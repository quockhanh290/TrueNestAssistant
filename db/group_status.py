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

def not_confirmed_ids(all_brokers=False, unknown_out=True, path=None):
    """REMINDGATE2: broker ids (user_id > 0) whose newest answer is «not in the group»; with unknown_out also those
    never checked; all_brokers=True -> every broker (switch on, no group id). Admin / test accounts are taken out
    by core.group_gate.excluded_ids."""
    with closing(connect(path)) as conn:
        conn.execute(_SQL)
        if all_brokers:
            return {r[0] for r in conn.execute("SELECT user_id FROM brokers WHERE user_id > 0")}
        if not unknown_out:
            return {r[0] for r in conn.execute("SELECT broker_id FROM broker_group_status WHERE in_group = 0")}
        return {r[0] for r in conn.execute(
            "SELECT b.user_id FROM brokers b LEFT JOIN broker_group_status s ON s.broker_id = b.user_id"
            " WHERE b.user_id > 0 AND COALESCE(s.in_group, 0) = 0")}


def refresh_due(cutoff, limit=60, path=None):
    """Brokers never checked first, then answers older than `cutoff` (the broker bot's refresh job)."""
    with closing(connect(path)) as conn:
        conn.execute(_SQL)
        return [r[0] for r in conn.execute(
            "SELECT b.user_id FROM brokers b LEFT JOIN broker_group_status s ON s.broker_id = b.user_id"
            " WHERE b.user_id > 0 AND (s.broker_id IS NULL OR s.checked_at < ?)"
            " ORDER BY COALESCE(s.checked_at, 0), b.user_id LIMIT ?", (float(cutoff), int(limit)))]


def renter_excluded(path=None):
    """REMINDGATE2 door 2 for code that must not import the gate module (renter/, db/ matching): the set of
    brokers outside the test group; switch off -> empty."""
    from core import group_gate as _gate
    return _gate.excluded_ids(path)