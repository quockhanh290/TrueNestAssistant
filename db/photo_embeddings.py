"""Durable DINOv2 photo embedding queue and vector storage."""
from array import array
from contextlib import closing
import math
import sqlite3
import sys
import time

from .core import connect
from media import listing_photos, photos


MODEL_VERSION = "dinov2-vits14-cls-pil-v1"
DIMS = 384
LEASE_SECONDS = 120
RETRY_DELAYS = (60, 600)
MAX_ATTEMPTS = 3


def _version(model_version):
    return MODEL_VERSION if model_version is None else model_version


def _migrate(conn):
    conn.executescript(
        "CREATE TABLE IF NOT EXISTS photo_embed_queue ("
        "listing_id TEXT NOT NULL, photo_url TEXT NOT NULL, model_version TEXT NOT NULL, "
        "status TEXT NOT NULL DEFAULT 'pending', attempts INTEGER NOT NULL DEFAULT 0, "
        "next_at REAL NOT NULL, last_error TEXT, created_at REAL NOT NULL, updated_at REAL NOT NULL, "
        "PRIMARY KEY (listing_id, photo_url, model_version));"
        "CREATE INDEX IF NOT EXISTS photo_embed_queue_due "
        "ON photo_embed_queue(model_version, status, next_at);"
        "CREATE TABLE IF NOT EXISTS photo_embeddings ("
        "listing_id TEXT NOT NULL, photo_url TEXT NOT NULL, model_version TEXT NOT NULL, "
        "content_sha256 TEXT NOT NULL, dims INTEGER NOT NULL, vector BLOB NOT NULL, created_at REAL NOT NULL, "
        "PRIMARY KEY (listing_id, photo_url, model_version));"
        "CREATE INDEX IF NOT EXISTS photo_embeddings_sha "
        "ON photo_embeddings(content_sha256, model_version);")


def is_embeddable_url(url):
    return photos.is_public_photo_url(url)


def enqueue(listing_id, photo_url, *, model_version=None, now=None, path=None):
    if not is_embeddable_url(photo_url):
        return False
    now = time.time() if now is None else now
    with closing(connect(path)) as conn:
        _migrate(conn)
        cur = conn.execute(
            "INSERT OR IGNORE INTO photo_embed_queue "
            "(listing_id, photo_url, model_version, status, attempts, next_at, created_at, updated_at) "
            "VALUES (?, ?, ?, 'pending', 0, ?, ?, ?)",
            (listing_id, photo_url, _version(model_version), now, now, now))
        conn.commit()
        return bool(cur.rowcount)


def _listing_keys(listing):
    ordered = []
    for entry in listing_photos.list_entries(listing):
        url = entry.get("web_url")
        if is_embeddable_url(url) and url not in ordered:
            ordered.append(url)
    remaining = set()
    for field in ("photo_hashes", "photo_phashes"):
        value = listing.get(field) or {}
        if isinstance(value, dict):
            remaining.update(k for k in value if is_embeddable_url(k))
    ordered.extend(sorted(remaining.difference(ordered)))
    return ordered


def backfill(*, model_version=None, now=None, path=None):
    now = time.time() if now is None else now
    try:
        from .listings import get_listing
        with closing(connect(path)) as conn:
            _migrate(conn)
            ids = [r[0] for r in conn.execute(
                "SELECT id FROM tg_listings WHERE status != 'deleted'").fetchall()]
    except sqlite3.OperationalError:
        return 0
    added = 0
    for listing_id in ids:
        listing = get_listing(listing_id, path=path)
        for url in _listing_keys(listing or {}):
            added += int(enqueue(listing_id, url, model_version=model_version, now=now, path=path))
    return added


def list_queue(*, listing_id=None, model_version=None, path=None):
    sql = "SELECT * FROM photo_embed_queue WHERE model_version=?"
    args = [_version(model_version)]
    if listing_id is not None:
        sql += " AND listing_id=?"
        args.append(listing_id)
    try:
        with closing(connect(path)) as conn:
            _migrate(conn)
            rows = conn.execute(sql + " ORDER BY created_at, rowid", args).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.OperationalError:
        return []


def claim(limit, *, now=None, model_version=None, path=None):
    now = time.time() if now is None else now
    rows = list_queue(model_version=model_version, path=path)
    due = sorted((r for r in rows if r["status"] == "pending" and r["next_at"] <= now),
                 key=lambda r: (r["next_at"], r["created_at"]))[:max(0, int(limit))]
    claimed = []
    for row in due:
        with closing(connect(path)) as conn:
            _migrate(conn)
            cur = conn.execute(
                "UPDATE photo_embed_queue SET next_at=?, updated_at=? "
                "WHERE listing_id=? AND photo_url=? AND model_version=? "
                "AND status='pending' AND next_at=?",
                (now + LEASE_SECONDS, now, row["listing_id"], row["photo_url"],
                 row["model_version"], row["next_at"]))
            conn.commit()
        if cur.rowcount:
            claimed.append(row)
    return claimed


def encode_vector(vec):
    values = array("f", vec)
    if sys.byteorder != "little":
        values.byteswap()
    return values.tobytes()


def decode_vector(blob):
    values = array("f")
    values.frombytes(blob)
    if sys.byteorder != "little":
        values.byteswap()
    return list(values)


def save_vector(row, vector, *, content_sha256, now=None, path=None):
    values = list(vector)
    if len(values) != DIMS or not all(math.isfinite(v) for v in values):
        raise ValueError("embedding must contain 384 finite values")
    norm = math.sqrt(sum(v * v for v in values))
    if abs(norm - 1.0) > 1e-3:
        raise ValueError("embedding must be L2-normalised")
    now = time.time() if now is None else now
    with closing(connect(path)) as conn:
        _migrate(conn)
        conn.execute(
            "INSERT OR REPLACE INTO photo_embeddings "
            "(listing_id, photo_url, model_version, content_sha256, dims, vector, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (row["listing_id"], row["photo_url"], row["model_version"], content_sha256,
             DIMS, encode_vector(values), now))
        conn.execute(
            "UPDATE photo_embed_queue SET status='done', updated_at=? "
            "WHERE listing_id=? AND photo_url=? AND model_version=?",
            (now, row["listing_id"], row["photo_url"], row["model_version"]))
        conn.commit()


def _error_text(error):
    if error is None:
        return None
    if isinstance(error, BaseException):
        text = f"{type(error).__name__}: {error}"
    else:
        text = str(error)
    return text[:300]


def finish(row, outcome, *, error=None, now=None, path=None):
    now = time.time() if now is None else now
    attempts = int(row["attempts"])
    if outcome == "gone":
        status, next_at = "gone", row["next_at"]
    elif outcome == "fail":
        attempts += 1
        if attempts >= MAX_ATTEMPTS:
            status, next_at = "failed", row["next_at"]
        else:
            status, next_at = "pending", now + RETRY_DELAYS[attempts - 1]
    else:
        raise ValueError("outcome must be 'fail' or 'gone'")
    with closing(connect(path)) as conn:
        _migrate(conn)
        conn.execute(
            "UPDATE photo_embed_queue SET status=?, attempts=?, next_at=?, last_error=?, updated_at=? "
            "WHERE listing_id=? AND photo_url=? AND model_version=?",
            (status, attempts, next_at, _error_text(error), now, row["listing_id"],
             row["photo_url"], row["model_version"]))
        conn.commit()
    return status


def vector_by_sha(content_sha256, *, model_version=None, path=None):
    try:
        with closing(connect(path)) as conn:
            _migrate(conn)
            row = conn.execute(
                "SELECT vector FROM photo_embeddings WHERE content_sha256=? AND model_version=? "
                "ORDER BY created_at, rowid LIMIT 1", (content_sha256, _version(model_version))).fetchone()
        return decode_vector(row["vector"]) if row else None
    except sqlite3.OperationalError:
        return None


def listing_vectors(listing_id, *, model_version=None, max_images=8, path=None):
    try:
        from .listings import get_listing
        listing = get_listing(listing_id, path=path)
        if not listing:
            return []
        keys = _listing_keys(listing)[:max(0, int(max_images))]
        with closing(connect(path)) as conn:
            _migrate(conn)
            rows = conn.execute(
                "SELECT photo_url, vector FROM photo_embeddings WHERE listing_id=? AND model_version=?",
                (listing_id, _version(model_version))).fetchall()
        by_url = {row["photo_url"]: decode_vector(row["vector"]) for row in rows}
        return [by_url[key] for key in keys if key in by_url]
    except sqlite3.OperationalError:
        return []


def list_embeddings(*, listing_id=None, model_version=None, path=None):
    sql = "SELECT * FROM photo_embeddings WHERE model_version=?"
    args = [_version(model_version)]
    if listing_id is not None:
        sql += " AND listing_id=?"
        args.append(listing_id)
    try:
        with closing(connect(path)) as conn:
            _migrate(conn)
            rows = conn.execute(sql + " ORDER BY created_at, rowid", args).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.OperationalError:
        return []


def queue_counts(*, model_version=None, path=None):
    try:
        with closing(connect(path)) as conn:
            _migrate(conn)
            rows = conn.execute(
                "SELECT status, COUNT(*) AS n FROM photo_embed_queue "
                "WHERE model_version=? GROUP BY status", (_version(model_version),)).fetchall()
        return {row["status"]: row["n"] for row in rows if row["n"]}
    except sqlite3.OperationalError:
        return {}
