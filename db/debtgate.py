"""DEBTGATE (Khanh 01/12/2026): the drafts the publish gate held back because the broker owed an overdue fee.

The table is created lazily by :func:`hold` (like bill_groups), so reading it on an old or read-only database
never changes it. Approval of a bill re-shows exactly these drafts, with their Luu button."""
from __future__ import annotations

import sqlite3
from contextlib import closing

from .core import _now, connect

_SCHEMA = """
CREATE TABLE IF NOT EXISTS debt_held_drafts (
    listing_id TEXT PRIMARY KEY,
    broker_id INTEGER NOT NULL,
    held_at REAL NOT NULL
);
"""


def hold(broker_id, listing_id, path=None):
    with closing(connect(path)) as conn:
        conn.executescript(_SCHEMA)
        conn.execute("INSERT OR REPLACE INTO debt_held_drafts (listing_id, broker_id, held_at) VALUES (?,?,?)",
                     (str(listing_id), broker_id, _now()))
        conn.commit()


def held_listing_ids(broker_id, path=None):
    """Held drafts of this broker that are still unpublished, oldest hold first."""
    with closing(connect(path)) as conn:
        try:
            rows = conn.execute(
                "SELECT h.listing_id FROM debt_held_drafts h JOIN tg_listings l ON CAST(l.id AS TEXT) = h.listing_id "
                "WHERE h.broker_id = ? AND l.status IN ('draft', 'pending_info') ORDER BY h.held_at, h.listing_id",
                (broker_id,)).fetchall()
        except sqlite3.OperationalError as exc:
            if "no such table" in str(exc).lower():
                return []
            raise
        return [row["listing_id"] for row in rows]


def release(listing_id, path=None):
    with closing(connect(path)) as conn:
        try:
            conn.execute("DELETE FROM debt_held_drafts WHERE listing_id = ?", (str(listing_id),))
            conn.commit()
        except sqlite3.OperationalError as exc:
            if "no such table" not in str(exc).lower():
                raise
