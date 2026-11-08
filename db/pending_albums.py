"""Album members received but not yet flushed, kept so a restart does not lose them (ALBUMRESTART)."""
from contextlib import closing
import sqlite3

from .core import _now, connect


PENDING_ALBUM_TTL = 24 * 60 * 60


def _migrate_pending_album_photos(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS pending_album_photos ("
        "broker_id INTEGER NOT NULL, media_group_id TEXT NOT NULL, file_id TEXT NOT NULL, "
        "seq INTEGER NOT NULL, chat_id INTEGER, message_id INTEGER, caption TEXT, "
        "forward_source TEXT, origin_ts REAL, sent_at REAL, created_at REAL NOT NULL, "
        "PRIMARY KEY (broker_id, media_group_id, file_id))"
    )


def remember_pending_album_photo(broker_id, media_group_id, file_id, *, chat_id=None, message_id=None,
                                 caption=None, forward_source=None, origin_ts=None, sent_at=None, now=None):
    """Store one received album member. Re-storing the same member keeps its first position."""
    if not media_group_id or not file_id:
        return False
    stamp = _now() if now is None else now
    with closing(connect()) as conn:
        _migrate_pending_album_photos(conn)
        seq = conn.execute(
            "SELECT COALESCE(MAX(seq), 0) + 1 FROM pending_album_photos "
            "WHERE broker_id = ? AND media_group_id = ?", (broker_id, str(media_group_id))).fetchone()[0]
        conn.execute(
            "INSERT INTO pending_album_photos (broker_id, media_group_id, file_id, seq, chat_id, message_id, "
            "caption, forward_source, origin_ts, sent_at, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(broker_id, media_group_id, file_id) DO UPDATE SET "
            "caption = COALESCE(NULLIF(excluded.caption, ''), pending_album_photos.caption)",
            (broker_id, str(media_group_id), file_id, seq, chat_id, message_id, caption or None,
             forward_source, origin_ts, sent_at, stamp))
        conn.commit()
    return True


def forget_pending_album(broker_id, media_group_id):
    """Drop one broker's pending album (it was flushed, or failed and was kept elsewhere)."""
    if not media_group_id:
        return
    try:
        with closing(connect()) as conn:
            conn.execute("DELETE FROM pending_album_photos WHERE broker_id = ? AND media_group_id = ?",
                         (broker_id, str(media_group_id)))
            conn.commit()
    except sqlite3.OperationalError:
        pass


def take_pending_albums(now=None):
    """Delete albums whose newest member is older than the TTL; return the rest grouped, oldest first.

    Result: list of {"broker_id", "media_group_id", "photos": [row dict, ...in arrival order]}.
    """
    stamp = _now() if now is None else now
    try:
        with closing(connect()) as conn:
            _migrate_pending_album_photos(conn)
            conn.execute(
                "DELETE FROM pending_album_photos WHERE (broker_id, media_group_id) IN ("
                "SELECT broker_id, media_group_id FROM pending_album_photos "
                "GROUP BY broker_id, media_group_id HAVING MAX(created_at) < ?)", (stamp - PENDING_ALBUM_TTL,))
            conn.commit()
            rows = [dict(r) for r in conn.execute(
                "SELECT * FROM pending_album_photos ORDER BY created_at, broker_id, media_group_id, seq")]
    except sqlite3.OperationalError:
        return []
    groups = {}
    for row in rows:
        groups.setdefault((row["broker_id"], row["media_group_id"]), []).append(row)
    return [{"broker_id": b, "media_group_id": m, "photos": photos} for (b, m), photos in groups.items()]
