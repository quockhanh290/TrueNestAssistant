"""WEBNOTIFY 12/12 (Khanh duyệt A+B): a renter who booked on the web (/s/<token>, /m/<name>) without Telegram.

A. «Nhận báo qua Telegram»: the sent screen opens the renter bot with /start b_<code>. The code is short, random, used
   once and lives LINK_TTL seconds; it names the bookings of ONE booking request (a /m/ or many-homes request = several
   share_bookings rows, all of them). When the bot gets it, the Telegram id goes into share_bookings.renter_telegram_id
   and the existing sender (db/share_guest.py + renter/feat_share_guest.py) does the rest.
   The bot also records every /start (renter_bot_starts) so share_guest.chat_started knows the chat exists.
B. «Trang theo dõi lịch của bạn»: /lich/<booking code> shows the state of the booking (read only) and, where the
   renter may already cancel by code on /s/ (db.share.cancel_booking_by_code), the same cancel. No new right.

Logic only (rules R24): no telegram, no HTTP. Quyền luôn kiểm ở máy chủ: the code is the only key, checked here.
"""
import json
import re
import secrets
import sqlite3
from contextlib import closing

from .core import connect, _now

LINK_TTL = 24 * 3600
CODE_LEN = 20                                    # "b_" + 20 = 22 chars, well under Telegram's 64
START_RE = re.compile(r"^b_([a-z0-9]{%d})$" % CODE_LEN)
TRACK_CODE_RE = re.compile(r"^[A-Za-z0-9_-]{20,64}$")   # db.share._booking_code: urlsafe base64 of 32 bytes (43 chars)
_ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789"


def _ensure(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS share_tg_links (code TEXT PRIMARY KEY, token TEXT NOT NULL,"
                 " booking_ids TEXT NOT NULL, lang TEXT, created_at REAL NOT NULL, expires_at REAL NOT NULL,"
                 " used_at REAL, used_by INTEGER)")
    conn.execute("CREATE TABLE IF NOT EXISTS renter_bot_starts (renter_telegram_id INTEGER PRIMARY KEY,"
                 " first_at REAL NOT NULL, last_at REAL NOT NULL)")


# ---- A: the one-time /start code -----------------------------------------------------------------------------------

def create_link(token, booking_ids, lang="vi", now=None, path=None):
    """A new b_<code> for these bookings of this page, or None when none of them can still take a Telegram id (unknown,
    another page, or already linked to a Telegram user)."""
    now = _now() if now is None else float(now)
    ids = [str(b) for b in (booking_ids or []) if b][:20]
    if not token or not ids:
        return None
    with closing(connect(path)) as conn:
        _ensure(conn)
        marks = ",".join("?" * len(ids))
        free = [r[0] for r in conn.execute(
            f"SELECT id FROM share_bookings WHERE token=? AND id IN ({marks}) AND renter_telegram_id IS NULL",
            (token, *ids))]
        if not free:
            return None
        code = "".join(secrets.choice(_ALPHABET) for _ in range(CODE_LEN))
        conn.execute("INSERT INTO share_tg_links (code,token,booking_ids,lang,created_at,expires_at) VALUES (?,?,?,?,?,?)",
                     (code, token, json.dumps(free), lang or "vi", now, now + LINK_TTL))
        conn.commit()
    return "b_" + code


def live(start_arg, now=None, path=None):
    """True when /start <start_arg> names an unused code that has not expired (the renter gate asks this)."""
    match = START_RE.match(str(start_arg or ""))
    if not match:
        return False
    now = _now() if now is None else float(now)
    try:
        with closing(connect(path)) as conn:
            row = conn.execute("SELECT 1 FROM share_tg_links WHERE code=? AND used_at IS NULL AND expires_at>?",
                               (match.group(1), now)).fetchone()
    except sqlite3.OperationalError:
        return False
    return bool(row)


def consume(start_arg, tg_id, now=None, path=None):
    """Use the code once for this Telegram user. {"ok": True, "booking_ids", "token", "lang", "again"} or
    {"error": "gone"} (unknown, malformed, expired) / {"error": "used"} (already used by someone else)."""
    match = START_RE.match(str(start_arg or ""))
    if not match or not tg_id:
        return {"error": "gone"}
    code, uid = match.group(1), int(tg_id)
    now = _now() if now is None else float(now)
    with closing(connect(path)) as conn:
        _ensure(conn)
        row = conn.execute("SELECT * FROM share_tg_links WHERE code=?", (code,)).fetchone()
        if not row:
            return {"error": "gone"}
        row = dict(row)
        out = {"ok": True, "booking_ids": json.loads(row["booking_ids"] or "[]"), "token": row["token"],
               "lang": row.get("lang") or "vi", "again": False}
        if row["used_at"] is not None:
            # one use: the same person tapping again is told it is on; anybody else gets the «link gone» line
            return dict(out, again=True) if row["used_by"] == uid else {"error": "used"}
        if float(row["expires_at"]) <= now:
            return {"error": "gone"}
        took = conn.execute("UPDATE share_tg_links SET used_at=?, used_by=? WHERE code=? AND used_at IS NULL",
                            (now, uid, code)).rowcount
        if not took:
            conn.rollback()
            return {"error": "used"}
        ids = out["booking_ids"]
        if ids:
            marks = ",".join("?" * len(ids))
            # a booking already tied to a Telegram user keeps its owner
            conn.execute(f"UPDATE share_bookings SET renter_telegram_id=? WHERE token=? AND id IN ({marks})"
                         " AND renter_telegram_id IS NULL", (uid, row["token"], *ids))
        conn.commit()
    return out


def record_start(tg_id, now=None, path=None):
    """The renter bot got /start from this user: a private chat exists, the bot may write to them."""
    if not tg_id:
        return
    now = _now() if now is None else float(now)
    with closing(connect(path)) as conn:
        _ensure(conn)
        conn.execute("INSERT INTO renter_bot_starts (renter_telegram_id,first_at,last_at) VALUES (?,?,?)"
                     " ON CONFLICT(renter_telegram_id) DO UPDATE SET last_at=excluded.last_at", (int(tg_id), now, now))
        conn.commit()


def booking_state(booking_id, path=None):
    """(state, scheduled_at) of one booking for the bot's confirmation line, or (None, None)."""
    from . import share as share_db
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT token FROM share_bookings WHERE id=?", (booking_id,)).fetchone()
    if not row:
        return None, None
    state = share_db.booking_status(row["token"], share_db._booking_code(booking_id, row["token"]), path=path)
    return (state["state"], state.get("scheduled_at")) if state else (None, None)


# ---- B: the private tracking link /lich/<code> ---------------------------------------------------------------------

def _row_by_code(code, path=None):
    if not isinstance(code, str) or not TRACK_CODE_RE.match(code):
        return None
    from . import share as share_db
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT id,token,viewing_id,consent_lang FROM share_bookings WHERE booking_code_hash=?",
                           (share_db._booking_code_hash(code),)).fetchone()
    return dict(row) if row else None


def _siblings(row, path=None):
    """Codes of the bookings of the same visit on the same page (one booking request of a many-homes link = one visit)."""
    from . import share as share_db
    with closing(connect(path)) as conn:
        ids = [r[0] for r in conn.execute(
            "SELECT id FROM share_bookings WHERE token=? AND viewing_id=? ORDER BY created_at,id",
            (row["token"], row["viewing_id"]))]
    return [share_db._booking_code(i, row["token"]) for i in ids] or [share_db._booking_code(row["id"], row["token"])]


def track_status(code, now=None, path=None):
    """{"state": "not_found"} | {"state": "expired"} (the link's page closed) | db.share.booking_status(...) + "homes"."""
    from . import share as share_db
    row = _row_by_code(code, path)
    if not row:
        return {"state": "not_found"}
    state = share_db.booking_status(row["token"], code, now=now, path=path)
    if not state:
        return {"state": "expired"}
    out = dict(state)
    out["homes"] = len(_siblings(row, path))
    out["lang"] = row.get("consent_lang")
    return out


def track_cancel(code, now=None, path=None):
    """Cancel the visit this code belongs to, exactly as /s/ cancels it by code (every home of the visit, like the
    request card's one cancel). {"ok": True} | {"error": "not_found" | "too_late" | "not_cancellable"}."""
    from . import share as share_db
    row = _row_by_code(code, path)
    if not row:
        return {"error": "not_found"}
    first = share_db.cancel_booking_by_code(row["token"], code, now=now, path=path)
    if first.get("error"):
        return first
    for other in _siblings(row, path):
        if other != code:
            share_db.cancel_booking_by_code(row["token"], other, now=now, path=path)
    return {"ok": True}
