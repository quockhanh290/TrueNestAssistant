"""Durable links from Telegram media groups to materialized listings."""
from contextlib import closing
import sqlite3

from .core import _now, connect


ALBUM_LINK_TTL = 24 * 60 * 60


def _migrate_album_listing_links(conn):
    """Create the small restart bridge for late Telegram album members."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS album_listing_links ("
        "broker_id INTEGER NOT NULL, media_group_id TEXT NOT NULL, "
        "listing_id TEXT NOT NULL, materialized_at REAL NOT NULL, "
        "PRIMARY KEY (broker_id, media_group_id))"
    )


def remember_album_listing(broker_id, media_group_id, listing_id, now=None):
    """Remember which listing one broker's album became."""
    if not media_group_id or not listing_id:
        return False
    stamp = _now() if now is None else now
    with closing(connect()) as conn:
        _migrate_album_listing_links(conn)
        conn.execute(
            "INSERT INTO album_listing_links "
            "(broker_id, media_group_id, listing_id, materialized_at) "
            "VALUES (?, ?, ?, ?) ON CONFLICT(broker_id, media_group_id) "
            "DO UPDATE SET listing_id = excluded.listing_id, "
            "materialized_at = excluded.materialized_at",
            (broker_id, str(media_group_id), listing_id, stamp),
        )
        conn.commit()
    return True


def get_album_listing_link(broker_id, media_group_id, now=None):
    """Return an unexpired broker-owned album link, or the safe default."""
    if not media_group_id:
        return None
    stamp = _now() if now is None else now
    try:
        with closing(connect()) as conn:
            row = conn.execute(
                "SELECT broker_id, media_group_id, listing_id, materialized_at "
                "FROM album_listing_links WHERE broker_id = ? "
                "AND media_group_id = ? AND materialized_at >= ?",
                (broker_id, str(media_group_id), stamp - ALBUM_LINK_TTL),
            ).fetchone()
    except sqlite3.OperationalError:
        return None
    return dict(row) if row else None
