"""Persistent, atomic reminder delivery ledger."""
from contextlib import closing

from .core import connect


def claim(kind, ref_id, window_key, broker_id, now_ts, max_attempts=1, path=None):
    with closing(connect(path)) as conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO reminder_log "
            "(kind, ref_id, window_key, broker_id, status, created_at) "
            "VALUES (?, ?, ?, ?, 'claimed', ?)",
            (kind, ref_id, window_key, broker_id, now_ts),
        )
        if cur.rowcount == 1:
            conn.commit()
            return True
        cur = conn.execute(
            "UPDATE reminder_log SET broker_id = ?, status = 'claimed', error = '' "
            "WHERE kind = ? AND ref_id = ? AND window_key = ? "
            "AND status = 'failed' AND attempts < ?",
            (broker_id, kind, ref_id, window_key, max_attempts),
        )
        conn.commit()
        return cur.rowcount == 1


def claim_many(entries, broker_id, now_ts, path=None):
    with closing(connect(path)) as conn:
        try:
            conn.execute("BEGIN")
            for kind, ref_id, window_key in entries:
                cur = conn.execute(
                    "INSERT OR IGNORE INTO reminder_log "
                    "(kind, ref_id, window_key, broker_id, status, created_at) "
                    "VALUES (?, ?, ?, ?, 'claimed', ?)",
                    (kind, ref_id, window_key, broker_id, now_ts),
                )
                if cur.rowcount != 1:
                    conn.rollback()
                    return False
            conn.commit()
            return True
        except Exception:
            conn.rollback()
            raise


def _update(kind, ref_id, window_key, sql, args, path):
    with closing(connect(path)) as conn:
        conn.execute(sql, args + (kind, ref_id, window_key))
        conn.commit()


def mark_sent(kind, ref_id, window_key, now_ts, path=None):
    _update(kind, ref_id, window_key, "UPDATE reminder_log SET status = 'sent', sent_at = ? WHERE kind = ? AND ref_id = ? AND window_key = ?", (now_ts,), path)


def mark_failed(kind, ref_id, window_key, error, path=None):
    _update(kind, ref_id, window_key, "UPDATE reminder_log SET status = 'failed', attempts = attempts + 1, error = ? WHERE kind = ? AND ref_id = ? AND window_key = ?", (str(error),), path)


def mark_skipped(kind, ref_id, window_key, status, path=None):
    _update(kind, ref_id, window_key, "UPDATE reminder_log SET status = ? WHERE kind = ? AND ref_id = ? AND window_key = ?", (status,), path)


def record_skip(kind, ref_id, window_key, broker_id, status, now_ts, path=None):
    with closing(connect(path)) as conn:
        conn.execute("INSERT OR IGNORE INTO reminder_log (kind, ref_id, window_key, broker_id, status, created_at) VALUES (?, ?, ?, ?, ?, ?)", (kind, ref_id, window_key, broker_id, status, now_ts))
        conn.commit()


def exists(kind, ref_id, window_key, path=None):
    with closing(connect(path)) as conn:
        return conn.execute("SELECT 1 FROM reminder_log WHERE kind = ? AND ref_id = ? AND window_key = ?", (kind, ref_id, window_key)).fetchone() is not None


def sent_since(kind, ref_id, since_ts, path=None):
    with closing(connect(path)) as conn:
        return conn.execute("SELECT 1 FROM reminder_log WHERE kind = ? AND ref_id = ? AND status = 'sent' AND sent_at >= ?", (kind, ref_id, since_ts)).fetchone() is not None


def purge_older_than(days, now_ts, path=None):
    with closing(connect(path)) as conn:
        cur = conn.execute("DELETE FROM reminder_log WHERE created_at < ?", (now_ts - days * 86400,))
        conn.commit()
        return cur.rowcount


def active_broker_ids(now_ts, days=30, path=None):
    since = now_ts - days * 86400
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT user_id FROM brokers b WHERE b.user_id > 0 AND (b.last_seen_at >= ? OR EXISTS (SELECT 1 FROM tg_listings x WHERE x.broker_id = b.user_id AND x.updated_at >= ?) OR EXISTS (SELECT 1 FROM clients x WHERE x.broker_id = b.user_id AND x.updated_at >= ?) OR EXISTS (SELECT 1 FROM viewings x WHERE x.broker_id = b.user_id AND x.updated_at >= ?) OR EXISTS (SELECT 1 FROM deals x WHERE x.broker_id = b.user_id AND x.updated_at >= ?))", (since, since, since, since, since)).fetchall()
        return {row[0] for row in rows}
