"""Durable progress for message-scoped stale-listing rounds."""
import json
import time
from contextlib import closing

from .core import connect

ROUND_TTL = 24 * 60 * 60


def _migrate_stale_review(conn):
    """Create or upgrade message-keyed stale review rounds idempotently."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS stale_review_rounds (
            round_key TEXT PRIMARY KEY, broker_id INTEGER NOT NULL,
            message_id INTEGER NOT NULL, started_at REAL NOT NULL,
            listing_ids TEXT NOT NULL DEFAULT '[]',
            passed_ids TEXT NOT NULL DEFAULT '[]',
            skipped_ids TEXT NOT NULL DEFAULT '[]',
            updated_count INTEGER NOT NULL DEFAULT 0,
            skipped_count INTEGER NOT NULL DEFAULT 0,
            expired_at REAL
        )
    """)
    info = list(conn.execute("PRAGMA table_info(stale_review_rounds)"))
    cols = {row["name"] for row in info}
    round_key_is_pk = any(row["name"] == "round_key" and row["pk"] == 1
                          for row in info)
    if not round_key_is_pk:
        conn.execute("ALTER TABLE stale_review_rounds RENAME TO stale_review_rounds_legacy")
        conn.execute("""
            CREATE TABLE stale_review_rounds (
                round_key TEXT PRIMARY KEY, broker_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL, started_at REAL NOT NULL,
                listing_ids TEXT NOT NULL DEFAULT '[]',
                passed_ids TEXT NOT NULL DEFAULT '[]',
                skipped_ids TEXT NOT NULL DEFAULT '[]',
                updated_count INTEGER NOT NULL DEFAULT 0,
                skipped_count INTEGER NOT NULL DEFAULT 0,
                expired_at REAL
            )
        """)
        legacy_cols = {row["name"] for row in conn.execute(
            "PRAGMA table_info(stale_review_rounds_legacy)")}
        message_id = "message_id" if "message_id" in legacy_cols else "0"
        skipped_ids = "skipped_ids" if "skipped_ids" in legacy_cols else "'[]'"
        conn.execute(f"""
            INSERT INTO stale_review_rounds
                (round_key, broker_id, message_id, started_at, listing_ids,
                 passed_ids, skipped_ids, updated_count, skipped_count)
            SELECT CAST(broker_id AS TEXT) || ':' || CAST({message_id} AS TEXT),
                   broker_id, {message_id}, started_at, listing_ids, passed_ids,
                   {skipped_ids}, updated_count, skipped_count
            FROM stale_review_rounds_legacy
        """)
        conn.execute("DROP TABLE stale_review_rounds_legacy")
    elif "expired_at" not in cols:
        conn.execute("ALTER TABLE stale_review_rounds ADD COLUMN expired_at REAL")
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_stale_review_round_key "
                 "ON stale_review_rounds(round_key)")


def _open():
    conn = connect()
    keep_open = False
    try:
        _migrate_stale_review(conn)
        conn.commit()
        keep_open = True
    finally:
        if not keep_open:
            conn.close()
    return conn


def _key(broker_id, message_id):
    return f"{broker_id}:{message_id}"


def get_round(broker_id, message_id):
    with closing(_open()) as conn:
        row = conn.execute(
            "SELECT * FROM stale_review_rounds WHERE round_key = ?",
            (_key(broker_id, message_id),)).fetchone()
        if row is None:
            return None
        if row["expired_at"] is not None or time.time() - row["started_at"] >= ROUND_TTL:
            conn.execute("UPDATE stale_review_rounds SET expired_at = COALESCE(expired_at, ?) "
                         "WHERE round_key = ?", (time.time(),
                         _key(broker_id, message_id)))
            conn.commit()
            return {"expired": True}
    return {
        "ids": json.loads(row["listing_ids"]),
        "passed": set(json.loads(row["passed_ids"])),
        "skipped_ids": set(json.loads(row["skipped_ids"])),
        "updated": row["updated_count"],
        "skipped_count": row["skipped_count"],
    }


def save_round(broker_id, message_id, session):
    payload = (
        _key(broker_id, message_id), broker_id, message_id, time.time(),
        json.dumps(session["ids"]), json.dumps(sorted(session["passed"])),
        json.dumps(sorted(session["skipped_ids"])), session["updated"],
        session["skipped_count"],
    )
    with closing(_open()) as conn:
        conn.execute("""
            INSERT INTO stale_review_rounds
                (round_key, broker_id, message_id, started_at, listing_ids,
                 passed_ids, skipped_ids, updated_count, skipped_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(round_key) DO UPDATE SET
                passed_ids=excluded.passed_ids,
                skipped_ids=excluded.skipped_ids,
                updated_count=excluded.updated_count,
                skipped_count=excluded.skipped_count
        """, payload)
        conn.commit()


def delete_round(broker_id, message_id):
    with closing(_open()) as conn:
        conn.execute("UPDATE stale_review_rounds SET expired_at = COALESCE(expired_at, ?) "
                     "WHERE round_key = ?", (time.time(),
                     _key(broker_id, message_id)))
        conn.commit()


def delete_broker(broker_id):
    with closing(_open()) as conn:
        conn.execute("DELETE FROM stale_review_rounds WHERE broker_id = ?",
                     (broker_id,))
        conn.commit()


def purge_expired(older_than=None):
    cutoff = time.time() - (older_than or ROUND_TTL)
    with closing(_open()) as conn:
        conn.execute("DELETE FROM stale_review_rounds WHERE expired_at IS NOT NULL "
                     "AND expired_at < ?", (cutoff,))
        conn.commit()


def active_passed_ids(broker_id, message_id):
    cutoff = time.time() - ROUND_TTL
    with closing(_open()) as conn:
        conn.execute("UPDATE stale_review_rounds SET expired_at = COALESCE(expired_at, ?) "
                     "WHERE started_at < ? AND expired_at IS NULL",
                     (time.time(), cutoff))
        rows = conn.execute(
            "SELECT passed_ids FROM stale_review_rounds "
            "WHERE broker_id = ? AND message_id != ? AND started_at >= ? "
            "AND expired_at IS NULL",
            (broker_id, message_id, cutoff)).fetchall()
        conn.commit()
    passed = set()
    for row in rows:
        passed.update(json.loads(row["passed_ids"]))
    return passed
