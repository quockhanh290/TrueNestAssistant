"""Shared renter-hub domain rules.  No Telegram, HTTP, or DOM imports live here."""
import datetime as dt
import json
from contextlib import closing

from db import renter, vntime
from db.core import connect, _now, reuse_connections
from renter import renter_debrief
from renter import renter_kept
from renter import renter_offers
from renter import renter_rules
from renter import renter_schedule
from renter import renter_stock
from renter import renter_text


def _stamp(value):
    return value.timestamp() if hasattr(value, "timestamp") else float(value)


def current_request(tg_id, now=None):
    """Newest live request, else the newest request ended in the last MY_DAYS."""
    renter.migrate()
    stamp = _stamp(_now() if now is None else now)
    with closing(connect()) as conn:
        found = conn.execute(
            "SELECT id FROM renter_requests WHERE renter_telegram_id=? "
            "AND status IN ('open','proposed','chosen') ORDER BY created_at DESC,rowid DESC LIMIT 1",
            (tg_id,)).fetchone()
        if not found:
            found = conn.execute(
                "SELECT id FROM renter_requests WHERE renter_telegram_id=? "
                "AND status IN ('closed','expired') AND ended_at IS NOT NULL AND ended_at>0 AND ended_at>=? "
                "ORDER BY ended_at DESC,rowid DESC LIMIT 1",
                (tg_id, stamp - renter_kept.MY_DAYS * 86400)).fetchone()
    return renter.get_request(found["id"]) if found else None


def live_requests(tg_id):
    """Every live request owned by ``tg_id``, newest first."""
    renter.migrate()
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT id FROM renter_requests WHERE renter_telegram_id=? "
            "AND status IN ('open','proposed','chosen') "
            "ORDER BY created_at DESC,rowid DESC",
            (tg_id,)).fetchall()
    return [renter.get_request(row["id"]) for row in rows]


def chosen_request(tg_id, wanted, now=None):
    """Resolve a hub choice without revealing whether another renter owns it."""
    if not wanted:
        return current_request(tg_id, now), True
    request = renter_rules.owned_request(tg_id, wanted)
    if not request:
        return None, False
    if request.get("status") in ("open", "proposed", "chosen"):
        return request, True
    return current_request(tg_id, now), True


def doors(request, now=None):
    """The single visibility rule shared by the renter bot and web hub."""
    if not request:
        return {key: False for key in ("edit", "offers", "contacts", "debrief", "home")}
    status = request.get("status")
    stamp = _stamp(_now() if now is None else now)
    return {
        "edit": status not in ("chosen", "closed", "expired"),
        "offers": status not in ("closed", "expired"),
        "contacts": bool(request.get("availability_sent_at")),
        "debrief": renter_debrief.has_due(request.get("renter_telegram_id"), request["id"], stamp),
        "home": True,
    }


def contact_logs(tg_id, now=None):
    """Every request whose number-sharing log exists, newest first and without an age cut."""
    renter.migrate()
    stamp = _stamp(_now() if now is None else now)
    out = []
    with closing(connect()) as conn:
        rows = conn.execute("SELECT * FROM renter_requests WHERE renter_telegram_id=?"
                            " ORDER BY created_at DESC,rowid DESC", (tg_id,)).fetchall()
        for raw in rows:
            request = renter.get_request(raw["id"])
            if not doors(request, stamp)["contacts"]:
                continue
            lang = renter_rules.preferred_language(request=request, fallback="en")
            page = renter_schedule.contacts_page(tg_id, request["id"], stamp) or {"items": []}
            out.append({"request_id": request["id"], "path": "/contacts/" + request["id"],
                        "ended": request.get("status") in ("closed", "expired"),
                        "summary": renter_stock._summary(request, lang),
                        "count": sum(1 for item in page["items"] if item.get("released_at"))})
    return out


def mark_seen(request_id, page, now=None):
    """Remember a successfully opened renter page without changing business data."""
    renter.migrate()
    stamp = _stamp(_now() if now is None else now)
    with closing(connect()) as conn:
        conn.execute("INSERT INTO renter_page_seen(request_id,page,seen_at) VALUES (?,?,?) "
                     "ON CONFLICT(request_id,page) DO UPDATE SET seen_at=excluded.seen_at",
                     (request_id, page, stamp))
        conn.commit()


def history(tg_id, request_id, now=None):
    """Homes whose confirmed viewing has finished, using the debrief query as the source."""
    renter.migrate()
    stamp = _stamp(_now() if now is None else now)
    request = renter_rules.owned_request(tg_id, request_id)
    if not request:
        return None
    lang = renter_rules.preferred_language(request=request, fallback="en")
    homes = []
    with closing(connect()) as conn:
        answers = renter_debrief._answers(conn, request_id)
        for row in renter_debrief._home_rows(conn, request_id, stamp):
            raw = dict(row)
            answer = answers.get((raw["viewing_id"], str(raw["listing_id"])), {})
            try:
                parsed = json.loads(raw.get("parsed") or "{}")
            except (TypeError, ValueError, json.JSONDecodeError):
                parsed = {}
            homes.append({
                "key": renter.offer_code(request_id, "home", raw["listing_id"]),
                "title": renter_offers.safe_title(renter_offers.schema.normalize_parsed(parsed), lang),
                "viewed_at": raw["slot_at"],
                "verdict": answer.get("verdict"),
                "note": answer.get("note"),
            })
    texts = renter_text.hub_texts(lang)
    texts.update({"debrief_verdict_" + verdict: renter_text.get("debrief_verdict_" + verdict, lang)
                  for verdict in renter_debrief.VERDICTS})
    return {"lang": lang, "texts": texts, "homes": homes}


def _viewing_items(conn, request, now, texts, lang="vi"):
    rows = conn.execute(
        "SELECT slot_at FROM renter_contact_intents WHERE request_id=? AND status='booked' AND slot_at>? "
        "ORDER BY slot_at", (request["id"], now)).fetchall()
    if not rows:
        return None, 0
    first_day = vntime.from_ts(rows[0]["slot_at"]).date()
    same = [row for row in rows if vntime.from_ts(row["slot_at"]).date() == first_day]
    times = renter_text.day_text(first_day, lang) + " · " + ", ".join(
        vntime.from_ts(row["slot_at"]).strftime("%H:%M") for row in same)
    return {"kind": "viewing", "path": "/booked/" + request["id"],
            "title": texts["hub_today_viewing"],
            "sub": texts["hub_today_viewing_sub"].format(n=len(same), time=times)}, len(rows)


def hub_state(tg_id, now=None, request_id=None, first_name=None, photo_token=None):
    """Complete JSON-ready contract for GET /api/renter/me (HUBPERF: one pooled set of connections per call)."""
    with reuse_connections():
        return _hub_state(tg_id, now, request_id, first_name, photo_token)


def _hub_state(tg_id, now, request_id, first_name, photo_token):
    stamp = _stamp(_now() if now is None else now)
    renter_name = renter_rules.redact_phones(str(first_name or "").strip())[:40].strip() or None
    choices = live_requests(tg_id)
    request, found = chosen_request(tg_id, request_id, stamp)
    if not found:
        return None
    lang = renter_rules.preferred_language(tg_id, request=request, fallback="en")
    server_lang = renter_rules.stored_language(tg_id, request=request, fallback=lang)
    texts = renter_text.hub_texts(lang)
    requests = [{"id": item["id"], "summary": renter_stock._summary(item, lang),
                 "status": item.get("status"), "created_at": item.get("created_at")}
                for item in choices]
    if not request:
        return {"lang": lang, "server_lang": server_lang, "texts": texts, "request": None, "requests": requests,
                "today": [], "rows": [], "privacy": None, "renter_name": renter_name,
                "offers_card": None,
                "profile_path": "/me/profile" if contact_logs(tg_id, stamp) or _has_request(tg_id) else None}
    gate = doors(request, stamp)
    rid = request["id"]
    ended = request.get("status") in ("closed", "expired")
    # HUBPERF: one offer-list build gives both the counts (offer_stats) and the card's live homes (offers_page).
    offer_stats, live_offers = renter_offers.hub_offers(request, stamp, photo_token)
    offers_card = None
    if not ended and gate["offers"] and offer_stats["count"]:
        if live_offers:
            prices = [home["price_vnd"] for home in live_offers if home["price_vnd"] is not None]
            price_min, price_max = min(prices), max(prices)
            price_text = renter_text.money(price_min / 1_000_000, lang, short=True)
            if price_max != price_min:
                price_text += " - " + renter_text.money(price_max / 1_000_000, lang, short=True)
            offers_card = {"path": "/offers/" + request["id"], "count": len(live_offers),
                           "price_min_vnd": price_min, "price_max_vnd": price_max,
                           "price_text": price_text, "thumb": live_offers[0]["thumb"]}
    with closing(connect()) as conn:
        viewing, schedule_count = _viewing_items(conn, request, stamp, texts, lang)
        keep_due = renter_kept.ask_due(conn, request)
    today = []
    if not ended and viewing:
        today.append(viewing)
    debrief_row = (renter_debrief.hub_row(request.get("renter_telegram_id"), rid, stamp)
                   if not ended and gate["debrief"] else None)
    if debrief_row:
        suffix = "review" if debrief_row == "review" else "debrief"
        today.append({"kind": "debrief", "path": "/debrief/" + rid,
                      "title": texts["hub_today_" + suffix], "sub": texts["hub_today_" + suffix + "_sub"]})
    if keep_due:
        today.append({"kind": "keep", "path": "/kept/" + rid,
                      "title": texts["hub_today_keep"], "sub": texts["hub_today_keep_sub"]})
    if not ended and offer_stats["new"]:
        today.append({"kind": "new_offers", "path": "/offers/" + rid,
                      "title": texts["hub_today_offers"],
                      "sub": texts["hub_new_homes"].format(n=offer_stats["new"])})
    stock = (renter_stock.stock_units(request) if renter_stock.stock_invited(request["id"])      # KHOINVITE 09/12
             and renter_stock.has_stock(request) else [])
    if not ended and stock and not offer_stats["count"]:
        today.append({"kind": "kho", "path": "/kho/" + rid,
                      "title": texts["hub_today_kho"], "sub": texts["hub_today_kho_sub"]})
    rows = []
    if gate["offers"]:
        rows.extend([
            {"kind": "offers", "path": "/offers/" + rid, "count": offer_stats["count"],
             "new": offer_stats["new"], "sub": texts["hub_row_offers_sub"]},
            {"kind": "schedule", "path": "/schedule/" + rid, "count": schedule_count,
             "new": None, "sub": texts["hub_row_schedule_sub"]},
        ])
    status_key = "hub_status_" + request.get("status", "open")
    rows.append({"kind": "request", "path": "/request/" + rid, "count": None, "new": None,
                 "sub": texts.get(status_key, texts["hub_status_open"])})
    if not ended and stock:
        rows.append({"kind": "kho", "path": "/kho/" + rid, "count": len(stock), "new": None,
                     "sub": texts["hub_row_kho_sub"]})
    rows.append({"kind": "privacy", "path": "/me/privacy", "count": None, "new": None,
                 "sub": texts["hub_row_privacy_sub"]})
    contacts = renter_schedule.contacts_page(tg_id, rid, stamp) or {"items": []}
    kept = renter_kept.page(tg_id, rid, stamp) or {"homes": []}
    viewed = history(tg_id, rid, stamp) or {"homes": []}
    privacy = {
        "contacts": {"open": gate["contacts"], "path": "/contacts/" + rid if gate["contacts"] else None,
                     "count": sum(1 for item in contacts["items"] if item.get("released_at"))},
        "kept": {"path": "/kept/" + rid, "count": len(kept["homes"]),
                 "shown": ended and bool(kept["homes"]),
                 "ask": ended and bool(kept["homes"]) and kept.get("choice") is None,
                 "homes": kept["homes"] if ended else [], "until": kept.get("until") if ended else None},
        "history": {"path": "/history/" + rid, "count": len(viewed["homes"])},
        "note": renter_text.get("contacts_hint", lang),
    }
    return {"lang": lang, "server_lang": server_lang, "texts": texts, "renter_name": renter_name,
            "offers_card": offers_card,
            "request": {"id": rid, "status": request.get("status"), "ended": ended,
                        "summary": renter_stock._summary(request, lang)},
            "requests": requests, "today": today[:3], "rows": rows, "privacy": privacy,
            "profile_path": "/me/profile"}


def _has_request(tg_id):
    with closing(connect()) as conn:
        return conn.execute("SELECT 1 FROM renter_requests WHERE renter_telegram_id=? LIMIT 1",
                            (tg_id,)).fetchone() is not None
