"""Persistent, atomic reminder delivery ledger."""
from contextlib import closing

from .core import connect


def _ensure_retry_columns(conn):
    columns = {row[1] for row in conn.execute("PRAGMA table_info(reminder_log)")}
    changed = False
    if "transient_attempts" not in columns:
        conn.execute("ALTER TABLE reminder_log ADD COLUMN transient_attempts INTEGER NOT NULL DEFAULT 0")
        changed = True
    if "next_try_at" not in columns:
        conn.execute("ALTER TABLE reminder_log ADD COLUMN next_try_at REAL NOT NULL DEFAULT 0")
        changed = True
    if changed:
        conn.commit()


def claim(kind, ref_id, window_key, broker_id, now_ts, max_attempts=1, path=None):
    with closing(connect(path)) as conn:
        _ensure_retry_columns(conn)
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
            "AND status = 'failed' AND attempts < ? AND next_try_at <= ?",
            (broker_id, kind, ref_id, window_key, max_attempts, now_ts),
        )
        conn.commit()
        return cur.rowcount == 1


def claim_many(entries, broker_id, now_ts, path=None, max_attempts=1):
    with closing(connect(path)) as conn:
        try:
            _ensure_retry_columns(conn)
            conn.execute("BEGIN")
            for kind, ref_id, window_key in entries:
                cur = conn.execute(
                    "INSERT OR IGNORE INTO reminder_log "
                    "(kind, ref_id, window_key, broker_id, status, created_at) "
                    "VALUES (?, ?, ?, ?, 'claimed', ?)",
                    (kind, ref_id, window_key, broker_id, now_ts),
                )
                if cur.rowcount != 1:
                    cur = conn.execute(
                        "UPDATE reminder_log SET broker_id=?,status='claimed',error='' "
                        "WHERE kind=? AND ref_id=? AND window_key=? AND status='failed' "
                        "AND attempts < ? AND next_try_at <= ?",
                        (broker_id, kind, ref_id, window_key, max_attempts, now_ts))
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


def mark_failed(kind, ref_id, window_key, error, path=None, error_obj=None, now_ts=None):
    """Record one failed send; Telegram-transient failures never consume the permanent limit."""
    from tgkit import tg_retry
    with closing(connect(path)) as conn:
        _ensure_retry_columns(conn)
        transient = tg_retry.is_transient(error_obj) if error_obj is not None else False
        if transient:
            row = conn.execute(
                "SELECT transient_attempts FROM reminder_log WHERE kind=? AND ref_id=? AND window_key=?",
                (kind, ref_id, window_key)).fetchone()
            count = int(row[0] or 0) + 1 if row else 1
            retry_after = getattr(error_obj, "retry_after", 0)
            retry_after = retry_after.total_seconds() if hasattr(retry_after, "total_seconds") else float(retry_after or 0)
            delay = (min(300.0, max(1.0, retry_after)) if retry_after
                     else min(300.0, 30.0 * (2 ** min(count - 1, 4))))
            conn.execute(
                "UPDATE reminder_log SET status='failed',transient_attempts=?,next_try_at=?,error=? "
                "WHERE kind=? AND ref_id=? AND window_key=?",
                (count, float(now_ts or 0) + delay, str(error), kind, ref_id, window_key))
        else:
            conn.execute(
                "UPDATE reminder_log SET status='failed',attempts=attempts+1,transient_attempts=0,"
                "next_try_at=?,error=? WHERE kind=? AND ref_id=? AND window_key=?",
                (float(now_ts or 0), str(error), kind, ref_id, window_key))
        conn.commit()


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
