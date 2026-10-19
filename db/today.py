"""Shared selection rules for the broker's Today summary."""
from contextlib import closing
import json

from .clients import CLOSED_CLIENT_STATUSES
from .core import _now, connect


FOLLOWUP_QUIET_DAYS = 3
REFRESH_AFTER_DAYS = 14
# Listings treated as currently published on Today. db.listings.py has no
# shared published-status constant; its duplicate check uses this same pair.
PUBLISHED_LISTING_STATUSES = ("submitted", "uncertain")


def listing_needs_refresh(row, now=None):
    """Return whole unconfirmed days when a published listing needs refresh.

    Only submitted and uncertain listings become due, strictly after the
    fourteen-day window. Confirmation is the broker's explicit freshness
    signal; legacy rows fall back to their last edit and then creation time.
    """
    if row.get("status") not in PUBLISHED_LISTING_STATUSES:
        return None
    freshness_at = (row.get("confirmed_at") if row.get("confirmed_at") is not None
                    else row.get("updated_at") if row.get("updated_at") is not None
                    else row.get("created_at"))
    now_ts = _now() if now is None else now
    age_days = (now_ts - freshness_at) / 86400
    if age_days <= REFRESH_AFTER_DAYS:
        return None
    return int(age_days)


def followup_clients_for(broker_id, limit=10, *, now=None, path=None):
    """Open urgent clients and clients silent for more than three days.

    Silence is measured from the last client contact, falling back to when
    the client was created for legacy rows.  Urgent clients lead the limited
    list so they are never displaced by quiet normal-priority clients.
    """
    now_ts = _now() if now is None else now
    cutoff = now_ts - FOLLOWUP_QUIET_DAYS * 86400
    placeholders = ", ".join("?" for _ in CLOSED_CLIENT_STATUSES)
    with closing(connect(path)) as conn:
        limit_sql = "" if limit is None else " LIMIT ?"
        values = (broker_id, *CLOSED_CLIENT_STATUSES, cutoff)
        if limit is not None:
            values += (limit,)
        rows = conn.execute(
            "SELECT * FROM clients WHERE broker_id = ?"
            f" AND status NOT IN ({placeholders})"
            " AND (urgency = 'urgent'"
            "      OR COALESCE(last_contact_at, created_at) < ?)"
            " ORDER BY CASE urgency WHEN 'urgent' THEN 0 ELSE 1 END,"
            " COALESCE(last_contact_at, created_at) ASC" + limit_sql,
            values,
        ).fetchall()
        return [
            {**dict(row), "viewed_listings": json.loads(row["viewed_listings"])}
            for row in rows
        ]


def listings_to_refresh(broker_id, limit=10, *, now=None, path=None):
    """Published listings not confirmed available for more than 14 days.

    ``limit=None`` returns every matching listing for callers that need an
    uncapped count; the default remains the ten-item list used by the UI.
    """
    now_ts = _now() if now is None else now
    placeholders = ", ".join("?" for _ in PUBLISHED_LISTING_STATUSES)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM tg_listings WHERE broker_id = ?"
            f" AND status IN ({placeholders})",
            (broker_id, *PUBLISHED_LISTING_STATUSES),
        ).fetchall()
    # Keep the numeric comparison in the shared function, as the existing
    # freshness readers do. In particular, malformed legacy time data must
    # surface as an error instead of SQLite silently comparing it as text.
    stale = [
        dict(row) for row in rows
        if listing_needs_refresh(dict(row), now=now_ts) is not None
    ]
    stale.sort(key=lambda row: row.get("confirmed_at") if row.get("confirmed_at")
               is not None else row.get("updated_at") if row.get("updated_at")
               is not None else row.get("created_at"))
    return stale if limit is None else stale[:limit]


def viewings_for_day(broker_id, day_start, day_end, *, path=None):
    """All of one broker's viewings in the Vietnam-day window, earliest first.

    This is deliberately the same all-status selection that powers
    ``/api/today``.  Reminder builders can further divide the returned day
    into their existing time windows without introducing another DB rule.
    """
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM viewings WHERE broker_id = ?"
            " AND scheduled_at >= ? AND scheduled_at < ?"
            " ORDER BY scheduled_at ASC",
            (broker_id, day_start, day_end),
        ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        try:
            item["listing_ids"] = json.loads(item.get("listing_ids") or "[]")
        except (TypeError, ValueError):
            item["listing_ids"] = []
        if not item["listing_ids"] and item.get("listing_id"):
            item["listing_ids"] = [item["listing_id"]]
        result.append(item)
    return result
