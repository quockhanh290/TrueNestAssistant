"""PHOTOFIX2: durable retry list for photos that did not reach their final storage.

A row says "this photo entry still needs work":
  reason "r2"    - R2 is on but the photo only exists as a local /media/ file.
  reason "fetch" - the photo could not be downloaded from Telegram (only the file id exists).
status: pending -> done | failed (all tries used, photo kept) | dropped (photo or listing is gone).
Thumbnails: an R2 thumbnail failure stays log-only (the original is on R2; the web falls back to it).
"""
import json
import time
from contextlib import closing

from .core import connect

# Seconds to wait before later try 1, 2, 3 (5 min, 30 min, 2 h), counted from the failure / previous try.
RETRY_DELAYS = (300, 1800, 7200)
LEASE_SECONDS = 900   # a claimed row is not handed out again while a run works on it


def _migrate(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS photo_upload_retries ("
        "listing_id TEXT NOT NULL, entry_id TEXT NOT NULL, reason TEXT NOT NULL, "
        "attempts INTEGER NOT NULL DEFAULT 0, next_at REAL, status TEXT NOT NULL DEFAULT 'pending', "
        "last_error TEXT, created_at REAL, updated_at REAL, "
        "PRIMARY KEY (listing_id, entry_id, reason))")


def record(listing_id, entry_id, reason, *, error=None, now=None):
    """Remember that a photo needs a later try. Safe to call twice: an existing row is kept."""
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        _migrate(conn)
        conn.execute(
            "INSERT OR IGNORE INTO photo_upload_retries (listing_id, entry_id, reason, attempts, next_at,"
            " status, last_error, created_at, updated_at) VALUES (?,?,?,0,?,'pending',?,?,?)",
            (listing_id, entry_id, reason, now + RETRY_DELAYS[0], error, now, now))
        conn.commit()


def list_retries(listing_id=None, status=None):
    sql, args = "SELECT * FROM photo_upload_retries WHERE 1=1", []
    if listing_id is not None:
        sql += " AND listing_id=?"
        args.append(listing_id)
    if status is not None:
        sql += " AND status=?"
        args.append(status)
    with closing(connect()) as conn:
        _migrate(conn)
        rows = conn.execute(sql + " ORDER BY created_at, rowid", args).fetchall()
    return [dict(r) for r in rows]


def count_failed():
    """How many photos used all their tries (shown to the admin only)."""
    with closing(connect()) as conn:
        _migrate(conn)
        return conn.execute("SELECT COUNT(*) FROM photo_upload_retries WHERE status='failed'").fetchone()[0]


def claim_due(now):
    """Rows due at ``now``, each claimed so an overlapping run skips it. Returns the claimed rows."""
    claimed = []
    for row in list_retries(status="pending"):
        if (row["next_at"] or 0) > now:
            continue
        with closing(connect()) as conn:
            cur = conn.execute(
                "UPDATE photo_upload_retries SET next_at=?, updated_at=? WHERE listing_id=? AND entry_id=?"
                " AND reason=? AND status='pending' AND next_at=?",
                (now + LEASE_SECONDS, now, row["listing_id"], row["entry_id"], row["reason"], row["next_at"]))
            conn.commit()
        if cur.rowcount:
            claimed.append(row)
    return claimed


def finish(row, outcome, now, *, error=None):
    """Close a claimed row. outcome: "ok", "gone" (photo/listing removed) or "fail" (try again later)."""
    attempts = row["attempts"]
    if outcome == "ok":
        status, next_at = "done", row["next_at"]
    elif outcome == "gone":
        status, next_at = "dropped", row["next_at"]
    else:
        attempts += 1
        if attempts >= len(RETRY_DELAYS):
            status, next_at = "failed", None
        else:
            status, next_at = "pending", now + RETRY_DELAYS[attempts]
    with closing(connect()) as conn:
        conn.execute(
            "UPDATE photo_upload_retries SET status=?, attempts=?, next_at=?, last_error=?, updated_at=?"
            " WHERE listing_id=? AND entry_id=? AND reason=? AND status='pending'",
            (status, attempts, next_at, error, now, row["listing_id"], row["entry_id"], row["reason"]))
        conn.commit()
    return status


def local_media_entries():
    """(listing_id, entry_id) of every live listing photo whose stored URL is still a local /media/ file."""
    out = []
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT id, photos FROM tg_listings WHERE status!='deleted' AND photos LIKE '%/media/%'").fetchall()
    for row in rows:
        try:
            items = json.loads(row["photos"] or "[]")
        except (TypeError, ValueError):
            continue
        for item in items:
            if isinstance(item, dict) and str(item.get("web_url") or "").startswith("/media/") and item.get("id"):
                out.append((row["id"], item["id"]))
    return out
