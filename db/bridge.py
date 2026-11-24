"""Persistence rules for Zalo/WhatsApp bot Q&A relay sessions."""
from __future__ import annotations

import json
import time
import uuid
from contextlib import closing

from .core import connect

SESSION_SECONDS = 30 * 60
RELAY_RETENTION_SECONDS = 7 * 24 * 60 * 60
CHANNELS = {"zalo", "whatsapp"}


def migrate(conn) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS bridge_sessions (
            broker_id INTEGER PRIMARY KEY,
            channel TEXT NOT NULL,
            last_at REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS bridge_relay_out (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            broker_id INTEGER NOT NULL,
            channel TEXT NOT NULL,
            text TEXT NOT NULL,
            options_json TEXT NOT NULL DEFAULT '[]',
            tg_message_id INTEGER,
            created_at REAL NOT NULL,
            sent_at REAL
        );
        CREATE INDEX IF NOT EXISTS idx_bridge_relay_pending
            ON bridge_relay_out(channel, id) WHERE sent_at IS NULL;
        """
    )


def open_session(broker_id: int, channel: str, *, now=None, path=None) -> None:
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        conn.execute(
            "INSERT OR REPLACE INTO bridge_sessions(broker_id, channel, last_at)"
            " VALUES (?,?,?)", (int(broker_id), channel, stamp))
        conn.commit()


def active_channel(broker_id: int, *, channel=None, now=None, path=None):
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        row = conn.execute(
            "SELECT channel, last_at FROM bridge_sessions WHERE broker_id=?",
            (int(broker_id),)).fetchone()
    if not row or stamp - float(row["last_at"]) > SESSION_SECONDS:
        return None
    if channel is not None and row["channel"] != channel:
        return None
    return row["channel"]


def refresh_session(broker_id: int, channel: str, *, now=None, path=None) -> bool:
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        cur = conn.execute(
            "UPDATE bridge_sessions SET last_at=? WHERE broker_id=? AND channel=?"
            " AND last_at>=?", (stamp, int(broker_id), channel,
                                stamp - SESSION_SECONDS))
        conn.commit()
        return cur.rowcount == 1


def add_relay(broker_id: int, channel: str, text: str, options: list,
              tg_message_id, *, now=None, path=None) -> bool:
    stamp = time.time() if now is None else float(now)
    if not text or active_channel(broker_id, channel=channel, now=stamp, path=path) is None:
        return False
    with closing(connect(path)) as conn:
        migrate(conn)
        conn.execute(
            "INSERT INTO bridge_relay_out(broker_id,channel,text,options_json,"
            "tg_message_id,created_at) VALUES (?,?,?,?,?,?)",
            (int(broker_id), channel, text,
             json.dumps(options, ensure_ascii=False), tg_message_id, stamp))
        conn.commit()
    return True


def latest_relay(broker_id: int, channel: str, *, with_options=False, path=None):
    where = " AND options_json NOT IN ('', '[]')" if with_options else ""
    with closing(connect(path)) as conn:
        migrate(conn)
        row = conn.execute(
            "SELECT * FROM bridge_relay_out WHERE broker_id=? AND channel=?"
            + where + " ORDER BY id DESC LIMIT 1", (int(broker_id), channel)).fetchone()
        return dict(row) if row else None


def queue_answer(payload: dict, *, path=None) -> str:
    """Queue with a lexically chronological id (generic outbox ids are random)."""
    nid = f"bridge:{time.time_ns():020d}:{uuid.uuid4().hex[:8]}"
    stamp = time.time()
    with closing(connect(path)) as conn:
        conn.execute(
            "INSERT INTO outbox_notifications(id,ntype,request_id,payload,created_at)"
            " VALUES (?,'bridge_answer',NULL,?,?)",
            (nid, json.dumps(payload, ensure_ascii=False), stamp))
        conn.commit()
    return nid


def pending_relays(channel: str, *, path=None) -> list[dict]:
    with closing(connect(path)) as conn:
        migrate(conn)
        return [dict(r) for r in conn.execute(
            "SELECT * FROM bridge_relay_out WHERE channel=? AND sent_at IS NULL"
            " ORDER BY id", (channel,)).fetchall()]


def recipient_for(channel: str, broker_id: int, *, path=None):
    table_col = {"whatsapp": ("wa_links", "phone"),
                 "zalo": ("zalo_links", "zalo_id")}.get(channel)
    if table_col is None:
        return None
    table, column = table_col
    with closing(connect(path)) as conn:
        try:
            row = conn.execute(
                f"SELECT {column} AS recipient FROM {table} WHERE telegram_id=?"
                " ORDER BY linked_at DESC LIMIT 1", (int(broker_id),)).fetchone()
        except Exception:
            return None
        return row["recipient"] if row else None


def mark_relay_sent(row_id: int, *, now=None, path=None) -> None:
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        conn.execute("UPDATE bridge_relay_out SET sent_at=? WHERE id=? AND sent_at IS NULL",
                     (stamp, int(row_id)))
        conn.commit()


def purge(*, now=None, path=None) -> int:
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        cur = conn.execute(
            "DELETE FROM bridge_relay_out WHERE sent_at IS NOT NULL AND sent_at<?",
            (stamp - RELAY_RETENTION_SECONDS,))
        conn.execute("DELETE FROM bridge_sessions WHERE last_at<?",
                     (stamp - SESSION_SECONDS,))
        conn.commit()
        return cur.rowcount
