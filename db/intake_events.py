"""Durable, short-lived audit rows for incoming listing intake items."""
from contextlib import closing
import json
import logging
import os
import sqlite3
import time

from .core import connect


log = logging.getLogger(__name__)
RETENTION_SECONDS = 7 * 24 * 60 * 60


def retention_seconds():
    """Keep-time of an event; INTAKE_EVENTS_KEEP_DAYS (days) read at each call, bad value -> 7 days."""
    try:
        days = float(os.environ.get("INTAKE_EVENTS_KEEP_DAYS", "") or 7)
    except ValueError:
        return RETENTION_SECONDS
    return days * 24 * 60 * 60 if days > 0 else RETENTION_SECONDS


def record_intake_event(*, broker_id, kind, chat_id=None, update_id=None,
                        message_id=None, received_at=None, tg_date=None,
                        media_group_id=None, file_id=None,
                        file_unique_id=None, caption=None, text=None,
                        callback_data=None, forward_source=None,
                        forward_origin_ts=None, forward_origin_key=None,
                        reply_to_message_id=None, reply_to_is_bot=None,
                        door=None, batch_id=None, status="open", meta=None):
    """Insert one event, returning its id; duplicates and write errors are falsy."""
    received_at = time.time() if received_at is None else float(received_at)
    meta_json = (meta if isinstance(meta, str) else
                 json.dumps(meta or {}, ensure_ascii=False, separators=(",", ":")))
    values = (
        broker_id, chat_id, update_id, message_id, kind, received_at, tg_date,
        media_group_id, file_id, file_unique_id, caption, text, callback_data,
        forward_source, forward_origin_ts, forward_origin_key,
        reply_to_message_id,
        int(bool(reply_to_is_bot)) if reply_to_is_bot is not None else None,
        door, batch_id, status, meta_json, received_at + retention_seconds(),
    )
    try:
        with closing(connect()) as conn:
            cur = conn.execute(
                "INSERT OR IGNORE INTO intake_events "
                "(broker_id, chat_id, update_id, message_id, kind, received_at, "
                "tg_date, media_group_id, file_id, file_unique_id, caption, text, "
                "callback_data, forward_source, forward_origin_ts, forward_origin_key, "
                "reply_to_message_id, reply_to_is_bot, door, batch_id, status, meta, "
                "purge_after) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                values)
            conn.commit()
            event_id = cur.lastrowid if cur.rowcount else None
            conn.close()
            return event_id
    except sqlite3.Error:
        log.warning("intake event write failed", exc_info=True)
        # Distinguish a failed write from a duplicate (None) so handlers keep
        # following the legacy path after a database outage.
        return 0


def purge_intake_events():
    """Delete expired rows; rows exactly seven days old are retained."""
    now = time.time()
    try:
        with closing(connect()) as conn:
            events = conn.execute(
                "DELETE FROM intake_events WHERE purge_after < ?", (now,)).rowcount
            batches = conn.execute(
                "DELETE FROM intake_batches WHERE purge_after < ?", (now,)).rowcount
            conn.commit()
            conn.close()
    except sqlite3.Error:
        log.warning("intake event purge failed", exc_info=True)
        return (0, 0)
    log.info("purged intake events=%s batches=%s", events, batches)
    return events, batches
