"""Daily Vietnam-time call ledger for the short-reply classifier."""

import datetime as dt
import time
from contextlib import closing

from .core import connect
from . import vntime


def _migrate(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS reply_ai_calls ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, broker_id INTEGER NOT NULL, "
        "called_at REAL NOT NULL, ok INTEGER NOT NULL, cost_usd REAL NOT NULL)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_reply_ai_calls_broker_called "
        "ON reply_ai_calls(broker_id, called_at)"
    )


def _stamp(now):
    if now is None:
        return time.time()
    if isinstance(now, dt.datetime):
        return vntime.to_ts(now)
    return float(now)


def _day_bounds(now):
    current = vntime.from_ts(_stamp(now))
    start = current.replace(hour=0, minute=0, second=0, microsecond=0)
    return start.timestamp(), (start + dt.timedelta(days=1)).timestamp()


def record_call(broker_id, *, ok, cost_usd, now=None):
    with closing(connect()) as conn:
        _migrate(conn)
        conn.execute(
            "INSERT INTO reply_ai_calls (broker_id, called_at, ok, cost_usd) "
            "VALUES (?, ?, ?, ?)",
            (broker_id, _stamp(now), 1 if ok else 0, float(cost_usd or 0.0)))
        conn.commit()


def calls_today(broker_id, now=None):
    start, end = _day_bounds(now)
    with closing(connect()) as conn:
        _migrate(conn)
        row = conn.execute(
            "SELECT COUNT(*) FROM reply_ai_calls WHERE broker_id=? "
            "AND called_at>=? AND called_at<?", (broker_id, start, end)).fetchone()
    return int(row[0])


def calls_today_all(now=None):
    start, end = _day_bounds(now)
    with closing(connect()) as conn:
        _migrate(conn)
        row = conn.execute(
            "SELECT COUNT(*) FROM reply_ai_calls WHERE called_at>=? AND called_at<?",
            (start, end)).fetchone()
    return int(row[0])
