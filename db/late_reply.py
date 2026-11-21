"""Persistent rate limit for apologies sent before handling delayed Telegram updates."""
from contextlib import closing

from .core import connect


LATE_AFTER_SECONDS = 10 * 60
APOLOGY_COOLDOWN_SECONDS = 30 * 60


def claim_now(bot_kind, chat_id, message_ts, *, path=None):
    """Claim against the shared Vietnam clock so Telegram handlers contain no timing rule."""
    from . import vntime
    return claim(bot_kind, chat_id, message_ts, vntime.now().timestamp(), path=path)


def claim(bot_kind, chat_id, message_ts, now_ts, *, path=None,
          late_after=LATE_AFTER_SECONDS, cooldown=APOLOGY_COOLDOWN_SECONDS):
    """Atomically claim one apology when an update is old enough and cooldown elapsed."""
    try:
        message_ts = float(message_ts)
        now_ts = float(now_ts)
    except (TypeError, ValueError):
        return False
    if now_ts - message_ts <= float(late_after):
        return False
    with closing(connect(path)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS telegram_late_reply ("
                     "bot_kind TEXT NOT NULL, chat_id INTEGER NOT NULL, last_sent_at REAL NOT NULL, "
                     "PRIMARY KEY(bot_kind, chat_id))")
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT last_sent_at FROM telegram_late_reply WHERE bot_kind=? AND chat_id=?",
            (str(bot_kind), int(chat_id))).fetchone()
        if row and now_ts - float(row[0]) < float(cooldown):
            conn.rollback()
            return False
        conn.execute(
            "INSERT INTO telegram_late_reply(bot_kind,chat_id,last_sent_at) VALUES (?,?,?) "
            "ON CONFLICT(bot_kind,chat_id) DO UPDATE SET last_sent_at=excluded.last_sent_at",
            (str(bot_kind), int(chat_id), now_ts))
        conn.commit()
        return True
