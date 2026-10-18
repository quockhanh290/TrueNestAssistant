"""Read-only, clock-injected queries for the daily digest reminders."""
from contextlib import closing
import json

from .core import connect


def _rows(conn, sql, values):
    return [dict(row) for row in conn.execute(sql, values).fetchall()]


def viewings_between(broker_id, start_ts, end_ts, path=None):
    with closing(connect(path)) as conn:
        rows = _rows(conn, "SELECT * FROM viewings WHERE broker_id = ? AND scheduled_at >= ? AND scheduled_at < ? ORDER BY scheduled_at ASC", (broker_id, start_ts, end_ts))
    for row in rows:
        try:
            row["listing_ids"] = json.loads(row.get("listing_ids") or "[]")
        except (TypeError, ValueError):
            row["listing_ids"] = []
        if not row["listing_ids"] and row.get("listing_id"):
            row["listing_ids"] = [row["listing_id"]]
    return rows


def stale_clients(broker_id, before_ts, limit=3, path=None):
    with closing(connect(path)) as conn:
        return _rows(conn, "SELECT * FROM clients WHERE broker_id = ? AND status NOT IN ('rented', 'cancelled') AND COALESCE(last_contact_at, created_at) < ? ORDER BY COALESCE(last_contact_at, created_at) ASC LIMIT ?", (broker_id, before_ts, limit))


def old_listings(broker_id, before_ts, limit=3, path=None):
    with closing(connect(path)) as conn:
        return _rows(conn, "SELECT * FROM tg_listings WHERE broker_id = ? AND status = 'submitted' AND confirmed_at < ? ORDER BY confirmed_at ASC LIMIT ?", (broker_id, before_ts, limit))


def listings_created(broker_id, start_ts, end_ts, path=None):
    with closing(connect(path)) as conn:
        return conn.execute("SELECT COUNT(*) FROM tg_listings WHERE broker_id = ? AND status != 'draft' AND created_at >= ? AND created_at < ?", (broker_id, start_ts, end_ts)).fetchone()[0]


def feedback_viewings(broker_id, now_ts, minimum_hours=1, maximum_hours=72, limit=5, path=None):
    with closing(connect(path)) as conn:
        return _rows(conn, "SELECT * FROM viewings WHERE broker_id = ? AND status = 'scheduled' AND scheduled_at <= ? AND scheduled_at > ? AND (feedback IS NULL OR feedback = '') ORDER BY scheduled_at DESC LIMIT ?", (broker_id, now_ts - minimum_hours * 3600, now_ts - maximum_hours * 3600, limit))


def deals_between(broker_id, start_ts, end_ts, path=None):
    with closing(connect(path)) as conn:
        return _rows(conn, "SELECT * FROM deals WHERE broker_id = ? AND closed_at >= ? AND closed_at < ? ORDER BY closed_at DESC", (broker_id, start_ts, end_ts))


def listing_brief(listing):
    try:
        parsed = json.loads(listing.get("parsed") or "{}")
    except (TypeError, ValueError):
        parsed = {}
    bedrooms = parsed.get("bedrooms")
    room = "Studio" if bedrooms == 0 else (str(int(bedrooms)) + "PN" if bedrooms else "?PN")
    place = parsed.get("building_name") or parsed.get("district") or "?"
    price = parsed.get("price_vnd")
    try:
        money = ("%g" % (float(price) / 1000000)) + "tr"
    except (TypeError, ValueError):
        money = "?"
    return room + " " + place + " " + money
