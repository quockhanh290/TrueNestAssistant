"""Shared renter availability and viewing-booking rules."""
import datetime as dt
import json
import uuid
from contextlib import closing
from zoneinfo import ZoneInfo

from db.core import connect, _now
from db import clients, renter, deals, refresh, money as db_money, same_home, broker_terms, pair_events
from db.viewings import viewing_state
from media import listing_photos
from media import photos
from renter import renter_rules
from renter import renter_offers
from renter import renter_text
from renter import renter_prep

VN = ZoneInfo("Asia/Ho_Chi_Minh")
from db.viewing_bands import VIEW_HOURS as HOURS, MIN_NOTICE_S as MIN_NOTICE, vn_today  # one shared rule with /s/


def _stamp(now):
    return now.timestamp() if hasattr(now, "timestamp") else float(now)


def _grid(now):
    now = _stamp(now)
    first = dt.datetime.fromtimestamp(now, VN).date()
    return [dt.datetime.combine(first + dt.timedelta(days=day), dt.time(hour), VN).timestamp()
            for day in range(7) for hour in HOURS]


def _valid_slots(values, now):
    if not isinstance(values, list) or not values:
        return None
    allowed = set(_grid(now))
    slots = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        value = float(value)
        if value not in allowed or value < _stamp(now) + MIN_NOTICE:
            return None
        if value not in slots:
            slots.append(value)
    return sorted(slots)


def _mask(value):
    from db.client_rules import mask_phone
    return mask_phone(value)


def _queue_notice(conn, request, kind, ref, payload, now):
    ref = str(ref)
    cur = conn.execute(
        "INSERT OR IGNORE INTO renter_notice_log(request_id,kind,ref,created_at) VALUES (?,?,?,?)",
        (request["id"], kind, ref, now))
    if cur.rowcount:
        conn.execute("INSERT INTO renter_message_queue"
                     " (id,renter_telegram_id,request_id,kind,payload,created_at,next_try_at)"
                     " VALUES (?,?,?,?,?,?,?)",
                     ("rmq:" + uuid.uuid4().hex[:12], request["renter_telegram_id"], request["id"],
                      kind, json.dumps(payload, ensure_ascii=False), now, now))


INVITE_TTL_S = 48 * 3600       # FLOWFIX-A F3 (Khanh 29/11): a viewing invitation nobody answers ends after 48 hours
INVITE_EXPIRED_NOTICE = "notice:invite_expired"


def gone_reason(request, intent):
    """FLOWFIX-A F1/F2/F3: why an invitation can no longer be answered (None while it can)."""
    if request["status"] == "closed":
        return "request_closed"
    if request["status"] == "expired":
        return "request_expired"
    if intent["status"] == "expired":
        return "invite_expired"
    if intent["status"] == "cancelled" and intent["cancelled_by"] == "renter":
        return "renter_changed_mind"
    if request["status"] != "chosen" or intent["status"] != "pending":
        return "not_available"
    return None


def _gone(request, intent):
    """The 409 a stale Confirm / Decline gets: the old ``not_available`` code plus a plain Vietnamese reason."""
    reason = gone_reason(request, intent) or "not_available"
    result = {"error": "not_available", "reason": reason}
    if reason in renter_text.BROKER_GONE_TEXT:
        result["error_vi"] = renter_text.BROKER_GONE_TEXT[reason]
    return result, 409


def expire_stale_invites(now=None, path=None):
    """FLOWFIX-A F3: pending invitations unanswered for 48 hours end; the renter gets a notice with the way to
    other agents / homes, the broker a short message (the 12-hour reminder stays as it was)."""
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    from db import renter_ended
    done = 0
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        rows = conn.execute(
            "SELECT i.request_id,i.broker_id,i.reopen_count,r.name,r.renter_telegram_id,r.id AS rid"
            " FROM renter_contact_intents i JOIN renter_requests r ON r.id=i.request_id"
            " WHERE i.status='pending' AND r.status='chosen' AND i.notified_at IS NOT NULL AND i.notified_at<=?"
            " ORDER BY i.request_id,i.broker_id", (now - INVITE_TTL_S,)).fetchall()
        by_request = {}
        for row in rows:
            cur = conn.execute("UPDATE renter_contact_intents SET status='expired',updated_at=?"
                               " WHERE request_id=? AND broker_id=? AND status='pending'",
                               (now, row["request_id"], row["broker_id"]))
            if not cur.rowcount:
                continue
            done += 1
            pair_events.record(conn, request_id=row["request_id"], broker_id=row["broker_id"], kind="invite_expired", actor="system", detail={"after_hours": 48}, now=now)
            renter_ended.queue_invite_ended(conn, row["request_id"], row["broker_id"], "timeout", row["name"], now)
            by_request.setdefault(row["request_id"], []).append(row)
        for request_id, items in by_request.items():
            ref = ",".join("%s:%s" % (item["broker_id"], item["reopen_count"] or 0) for item in items)
            _queue_notice(conn, {"id": request_id, "renter_telegram_id": items[0]["renter_telegram_id"]},
                          INVITE_EXPIRED_NOTICE, ref, {"count": len(items)}, now)
        conn.commit()
    return done


def _public_name(row, lang):
    """Broker name a renter sees before the viewing is fixed: no phone, Zalo or link
    (security review 15/11 H3; same rule as the Offers page)."""
    raw = (row["display_name"] or row["name"] or "").strip()
    return renter_offers.public_broker_name(raw, lang) if raw else ""


def share_brokers(request_id, path=None, lang=None):
    """Names of shortlisted brokers who may still receive new availability."""
    renter.migrate(path)
    with closing(connect(path)) as conn:
        if lang is None:
            request = conn.execute("SELECT * FROM renter_requests WHERE id=?", (request_id,)).fetchone()
            lang = renter_rules.preferred_language(request=request, fallback="vi") if request else "vi"
        return sorted({_public_name(row, lang)
                       for row in conn.execute(
                            "SELECT b.display_name,b.name FROM renter_shortlist s"
                            " JOIN brokers b ON b.user_id=s.broker_id"
                            " LEFT JOIN renter_contact_intents i ON i.request_id=s.request_id"
                            "  AND i.broker_id=s.broker_id"
                            " WHERE s.request_id=? AND COALESCE(i.status,'')!='booked'",
                           (request_id,))
                       if (row["display_name"] or row["name"] or "").strip()})


def _contact_home_titles(conn, request_id, broker_id, lang):
    homes = []
    for row in conn.execute(
            "SELECT l.* FROM renter_shortlist s JOIN tg_listings l ON l.id=s.listing_id"
            " WHERE s.request_id=? AND s.broker_id=? ORDER BY s.created_at,s.listing_id",
            (request_id, broker_id)):
        try:
            parsed = json.loads(row["parsed"] or "{}")
        except ValueError:
            parsed = {}
        urls = [listing_photos.web_url(entry) for entry in listing_photos.list_entries(dict(row))]
        urls = [url for url in urls if url]
        homes.append({"title": renter_offers.safe_title(parsed, lang),
                      "thumb": (photos.thumb_url(urls[0]) or urls[0]) if urls else None})
    return homes


def _public_shortlist_homes(conn, request_id, lang, broker_id=None, renter_id=None,
                            photo_token=None, now=None):
    """Small offer-compatible home rows, in shortlist order."""
    args = [request_id]
    broker_filter = ""
    if broker_id is not None:
        broker_filter = " AND s.broker_id=?"
        args.append(broker_id)
    query = (
        "SELECT s.broker_id,l.*,b.display_name,b.name,c.code FROM renter_shortlist s"
        " JOIN tg_listings l ON l.id=s.listing_id"
        " JOIN brokers b ON b.user_id=s.broker_id"
        " JOIN renter_offer_codes c ON c.request_id=s.request_id AND c.kind='home'"
        "  AND c.target=CAST(s.listing_id AS TEXT)"
        " WHERE s.request_id=?" + broker_filter +
        " ORDER BY s.created_at,s.listing_id"
    )
    homes = []
    for row in conn.execute(query, args):
        listing = dict(row)
        try:
            parsed = json.loads(row["parsed"] or "{}")
        except ValueError:
            parsed = {}
        urls = renter_offers._photo_urls(
            listing, request_id, renter_id, photo_token, now)
        price = parsed.get("price_vnd")
        homes.append({
            "key": row["code"],
            "title": renter_offers.safe_title(parsed, lang),
            "price_text": renter_text.money(
                float(price) / 1_000_000 if price is not None else None, lang, short=True),
            "thumb": (renter_offers.photos.thumb_url(urls[0]) or urls[0]) if urls else None,
            "district": renter_rules.place_label(parsed["district"], lang) if parsed.get("district") else None,
            "broker_name": _public_name(row, lang),
            "broker_id": row["broker_id"],
        })
    order = {}
    owned = renter_rules.owned_request(renter_id, request_id) if renter_id is not None else None
    if owned:
        try:
            page = renter_offers.offers_page(owned, now if now is not None else _now(), photo_token)
            order = {home["key"]: i for i, home in enumerate(page["homes"])}
        except Exception:
            order = {}
    homes.sort(key=lambda home: order.get(home["key"], len(order)))  # stable: same order as Offers
    return homes


def booked_page(tg_id, request_id, now=None, path=None, photo_token=None):
    """Booked and still-waiting viewings for one renter-owned request."""
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    with closing(connect(path)) as conn:
        request = conn.execute(
            "SELECT * FROM renter_requests WHERE id=? AND renter_telegram_id=?",
            (request_id, tg_id)).fetchone()
        if not request:
            return None
        lang = renter_rules.preferred_language(request=request, fallback="vi")
        ended = request["status"] in ("closed", "expired")
        all_homes = _public_shortlist_homes(
            conn, request_id, lang, renter_id=tg_id, photo_token=photo_token, now=now)
        homes_by_broker = {}
        for home in all_homes:
            public = {key: home[key] for key in ("key", "title", "price_text", "thumb")}
            homes_by_broker.setdefault(home["broker_id"], []).append(public)
        bookings = []
        for row in conn.execute(
                "SELECT i.broker_id,i.slot_at,b.display_name,b.name,b.phone,c.code"
                " FROM renter_contact_intents i"
                " JOIN brokers b ON b.user_id=i.broker_id"
                " JOIN renter_offer_codes c ON c.request_id=i.request_id AND c.kind='broker'"
                "  AND CAST(c.target AS INTEGER)=i.broker_id"
                " WHERE i.request_id=? AND i.status='booked' AND i.slot_at>=?"
                " ORDER BY i.slot_at,i.broker_id", (request_id, now)):
            bookings.append({
                "key": row["code"], "broker_name": row["display_name"] or row["name"] or "",
                "broker_phone": row["phone"] or "", "slot_at": row["slot_at"],
                "homes": homes_by_broker.get(row["broker_id"], []),
            })
        waiting = []
        pending = conn.execute(
            "SELECT i.broker_id,b.display_name,b.name,c.code FROM renter_contact_intents i"
            " JOIN brokers b ON b.user_id=i.broker_id"
            " JOIN renter_offer_codes c ON c.request_id=i.request_id AND c.kind='broker'"
            "  AND CAST(c.target AS INTEGER)=i.broker_id"
            " WHERE i.request_id=? AND i.status='pending' ORDER BY i.created_at,i.broker_id",
            (request_id,)).fetchall()
        for row in pending:
            broker = broker_page(row["broker_id"], request_id, now=now, path=path)
            homes = homes_by_broker.get(row["broker_id"], [])
            waiting.append({
                "key": row["code"], "broker_name": _public_name(row, lang),
                "homes_count": len(homes),
                "sent_count": sum(1 for slot in (broker or {}).get("slots", []) if slot["state"] == "free"),
                "thumb": homes[0]["thumb"] if homes else None,
            })
        return {
            "lang": lang, "texts": renter_text.public_schedule_texts(lang),
            "request": request_id, "ended": ended, "bookings": bookings,
            "waiting": waiting, "viewing_tips": renter_prep.build_texts(lang, "schedule:tips"),
        }


def contacts_page(tg_id, request_id, now=None, path=None):
    """Read-only per-request log of brokers whose contact was released."""
    renter.migrate(path)
    with closing(connect(path)) as conn:
        request = conn.execute(
            "SELECT * FROM renter_requests WHERE id=? AND renter_telegram_id=?",
            (request_id, tg_id)).fetchone()
        if not request:
            return None
        now = _stamp(_now() if now is None else now)
        ended = request["status"] in ("closed", "expired")
        lang = renter_rules.preferred_language(request=request, fallback="vi")
        items = []
        query = (
            "SELECT i.broker_id,i.client_id,i.status,i.cancelled_by,i.contact_released_at,i.confirmed_contact,"
            " i.reopen_count,i.slot_at,i.viewing_id,b.display_name,b.name,c.code,"
            " v.status AS viewing_status,v.scheduled_at AS viewing_slot FROM renter_contact_intents i"
            " JOIN brokers b ON b.user_id=i.broker_id"
            " JOIN renter_offer_codes c ON c.request_id=i.request_id AND c.kind='broker'"
            "  AND CAST(c.target AS INTEGER)=i.broker_id"
            " LEFT JOIN viewings v ON v.id=i.viewing_id"
            " WHERE i.request_id=? AND (i.contact_released_at IS NOT NULL OR i.confirmed_contact IS NOT NULL)"
            " ORDER BY i.contact_released_at IS NULL, i.contact_released_at DESC, i.broker_id"
        )
        for row in conn.execute(query, (request_id,)):
            # Contact history gives renter answers precedence over a later
            # cancellation, while the shared helper still owns the seen/past rules.
            candidate_status = ("done" if row["viewing_status"] == "done" else
                                "scheduled" if row["viewing_id"] else row["viewing_status"])
            worked_state = viewing_state({
                "id": row["viewing_id"], "status": candidate_status,
                "scheduled_at": row["viewing_slot"] if row["viewing_id"] else row["slot_at"],
            }, now=now, conn=conn)
            broker_cancelled = (row["status"] == "cancelled"
                                and row["cancelled_by"] != "renter")
            if worked_state == "done":
                state = "viewed"
            elif ended and not broker_cancelled:
                state = "closed"
            elif row["status"] == "cancelled":
                state = "cancelled"
            elif row["status"] == "booked" and worked_state == "past":
                state = "past"
            elif row["status"] == "booked":
                state = "active"
            else:
                state = "pending"
            from db import renter_ended
            held = renter_ended.card_holds_contact(conn, row["broker_id"], row["client_id"],
                                                   row["confirmed_contact"])
            verdicts = conn.execute(
                "SELECT listing_id,verdict FROM renter_debrief WHERE request_id=? AND broker_id=?"
                " ORDER BY updated_at DESC", (request_id, row["broker_id"])).fetchall()
            latest = {}
            for verdict in verdicts:
                latest.setdefault(str(verdict["listing_id"]), verdict["verdict"])
            items.append({
                "key": row["code"],
                "broker_name": ((row["display_name"] or row["name"] or "") if row["status"] == "booked"
                                else _public_name(row, lang)),
                "homes": _contact_home_titles(conn, request_id, row["broker_id"], lang),
                "liked": sum(1 for value in latest.values() if value in ("liked", "may_close")),
                "slot_at": row["viewing_slot"] if row["viewing_id"] else row["slot_at"],
                "released_at": row["contact_released_at"],
                "channel": request["contact_channel"],
                "state": state,
                "held": held,
                "reopen_count": int(row["reopen_count"] or 0),
            })
        sent = request["availability_sent_at"] is not None
        return {"lang": lang, "texts": renter_text.public_schedule_texts(lang),
                "request": request_id, "count": len(items),
                "ended": ended,
                "contact": request["phone"] if sent else None,
                "channel": request["contact_channel"] if sent else None,
                "items": items}


def _focus_home(conn, request_id, home, now):
    """BR-06b: the offer code of a home this request shortlisted that is still available, else None (generic screen)."""
    if not home:
        return None
    row = conn.execute(
        "SELECT c.code,l.status,l.parsed FROM renter_offer_codes c JOIN renter_shortlist s"
        " ON s.request_id=c.request_id AND CAST(s.listing_id AS TEXT)=c.target JOIN tg_listings l ON l.id=s.listing_id"
        " WHERE c.request_id=? AND c.kind='home' AND c.code=?", (request_id, str(home))).fetchone()
    if not row:
        return None
    try:
        parsed = json.loads(row["parsed"] or "{}")
    except ValueError:
        parsed = {}
    from listings import listing_codes
    if not listing_codes.availability(parsed, row["status"], dt.date.fromtimestamp(now)).get("ok"):
        return None
    return row["code"]


def schedule_page(tg_id, request_id, now=None, path=None, username=None, photo_token=None, home=None):
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    with closing(connect(path)) as conn:
        request = conn.execute(
            "SELECT * FROM renter_requests WHERE id=? AND renter_telegram_id=?", (request_id, tg_id)).fetchone()
        if not request:
            return None
        lang = renter_rules.preferred_language(request=request, fallback="vi")
        shortlist = conn.execute("SELECT * FROM renter_shortlist WHERE request_id=?", (request_id,)).fetchall()
        homes = _public_shortlist_homes(
            conn, request_id, lang, renter_id=tg_id, photo_token=photo_token, now=now)
        focus = _focus_home(conn, request_id, home, now)
        schedule_homes = [{key: h[key] for key in
                           ("key", "title", "price_text", "thumb", "district", "broker_name")}
                          for h in homes]
        if focus:
            schedule_homes.sort(key=lambda h: h["key"] != focus)   # stable: the focused home first
        booked = {row[0] for row in conn.execute(
            "SELECT slot_at FROM renter_contact_intents WHERE request_id=? AND status='booked'", (request_id,))}
        bookings = []
        for item in conn.execute(
                "SELECT i.broker_id,i.slot_at,b.display_name,b.name,b.phone,c.code FROM renter_contact_intents i"
                " JOIN brokers b ON b.user_id=i.broker_id JOIN renter_offer_codes c"
                " ON c.request_id=i.request_id AND c.kind='broker' AND CAST(c.target AS INTEGER)=i.broker_id"
                " WHERE i.request_id=? AND i.status='booked' AND i.slot_at>=? ORDER BY i.slot_at",
                (request_id, now)):
            titles = [home["title"] for home in _contact_home_titles(
                conn, request_id, item["broker_id"], lang)]
            bookings.append({"key": item["code"], "broker_name": item["display_name"] or item["name"] or "",
                             "broker_phone": item["phone"] or "", "slot_at": item["slot_at"],
                             "titles": titles})
        selected = {row[0] for row in conn.execute(
            "SELECT slot_at FROM renter_availability WHERE request_id=?", (request_id,))}
        shared = conn.execute(
            "SELECT phone,created_at FROM renter_contact_share WHERE renter_telegram_id=?", (tg_id,)).fetchone()
        if shared and shared["created_at"] < now - 3600:
            conn.execute("DELETE FROM renter_contact_share WHERE renter_telegram_id=?", (tg_id,))
            conn.commit()
            shared = None
        slots = []
        for value in _grid(now):
            state = "booked" if value in booked else ("past" if value < now else
                    "too_soon" if value < now + MIN_NOTICE else "free")
            slots.append({"slot_at": value, "state": state, "selected": value in selected})
        return {
            "lang": lang,
            "texts": renter_text.public_schedule_texts(lang),
            "request": request_id,
            "today": vn_today(now).isoformat(),
            "summary": {"homes": len(shortlist), "brokers": len({r["broker_id"] for r in shortlist})},
            "homes": schedule_homes,
            "focus_home": focus,
            "slots": slots,
            "contact": _mask(request["phone"]) if request["availability_sent_at"] else None,
            "contact_channel": request["contact_channel"],
            "shared_phone": shared["phone"] if shared else None,
            "telegram_contact": renter_rules.clean_contact("telegram", "", username=username),
            "locked": request["status"] if request["status"] in ("closed", "expired") else None,
            "status": request["status"],
            "bookings": bookings,
            "has_waiting": bool(conn.execute(
                "SELECT 1 FROM renter_contact_intents WHERE request_id=? AND status='pending' LIMIT 1",
                (request_id,)).fetchone()),
            "viewing_tips": renter_prep.build_texts(lang, "schedule:tips"),
            "share_with": share_brokers(request_id, path=path, lang=lang),
        }


def save_schedule(tg_id, request_id, body, now=None, path=None, username=None):
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    body = body if isinstance(body, dict) else {}
    slots = _valid_slots(body.get("slots"), now)
    if slots is None:
        return {"error": "bad_field", "fields": [{"field": "slots"}]}, 400
    try:
        with closing(connect(path)) as conn:
            conn.execute("BEGIN IMMEDIATE")
            request = conn.execute(
                "SELECT * FROM renter_requests WHERE id=? AND renter_telegram_id=?", (request_id, tg_id)).fetchone()
            if not request:
                return {"error": "not_found"}, 404
            if request["status"] not in ("open", "proposed", "chosen"):
                return {"error": "read_only"}, 409
            reinvite_cancelled(conn, request_id, now)
            chosen = conn.execute(
                "SELECT broker_id,listing_id FROM renter_shortlist WHERE request_id=?", (request_id,)).fetchall()
            if not chosen:
                return {"error": "no_shortlist"}, 400
            channel = body.get("channel")
            contact = body.get("contact")
            if channel is None and contact is None and request["availability_sent_at"]:
                channel, contact = request["contact_channel"], request["phone"]
            cleaned = renter_rules.clean_contact(channel, contact, username=username)
            if not cleaned:
                return {"error": "bad_field", "fields": [{"field": "contact"}]}, 400
            grouped = {}
            for row in chosen:
                grouped.setdefault(row["broker_id"], []).append(row["listing_id"])
            eligible = {}
            held_homes = 0          # RENTERTIMESACK: homes of agents who cannot take the times now
            from db import group_status       # REMINDGATE2 door 2: outside the test group = not invited
            excluded = group_status.renter_excluded(path)
            for broker_id, listing_ids in grouped.items():
                cooldown = refresh.get_refresh_cooldown(broker_id, path=path)
                locked = (broker_id in excluded or broker_terms.is_fee_blocked_for_request(broker_id, request_id, now=now, path=path)
                          or (cooldown and float(cooldown) > now))
                if not locked:
                    eligible[broker_id] = listing_ids
                else:
                    held_homes += len(listing_ids)
            if not eligible:
                return {"error": "no_broker"}, 409
            booked_slots = [row[0] for row in conn.execute(
                "SELECT slot_at FROM renter_contact_intents WHERE request_id=? AND status='booked'", (request_id,))]
            conn.execute("DELETE FROM renter_availability WHERE request_id=?", (request_id,))
            conn.executemany("INSERT INTO renter_availability(request_id,slot_at) VALUES (?,?)",
                             [(request_id, slot) for slot in sorted(set(slots + booked_slots))])
            shared = conn.execute("SELECT phone,created_at FROM renter_contact_share WHERE renter_telegram_id=?",
                                  (tg_id,)).fetchone()
            verified = int(bool(shared and shared["created_at"] >= now - 3600 and shared["phone"] == cleaned))
            conn.execute("UPDATE renter_requests SET status='chosen',chosen_broker_id=NULL,phone=?,"
                         " contact_channel=?,phone_verified=?,availability_sent_at=? WHERE id=?",
                         (cleaned, channel, verified, now, request_id))
            match_ids = json.loads(request["match_request_ids"] or "[]")
            if match_ids:
                marks = ",".join("?" for _ in match_ids)
                conn.execute("UPDATE send_queue SET status='failed' WHERE kind='renter_lead'"
                             f" AND status='queued' AND request_id IN ({marks})", match_ids)
            rebook_refused = 0
            reached = {}            # RENTERTIMESACK: agent -> homes, whose pending invitation now carries these times
            for broker_id, listing_ids in eligible.items():
                existing = conn.execute("SELECT status,viewing_id,cancelled_by,reopen_count FROM renter_contact_intents WHERE request_id=? AND broker_id=?",
                                        (request_id, broker_id)).fetchone()
                shown = {"slot_count": len(slots), "listing_count": len(listing_ids), "channel": channel}
                if existing:
                    if (existing["status"] == "cancelled" and existing["cancelled_by"] == "renter"
                            and int(existing["reopen_count"] or 0) < 1):
                        conn.execute("UPDATE renter_contact_intents SET status='pending',listing_count=?,notified_at=?,"
                                     " reminded_at=NULL,renter_told_at=NULL,slot_at=NULL,viewing_id=NULL,cancelled_by=NULL,"
                                     " reopen_count=reopen_count+1,updated_at=? WHERE request_id=? AND broker_id=?",
                                     (len(listing_ids), now, now, request_id, broker_id))
                        pair_events.record(conn, request_id=request_id, broker_id=broker_id, kind="invite_reopened", actor="renter", detail={"from_status": "cancelled", "reopen_count": int(existing["reopen_count"] or 0) + 1}, now=now)
                    elif existing["status"] == "cancelled":
                        rebook_refused += 1
                        held_homes += len(listing_ids)
                        continue
                    elif existing["status"] == "closed":
                        if not conn.execute(
                                "SELECT 1 FROM renter_ask_prices WHERE request_id=? AND broker_id=?"
                                " AND closed_at IS NULL LIMIT 1", (request_id, broker_id)).fetchone():
                            continue
                        conn.execute("UPDATE renter_contact_intents SET status='pending',listing_count=?,notified_at=?,"
                                     " reminded_at=NULL,updated_at=? WHERE request_id=? AND broker_id=?",
                                     (len(listing_ids), now, now, request_id, broker_id))
                        pair_events.record(conn, request_id=request_id, broker_id=broker_id, kind="invite_reopened", actor="renter", detail={"from_status": "closed", "reopen_count": int(existing["reopen_count"] or 0)}, now=now)
                    else:
                        if existing["status"] == "pending":
                            conn.execute("UPDATE renter_contact_intents SET listing_count=?,notified_at=?,"
                                         " reminded_at=NULL,updated_at=? WHERE request_id=? AND broker_id=?",
                                         (len(listing_ids), now, now, request_id, broker_id))
                            pair_events.record(conn, request_id=request_id, broker_id=broker_id, kind="times_updated", actor="renter", detail=shown, now=now)
                            reached[broker_id] = len(listing_ids)    # still invited: the new times reach him too
                        continue
                else:
                    conn.execute("INSERT INTO renter_contact_intents"
                                 " (request_id,broker_id,status,created_at,listing_count,notified_at,updated_at)"
                                 " VALUES (?,?,'pending',?,?,?,?)",
                                 (request_id, broker_id, now, len(listing_ids), now, now))
                    pair_events.record(conn, request_id=request_id, broker_id=broker_id, kind="times_sent", actor="renter", detail=shown, now=now)
                payload = {"request_id": request_id, "listing_count": len(listing_ids)}
                conn.execute("INSERT INTO send_queue(kind,request_id,broker_id,payload,status,attempts,next_try_at)"
                             " VALUES ('renter_viewing_ask',?,?,?,'queued',0,?)"
                             " ON CONFLICT(request_id,broker_id,kind) DO UPDATE SET payload=excluded.payload,"
                             " status='queued',attempts=0,next_try_at=excluded.next_try_at,sent_at=NULL,attempted_at=NULL",
                             (request_id, broker_id, json.dumps(payload), now))
                reached[broker_id] = len(listing_ids)
            if reached:
                _queue_times_sent(conn, request, {"slots": len(slots), "brokers": len(reached),
                                                  "homes": sum(reached.values()), "held": held_homes}, now)
            conn.commit()
    except Exception:
        # VIEWFIX 12/12: the renter sees the error; the server keeps the trace (was: no log at all)
        import logging
        logging.getLogger(__name__).exception("renter viewing times for request %s not saved", request_id)
        return {"error": "write_failed"}, 500
    return {"ok": True, "rebook_refused": rebook_refused}, 200


TIMES_SENT_KIND = "notice:times_sent"


def _queue_times_sent(conn, request, payload, now):
    """RENTERTIMESACK: one "your times were sent" notice per save; an unsent older one is replaced, never stacked."""
    body = json.dumps(payload, ensure_ascii=False)
    queued = conn.execute(
        "SELECT id FROM renter_message_queue WHERE request_id=? AND kind=? AND sent_at IS NULL AND failed_at IS NULL"
        " ORDER BY created_at DESC LIMIT 1", (request["id"], TIMES_SENT_KIND)).fetchone()
    if queued:
        conn.execute("UPDATE renter_message_queue SET payload=?,created_at=?,next_try_at=?,attempts=0 WHERE id=?",
                     (body, now, now, queued["id"]))
        return
    _queue_notice(conn, request, TIMES_SENT_KIND, uuid.uuid4().hex, payload, now)


def _listing_row(conn, listing_id):
    row = conn.execute("SELECT * FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
    if not row:
        return None
    listing = dict(row)
    try:
        listing["parsed"] = json.loads(row["parsed"] or "{}")
    except ValueError:
        listing["parsed"] = {}
    return listing


def _own_price(listing):
    try:
        return int((listing.get("parsed") or {}).get("price_vnd"))
    except (TypeError, ValueError):
        return None


def _reported_rented(conn, request_id, broker_id, listing_ids):
    """Decision 49: whether this broker reported any listed copy rented since this stock invitation was made."""
    listing_ids = set(listing_ids)
    if not listing_ids:
        return False
    marks = ",".join("?" for _ in listing_ids)
    rows = conn.execute(
        "SELECT listing_id,asked_at FROM renter_ask_prices WHERE request_id=? AND broker_id=?"
        f" AND listing_id IN ({marks})", (request_id, broker_id, *listing_ids)).fetchall()
    if not rows:
        return False
    asked_at = min(row["asked_at"] for row in rows)
    for listing_id in listing_ids:
        current = conn.execute("SELECT status FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
        if (current and current[0] == "rented") or conn.execute(
                "SELECT 1 FROM tg_events WHERE listing_id=? AND new_status='rented' AND created_at>=? LIMIT 1",
                (listing_id, asked_at - 1)).fetchone():
            return True
    return False


def broker_lines(conn, request_id, broker_id, path=None):
    """The homes this broker was asked for, one line per card, with the price he takes the renter at (KHO-RULE 2.M).

    Taken = min(the price asked, his lowest in the card when asked, his lowest in the card now); a broker whose
    listings are all gone keeps the locked price. One shared function: /pick, the invitation, the nudge and the
    confirm all read it. [] when the renter asked nothing through the stock (the old shortlist flow)."""
    rows = [dict(row) for row in conn.execute(
        "SELECT * FROM renter_ask_prices WHERE request_id=? AND broker_id=? AND closed_at IS NULL"
        " ORDER BY asked_at, listing_id",
        (request_id, broker_id))]
    if not rows:
        return []
    from renter import renter_stock
    cards, index = renter_stock.kho_cards(path)
    members = {entry["id"]: group for entry, group in cards}
    prices = {entry["id"]: entry.get("price_vnd") for entry, group in cards}
    grouped = {}
    for row in rows:
        grouped.setdefault(row["card"] or row["listing_id"], []).append(row)
    lines = []
    for card, group in grouped.items():
        ids = [row["listing_id"] for row in group]
        quoted = int(group[0]["quoted_price_vnd"])
        asked_own = min(int(row["own_price_vnd"] if row["own_price_vnd"] is not None else row["quoted_price_vnd"])
                        for row in group)
        entry_id = next((index[i] for i in ids if i in index), None)
        if entry_id:
            live = [listing for owner, listing in members.get(entry_id, []) if owner == broker_id]
        else:
            live = [found for found in (_listing_row(conn, i) for i in ids)
                    if found and found.get("status") == "submitted"]
        live = sorted(((_own_price(item), str(item["id"]), item) for item in live if _own_price(item) is not None),
                      key=lambda item: item[:2])
        own_now = live[0][0] if live else None
        market = prices.get(entry_id) if entry_id else None   # KHO decision 79: the card's main price, read now
        # 1c (Khanh 12/12): how many OTHER brokers post this card now (distinct owners of its live copies)
        others = len({owner for owner, _ in members.get(entry_id, []) if owner != broker_id}) if entry_id else 0
        taken = min([quoted, asked_own] + ([own_now] if own_now is not None else []))
        if live:
            listing_id = live[0][1]
        else:
            listing_id = min(group, key=lambda row: (row["price_vnd"] if row["price_vnd"] is not None else 1 << 60,
                                                     row["listing_id"]))["listing_id"]
        if taken < quoted:
            kind = "lowest"
        elif own_now is not None and own_now > quoted:
            kind = "raised"
        else:
            kind = "plain"
        agree = None if (own_now is not None and taken == own_now == quoted) else taken
        reported = _reported_rented(conn, request_id, broker_id, ids)
        found = _listing_row(conn, listing_id) or {"parsed": {}}
        parsed = found.get("parsed") or {}
        lines.append({"card": card, "listing_id": listing_id, "card_ids": set(ids) | {str(i[1]) for i in live},
                      "quoted": quoted, "own_asked": asked_own, "own_now": own_now, "taken": taken,
                      "price_vnd": own_now if own_now is not None else asked_own, "agree_price_vnd": agree,
                      "market_vnd": int(market) if market is not None else None,
                      "kind": kind, "others": others, "reported_rented": reported, "listing": found,
                      "title": parsed.get("building_name") or renter_offers.safe_title(parsed, "vi")})
    return lines


def _fail_queued_same_ids(conn, request_id, broker_id, kind, listing_ids):
    """Q1 (Khanh 24/11): a still-unsent opposite message about the same homes is dropped. True when one was dropped."""
    row = conn.execute("SELECT payload FROM send_queue WHERE request_id=? AND broker_id=? AND kind=? AND status='queued'",
                       (request_id, broker_id, kind)).fetchone()
    if not row:
        return False
    try:
        queued = set(json.loads(row["payload"] or "{}").get("listing_ids") or [])
    except (TypeError, ValueError):
        return False
    if queued != set(listing_ids):
        return False
    conn.execute("UPDATE send_queue SET status='failed' WHERE request_id=? AND broker_id=? AND kind=?",
                 (request_id, broker_id, kind))
    return True


def reinvite_cancelled(conn, request_id, now):
    """Open stock rows closed by a viewing that is no longer booked; save_schedule sends any resulting invitation."""
    rows = conn.execute(
        "SELECT a.broker_id,a.listing_id,COALESCE(NULLIF(a.card,''),a.listing_id) AS card"
        " FROM renter_ask_prices a"
        " JOIN renter_contact_intents i ON i.request_id=a.request_id AND i.broker_id=a.broker_id"
        " WHERE a.request_id=? AND a.closed_at IS NOT NULL AND a.closed_by_viewing IS NOT NULL"
        " AND i.status IN ('closed','pending')"
        " AND NOT EXISTS (SELECT 1 FROM renter_contact_intents held WHERE held.request_id=a.request_id"
        " AND held.viewing_id=a.closed_by_viewing AND held.status='booked')",
        (request_id,)).fetchall()
    grouped = {}
    for row in rows:
        grouped.setdefault((row["broker_id"], row["card"]), []).append(row)
    for (broker_id, _card), group in grouped.items():
        listing_ids = [row["listing_id"] for row in group]
        if _reported_rented(conn, request_id, broker_id, listing_ids):
            continue
        for listing_id in listing_ids:
            conn.execute("UPDATE renter_ask_prices SET closed_at=NULL,closed_by_viewing=NULL"
                         " WHERE request_id=? AND broker_id=? AND listing_id=? AND closed_at IS NOT NULL",
                         (request_id, broker_id, listing_id))
            if conn.execute("INSERT OR IGNORE INTO renter_shortlist(request_id,broker_id,listing_id,created_at)"
                            " VALUES (?,?,?,?)", (request_id, broker_id, listing_id, now)).rowcount:
                pair_events.record(conn, request_id=request_id, broker_id=broker_id, kind="home_picked", actor="renter", listing_id=listing_id, detail={"via": "stock"}, now=now)


def reopen_closed_by(conn, viewing_id, now, path=None):
    """KHO-REOPEN: a confirmed viewing was cancelled; the stock rows that booking closed open again for the other
    brokers, in the cancel's own transaction (the caller commits). Nothing is written when nothing can be booked."""
    intent = conn.execute("SELECT request_id,broker_id FROM renter_contact_intents WHERE viewing_id=?",
                          (viewing_id,)).fetchone()
    if not intent:
        return
    request_id, owner_id = intent["request_id"], intent["broker_id"]
    request = conn.execute("SELECT status FROM renter_requests WHERE id=?", (request_id,)).fetchone()
    if not request or request["status"] != "chosen":
        return
    rows = conn.execute(
        "SELECT broker_id,listing_id,COALESCE(NULLIF(card,''),listing_id) AS card FROM renter_ask_prices"
        " WHERE request_id=? AND closed_by_viewing=? AND closed_at IS NOT NULL AND broker_id!=?",
        (request_id, viewing_id, owner_id)).fetchall()
    if not rows:
        return
    booked = [row[0] for row in conn.execute(
        "SELECT slot_at FROM renter_contact_intents WHERE request_id=? AND status='booked'", (request_id,))]
    if not any(row[0] >= now + MIN_NOTICE and not any(abs(row[0] - other) < 3600 for other in booked)
               for row in conn.execute("SELECT slot_at FROM renter_availability WHERE request_id=?", (request_id,))):
        return
    by_broker = {}
    for row in rows:
        by_broker.setdefault(row["broker_id"], {}).setdefault(row["card"], []).append(row)
    by_broker = {
        broker_id: [row for group in cards.values()
                    if not _reported_rented(conn, request_id, broker_id,
                                            [row["listing_id"] for row in group])
                    for row in group]
        for broker_id, cards in by_broker.items()
    }
    from db import group_status        # REMINDGATE2 door 2: no reopened invitation to a broker outside the group
    excluded = group_status.renter_excluded(path)
    for other_id, reopened in by_broker.items():
        if not reopened or other_id in excluded:
            continue
        state = conn.execute("SELECT status FROM renter_contact_intents WHERE request_id=? AND broker_id=?",
                             (request_id, other_id)).fetchone()
        if not state or state["status"] not in ("closed", "pending"):
            continue
        for row in reopened:
            conn.execute("UPDATE renter_ask_prices SET closed_at=NULL,closed_by_viewing=NULL"
                         " WHERE request_id=? AND broker_id=? AND listing_id=?",
                         (request_id, other_id, row["listing_id"]))
            conn.execute("INSERT OR IGNORE INTO renter_shortlist(request_id,broker_id,listing_id,created_at)"
                         " VALUES (?,?,?,?)", (request_id, other_id, row["listing_id"], now))
        conn.execute("UPDATE renter_contact_intents SET status='pending',notified_at=?,reminded_at=NULL,updated_at=?"
                     " WHERE request_id=? AND broker_id=? AND status IN ('closed','pending')",
                     (now, now, request_id, other_id))
        if state["status"] == "closed":
            pair_events.record(conn, request_id=request_id, broker_id=other_id, kind="invite_reopened", actor="system", detail={"from_status": "closed"}, now=now)
        cards = {row["card"] for row in reopened}
        lines = [line for line in broker_lines(conn, request_id, other_id, path)
                 if (line["card"] or line["listing_id"]) in cards]
        if not lines:
            continue
        ids = sorted(set().union(*(line["card_ids"] for line in lines)))
        if _fail_queued_same_ids(conn, request_id, other_id, "renter_viewing_closed", ids):
            continue
        titles = [f'{line["title"]} {db_money.format_vnd(line["price_vnd"])}' for line in lines]
        payload = {"request_id": request_id, "listing_ids": ids, "titles": titles}
        conn.execute(
            "INSERT INTO send_queue(kind,request_id,broker_id,payload,status,attempts,next_try_at)"
            " VALUES ('renter_viewing_reopened',?,?,?,'queued',0,?)"
            " ON CONFLICT(request_id,broker_id,kind) DO UPDATE SET payload=excluded.payload,"
            " status='queued',attempts=0,next_try_at=excluded.next_try_at,sent_at=NULL,attempted_at=NULL",
            (request_id, other_id, json.dumps(payload, ensure_ascii=False), now))


def _close_other_stock_invitations(conn, request_id, winner_id, taken_lines, now, path, viewing_id=None):
    """Close only the stock-card rows another broker can no longer confirm, inside confirm's transaction."""
    taken_cards = {line["card"] or line["listing_id"] for line in taken_lines}
    if not taken_cards:
        return
    taken_ids = set().union(*(line["card_ids"] for line in taken_lines))

    def photo_codes(listing_id):
        row = conn.execute("SELECT photo_hashes FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
        try:
            values = json.loads(row[0] or "{}").values() if row else ()
        except (TypeError, ValueError):
            values = ()
        return tuple(str(value) for value in values)

    taken_photos = {listing_id: photo_codes(listing_id) for listing_id in taken_ids}
    for row in conn.execute(
            "SELECT listing_id,COALESCE(NULLIF(card,''),listing_id) AS card FROM renter_ask_prices"
            " WHERE request_id=? AND closed_at IS NULL", (request_id,)):
        if row["card"] in taken_cards:
            continue
        candidate = photo_codes(row["listing_id"])
        if any(sum(1 for code in candidate if any(same_home.hamming_hex(code, other) <= same_home.HAMMING_MAX
                                                   for other in codes)) >= 2
               for codes in taken_photos.values()):
            taken_cards.add(row["card"])

    placeholders = ",".join("?" for _ in taken_cards)
    others = conn.execute(
        "SELECT DISTINCT a.broker_id FROM renter_ask_prices a"
        " JOIN renter_contact_intents i ON i.request_id=a.request_id AND i.broker_id=a.broker_id"
        " WHERE a.request_id=? AND a.broker_id!=? AND a.closed_at IS NULL AND i.status='pending'"
        f" AND COALESCE(NULLIF(a.card,''),a.listing_id) IN ({placeholders})",
        (request_id, winner_id, *taken_cards)).fetchall()
    for other in others:
        other_id = other["broker_id"]
        closed_lines = [line for line in broker_lines(conn, request_id, other_id, path)
                        if (line["card"] or line["listing_id"]) in taken_cards]
        if not closed_lines:
            continue
        closed_ids = set().union(*(line["card_ids"] for line in closed_lines))
        titles = [f'{line["title"]} {db_money.format_vnd(line["price_vnd"])}' for line in closed_lines]
        conn.execute(
            "UPDATE renter_ask_prices SET closed_at=?,closed_by_viewing=? WHERE request_id=? AND broker_id=?"
            f" AND closed_at IS NULL AND COALESCE(NULLIF(card,''),listing_id) IN ({placeholders})",
            (now, viewing_id, request_id, other_id, *taken_cards))
        for listing_id in closed_ids:
            conn.execute("DELETE FROM renter_shortlist WHERE request_id=? AND broker_id=? AND listing_id=?",
                         (request_id, other_id, listing_id))
        remaining = conn.execute(
            "SELECT 1 FROM renter_ask_prices WHERE request_id=? AND broker_id=? AND closed_at IS NULL LIMIT 1",
            (request_id, other_id)).fetchone()
        if not remaining:
            closed_now = conn.execute("UPDATE renter_contact_intents SET status='closed',updated_at=?"
                                      " WHERE request_id=? AND broker_id=? AND status='pending'",
                                      (now, request_id, other_id))
            if closed_now.rowcount:
                pair_events.record(conn, request_id=request_id, broker_id=other_id, kind="invite_closed", actor="system", detail={"reason": "home_taken"}, now=now)
        if _fail_queued_same_ids(conn, request_id, other_id, "renter_viewing_reopened", sorted(closed_ids)):
            continue
        payload = {"request_id": request_id, "listing_ids": sorted(closed_ids), "titles": titles}
        conn.execute(
            "INSERT INTO send_queue(kind,request_id,broker_id,payload,status,attempts,next_try_at)"
            " VALUES ('renter_viewing_closed',?,?,?,'queued',0,?)"
            " ON CONFLICT(request_id,broker_id,kind) DO UPDATE SET payload=excluded.payload,"
            " status='queued',attempts=0,next_try_at=excluded.next_try_at,sent_at=NULL,attempted_at=NULL",
            (request_id, other_id, json.dumps(payload, ensure_ascii=False), now))


def broker_page(broker_id, request_id, now=None, path=None):
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    with closing(connect(path)) as conn:
        intent = conn.execute("SELECT * FROM renter_contact_intents WHERE request_id=? AND broker_id=?",
                              (request_id, broker_id)).fetchone()
        request = conn.execute("SELECT status FROM renter_requests WHERE id=?", (request_id,)).fetchone()
        if not intent or not request:
            return None
        closed = request["status"] != "chosen" or intent["status"] != "pending"
        homes = []
        lines = broker_lines(conn, request_id, broker_id, path)
        covered = set().union(*[line["card_ids"] for line in lines]) if lines else set()
        sources = [(line["listing"], line) for line in lines]
        for row in conn.execute("SELECT l.* FROM renter_shortlist s JOIN tg_listings l ON l.id=s.listing_id"
                                " WHERE s.request_id=? AND s.broker_id=?", (request_id, broker_id)):
            if row["id"] not in covered:
                sources.append((dict(row), None))
        for listing, line in sources:
            row = listing
            try:
                parsed = row["parsed"] if isinstance(row["parsed"], dict) else json.loads(row["parsed"] or "{}")
            except ValueError:
                parsed = {}
            urls = renter_offers._photo_urls(dict(listing, parsed=json.dumps(parsed)) if isinstance(
                listing.get("parsed"), dict) else listing)
            price = line["price_vnd"] if line else parsed.get("price_vnd")
            try:
                price_text = renter_text.money(float(price) / 1_000_000, "vi", short=True)
            except (TypeError, ValueError):
                price_text = "—"
            meta = []
            if parsed.get("bedrooms") is not None:
                meta.append(renter_offers._number(parsed["bedrooms"]) + " PN")
            if parsed.get("area_m2") is not None:
                area_text = renter_offers._number(parsed["area_m2"]).replace(".", ",")
                meta.append(area_text + " m²")
            homes.append({"title": parsed.get("building_name") or renter_offers.safe_title(parsed, "vi"),
                          "thumb": urls[0] if urls else None, "price_vnd": price, "price_text": price_text,
                          "meta_text": " · ".join(meta), "listing_id": row.get("id"),
                          "agree_price_vnd": line["agree_price_vnd"] if line else None})
        booked = [row[0] for row in conn.execute(
            "SELECT slot_at FROM renter_contact_intents WHERE request_id=? AND status='booked' AND broker_id!=?",
            (request_id, broker_id))]
        slots = []
        for row in conn.execute("SELECT slot_at FROM renter_availability WHERE request_id=? ORDER BY slot_at", (request_id,)):
            value = row[0]
            state = "too_soon" if value < now + MIN_NOTICE else (
                "taken" if any(abs(value - other) < 3600 for other in booked)
                or _broker_busy(conn, broker_id, value) else "free")
            slots.append({"slot_at": value, "state": state})
        return {"request": request_id, "homes": homes, "slots": slots,
                "title": renter_text.pick_title_text(len(homes), "vi"),
                "status": "closed" if closed else intent["status"],
                "reason": gone_reason(request, intent) if closed else None}


def _find_client_by_phone(conn, broker_id, phone):
    from db.client_rules import canonical_phone

    needle = canonical_phone(phone)
    if not needle:
        return None
    for row in conn.execute(
            "SELECT id,phone FROM clients WHERE broker_id=? AND status NOT IN ('rented','cancelled')",
            (broker_id,)):
        if canonical_phone(row["phone"] or "") == needle:
            return row["id"]
    return None


def _find_client_by_telegram(conn, broker_id, request_id, telegram_id, intent_created_at, intent_rowid):
    if telegram_id is None:
        return None
    return conn.execute(
        "SELECT i.client_id,c.phone FROM renter_contact_intents i"
        " JOIN renter_requests r ON r.id=i.request_id"
        " JOIN clients c ON c.id=i.client_id AND c.broker_id=i.broker_id"
        " WHERE i.broker_id=? AND i.request_id!=? AND r.renter_telegram_id=?"
        " AND i.client_id IS NOT NULL AND TRIM(CAST(i.client_id AS TEXT))!=''"
        " AND c.status NOT IN ('rented','cancelled')"
        " AND (i.created_at<? OR (i.created_at=? AND i.rowid<?))"
        " ORDER BY i.created_at DESC,i.rowid DESC LIMIT 1",
        (broker_id, request_id, telegram_id, intent_created_at, intent_created_at, intent_rowid)).fetchone()


def _append_client_note(conn, broker_id, client_id, line, now):
    """Append one contact line without replacing broker-written notes."""
    row = conn.execute("SELECT notes FROM clients WHERE id=? AND broker_id=?",
                       (client_id, broker_id)).fetchone()
    if not row:
        return
    notes = str(row["notes"] or "")
    if line in notes.splitlines():
        return
    combined = notes.rstrip() + ("\n" if notes.rstrip() else "") + line
    conn.execute("UPDATE clients SET notes=?,updated_at=? WHERE id=? AND broker_id=?",
                 (combined, now, client_id, broker_id))


def _broker_busy(conn, broker_id, slot_at):
    """True when this broker already has a live viewing within an hour of the slot, for any request."""
    return bool(conn.execute(
        "SELECT 1 FROM viewings WHERE broker_id=? AND status IN ('scheduled','pending')"
        " AND ABS(scheduled_at-?)<3600", (broker_id, slot_at)).fetchone())


def confirm(broker_id, request_id, slot_at, now=None, path=None, agreed_prices=None, listing_ids=None):
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    if isinstance(slot_at, bool) or not isinstance(slot_at, (int, float)):
        return {"error": "bad_field"}, 400
    slot_at = float(slot_at)
    broker_terms.rule_since(now=now, path=path)     # FEEBLOCK: stored before the write transaction below opens
    try:
        with closing(connect(path)) as conn:
            conn.execute("BEGIN IMMEDIATE")
            request = conn.execute("SELECT * FROM renter_requests WHERE id=?", (request_id,)).fetchone()
            intent = conn.execute("SELECT rowid AS _rowid,* FROM renter_contact_intents"
                                  " WHERE request_id=? AND broker_id=?",
                                  (request_id, broker_id)).fetchone()
            if not request or not intent:
                return {"error": "not_found"}, 404
            if request["status"] != "chosen" or intent["status"] != "pending":
                return _gone(request, intent)
            # FEEBLOCK terms_missing: his own action. An invitation sent before the terms rule needs no agreement.
            if broker_terms.terms_block(broker_id, intent["created_at"], path=path):
                return {"error": "terms_required", "kind": "terms",
                        "error_vi": broker_terms.refusal_text_terms(broker_id, path=path)}, 403
            if slot_at < now + MIN_NOTICE or not conn.execute(
                    "SELECT 1 FROM renter_availability WHERE request_id=? AND slot_at=?",
                    (request_id, slot_at)).fetchone():
                return {"error": "bad_slot"}, 400
            clash = conn.execute("SELECT 1 FROM renter_contact_intents WHERE request_id=? AND status='booked'"
                                 " AND ABS(slot_at-?)<3600", (request_id, slot_at)).fetchone()
            if clash or _broker_busy(conn, broker_id, slot_at):    # SIMFIX: the broker's other renters count too
                return {"error": "slot_taken"}, 409
            lines = broker_lines(conn, request_id, broker_id, path)
            chosen_ids = None
            known = {row[0] for row in conn.execute(
                "SELECT listing_id FROM renter_shortlist WHERE request_id=? AND broker_id=?",
                (request_id, broker_id))}
            for line in lines:
                known |= line["card_ids"]
            if isinstance(agreed_prices, dict) and any(str(key) not in known for key in agreed_prices):
                return {"error": "bad_field"}, 400    # a key that is not a home of this invitation (spec 4.5)
            if listing_ids is not None:               # decision 23: the homes he takes; a wrong list writes nothing
                if (not isinstance(listing_ids, (list, tuple)) or not listing_ids
                        or any(not isinstance(item, str) or item not in known for item in listing_ids)):
                    return {"error": "bad_field"}, 400
                chosen_ids = set(listing_ids)
            taken_lines = [line for line in lines if chosen_ids is None or line["card_ids"] & chosen_ids]
            if lines and not taken_lines:
                return {"error": "bad_field"}, 400
            if any(line["reported_rented"] for line in taken_lines):           # decision 49
                return {"error": "not_available"}, 409
            agreed_prices = agreed_prices if isinstance(agreed_prices, dict) else {}
            writes = []
            for line in taken_lines:
                if line["agree_price_vnd"] is None:
                    continue
                key = next((k for k in agreed_prices if str(k) in line["card_ids"]), None)
                value = agreed_prices.get(key) if key is not None else None
                if isinstance(value, bool) or not isinstance(value, (int, float)) or int(value) != value \
                        or int(value) != line["agree_price_vnd"]:
                    return {"error": "price_agreement"}, 409          # nothing written, nothing told (decision 22, 64)
                writes.append((str(key), line))
            cur = conn.execute("UPDATE renter_contact_intents SET status='booked',slot_at=?,updated_at=?,"
                               " contact_released_at=COALESCE(contact_released_at,?)"
                               " WHERE request_id=? AND broker_id=? AND status='pending'",
                               (slot_at, now, now, request_id, broker_id))
            if not cur.rowcount:
                return {"error": "slot_taken"}, 409

            phone = request["phone"] if request["contact_channel"] != "telegram" else ""
            stored = intent["client_id"]
            client_id = stored if stored and conn.execute(
                "SELECT 1 FROM clients WHERE id=? AND broker_id=?", (stored, broker_id)).fetchone() else None
            telegram_client = None
            if not client_id:
                telegram_client = _find_client_by_telegram(
                    conn, broker_id, request_id, request["renter_telegram_id"],
                    intent["created_at"], intent["_rowid"])
                client_id = telegram_client["client_id"] if telegram_client else None
            if not client_id:
                client_id = _find_client_by_phone(conn, broker_id, phone)
            if not client_id:
                client_id = clients.create_client(
                    broker_id, name=request["name"], phone=phone, status="new",
                    language=request["language"], connection=conn,
                    client_source="renter_bot")
            elif telegram_client and request["contact_channel"] != "telegram":
                from db.client_rules import canonical_phone
                typed_phone = canonical_phone(phone)
                if typed_phone and typed_phone != canonical_phone(telegram_client["phone"] or ""):
                    if str(telegram_client["phone"] or "").strip():
                        _append_client_note(conn, broker_id, client_id,
                                            f"Số mới khách nhập khi đặt lịch: {phone}", now)
                    else:
                        conn.execute("UPDATE clients SET phone=?,updated_at=? WHERE id=? AND broker_id=?",
                                     (phone, now, client_id, broker_id))
            elif (request["contact_channel"] != "telegram"
                  and (not stored or request["phone"] != intent["confirmed_contact"])):
                conn.execute("UPDATE clients SET phone=?,updated_at=? WHERE id=? AND broker_id=?",
                             (phone, now, client_id, broker_id))
            if request["contact_channel"] == "telegram":
                _append_client_note(conn, broker_id, client_id,
                                    f"Telegram: {request['phone']}", now)

            shortlisted = [row[0] for row in conn.execute(
                "SELECT listing_id FROM renter_shortlist WHERE request_id=? AND broker_id=?",
                (request_id, broker_id))]
            skipped = [line for line in lines if line not in taken_lines]
            if lines:
                taken_ids = set().union(*[line["card_ids"] for line in taken_lines])
                skipped_ids = set().union(*[line["card_ids"] for line in skipped]) if skipped else set()
                listing_ids = [i for i in shortlisted if i in taken_ids or (i not in skipped_ids and chosen_ids is None)]
                listing_ids += [line["listing_id"] for line in taken_lines
                                if not set(listing_ids) & line["card_ids"]]
                for gone in skipped_ids & set(shortlisted):
                    conn.execute("DELETE FROM renter_shortlist WHERE request_id=? AND broker_id=? AND listing_id=?",
                                 (request_id, broker_id, gone))
            else:
                listing_ids = shortlisted
            for key, line in writes:
                found = conn.execute(
                    "UPDATE renter_ask_prices SET agreed_price_vnd=?, agreed_at=? WHERE request_id=? AND broker_id=?"
                    " AND listing_id=?", (line["agree_price_vnd"], now, request_id, broker_id, key))
                if not found.rowcount:
                    conn.execute(
                        "INSERT INTO renter_ask_prices(request_id,broker_id,listing_id,quoted_price_vnd,own_price_vnd,"
                        " asked_at,agreed_price_vnd,agreed_at,card,price_vnd) VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (request_id, broker_id, key, line["quoted"], line["own_asked"], now, line["agree_price_vnd"],
                         now, line["card"], None))
            from listings import write_core
            made = write_core.schedule_viewing(
                broker_id, client_id=client_id, listing_ids=listing_ids,
                scheduled_at=slot_at, max_listings=5, connection=conn, own_deleted_listing_ok=True)
            if not made.get("ok"):
                raise RuntimeError("viewing refused")
            viewing_id = made["viewing_id"]
            conn.execute("UPDATE renter_contact_intents SET viewing_id=?,client_id=?,confirmed_contact=?"
                         " WHERE request_id=? AND broker_id=?",
                         (viewing_id, client_id, request["phone"], request_id, broker_id))
            pair_events.on_confirmed(conn, request_id, broker_id, viewing_id, slot_at, now)
            _close_other_stock_invitations(conn, request_id, broker_id, taken_lines, now, path, viewing_id)
            ref = str(broker_id) if not intent["reopen_count"] else f"{broker_id}:{intent['reopen_count']}"
            _queue_notice(conn, request, "notice:booked", ref,
                          {"broker_id": broker_id, "slot_at": slot_at, "listing_ids": listing_ids,
                           "lower": [{"title": line["title"], "price": line["taken"], "quoted": line["quoted"]}
                                     for line in taken_lines if line["taken"] < line["quoted"]],
                           "skipped": [line["title"] for line in skipped] if lines else []}, now)
            broker = conn.execute("SELECT display_name,name,phone,zalo FROM brokers WHERE user_id=?", (broker_id,)).fetchone()
            conn.commit()
            return {"ok": True, "name": request["name"], "contact": request["phone"],
                    "channel": request["contact_channel"], "broker": dict(broker) if broker else {}}, 200
    except Exception:
        return {"error": "booking_failed"}, 500


def decline(broker_id, request_id, now=None, path=None):
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        request = conn.execute("SELECT * FROM renter_requests WHERE id=?", (request_id,)).fetchone()
        if not request or not conn.execute("SELECT 1 FROM renter_contact_intents WHERE request_id=? AND broker_id=?",
                                           (request_id, broker_id)).fetchone():
            return {"error": "not_found"}, 404
        intent = conn.execute("SELECT * FROM renter_contact_intents WHERE request_id=? AND broker_id=?",
                              (request_id, broker_id)).fetchone()
        cur = conn.execute("UPDATE renter_contact_intents SET status='declined',updated_at=?"
                           " WHERE request_id=? AND broker_id=? AND status='pending'", (now, request_id, broker_id))
        if not cur.rowcount:
            return _gone(request, intent)
        ref = str(broker_id) if not intent["reopen_count"] else f"{broker_id}:{intent['reopen_count']}"
        _queue_notice(conn, request, "notice:declined", ref, {"broker_id": broker_id}, now)
        pair_events.record(conn, request_id=request_id, broker_id=broker_id, kind="viewing_declined", actor="broker", now=now)
        conn.commit()
    return {"ok": True}, 200


def cancel_booking(tg_id, request_id, key, now=None, path=None):
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    with closing(connect(path)) as conn:
        request = conn.execute("SELECT 1 FROM renter_requests WHERE id=? AND renter_telegram_id=?",
                               (request_id, tg_id)).fetchone()
        code = conn.execute("SELECT target FROM renter_offer_codes WHERE request_id=? AND kind='broker' AND code=?",
                            (request_id, key)).fetchone()
        if not request or not code:
            return {"error": "not_found"}, 404
        broker_id = int(code[0])
        intent = conn.execute("SELECT viewing_id,slot_at FROM renter_contact_intents WHERE request_id=? AND broker_id=?"
                              " AND status='booked'", (request_id, broker_id)).fetchone()
        if not intent or not intent[0]:
            return {"error": "not_booked"}, 409
    from listings import write_core
    result = write_core.close_viewing(broker_id, intent[0], "cancelled", origin="renter")
    if not result.get("ok"):
        return {"error": "cancel_failed"}, 409
    with closing(connect(path)) as conn:
        conn.execute("UPDATE renter_message_queue SET failed_at=? WHERE request_id=?"
                     " AND kind='notice:viewing_changed' AND sent_at IS NULL AND payload LIKE ?",
                     (now, request_id, '%"viewing_id": "' + intent[0] + '"%'))
        conn.execute("INSERT INTO send_queue(kind,request_id,broker_id,payload,status,attempts,next_try_at)"
                     " VALUES ('renter_viewing_cancelled',?,?,?,'queued',0,?)"
                     " ON CONFLICT(request_id,broker_id,kind) DO UPDATE SET payload=excluded.payload,"
                     " status='queued',attempts=0,next_try_at=excluded.next_try_at,sent_at=NULL,attempted_at=NULL",
                     (request_id, broker_id, json.dumps({"request_id": request_id,
                                                        "slot_at": intent["slot_at"],
                                                        "revoked": bool(result.get("revoked"))}), now))
        conn.commit()
    return {"ok": True}, 200
