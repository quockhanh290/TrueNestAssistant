"""Durable links from Telegram intake summary cards to listings."""
from contextlib import closing
import sqlite3

from .core import _now, connect


SUMMARY_CARD_LINK_TTL = 7 * 24 * 60 * 60


def _migrate_summary_card_links(conn):
    """Create the restart-safe summary-card reply bridge."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS summary_card_listing_links ("
        "broker_id INTEGER NOT NULL, chat_id INTEGER NOT NULL, "
        "message_id INTEGER NOT NULL, listing_id TEXT NOT NULL, "
        "linked_at REAL NOT NULL, "
        "PRIMARY KEY (broker_id, chat_id, message_id))"
    )


def remember_summary_card_link(
        broker_id, chat_id, message_id, listing_id, now=None):
    """Remember which listing a broker-visible summary card represents.

    One row per (broker, chat, message): repeating a tap on the same card upserts, and every
    other card of the same home stays a valid reply target.
    """
    if message_id is None or not listing_id:
        return False
    stamp = _now() if now is None else now
    with closing(connect()) as conn:
        _migrate_summary_card_links(conn)
        conn.execute(
            "INSERT INTO summary_card_listing_links "
            "(broker_id, chat_id, message_id, listing_id, linked_at) "
            "VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(broker_id, chat_id, message_id) DO UPDATE SET "
            "listing_id = excluded.listing_id, linked_at = excluded.linked_at",
            (broker_id, chat_id, message_id, listing_id, stamp),
        )
        conn.commit()
    return True


def get_summary_card_link(
        broker_id, chat_id, message_id, now=None):
    """Return an unexpired card link owned by this broker and chat."""
    if message_id is None:
        return None
    stamp = _now() if now is None else now
    try:
        with closing(connect()) as conn:
            row = conn.execute(
                "SELECT broker_id, chat_id, message_id, listing_id, linked_at "
                "FROM summary_card_listing_links WHERE broker_id = ? "
                "AND chat_id = ? AND message_id = ? AND linked_at >= ?",
                (broker_id, chat_id, message_id,
                 stamp - SUMMARY_CARD_LINK_TTL),
            ).fetchone()
    except sqlite3.OperationalError:
        return None
    return dict(row) if row else None


def latest_summary_card_link(broker_id, listing_id, chat_id=None, now=None):
    """Return the newest unexpired summary card for one broker-owned listing."""
    stamp = _now() if now is None else now
    sql = (
        "SELECT broker_id, chat_id, message_id, listing_id, linked_at "
        "FROM summary_card_listing_links WHERE broker_id=? AND listing_id=? "
        "AND linked_at>=?")
    values = [broker_id, listing_id, stamp - SUMMARY_CARD_LINK_TTL]
    if chat_id is not None:
        sql += " AND chat_id=?"
        values.append(chat_id)
    sql += " ORDER BY linked_at DESC, message_id DESC LIMIT 1"
    try:
        with closing(connect()) as conn:
            row = conn.execute(sql, values).fetchone()
    except sqlite3.OperationalError:
        return None
    return dict(row) if row else None


def summary_card_links_for(broker_id, listing_id, now=None):
    """Every unexpired summary card of one broker-owned listing (oldest first)."""
    stamp = _now() if now is None else now
    try:
        with closing(connect()) as conn:
            rows = conn.execute(
                "SELECT broker_id, chat_id, message_id, listing_id, linked_at "
                "FROM summary_card_listing_links WHERE broker_id=? AND listing_id=? "
                "AND linked_at>=? ORDER BY linked_at, message_id",
                (broker_id, listing_id, stamp - SUMMARY_CARD_LINK_TTL)).fetchall()
    except sqlite3.OperationalError:
        return []
    return [dict(r) for r in rows]
