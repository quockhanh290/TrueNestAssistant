"""Persistent one-choice-per-message locks.

This is a domain/DB module: Telegram keyboards are stored as opaque JSON and
interpreted only by the UI layer.
"""
from contextlib import closing
import sqlite3
import time


LOCK_TTL_SECONDS = 600


_COLUMNS = ("chat_id, message_id, kind, callback_data, chosen_label, original_text, "
            "original_keyboard_json, user_id, locked_at")


def _create(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS choice_locks ("
        " bot TEXT NOT NULL DEFAULT 'broker',"
        " chat_id INTEGER NOT NULL,"
        " message_id INTEGER NOT NULL,"
        " kind TEXT NOT NULL,"
        " callback_data TEXT NOT NULL,"
        " chosen_label TEXT NOT NULL,"
        " original_text TEXT NOT NULL,"
        " original_keyboard_json TEXT NOT NULL,"
        " user_id INTEGER NOT NULL,"
        " locked_at REAL NOT NULL,"
        " PRIMARY KEY (bot, chat_id, message_id)"
        ")"
    )


def migrate(conn):
    """Lock key is (bot, chat_id, message_id): both bots share one SQLite file. An old table without the bot column
    (3ab76f13) is rebuilt and every old row stays as a broker lock."""
    cols = {row[1] for row in conn.execute("PRAGMA table_info(choice_locks)")}
    if cols and "bot" not in cols:
        conn.execute("ALTER TABLE choice_locks RENAME TO choice_locks_old")
        _create(conn)
        conn.execute(f"INSERT INTO choice_locks (bot, {_COLUMNS}) SELECT 'broker', {_COLUMNS} FROM choice_locks_old")
        conn.execute("DROP TABLE choice_locks_old")
        return
    _create(conn)


def claim(chat_id, message_id, kind, callback_data, chosen_label,
          original_text, original_keyboard_json, user_id, *, now=None, path=None, bot="broker"):
    """Claim a message with one conditional write; return whether it won."""
    from db.core import connect

    locked_at = time.time() if now is None else now
    with closing(connect(path)) as conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO choice_locks "
            "(bot, chat_id, message_id, kind, callback_data, chosen_label, original_text, "
            " original_keyboard_json, user_id, locked_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (bot, chat_id, message_id, kind, callback_data, chosen_label,
             original_text, original_keyboard_json, user_id, locked_at),
        )
        conn.commit()
        return cur.rowcount == 1


def get(chat_id, message_id, *, path=None, bot="broker"):
    from db.core import connect

    try:
        with closing(connect(path)) as conn:
            row = conn.execute(
                "SELECT * FROM choice_locks WHERE bot = ? AND chat_id = ? AND message_id = ?",
                (bot, chat_id, message_id),
            ).fetchone()
            return dict(row) if row else None
    except sqlite3.OperationalError:
        return None


def release(chat_id, message_id, *, path=None, bot="broker"):
    from db.core import connect

    with closing(connect(path)) as conn:
        cur = conn.execute(
            "DELETE FROM choice_locks WHERE bot = ? AND chat_id = ? AND message_id = ?",
            (bot, chat_id, message_id),
        )
        conn.commit()
        return cur.rowcount


def discard_original_actions(chat_id, message_id, *, path=None, bot="broker"):
    """Keep a claimed lock but make its final keyboard the check row only."""
    from db.core import connect

    with closing(connect(path)) as conn:
        cur = conn.execute(
            "UPDATE choice_locks SET original_keyboard_json=?"
            " WHERE bot=? AND chat_id=? AND message_id=?",
            ('{"inline_keyboard":[]}', bot, chat_id, message_id),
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
