"""Persistent one-choice-per-message locks.

This is a domain/DB module: Telegram keyboards are stored as opaque JSON and
interpreted only by the UI layer.
"""
from contextlib import closing
import sqlite3
import time


LOCK_TTL_SECONDS = 600


def migrate(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS choice_locks ("
        " chat_id INTEGER NOT NULL,"
        " message_id INTEGER NOT NULL,"
        " kind TEXT NOT NULL,"
        " callback_data TEXT NOT NULL,"
        " chosen_label TEXT NOT NULL,"
        " original_text TEXT NOT NULL,"
        " original_keyboard_json TEXT NOT NULL,"
        " user_id INTEGER NOT NULL,"
        " locked_at REAL NOT NULL,"
        " PRIMARY KEY (chat_id, message_id)"
        ")"
    )


def claim(chat_id, message_id, kind, callback_data, chosen_label,
          original_text, original_keyboard_json, user_id, *, now=None, path=None):
    """Claim a message with one conditional write; return whether it won."""
    from db.core import connect

    locked_at = time.time() if now is None else now
    with closing(connect(path)) as conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO choice_locks "
            "(chat_id, message_id, kind, callback_data, chosen_label, original_text, "
            " original_keyboard_json, user_id, locked_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (chat_id, message_id, kind, callback_data, chosen_label,
             original_text, original_keyboard_json, user_id, locked_at),
        )
        conn.commit()
        return cur.rowcount == 1


def get(chat_id, message_id, *, path=None):
    from db.core import connect

    try:
        with closing(connect(path)) as conn:
            row = conn.execute(
                "SELECT * FROM choice_locks WHERE chat_id = ? AND message_id = ?",
                (chat_id, message_id),
            ).fetchone()
            return dict(row) if row else None
    except sqlite3.OperationalError:
        return None


def release(chat_id, message_id, *, path=None):
    from db.core import connect

    with closing(connect(path)) as conn:
        cur = conn.execute(
            "DELETE FROM choice_locks WHERE chat_id = ? AND message_id = ?",
            (chat_id, message_id),
        )
        conn.commit()
        return cur.rowcount


def can_choose_again(lock, *, now=None):
    current = time.time() if now is None else now
    return current - lock["locked_at"] <= LOCK_TTL_SECONDS


def sent_label():
    """Locked G-button label using the shared Vietnam clock."""
    from db import vntime

    return f"✓ Đã gửi {vntime.now().strftime('%H:%M')}"
