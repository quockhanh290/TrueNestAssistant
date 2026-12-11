"""B8/PUBRATE: the renter rates the broker of a viewing. Specs: _spec_b8_review.md, _spec_public_ratings.md.

One shared module: the bot buttons, the mini app and the admin screen all go through these functions (bot = web).
The broker and renter may see only the anonymous public aggregate defined by PUBRATE; individual reviews remain admin-only.
No ranking, matching, plan or fee reads reviews. Importers are restricted by tests/acceptance/b8/b8_harness.py.
"""
import json
from collections import Counter
import sqlite3
from contextlib import closing
from decimal import Decimal, ROUND_HALF_UP

from db import pair_events, renter
from db.core import connect, _now

GOOD_TAGS = ("on_time", "as_described", "helpful", "no_pressure")
BAD_TAGS = ("late", "not_as_described", "pushy_deposit", "extra_fees")
REVIEW_TAGS = GOOD_TAGS + BAD_TAGS
SOURCES = ("bot", "web")
ASK_KIND = "notice:review_ask"   # the one renter message when a viewing closed without the renter's tap
ASK_HOW = ("done", "auto", "partial")
SEEN_VERDICTS = ("liked", "disliked", "may_close")
WINDOW_S = 7 * 86400          # no question, no answer, more than 7 days after the viewing
CHIP_LOCK_S = 600             # chips can change for 10 minutes after the stars
DEFAULT_DAYS = 90


def _stamp(value):
    return value.timestamp() if hasattr(value, "timestamp") else float(value)


def _tags_of(value):
    try:
        data = json.loads(value or "[]")
    except (TypeError, ValueError):
        return []
    return [tag for tag in data if tag in REVIEW_TAGS] if isinstance(data, list) else []


def public_ok_for(conn, viewing_id, now):
    """Whether a newly stored review may join the public aggregate without breaking the old private promise."""
    meta = conn.execute("SELECT value FROM renter_review_meta WHERE key='public_since'").fetchone()
    if not meta or _stamp(now) < float(meta["value"]):
        return 0
    old_ask = conn.execute(
        "SELECT 1 FROM renter_notice_log WHERE kind=? AND ref=? AND created_at<? LIMIT 1",
        (ASK_KIND, viewing_id, float(meta["value"]))).fetchone()
    return 0 if old_ask else 1


def _public_top(counter, codes):
    return [{"tag": code, "n": counter[code]} for code in
            sorted((c for c in codes if counter[c]), key=lambda c: (-counter[c], codes.index(c)))[:3]]


def public_summary(broker_id, path=None):
    """Anonymous aggregate of eligible reviews for one broker, or None until three reviews qualify."""
    # Read-only on purpose: this runs on every public /s/ and /m/ view, so it must not migrate or write
    # (renter.migrate commits a backfill on every call). No table/column yet = no review yet.
    try:
        with closing(connect(path)) as conn:
            rows = conn.execute(
                "SELECT r.* FROM renter_broker_review r WHERE r.broker_id=? AND r.stars IS NOT NULL"
                " AND r.public_ok=1 AND EXISTS (SELECT 1 FROM deals d WHERE d.source='truenest'"
                " AND d.broker_id=r.broker_id AND d.renter_request_id=r.request_id)"
                " ORDER BY r.request_id,r.created_at DESC,r.viewing_id DESC", (broker_id,)).fetchall()
    except sqlite3.OperationalError:
        return None
    latest = []
    seen = set()
    for row in rows:
        key = (row["request_id"], row["broker_id"])
        if key not in seen:
            latest.append(row)
            seen.add(key)
    if len(latest) < 3:
        return None
    stars = [int(row["stars"]) for row in latest]
    avg = (Decimal(sum(stars)) / Decimal(len(stars))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    tags = Counter(tag for row in latest for tag in _tags_of(row["tags"]))
    en = format(avg, ".1f")
    return {"avg": float(avg), "avg_text": {"vi": en.replace(".", ","), "en": en}, "n": len(latest),
            "dist": [stars.count(value) for value in range(5, 0, -1)],
            "good": _public_top(tags, GOOD_TAGS), "bad": _public_top(tags, BAD_TAGS)}


def _intent(conn, viewing_id):
    return conn.execute(
        "SELECT i.request_id,i.broker_id,i.slot_at,r.renter_telegram_id FROM renter_contact_intents i"
        " JOIN renter_requests r ON r.id=i.request_id"
        " WHERE i.viewing_id=? AND i.status='booked'", (viewing_id,)).fetchone()


def due(conn, viewing_id, now):
    """Should the renter be asked to rate this viewing's broker now? The five conditions of spec section 1."""
    now = _stamp(now)
    intent = _intent(conn, viewing_id) if viewing_id else None
    if not intent or not intent["renter_telegram_id"]:
        return False
    if now > float(intent["slot_at"] or 0) + WINDOW_S:
        return False
    closed = conn.execute("SELECT how FROM renter_debrief_closed WHERE viewing_id=?", (viewing_id,)).fetchone()
    if not closed or closed["how"] not in ASK_HOW:
        return False
    seen = conn.execute(
        "SELECT 1 FROM renter_debrief WHERE viewing_id=? AND verdict IN ('liked','disliked','may_close') LIMIT 1",
        (viewing_id,)).fetchone()
    if not seen:
        return False
    return not conn.execute("SELECT 1 FROM renter_broker_review WHERE viewing_id=?", (viewing_id,)).fetchone()


def ask_info(conn, viewing_id):
    """{"request_id", "broker_id", "broker_name", "slot_at"} of a viewing for the question, or None."""
    row = conn.execute(
        "SELECT i.request_id,i.broker_id,i.slot_at,b.display_name,b.name FROM renter_contact_intents i"
        " LEFT JOIN brokers b ON b.user_id=i.broker_id WHERE i.viewing_id=?", (viewing_id,)).fetchone()
    if not row:
        return None
    return {"request_id": row["request_id"], "broker_id": row["broker_id"], "slot_at": row["slot_at"],
            "broker_name": row["display_name"] or row["name"] or ""}


def info(viewing_id, path=None):
    renter.migrate(path)
    with closing(connect(path)) as conn:
        return ask_info(conn, viewing_id)


def pending(conn, request_id, now):
    """The web page's review_due: [{"viewing", "broker_name", "slot_at"}] of this request's viewings still to rate."""
    out = []
    for row in conn.execute(
            "SELECT viewing_id FROM renter_contact_intents WHERE request_id=? AND status='booked'"
            " AND viewing_id IS NOT NULL ORDER BY slot_at", (request_id,)).fetchall():
        if due(conn, row["viewing_id"], now):
            info = ask_info(conn, row["viewing_id"])
            out.append({"viewing": row["viewing_id"], "broker_name": info["broker_name"], "slot_at": info["slot_at"]})
    return out


def is_due(viewing_id, now=None, path=None):
    renter.migrate(path)
    with closing(connect(path)) as conn:
        return due(conn, viewing_id, _now() if now is None else now)


def get(tg_id, request_id, viewing_id, path=None):
    """The stored review of an owned viewing as {"stars", "tags", "created_at", "source"}, or None."""
    renter.migrate(path)
    with closing(connect(path)) as conn:
        if not conn.execute("SELECT 1 FROM renter_requests WHERE id=? AND renter_telegram_id=?",
                            (request_id, tg_id)).fetchone():
            return None
        row = conn.execute("SELECT * FROM renter_broker_review WHERE viewing_id=? AND request_id=?",
                           (viewing_id, request_id)).fetchone()
        if not row:
            return None
        return {"stars": row["stars"], "tags": _tags_of(row["tags"]), "created_at": row["created_at"],
                "source": row["source"]}


def _check_tags(tags):
    if not isinstance(tags, (list, tuple)) or any(not isinstance(tag, str) or tag not in REVIEW_TAGS for tag in tags):
        return None
    return list(dict.fromkeys(tags))


def record_stars(tg_id, request_id, viewing_id, stars, source, now=None, tags=(), path=None):
    """Store the one review of a viewing: stars 1..5, or None for Skip. The first write wins; a second one answers
    ({"error": "already", "already": True}, 409) and changes nothing. Returns (body, status)."""
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    if stars is not None and (type(stars) is not int or not 1 <= stars <= 5):
        return {"error": "bad_field", "reason": "stars_out_of_range"}, 400
    chips = _check_tags(tags)
    if chips is None or source not in SOURCES:
        return {"error": "bad_field", "reason": "bad_review"}, 400
    if stars is None:
        chips = []
    with closing(connect(path)) as conn:
        if not conn.execute("SELECT 1 FROM renter_requests WHERE id=? AND renter_telegram_id=?",
                            (request_id, tg_id)).fetchone():
            return {"error": "not_found"}, 404
        intent = conn.execute(
            "SELECT broker_id FROM renter_contact_intents WHERE request_id=? AND viewing_id=? AND status='booked'",
            (request_id, viewing_id)).fetchone() if isinstance(viewing_id, str) else None
        if not intent:
            return {"error": "not_found"}, 404
        if conn.execute("SELECT 1 FROM renter_broker_review WHERE viewing_id=?", (viewing_id,)).fetchone():
            return {"error": "already", "already": True}, 409
        if not due(conn, viewing_id, now):
            return {"error": "expired"}, 409
        public_ok = public_ok_for(conn, viewing_id, now)
        cur = conn.execute(
            "INSERT INTO renter_broker_review(viewing_id,request_id,broker_id,stars,tags,source,created_at,updated_at,public_ok)"
            " VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(viewing_id) DO NOTHING",
            (viewing_id, request_id, intent["broker_id"], stars, json.dumps(chips), source, now, now, public_ok))
        if cur.rowcount:
            pair_events.record(conn, request_id=request_id, broker_id=intent["broker_id"], kind="broker_rated", actor="renter", viewing_id=viewing_id, detail={"stars": stars, "tags": chips}, now=now)
        conn.commit()
        if not cur.rowcount:
            return {"error": "already", "already": True}, 409
    return {"ok": True, "stars": stars, "tags": chips}, 200


def queue_ask(tg_id, request_id, viewing_id, now=None, path=None):
    """Queue the ONE separate star question (notice:review_ask) of a viewing, right after the thanks + summary notice.
    Does nothing when it is not due; the notice log keeps it to one per viewing."""
    from renter import renter_notify
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    with closing(connect(path)) as conn:
        request = conn.execute("SELECT * FROM renter_requests WHERE id=? AND renter_telegram_id=?",
                               (request_id, tg_id)).fetchone()
        if not request or not due(conn, viewing_id, now):
            return False
        made = renter_notify._add(conn, dict(request), ASK_KIND, viewing_id, {"viewing_id": viewing_id},
                                  now + 0.001, next_try_at=now)   # created just after notice:debrief_done
        conn.commit()
    return made


def toggle_tag(tg_id, request_id, viewing_id, tag, now=None, path=None):
    """Switch one chip on or off, only on a review with stars and only within 10 minutes of them."""
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    if tag not in REVIEW_TAGS:
        return {"error": "bad_field"}, 400
    with closing(connect(path)) as conn:
        if not conn.execute("SELECT 1 FROM renter_requests WHERE id=? AND renter_telegram_id=?",
                            (request_id, tg_id)).fetchone():
            return {"error": "not_found"}, 404
        row = conn.execute("SELECT * FROM renter_broker_review WHERE viewing_id=? AND request_id=?",
                           (viewing_id, request_id)).fetchone()
        if not row:
            return {"error": "not_found"}, 404
        if row["stars"] is None or now > float(row["created_at"]) + CHIP_LOCK_S:
            return {"error": "locked"}, 409
        tags = _tags_of(row["tags"])
        tags.remove(tag) if tag in tags else tags.append(tag)
        conn.execute("UPDATE renter_broker_review SET tags=?,updated_at=? WHERE viewing_id=?",
                     (json.dumps(tags), now, viewing_id))
        conn.commit()
    return {"ok": True, "tags": tags}, 200


def clear_tags_for(conn, request_ids):
    """Profile delete (Khanh Q3): keep stars + broker + date, drop the chips."""
    if request_ids:
        marks = ",".join("?" for _ in request_ids)
        conn.execute(f"UPDATE renter_broker_review SET tags='[]' WHERE request_id IN ({marks})", list(request_ids))


def texts(lang):
    """The review wording for the mini app step (raw templates; the page fills {broker} and {at})."""
    from renter import renter_text
    keys = ("review_ask", "review_skip", "review_optional", "review_send", "review_thanks") + tuple(
        "review_tag_" + code for code in REVIEW_TAGS)
    return {key: renter_text._TEXT[lang][key] for key in keys}


# ---- the admin numbers (spec section 4) -------------------------------------------------------------------------------

def _since(days):
    if days is None:
        return None
    return _stamp(_now()) - float(days) * 86400


def _rows(conn, since_ts, broker=None):
    sql = "SELECT * FROM renter_broker_review WHERE 1=1"
    args = []
    if since_ts is not None:
        sql += " AND created_at>=?"
        args.append(since_ts)
    if broker is not None:
        sql += " AND broker_id=?"
        args.append(broker)
    return conn.execute(sql + " ORDER BY created_at DESC,viewing_id", args).fetchall()


def _top(counter, codes):
    pairs = sorted(((code, counter[code]) for code in codes if counter.get(code)), key=lambda p: (-p[1], p[0]))
    return [{"tag": code, "n": n} for code, n in pairs[:3]]


def admin_summary(days=DEFAULT_DAYS, path=None):
    """One row per broker with reviews in the last ``days`` days (None = all)."""
    renter.migrate(path)
    from core import config
    from db.gate import is_unlimited
    with closing(connect(path)) as conn:
        since = _since(days)
        by_broker = {}
        for row in _rows(conn, since):
            by_broker.setdefault(row["broker_id"], []).append(row)
        out = []
        for broker_id, rows in by_broker.items():
            stars = [r["stars"] for r in rows if r["stars"] is not None]
            dist = [stars.count(i) for i in range(1, 6)]
            chips = {}
            for r in rows:
                for tag in _tags_of(r["tags"]):
                    chips[tag] = chips.get(tag, 0) + 1
            info = conn.execute("SELECT display_name,name FROM brokers WHERE user_id=?", (broker_id,)).fetchone()
            moved = conn.execute(
                "SELECT COUNT(DISTINCT viewing_id) FROM renter_debrief WHERE broker_id=? AND reason='broker_moved'"
                + (" AND updated_at>=?" if since is not None else ""),
                (broker_id,) + ((since,) if since is not None else ())).fetchone()[0]
            test = False
            for r in rows:
                owner = conn.execute("SELECT renter_telegram_id FROM renter_requests WHERE id=?",
                                     (r["request_id"],)).fetchone()
                tg = owner["renter_telegram_id"] if owner else 0
                test = test or is_unlimited(tg) or config.is_admin(tg)
            out.append({
                "broker_id": broker_id, "name": (info["display_name"] or info["name"]) if info else str(broker_id),
                "n": len(stars), "avg": round(sum(stars) / len(stars), 1) if stars else None, "dist": dist,
                "skipped": len(rows) - len(stars), "bad_tags": _top(chips, BAD_TAGS), "good_tags": _top(chips, GOOD_TAGS),
                "moved": int(moved or 0), "enough": len(stars) >= 3, "last_at": max(r["created_at"] for r in rows),
                "test_account": test})
    out.sort(key=lambda r: (not r["enough"], r["avg"] if r["avg"] is not None else 99, r["name"] or ""))
    return {"brokers": out, "days": days}


def admin_detail(broker_id, days=DEFAULT_DAYS, path=None):
    """Each review of one broker, newest first. No renter name, phone or id."""
    renter.migrate(path)
    with closing(connect(path)) as conn:
        info = conn.execute("SELECT display_name,name FROM brokers WHERE user_id=?", (broker_id,)).fetchone()
        reviews = []
        for row in _rows(conn, _since(days), broker_id):
            slot = conn.execute("SELECT slot_at FROM renter_contact_intents WHERE viewing_id=?",
                                (row["viewing_id"],)).fetchone()
            homes = conn.execute(
                "SELECT COUNT(*) FROM renter_debrief WHERE viewing_id=? AND verdict IN ('liked','disliked','may_close')",
                (row["viewing_id"],)).fetchone()[0]
            reviews.append({"slot_at": slot["slot_at"] if slot else None, "stars": row["stars"],
                            "tags": _tags_of(row["tags"]), "homes_seen": int(homes or 0),
                            "source": row["source"], "created_at": row["created_at"]})
    stars = [r["stars"] for r in reviews if r["stars"] is not None]
    return {"broker_id": broker_id, "name": (info["display_name"] or info["name"]) if info else str(broker_id),
            "reviews": reviews, "days": days,
            "n": len(stars), "avg": round(sum(stars) / len(stars), 1) if stars else None,
            "skipped": len(reviews) - len(stars)}
