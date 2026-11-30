"""Read-only queries for the viewing reminder tick."""
from contextlib import closing
import json

from .core import connect


def _row(row):
    value = dict(row)
    try:
        value["listing_ids"] = json.loads(value.get("listing_ids") or "[]")
    except (TypeError, ValueError):
        value["listing_ids"] = []
    if not value["listing_ids"] and value.get("listing_id"):
        value["listing_ids"] = [value["listing_id"]]
    return value


def pre_viewings(now_ts, path=None):
    """Scheduled viewings in the R1 window, ordered by viewing time."""
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM viewings WHERE status = 'scheduled' "
            "AND scheduled_at > ? AND scheduled_at <= ? "
            "AND scheduled_at - created_at >= 1200 ORDER BY scheduled_at ASC",
            (now_ts + 600, now_ts + 3900),
        ).fetchall()
        return [_row(row) for row in rows]


def pre30_viewings(now_ts, path=None):
    """Khanh 30/11: scheduled viewings 5..30 minutes away, booked at least 30 minutes ahead (broker 30-minute reminder)."""
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM viewings WHERE status = 'scheduled' "
            "AND scheduled_at > ? AND scheduled_at <= ? "
            "AND scheduled_at - created_at >= 1800 ORDER BY scheduled_at ASC",
            (now_ts + 300, now_ts + 1800),
        ).fetchall()
        return [_row(row) for row in rows]


def feedback_viewings(now_ts, path=None):
    """Scheduled feedback candidates in the R2 window, oldest first."""
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM viewings WHERE status = 'scheduled' "
            "AND scheduled_at <= ? AND scheduled_at >= ? "
            "AND (feedback IS NULL OR feedback = '') "
            "ORDER BY broker_id ASC, scheduled_at ASC",
            (now_ts - 7200, now_ts - 259200),
        ).fetchall()
        return [_row(row) for row in rows]
