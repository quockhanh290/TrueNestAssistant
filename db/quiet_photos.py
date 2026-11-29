"""FIX5c: photos held quietly for a post text (FIX5/FIX5b), kept so a restart does not lose them."""
from contextlib import closing
import json
import sqlite3

from .core import _now, connect


def _migrate_quiet_photo_holds(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS quiet_photo_holds ("
        "broker_id INTEGER PRIMARY KEY, photo_file_ids TEXT NOT NULL, chat_id INTEGER, "
        "reply_to INTEGER, ack_sent INTEGER NOT NULL DEFAULT 0, held_at REAL NOT NULL)")


def save_quiet_hold(broker_id, photo_file_ids, *, chat_id=None, reply_to=None, ack_sent=False, held_at=None):
    """Store (or replace) the broker's quiet hold; ``held_at`` is when the 5 minutes started."""
    stamp = _now() if held_at is None else held_at
    try:
        with closing(connect()) as conn:
            _migrate_quiet_photo_holds(conn)
            conn.execute(
                "INSERT OR REPLACE INTO quiet_photo_holds "
                "(broker_id, photo_file_ids, chat_id, reply_to, ack_sent, held_at) VALUES (?,?,?,?,?,?)",
                (broker_id, json.dumps(list(photo_file_ids), ensure_ascii=False), chat_id, reply_to,
                 1 if ack_sent else 0, stamp))
            conn.commit()
    except sqlite3.OperationalError:
        pass


def forget_quiet_hold(broker_id):
    try:
        with closing(connect()) as conn:
            _migrate_quiet_photo_holds(conn)
            conn.execute("DELETE FROM quiet_photo_holds WHERE broker_id = ?", (broker_id,))
            conn.commit()
    except sqlite3.OperationalError:
        pass


def load_quiet_holds():
    """Every stored hold (the caller decides by age whether it is still inside its window)."""
    try:
        with closing(connect()) as conn:
            _migrate_quiet_photo_holds(conn)
            rows = [dict(r) for r in conn.execute("SELECT * FROM quiet_photo_holds ORDER BY held_at")]
    except sqlite3.OperationalError:
        return []
    for row in rows:
        try:
            row["photo_file_ids"] = json.loads(row["photo_file_ids"] or "[]")
        except (TypeError, ValueError):
            row["photo_file_ids"] = []
    return rows
