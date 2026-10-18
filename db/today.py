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


def followup_clients_for(broker_id, limit=10):
    """Open urgent clients and clients silent for more than three days.

    Silence is measured from the last client contact, falling back to when
    the client was created for legacy rows.  Urgent clients lead the limited
    list so they are never displaced by quiet normal-priority clients.
    """
    cutoff = _now() - FOLLOWUP_QUIET_DAYS * 86400
    placeholders = ", ".join("?" for _ in CLOSED_CLIENT_STATUSES)
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM clients WHERE broker_id = ?"
            f" AND status NOT IN ({placeholders})"
            " AND (urgency = 'urgent'"
            "      OR COALESCE(last_contact_at, created_at) < ?)"
            " ORDER BY CASE urgency WHEN 'urgent' THEN 0 ELSE 1 END,"
            " COALESCE(last_contact_at, created_at) ASC LIMIT ?",
            (broker_id, *CLOSED_CLIENT_STATUSES, cutoff, limit),
        ).fetchall()
        return [
            {**dict(row), "viewed_listings": json.loads(row["viewed_listings"])}
            for row in rows
        ]


def listings_to_refresh(broker_id, limit=10):
    """Published listings not confirmed available for more than 14 days.

    ``limit=None`` returns every matching listing for callers that need an
    uncapped count; the default remains the ten-item list used by the UI.
    """
    cutoff = _now() - REFRESH_AFTER_DAYS * 86400
    placeholders = ", ".join("?" for _ in PUBLISHED_LISTING_STATUSES)
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM tg_listings WHERE broker_id = ?"
            f" AND status IN ({placeholders})",
            (broker_id, *PUBLISHED_LISTING_STATUSES),
        ).fetchall()
    # Keep the numeric comparison in Python, as the existing freshness
    # readers do.  In particular, malformed legacy time data must surface as
    # an error instead of SQLite silently comparing it as text.
    stale = [
        dict(row) for row in rows
        if (row["confirmed_at"] if row["confirmed_at"] is not None
            else row["updated_at"] if row["updated_at"] is not None
            else row["created_at"]) < cutoff
    ]
    stale.sort(key=lambda row: row.get("confirmed_at") if row.get("confirmed_at")
               is not None else row.get("updated_at") if row.get("updated_at")
               is not None else row.get("created_at"))
    return stale if limit is None else stale[:limit]
