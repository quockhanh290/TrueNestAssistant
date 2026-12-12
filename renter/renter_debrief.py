"""Shared domain rules for renter feedback after booked viewings."""
import datetime as dt
import json
import logging
from contextlib import closing
from zoneinfo import ZoneInfo

from db.core import connect, _now
from db import pair_events, renter
from moderation import offtopic
from renter import broker_review
from renter import renter_offers
from renter import renter_rules
from renter import renter_text

VN = ZoneInfo("Asia/Ho_Chi_Minh")
VERDICTS = ("liked", "disliked", "may_close", "not_viewed")
TAGS = ("as_photos", "bright", "quiet", "broker_helpful", "noisy", "damp", "overpriced")
MINUS_TAGS = ("noisy", "damp", "overpriced")
REASONS = ("broker_moved", "already_rented", "renter_busy", "other")
ORDER = {value: index for index, value in enumerate(("may_close", "liked", "disliked", "not_viewed"))}


def _stamp(value):
    return value.timestamp() if hasattr(value, "timestamp") else float(value)


def _json_list(value):
    try:
        data = json.loads(value or "[]")
    except (TypeError, ValueError):
        return []
    return data if isinstance(data, list) else []


def home_status(parsed, status):
    """Shared by bot and web: 'rented', 'available' or None (no label)."""
    if status in ("rented", "deposited"):
        return "rented"
    if isinstance(parsed, str):
        try:
            parsed = json.loads(parsed or "{}")
        except (TypeError, ValueError):
            parsed = {}
    from listings.listing_codes import availability
    if availability(parsed or {}, status)["state"] in ("now", "dated"):
        return "available"
    return None


def _listing(row, lang):
    listing = dict(row)
    try:
        parsed = json.loads(listing.get("parsed") or "{}")
    except (TypeError, ValueError):
        parsed = {}
    urls = renter_offers._photo_urls(listing)
    price = parsed.get("price_vnd")
    meta = []
    if parsed.get("bedrooms") is not None:
        meta.append(renter_text.get("offer_title_bedrooms", lang, beds=renter_offers._number(parsed["bedrooms"])))
    if parsed.get("area_m2") is not None:
        meta.append(renter_offers._number(parsed["area_m2"]).replace(".", ",") + " m²")
    return {
        "title": renter_offers.safe_title(parsed, lang),
        "price_text": renter_text.money(float(price) / 1_000_000, lang, short=True)
        if isinstance(price, (int, float)) else "—",
        "meta_text": " · ".join(meta),
        "thumb": (renter_offers._photo_urls(listing) or [None])[0],
        "status": home_status(parsed, listing.get("status")),
    }


def _owned(conn, tg_id, request_id):
    row = conn.execute("SELECT * FROM renter_requests WHERE id=? AND renter_telegram_id=?",
                       (request_id, tg_id)).fetchone()
    return dict(row) if row else None


def _home_rows(conn, request_id, now):
    return conn.execute(
        "SELECT i.viewing_id,i.broker_id,i.slot_at,b.display_name,b.name,s.listing_id,l.* "
        "FROM renter_contact_intents i "
        "JOIN renter_shortlist s ON s.request_id=i.request_id AND s.broker_id=i.broker_id "
        "JOIN tg_listings l ON l.id=s.listing_id "
        "JOIN brokers b ON b.user_id=i.broker_id "
        "WHERE i.request_id=? AND i.status='booked' AND i.viewing_id IS NOT NULL "
        "AND i.slot_at+3600<=? ORDER BY i.slot_at,s.listing_id",
        (request_id, now)).fetchall()


def _answers(conn, request_id):
    rows = conn.execute("SELECT * FROM renter_debrief WHERE request_id=?", (request_id,)).fetchall()
    return {(row["viewing_id"], str(row["listing_id"])): dict(row) for row in rows}


def _labels(lang):
    return {
        "verdicts": {code: renter_text.get("debrief_verdict_" + code, lang) for code in VERDICTS},
        "tags": {code: renter_text.get("debrief_tag_" + code, lang) for code in TAGS},
        "reasons": {code: renter_text.get("debrief_reason_" + code, lang) for code in REASONS},
        "tag_groups": {"good": [tag for tag in TAGS if tag not in MINUS_TAGS], "bad": list(MINUS_TAGS)},
    }


def summary_lines(homes, lang="vi"):
    """Return ordered, note-free summary rows shared by bot and web."""
    labels = _labels(lang)
    icons = {"may_close": "⭐", "liked": "👍", "disliked": "👎", "not_viewed": "⛔"}
    ordered = sorted((home for home in homes if home.get("verdict")),
                     key=lambda home: (ORDER[home["verdict"]], home.get("slot_at", 0), home.get("order", 0)))
    result = []
    for home in ordered:
        verdict = home["verdict"]
        text = icons[verdict] + " " + labels["verdicts"][verdict] + " — " + home["title"]
        if verdict == "not_viewed":
            text += " (" + labels["reasons"].get(home.get("reason"), "") + ")"
        else:
            text += " · " + home["price_text"]
            minus = [labels["tags"][tag] for tag in home.get("tags", []) if tag in MINUS_TAGS]
            if minus:
                text += (" · " + (renter_text.get("debrief_minus_prefix", lang) if verdict == "may_close" else "")
                         + ", ".join(minus))
        result.append({"verdict": verdict, "text": text, "key": home["key"]})
    return result


def done_state(conn, request_id, now, homes=None):
    """Return the persisted completion state for one renter request."""
    due_homes = homes
    if due_homes is None:
        answers = _answers(conn, request_id)
        due_homes = [answers.get((row["viewing_id"], str(row["listing_id"])), {})
                     for row in _home_rows(conn, request_id, now)]
    future = conn.execute(
        "SELECT 1 FROM renter_contact_intents WHERE request_id=? AND status='booked'"
        " AND slot_at>? LIMIT 1", (request_id, now)).fetchone()
    return bool(due_homes) and all(home.get("verdict") for home in due_homes) and not future


def is_last(conn, viewing_id, listing_id):
    """Return whether every other home in this viewing already has a verdict."""
    row = conn.execute(
        "SELECT i.request_id,i.broker_id FROM renter_contact_intents i"
        " WHERE i.viewing_id=? AND i.status='booked' LIMIT 1", (viewing_id,)).fetchone()
    if not row:
        return False
    missing = conn.execute(
        "SELECT 1 FROM renter_shortlist s LEFT JOIN renter_debrief d"
        " ON d.viewing_id=? AND d.listing_id=s.listing_id"
        " WHERE s.request_id=? AND s.broker_id=? AND s.listing_id<>?"
        " AND d.listing_id IS NULL LIMIT 1",
        (viewing_id, row["request_id"], row["broker_id"], str(listing_id))).fetchone()
    return not missing


def _reminder_exhausted(conn, request_id, viewing_id, now):
    sent = conn.execute(
        "SELECT MAX(sent_at) AS sent_at FROM renter_message_queue"
        " WHERE request_id=? AND kind='notice:debrief_remind' AND sent_at IS NOT NULL"
        " AND json_extract(payload,'$.viewing_id')=?",
        (request_id, viewing_id)).fetchone()
    return bool(sent and sent["sent_at"] is not None and now >= float(sent["sent_at"]) + 7200)


def finished(conn, request_id, now):
    """Return whether every due viewing is closed or has exhausted its reminder."""
    if conn.execute(
            "SELECT 1 FROM renter_contact_intents WHERE request_id=? AND status='booked'"
            " AND slot_at>? LIMIT 1", (request_id, now)).fetchone():
        return False
    due = conn.execute(
        "SELECT viewing_id FROM renter_contact_intents WHERE request_id=? AND status='booked'"
        " AND viewing_id IS NOT NULL AND slot_at+3600<=?", (request_id, now)).fetchall()
    if not due:
        return False
    for item in due:
        if conn.execute("SELECT 1 FROM renter_debrief_closed WHERE viewing_id=?",
                        (item["viewing_id"],)).fetchone():
            continue
        answered = conn.execute("SELECT 1 FROM renter_debrief WHERE viewing_id=? LIMIT 1",
                                (item["viewing_id"],)).fetchone()
        if answered or not _reminder_exhausted(conn, request_id, item["viewing_id"], now):
            return False
    return True


def _followup_state(conn, request_id, listing_id, now):
    """RENTERUI6 hook: the S9b step of one home (t1/t2/t3/None), asked from the shared domain module once it exists."""
    try:
        from renter import renter_followup
    except ImportError:
        return None
    hook = getattr(renter_followup, "web_state", None)
    return hook(conn, request_id, listing_id, now) if hook else None


def page(tg_id, request_id, now=None, path=None):
    """Build the entire renter debrief page, or ``None`` for a non-owner."""
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    with closing(connect(path)) as conn:
        request = _owned(conn, tg_id, request_id)
        if not request:
            return None
        lang = renter_rules.display_language(request.get("language"), "en")
        rows = _home_rows(conn, request_id, now)
        answers = _answers(conn, request_id)
        grouped, flat = [], []
        current = None
        for index, row in enumerate(rows):
            raw = dict(row)
            if current is None or current["viewing_id"] != raw["viewing_id"]:
                current = {"viewing_id": raw["viewing_id"], "key": raw["viewing_id"],
                           "broker_name": raw["display_name"] or raw["name"] or "",
                           "slot_at": raw["slot_at"], "homes": []}
                grouped.append(current)
            key = renter.offer_code(request_id, "home", raw["listing_id"], path=path)
            answer = answers.get((raw["viewing_id"], str(raw["listing_id"])), {})
            home = {"key": key, **_listing(raw, lang), "verdict": answer.get("verdict"),
                    "tags": _json_list(answer.get("tags")), "reason": answer.get("reason"),
                    "note": answer.get("note") or None,  # RUIFIX12 M2
                    "slot_at": raw["slot_at"], "order": index,
                    "last": is_last(conn, raw["viewing_id"], raw["listing_id"])}
            state = _followup_state(conn, request_id, raw["listing_id"], now)
            if state is not None:
                home["followup"] = state
            current["homes"].append(home)
            flat.append(home)
        done = done_state(conn, request_id, now, homes=flat)
        closed_ids = {row["viewing_id"] for row in conn.execute(
            "SELECT viewing_id FROM renter_debrief_closed WHERE request_id=?", (request_id,))}
        nxt = next(({"viewing": view["key"], "key": home["key"]}
                    for view in grouped for home in view["homes"] if not home["verdict"]), None)
        public_texts = {kind: renter_text._TEXT[lang][kind] for kind in renter_text.DEBRIEF_KINDS}
        public_texts.update(_labels(lang))
        public_texts.update(broker_review.texts(lang))
        return {"lang": lang,
                "viewings": [{**{key: value for key, value in view.items() if key != "viewing_id"},
                               "closed": view["viewing_id"] in closed_ids}
                              for view in grouped], "next": nxt, "done": done,
                "finished": finished(conn, request_id, now),
                "summary": summary_lines(flat, lang), "texts": public_texts,
                "review_due": broker_review.pending(conn, request_id, now)}


def _resolve_home(conn, request_id, home_key):
    code = conn.execute("SELECT target FROM renter_offer_codes WHERE request_id=? AND kind='home' AND code=?",
                        (request_id, str(home_key))).fetchone()
    if not code:
        return None
    return conn.execute(
        "SELECT i.viewing_id,i.broker_id,i.slot_at,s.listing_id FROM renter_shortlist s "
        "JOIN renter_contact_intents i ON i.request_id=s.request_id AND i.broker_id=s.broker_id "
        "WHERE s.request_id=? AND s.listing_id=? AND i.status='booked' AND i.viewing_id IS NOT NULL",
        (request_id, code["target"])).fetchone()


def _broker_summary(conn, request, viewing_id, broker_id, slot_at, now=None):
    homes = conn.execute(
        "SELECT d.verdict,d.tags,s.listing_id,l.parsed FROM renter_shortlist s "
        "LEFT JOIN renter_debrief d ON d.viewing_id=? AND d.listing_id=s.listing_id "
        "JOIN tg_listings l ON l.id=s.listing_id WHERE s.request_id=? AND s.broker_id=? ORDER BY s.listing_id",
        (viewing_id, request["id"], broker_id)).fetchall()
    total = len(homes)
    if not total:
        return
    labels = _labels("vi")
    lines = []
    for home in homes:
        try:
            parsed = json.loads(home["parsed"] or "{}")
        except (TypeError, ValueError):
            parsed = {}
        title = renter_offers.safe_title(parsed, "vi")
        if home["verdict"] is None:
            lines.append("• " + title + " — " + renter_text.BROKER_VIEWING_TEXT["debrief_no_answer"])
        else:
            tags = [labels["tags"][tag] for tag in _json_list(home["tags"]) if tag in TAGS]
            lines.append("• " + title + " — " + labels["verdicts"][home["verdict"]]
                         + ((" · " + ", ".join(tags)) if tags else ""))
    at = dt.datetime.fromtimestamp(float(slot_at), VN).strftime("%H:%M %d/%m")
    name = (str(request.get("name") or "").split() or [
        renter_text.BROKER_VIEWING_TEXT["debrief_guest"]])[0]
    seen = sum(1 for home in homes if home["verdict"] not in (None, "not_viewed"))
    kind = "debrief_summary" if seen == total else (
        "debrief_summary_partial" if seen else "debrief_summary_none")
    text = (renter_text.broker_viewing_text(
        kind, broker_id, name=name, seen=seen, total=total, at=at)
            + "\n" + "\n".join(lines))
    # FLOWFIX-B F4: the viewing and the broker's client travel with the text, so the bot message can open them.
    try:
        row = conn.execute("SELECT client_id FROM viewings WHERE id=? AND broker_id=?",
                           (viewing_id, broker_id)).fetchone()
    except Exception:                       # a database without the broker viewings table: text only
        row = None
    conn.execute("INSERT OR IGNORE INTO send_queue(kind,request_id,broker_id,payload,status,attempts,next_try_at) "
                 "VALUES ('renter_debrief_summary',?,?,?,'queued',0,?)",
                 (request["id"], broker_id,
                  json.dumps({"text": text, "viewing_id": viewing_id, "client_id": (row[0] if row else None)},
                             ensure_ascii=False),
                  _stamp(_now() if now is None else now)))


def _close(conn, request, viewing_id, broker_id, slot_at, now, how, *, queue_done=True):
    cur = conn.execute(
        "INSERT OR IGNORE INTO renter_debrief_closed"
        " (viewing_id,request_id,broker_id,closed_at,how) VALUES (?,?,?,?,?)",
        (viewing_id, request["id"], broker_id, now, how))
    if not cur.rowcount:
        return False
    if how != "none":
        _broker_summary(conn, request, viewing_id, broker_id, slot_at, now=now)
    if queue_done and request.get("status") not in ("closed", "expired") and finished(conn, request["id"], now):
        from renter import renter_notify
        queue_now = min(float(now), float(_now()))
        renter_notify._add(conn, request, "notice:debrief_done", request["id"],
                           {"tap": how in ("done", "reason", "auto")}, queue_now)
    if how in ("auto", "partial") and broker_review.due(conn, viewing_id, now):
        from renter import renter_notify  # B8 Q2: ONE separate question when nobody tapped Xong, never repeated
        renter_notify._add(conn, request, broker_review.ASK_KIND, viewing_id, {"viewing_id": viewing_id},
                           min(float(now), float(_now())) + 0.001, next_try_at=min(float(now), float(_now())))
    return True


def close_due(conn, request_id, now):
    """Close complete, partial, and reminder-exhausted viewings due at ``now``."""
    request_row = conn.execute("SELECT * FROM renter_requests WHERE id=?", (request_id,)).fetchone()
    if not request_row:
        return 0
    request = dict(request_row)
    made = 0
    intents = conn.execute(
        "SELECT viewing_id,broker_id,slot_at FROM renter_contact_intents"
        " WHERE request_id=? AND status='booked' AND viewing_id IS NOT NULL AND slot_at+3600<=?",
        (request_id, now)).fetchall()
    for intent in intents:
        if conn.execute("SELECT 1 FROM renter_debrief_closed WHERE viewing_id=?",
                        (intent["viewing_id"],)).fetchone():
            continue
        total = conn.execute(
            "SELECT COUNT(*) FROM renter_shortlist WHERE request_id=? AND broker_id=?",
            (request_id, intent["broker_id"])).fetchone()[0]
        answer = conn.execute(
            "SELECT COUNT(*) AS n,MAX(updated_at) AS touched FROM renter_debrief WHERE viewing_id=?",
            (intent["viewing_id"],)).fetchone()
        count = int(answer["n"] or 0)
        state_touch = conn.execute(
            "SELECT MAX(created_at) FROM renter_home_states WHERE viewing_id=?",
            (intent["viewing_id"],)).fetchone()[0]
        touched = max(float(answer["touched"] or 0), float(state_touch or 0))
        how = None
        if total and count >= total and now >= touched + 120:
            how = "auto"
        elif count and count < total and now >= touched + 7200:
            how = "partial"
        elif not count and _reminder_exhausted(conn, request_id, intent["viewing_id"], now):
            how = "none"
        if how:
            made += int(_close(conn, request, intent["viewing_id"], intent["broker_id"],
                               intent["slot_at"], now, how))
    return made


def note_is_meant(waiting, reply_to_id, now_ts):
    """RUIFIX9: is this text the note the renter was asked for?  Pure; ``waiting`` is the bot's wait or None."""
    if not waiting or waiting.get("until", 0) < now_ts:
        return False
    return reply_to_id is None or reply_to_id == waiting.get("ask_id")


def set_note_wait(tg_id, wait, path=None):
    """K22FIX: the 'waiting for the note' state outlives a bot restart (same 10 minute life as before)."""
    renter.migrate(path)
    with closing(connect(path)) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO renter_note_wait(renter_telegram_id,request_id,home_key,ask_id,until) VALUES(?,?,?,?,?)",
            (tg_id, wait["rid"], wait["home"], wait.get("ask_id"), wait["until"]))
        conn.commit()


def get_note_wait(tg_id, now_ts, path=None):
    """K22FIX: the stored wait in the shape the bot keeps in memory, or None (missing or past ``until``)."""
    renter.migrate(path)
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT * FROM renter_note_wait WHERE renter_telegram_id=?", (tg_id,)).fetchone()
        if not row:
            return None
        if row["until"] < now_ts:
            conn.execute("DELETE FROM renter_note_wait WHERE renter_telegram_id=?", (tg_id,))
            conn.commit()
            return None
        return {"rid": row["request_id"], "home": row["home_key"], "ask_id": row["ask_id"], "until": row["until"]}


def clear_note_wait(tg_id, path=None):
    renter.migrate(path)
    with closing(connect(path)) as conn:
        conn.execute("DELETE FROM renter_note_wait WHERE renter_telegram_id=?", (tg_id,))
        conn.commit()


def _clean_note(note):
    """RUIFIX10 2: phones out, each line trimmed with inner whitespace collapsed, no blank lines at the ends and
    at most one blank line in a row; None when nothing is left."""
    cleaned = offtopic.strip_phones(note)[0].replace("\r\n", "\n").replace("\r", "\n")
    kept = []
    for line in (" ".join(line.split()) for line in cleaned.split("\n")):
        if line or (kept and kept[-1]):
            kept.append(line)
    while kept and not kept[-1]:
        kept.pop()
    return "\n".join(kept) or None


def looks_like_new_request(text, now):
    """RUIFIX10 4: a price AND (an area or a room count), read by the request flow's own rule reader.  No AI."""
    if not isinstance(text, str) or not text.strip():
        return False
    parsed = (renter_rules.read_request(text, now) or {}).get("parsed") or {}
    price = parsed.get("max_price") is not None or parsed.get("min_price") is not None
    area = bool(parsed.get("district") or parsed.get("areas"))
    rooms = parsed.get("bedrooms") is not None or bool(parsed.get("accepted_bedrooms"))
    return price and (area or rooms)


def record(tg_id, request_id, home_key, verdict, tags=(), reason=None, note=None, now=None, path=None,
           finish=False):
    """Validate and upsert one home response, returning an HTTP-style pair."""
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    if verdict not in VERDICTS or not isinstance(tags, (list, tuple)) or any(tag not in TAGS for tag in tags):
        return {"error": "bad_field", "reason": "bad_verdict"}, 400
    if (verdict == "not_viewed") != (reason in REASONS):
        return {"error": "bad_field", "reason": "bad_reason"}, 400
    if note is not None and (not isinstance(note, str) or len(note) > 500):
        return {"error": "bad_field", "reason": "note_too_long"}, 400
    if isinstance(note, str):
        note = _clean_note(note)  # RUIFIX9: typed phones never stored; RUIFIX10 2: line breaks kept (bot = web)
    with closing(connect(path)) as conn:
        request = _owned(conn, tg_id, request_id)
        if not request:
            return {"error": "not_found"}, 404
        if request.get("status") == "closed":   # RB-32b: a closed request takes no debrief write (bot = web)
            return {"error": "closed"}, 409
        home = _resolve_home(conn, request_id, home_key)
        if not home:
            return {"error": "not_found"}, 404
        if float(home["slot_at"] or 0) + 3600 > now:
            return {"error": "too_early"}, 409
        conn.execute(
            "INSERT INTO renter_debrief(request_id,viewing_id,broker_id,listing_id,verdict,tags,reason,note,created_at,updated_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(viewing_id,listing_id) DO UPDATE SET "
            "verdict=excluded.verdict,tags=excluded.tags,reason=excluded.reason,note=COALESCE(excluded.note, renter_debrief.note),updated_at=excluded.updated_at",
            (request_id, home["viewing_id"], home["broker_id"], home["listing_id"], verdict,
             json.dumps(list(dict.fromkeys(tags)), ensure_ascii=False), reason, note, now, now))
        pair_events.record(conn, request_id=request_id, broker_id=home["broker_id"], kind="home_rated", actor="renter", listing_id=home["listing_id"], viewing_id=home["viewing_id"], detail={"verdict": verdict, "tags": list(dict.fromkeys(tags))}, now=now)
        last = is_last(conn, home["viewing_id"], home["listing_id"])
        if last and verdict == "not_viewed":
            _close(conn, request, home["viewing_id"], home["broker_id"], home["slot_at"], now, "reason")
        elif last and finish:
            _close(conn, request, home["viewing_id"], home["broker_id"], home["slot_at"], now, "done")
        conn.commit()
    if verdict in ("liked", "disliked", "may_close"):
        from db import listings as _listings      # AVAIL L4: a seen home the renter rated = weak 'still tended'
        _listings.mark_soft_signal(home["listing_id"], home["broker_id"], "debrief", now=now, path=path)
    if reason == "already_rented":
        try:
            from db import availability
            availability.client_said_rented(home["listing_id"], "debrief", path=path)
        except Exception:
            logging.getLogger(__name__).exception("availability debrief follow-up failed for %s", home["listing_id"])
    body = page(tg_id, request_id, now, path=path)
    return {"ok": True, **body}, 200


def clear_note(tg_id, request_id, home_key, now=None, path=None):
    """B3: delete the saved note of one home (a separate button; an empty box in ``record`` still keeps the note).
    Touches only ``note`` and ``updated_at``; bot and web both come through here."""
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    with closing(connect(path)) as conn:
        if not _owned(conn, tg_id, request_id):
            return {"error": "not_found"}, 404
        home = _resolve_home(conn, request_id, home_key)
        if not home:
            return {"error": "not_found"}, 404
        cursor = conn.execute(
            "UPDATE renter_debrief SET note=NULL,updated_at=? WHERE viewing_id=? AND listing_id=? AND note IS NOT NULL",
            (now, home["viewing_id"], home["listing_id"]))
        cleared = cursor.rowcount > 0
        conn.commit()
    body = page(tg_id, request_id, now, path=path)
    return {"ok": True, "cleared": cleared, **body}, 200


def finish(tg_id, request_id, home_key, now=None, path=None):
    """Close the owned viewing containing ``home_key`` when all homes are answered."""
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    with closing(connect(path)) as conn:
        request = _owned(conn, tg_id, request_id)
        if not request:
            return {"error": "not_found"}, 404
        home = _resolve_home(conn, request_id, home_key)
        if not home:
            return {"error": "not_found"}, 404
        prior = conn.execute("SELECT 1 FROM renter_debrief_closed WHERE viewing_id=?",
                             (home["viewing_id"],)).fetchone()
        closed = False
        if not prior and is_last(conn, home["viewing_id"], home["listing_id"]):
            answer = conn.execute(
                "SELECT 1 FROM renter_debrief WHERE viewing_id=? AND listing_id=?",
                (home["viewing_id"], home["listing_id"])).fetchone()
            if answer:
                closed = _close(conn, request, home["viewing_id"], home["broker_id"],
                                home["slot_at"], now, "done", queue_done=False)
                if closed and finished(conn, request_id, now):
                    conn.execute(
                        "INSERT OR IGNORE INTO renter_notice_log(request_id,kind,ref,created_at)"
                        " VALUES (?,'notice:debrief_done',?,?)", (request_id, request_id, now))
        conn.commit()
        return {"ok": True, "closed": bool(closed), "already": bool(prior)}, 200


def completion(tg_id, request_id, now=None, path=None):
    """Completion presentation state, including the D5 no-liked rule evaluated at render time."""
    stamp = _stamp(_now() if now is None else now)
    state = page(tg_id, request_id, stamp, path=path)
    if not state:
        return None
    verdicts = [home.get("verdict") for view in state["viewings"] for home in view["homes"]]
    counted = [verdict for verdict in verdicts if verdict and verdict != "not_viewed"]
    none_liked = bool(counted) and "disliked" in counted and not any(
        verdict in ("liked", "may_close") for verdict in counted)
    kind = "summary"
    if none_liked:
        from db import lead_priority
        eligible = lead_priority.can_request_more(tg_id, request_id, stamp, path=path)
        if eligible.get("ok"):
            kind = "none_liked_more"
        else:
            from db import near_match
            close = near_match.can_invite(tg_id, request_id, stamp, path=path)
            kind = "none_liked_near" if close.get("ok") else "none_liked_open"
            state["near_count"] = close.get("count", 0)
    return {"kind": kind, "state": state}


def has_due(tg_id, request_id, now=None, path=None):
    result = page(tg_id, request_id, now, path=path)
    return bool(result and result["viewings"])


def row_kind(result):
    """The one rule for the hub's debrief row, from a built page: "debrief" while a home of an open viewing has no
    verdict, "review" when only the agent rating is left (RETESTFIX 22/11: the hub then says "Rate your agent"),
    None when nothing waits."""
    if not result:
        return None
    if any(not home.get("verdict") for view in result["viewings"] if not view["closed"]
           for home in view["homes"]):
        return "debrief"
    return "review" if result.get("review_due") else None


def hub_row(tg_id, request_id, now=None, path=None):
    """UXFIX 21/11: what the hub's "Today" debrief row should say, or None. has_due stays the door (the page also shows
    the finished summary); this goes once the renter has answered."""
    return row_kind(page(tg_id, request_id, now, path=path))


def needs_answer(tg_id, request_id, now=None, path=None):
    return hub_row(tg_id, request_id, now, path=path) is not None


def answer(tg_id, request_id, home_key, path=None):
    """Load one owned home answer for callback rendering without exposing raw ids."""
    renter.migrate(path)
    with closing(connect(path)) as conn:
        if not _owned(conn, tg_id, request_id):
            return None
        home = _resolve_home(conn, request_id, home_key)
        if not home:
            return None
        row = conn.execute(
            "SELECT verdict,tags,reason,note FROM renter_debrief WHERE viewing_id=? AND listing_id=?",
            (home["viewing_id"], home["listing_id"])).fetchone()
        if not row:
            return None
        result = dict(row)
        result["tags"] = _json_list(result.get("tags"))
        result["viewing_id"] = home["viewing_id"]
        result["last"] = is_last(conn, home["viewing_id"], home["listing_id"])
        result["closed"] = bool(conn.execute(
            "SELECT 1 FROM renter_debrief_closed WHERE viewing_id=?", (home["viewing_id"],)).fetchone())
        return result
