"""ADMINBROKERS round 3: the last getChatMember answer for each broker (GROUPGATE writes it, Quan tri > Moi gioi reads it).

One row per broker. Only a real yes/no from Telegram is recorded (a network error is not an answer)."""
import time
from contextlib import closing

from .core import connect

_SQL = ("CREATE TABLE IF NOT EXISTS broker_group_status (broker_id INTEGER PRIMARY KEY, in_group INTEGER NOT NULL, "
        "checked_at REAL NOT NULL, source TEXT NOT NULL)")


def migrate(conn):
    conn.execute(_SQL)


def record(broker_id, in_group, now=None, source="getChatMember", path=None):
    now = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        conn.execute(_SQL)
        conn.execute("INSERT OR REPLACE INTO broker_group_status (broker_id, in_group, checked_at, source) VALUES (?,?,?,?)",
                     (int(broker_id), 1 if in_group else 0, now, source))
        conn.commit()


def outside_ids(path=None):
    """Broker ids whose newest answer says «not in the group»."""
    with closing(connect(path)) as conn:
        try:
            return {r[0] for r in conn.execute("SELECT broker_id FROM broker_group_status WHERE in_group = 0")}
        except Exception:
            return set()


def status_of(broker_id, path=None):
    """'in' | 'out' | 'unknown'."""
    with closing(connect(path)) as conn:
        try:
            r = conn.execute("SELECT in_group FROM broker_group_status WHERE broker_id = ?", (int(broker_id),)).fetchone()
        except Exception:
            return "unknown"
    return "unknown" if r is None else ("in" if r[0] else "out")