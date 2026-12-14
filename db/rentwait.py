"""RENTWAIT 13/12 (Khanh, popup 13/12): renters turned away by RENTERGATE are kept, and told once when the renter bot opens.

1. core.renter_gate.bot_gate calls note_blocked() each time it refuses someone in a private chat. One row per Telegram
   user: chat_id, user_id, language, first and last refusal, and the delivery state. Nothing else about the person.
   Brokers (a row in `brokers`), the admin and the test accounts are never written (Khanh: never send to a broker).
2. The admin opens the renter bot to everyone (RENTERGATE_MODE 3) in Quản trị. The mini app shows a confirmation with
   pending_count(); only when the admin confirms does the PUT carry notify_waitlist=true and queue_open_notice() runs.
   Changing the switch without that flag (or to mode 2) sends nothing.
3. queue_open_notice() puts one row per waiting renter in the renter outbox (renter_message_queue, kind KIND, no
   request). renter/feat_renter_outbox._renter_tick drains it with due_batch(): PER_TICK messages per tick, held in the
   shared quiet hours (renter_notify.quiet_until, 23:00-06:00 VN, like NIGHTMSG), dropped back to «not queued» when the
   switch is no longer at 3 when the row comes due. Telegram's RetryAfter / network errors go through
   renter_notify.mark_failed. Forbidden (he blocked the bot) marks the row and skips him for good.
4. Each renter gets the message once: notified_at is set when it is sent, and a renter with notified_at is never queued
   again, also when the switch goes 3 -> 1 -> 3.

Logic only: no telegram import, no HTTP.
"""
import json
import logging
import sqlite3
import uuid
from contextlib import closing

from .core import connect, _now

log = logging.getLogger(__name__)

KIND = "waitlist:open"
PER_TICK = 20               # the renter tick runs every 30 s; Telegram allows ~30 messages/s per bot


def _ensure(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS renter_waitlist (user_id INTEGER PRIMARY KEY, chat_id INTEGER NOT NULL,"
                 " lang TEXT NOT NULL, first_blocked_at REAL NOT NULL, last_blocked_at REAL NOT NULL,"
                 " queued_at REAL, notified_at REAL, bot_blocked_at REAL)")


def _is_broker(conn, uid):
    try:
        return conn.execute("SELECT 1 FROM brokers WHERE user_id=? LIMIT 1", (uid,)).fetchone() is not None
    except sqlite3.OperationalError:
        return False


def _exempt(uid):
    from core import config
    from db import gate
    return config.is_admin(uid) or gate.is_unlimited(uid)


def note_blocked(user_id, chat_id, lang, now=None, path=None):
    """Keep (or refresh) one turned-away renter. Brokers, the admin and the test accounts are never written."""
    if not isinstance(user_id, int) or isinstance(user_id, bool) or user_id <= 0 or _exempt(user_id):
        return False
    now = _now() if now is None else float(now)
    lang = "vi" if lang == "vi" else "en"
    with closing(connect(path)) as conn:
        if _is_broker(conn, user_id):
            return False
        _ensure(conn)
        conn.execute("INSERT INTO renter_waitlist (user_id,chat_id,lang,first_blocked_at,last_blocked_at)"
                     " VALUES (?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET chat_id=excluded.chat_id,"
                     " lang=excluded.lang, last_blocked_at=excluded.last_blocked_at",
                     (user_id, int(chat_id or user_id), lang, now, now))
        conn.commit()
    return True


_WAITING = ("SELECT w.* FROM renter_waitlist w WHERE w.notified_at IS NULL AND w.bot_blocked_at IS NULL"
            " AND NOT EXISTS (SELECT 1 FROM brokers b WHERE b.user_id=w.user_id)")


def _waiting(conn):
    try:
        rows = conn.execute(_WAITING).fetchall()
    except sqlite3.OperationalError:          # no brokers table / no waitlist yet
        try:
            rows = conn.execute("SELECT * FROM renter_waitlist WHERE notified_at IS NULL AND bot_blocked_at IS NULL"
                                ).fetchall()
        except sqlite3.OperationalError:
            return []
    return [dict(r) for r in rows if not _exempt(r["user_id"])]


def pending_count(path=None):
    """How many people the «we are open» message would reach now (shown in the admin confirmation)."""
    with closing(connect(path)) as conn:
        return len(_waiting(conn))


def queue_open_notice(now=None, path=None):
    """Admin confirmed mode 3: one outbox row per waiting renter not already queued. Returns the number queued."""
    from . import renter
    renter.migrate(path)
    now = _now() if now is None else float(now)
    count = 0
    with closing(connect(path)) as conn:
        _ensure(conn)
        for row in _waiting(conn):
            if row["queued_at"] is not None:
                continue
            conn.execute("INSERT INTO renter_message_queue (id,renter_telegram_id,request_id,kind,payload,created_at,"
                         "next_try_at) VALUES (?,?,NULL,?,?,?,?)",
                         ("rmq:" + uuid.uuid4().hex[:12], row["chat_id"], KIND,
                          json.dumps({"user_id": row["user_id"], "lang": row["lang"]}), now, now))
            conn.execute("UPDATE renter_waitlist SET queued_at=? WHERE user_id=?", (now, row["user_id"]))
            count += 1
        conn.commit()
    log.info("rentwait: %s open notices queued", count)
    return count


def _unqueue(conn, now):
    """The switch left mode 3 before the rows went out: take them back; a later confirmed opening queues them again."""
    conn.execute("UPDATE renter_message_queue SET failed_at=? WHERE kind=? AND sent_at IS NULL AND failed_at IS NULL",
                 (now, KIND))
    conn.execute("UPDATE renter_waitlist SET queued_at=NULL WHERE notified_at IS NULL AND queued_at IS NOT NULL")


def due_batch(now=None, limit=PER_TICK, path=None):
    """Rows the renter tick may send now: [{id, chat_id, user_id, lang}]."""
    from core import renter_gate
    from renter import renter_notify
    now = _now() if now is None else float(now)
    with closing(connect(path)) as conn:
        try:
            _ensure(conn)
            rows = [dict(r) for r in conn.execute(
                "SELECT * FROM renter_message_queue WHERE kind=? AND sent_at IS NULL AND failed_at IS NULL"
                " AND next_try_at<=? ORDER BY created_at,id", (KIND, now)).fetchall()]
        except sqlite3.OperationalError:
            return []
        if not rows:
            return []
        if renter_gate.mode() != renter_gate.MODE_OPEN:
            _unqueue(conn, now)
            conn.commit()
            return []
        quiet = renter_notify.quiet_until(now, path)
        if quiet > now:                     # 23:00-06:00 VN: hold every due row until the end of the quiet hours
            conn.executemany("UPDATE renter_message_queue SET next_try_at=? WHERE id=?", [(quiet, r["id"]) for r in rows])
            conn.commit()
            return []
        out, seen = [], set()
        for row in rows:
            payload = json.loads(row["payload"] or "{}")
            uid = payload.get("user_id") or row["renter_telegram_id"]
            if uid in seen:                 # a second row for the same person never goes out in the same batch
                conn.execute("UPDATE renter_message_queue SET failed_at=? WHERE id=?", (now, row["id"]))
                continue
            seen.add(uid)
            state = conn.execute("SELECT notified_at,bot_blocked_at FROM renter_waitlist WHERE user_id=?",
                                 (uid,)).fetchone()
            if (state is None or state["notified_at"] is not None or state["bot_blocked_at"] is not None
                    or _is_broker(conn, uid) or _exempt(uid)):
                conn.execute("UPDATE renter_message_queue SET failed_at=? WHERE id=?", (now, row["id"]))
                continue
            out.append({"id": row["id"], "chat_id": row["renter_telegram_id"], "user_id": uid,
                        "lang": payload.get("lang") or "en"})
            if len(out) >= limit:
                break
        conn.commit()
    return out


def mark_sent(item, now=None, path=None):
    now = _now() if now is None else float(now)
    with closing(connect(path)) as conn:
        conn.execute("UPDATE renter_message_queue SET sent_at=? WHERE id=?", (now, item["id"]))
        conn.execute("UPDATE renter_waitlist SET notified_at=? WHERE user_id=?", (now, item["user_id"]))
        conn.commit()


def mark_failed(item, exc, now=None, path=None):
    """Forbidden (blocked the bot): mark him and never try again. Anything else: the renter outbox retry rule."""
    now = _now() if now is None else float(now)
    name = type(exc).__name__
    if name == "Forbidden":
        with closing(connect(path)) as conn:
            conn.execute("UPDATE renter_message_queue SET failed_at=? WHERE id=?", (now, item["id"]))
            conn.execute("UPDATE renter_waitlist SET bot_blocked_at=? WHERE user_id=?", (now, item["user_id"]))
            conn.commit()
        return
    from renter import renter_notify
    retry = getattr(exc, "retry_after", 0)
    retry = retry.total_seconds() if hasattr(retry, "total_seconds") else float(retry or 0)
    renter_notify.mark_failed(item["id"], now, name, retry, path=path, error=exc)


async def send_due(bot, now=None, path=None):
    """Called by the renter tick: send what due_batch() gives. Returns the number sent."""
    from renter import renter_text
    sent = 0
    for item in due_batch(now, path=path):
        try:
            await bot.send_message(chat_id=item["chat_id"], text=renter_text.rentwait_open_text(item["lang"]))
        except Exception as exc:  # noqa: BLE001 - every error goes through the retry / blocked rule
            mark_failed(item, exc, now, path)
        else:
            mark_sent(item, now, path)
            sent += 1
    return sent
