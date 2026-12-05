"""Persistence rules for Zalo/WhatsApp bot Q&A relay sessions."""
from __future__ import annotations

import json
import re
import time
import uuid
from contextlib import closing

from .core import connect

SESSION_SECONDS = 30 * 60
RELAY_RETENTION_SECONDS = 7 * 24 * 60 * 60
RELAY_OPEN_SECONDS = 24 * 60 * 60
RELAY_RECENT_SECONDS = 10 * 60
REASK_BATCH_SECONDS = 120
CHANNELS = {"zalo", "whatsapp"}

POST_KEY_RE = re.compile(r"(?:tg:[0-9a-f]{12}|pd:[0-9a-f]{16}|ph:[0-9a-f]{16})")

# Literal gone/expired notices written by intake/feat_intake.py.  Match these
# messages, not generic words such as "hết hạn", which may occur in a real
# question.
CLOSED_NOTICE_TEXTS = frozenset({
    "Bài được gợi ý không còn nữa ạ.",
    "Bài này đã hết hạn hoặc đã được xử lý.",
    "Câu hỏi này đã hết hạn hoặc đã được trả lời rồi ạ.",
    "Tin cũ không còn nữa 😅",
    "Tin này đã lưu hoặc không còn nữa, ",
    "Tin này không còn nữa ạ.",
    "Tin này không còn nữa 😅",
    "Tin này không còn nữa.",
})
CLOSED_NOTICE_PREFIXES = ("Tin này đã lưu hoặc không còn nữa, ",)


def migrate(conn) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS bridge_sessions (
            broker_id INTEGER NOT NULL,
            channel TEXT NOT NULL,
            last_at REAL NOT NULL,
            PRIMARY KEY (broker_id, channel)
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
        CREATE TABLE IF NOT EXISTS bridge_source (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            broker_id INTEGER NOT NULL,
            channel TEXT NOT NULL,
            tg_message_id INTEGER,
            src_ref TEXT NOT NULL,
            created_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_bridge_source_latest
            ON bridge_source(broker_id, channel, created_at DESC, id DESC);
        CREATE TABLE IF NOT EXISTS bridge_review_notice (
            draft_id TEXT PRIMARY KEY,
            broker_id INTEGER NOT NULL,
            told_at REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS bridge_text_wait (
            draft_id TEXT PRIMARY KEY,
            broker_id INTEGER NOT NULL,
            sent_at REAL NOT NULL
        );
        """
    )
    _migrate_session_key(conn)
    # BRIDGEREPLY: external message id of the sent question + closed marker.
    cols = {r[1] for r in conn.execute("PRAGMA table_info(bridge_relay_out)")}
    for name, ddl in (("ext_msg_id", "TEXT"), ("answered_at", "REAL"),
                      ("quote_ref", "TEXT"), ("styles_json", "TEXT"),
                      ("attempts", "INTEGER NOT NULL DEFAULT 0"), ("failed_at", "REAL"),
                      ("next_try_at", "REAL"), ("fail_code", "TEXT")):
        if name in cols:
            continue
        try:
            conn.execute(f"ALTER TABLE bridge_relay_out ADD COLUMN {name} {ddl}")
        except Exception as exc:  # noqa: BLE001 - a parallel migrate won the race
            if "duplicate column" not in str(exc).lower():
                raise


def _session_pk(conn) -> list:
    rows = conn.execute("PRAGMA table_info(bridge_sessions)").fetchall()
    return sorted(str(r[1]) for r in rows if r[5])


def _migrate_session_key(conn) -> None:
    """BRIDGEFIX3: one session per (broker, channel). The old table keyed by broker only
    is rebuilt once inside one transaction; a parallel migrate re-checks the key."""
    if _session_pk(conn) == ["broker_id", "channel"]:
        return
    try:
        conn.commit()
        conn.execute("BEGIN IMMEDIATE")
    except Exception as exc:  # noqa: BLE001 - locked: another migrate is doing it
        if "locked" in str(exc).lower() or "busy" in str(exc).lower():
            return
        raise
    try:
        if _session_pk(conn) != ["broker_id", "channel"]:
            conn.execute("DROP TABLE IF EXISTS bridge_sessions_new")
            conn.execute(
                "CREATE TABLE bridge_sessions_new (broker_id INTEGER NOT NULL,"
                " channel TEXT NOT NULL, last_at REAL NOT NULL,"
                " PRIMARY KEY (broker_id, channel))")
            conn.execute(
                "INSERT OR REPLACE INTO bridge_sessions_new(broker_id,channel,last_at)"
                " SELECT broker_id,channel,last_at FROM bridge_sessions")
            conn.execute("DROP TABLE bridge_sessions")
            conn.execute("ALTER TABLE bridge_sessions_new RENAME TO bridge_sessions")
        conn.execute("COMMIT")
    except Exception:
        try:
            conn.execute("ROLLBACK")
        except Exception:  # noqa: BLE001
            pass
        raise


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
        if channel is not None:
            row = conn.execute(
                "SELECT channel, last_at FROM bridge_sessions"
                " WHERE broker_id=? AND channel=?", (int(broker_id), channel)).fetchone()
        else:
            row = conn.execute(
                "SELECT channel, last_at FROM bridge_sessions WHERE broker_id=?"
                " AND last_at>=? ORDER BY last_at DESC LIMIT 1",
                (int(broker_id), stamp - SESSION_SECONDS)).fetchone()
    if not row or stamp - float(row["last_at"]) > SESSION_SECONDS:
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


def _decode_options(raw) -> list:
    try:
        opts = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return []
    return [o for o in opts if isinstance(o, dict)] if isinstance(opts, list) else []


def _post_keys(options: list) -> set[str]:
    keys = set()
    for option in options:
        keys.update(POST_KEY_RE.findall(str(option.get("data") or "")))
    return keys


def count_open_posts(rows: list[dict]) -> int:
    """Count open posts, joining questions that share a post key."""
    groups: list[set[str]] = []
    keyless = 0
    for row in rows:
        keys = _post_keys(row.get("options") or [])
        if not keys:
            keyless += 1
            continue
        overlaps = [group for group in groups if group & keys]
        if not overlaps:
            groups.append(set(keys))
            continue
        merged = set(keys)
        for group in overlaps:
            merged.update(group)
            groups.remove(group)
        groups.append(merged)
    return keyless + len(groups)


def _is_closed_notice(text: str) -> bool:
    value = str(text or "")
    return value in CLOSED_NOTICE_TEXTS or value.startswith(CLOSED_NOTICE_PREFIXES)


ADDITIVE_PREFIXES = ("paste:unphoto:",)
ADDITIVE_OPEN_SECONDS = 10 * 60


def _is_additive(row: dict, stamp: float) -> bool:
    options = row.get("options") or []
    return (bool(options) and stamp - float(row.get("created_at") or 0) <= ADDITIVE_OPEN_SECONDS
            and all(str(o.get("data") or "").startswith(ADDITIVE_PREFIXES) for o in options))


def open_additive(broker_id: int, channel: str, prefixes=None, *, now=None, path=None) -> list[dict]:
    """Open rows whose choices only add to the next message of the same post ("Bỏ ảnh vừa thêm")."""
    stamp = time.time() if now is None else float(now)
    return [r for r in open_relays(broker_id, channel, now=stamp, path=path) if _is_additive(r, stamp)]


def _open_rows(conn, broker_id: int, channel: str, stamp: float) -> list[dict]:
    """Open questions (newest first): options, not answered, not replaced by a
    newer row of the same Telegram message, younger than RELAY_OPEN_SECONDS."""
    rows = conn.execute(
        "SELECT * FROM bridge_relay_out r WHERE r.broker_id=? AND r.channel=?"
        " AND r.options_json NOT IN ('', '[]') AND r.answered_at IS NULL"
        " AND ?-r.created_at<=?"
        " AND NOT EXISTS (SELECT 1 FROM bridge_relay_out n WHERE n.broker_id=r.broker_id"
        "  AND n.channel=r.channel AND r.tg_message_id IS NOT NULL"
        "  AND n.tg_message_id=r.tg_message_id AND n.id>r.id)"
        " ORDER BY r.id DESC", (int(broker_id), channel, stamp, RELAY_OPEN_SECONDS)).fetchall()
    newer = conn.execute(
        "SELECT id,text,options_json FROM bridge_relay_out"
        " WHERE broker_id=? AND channel=? AND options_json NOT IN ('', '[]')"
        " ORDER BY id DESC", (int(broker_id), channel)).fetchall()
    keyed_newer = []
    for candidate in newer:
        options = _decode_options(candidate["options_json"])
        if _is_additive({"options": options, "created_at": time.time()}, time.time()):
            continue    # DUPQNUM: "Bỏ ảnh vừa thêm" never replaces the card of its post
        keys = _post_keys(options)
        if options and keys:
            keyed_newer.append((int(candidate["id"]), keys))

    out = []
    for r in rows:
        d = dict(r)
        d["options"] = _decode_options(d.get("options_json"))
        if not d["options"] or _is_closed_notice(d.get("text")):
            continue
        keys = _post_keys(d["options"])
        if _is_additive(d, stamp):
            out.append(d)       # DUPQNUM: "Bỏ ảnh vừa thêm" stays beside the card that follows it
            continue
        if keys and any(new_id > int(d["id"]) and keys & new_keys
                        for new_id, new_keys in keyed_newer):
            continue
        out.append(d)
    return out


def open_relays(broker_id: int, channel: str, *, now=None, path=None) -> list[dict]:
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        return _open_rows(conn, broker_id, channel, stamp)


def reask_number_offset(broker_id: int, channel: str, tg_message_id, *, now=None, path=None) -> int:
    """Largest choice number in the current card/re-ask display batch (D3)."""
    stamp = time.time() if now is None else float(now)
    top = 0
    for row in open_relays(broker_id, channel, now=stamp, path=path):
        if tg_message_id is not None and row.get("tg_message_id") == tg_message_id:
            continue
        if stamp - float(row.get("created_at") or 0) > REASK_BATCH_SECONDS:
            continue
        top = max(top, max((int(o.get("n") or 0) for o in row.get("options") or []), default=0))
    return top


def _span(row: dict):
    ns = [int(o["n"]) for o in row["options"] if str(o.get("n", "")).isdigit()]
    return (min(ns), max(ns)) if ns else None


def add_source(broker_id: int, channel: str, tg_message_id, src_ref: str,
               *, now=None, path=None) -> bool:
    """Remember one incoming bridge message without ever logging its opaque ref."""
    if channel not in CHANNELS or src_ref in (None, ""):
        return False
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        conn.execute(
            "INSERT INTO bridge_source(broker_id,channel,tg_message_id,src_ref,created_at)"
            " VALUES (?,?,?,?,?)",
            (int(broker_id), channel, tg_message_id, str(src_ref), stamp))
        conn.commit()
    return True


def source_for_message(broker_id: int, channel: str, tg_message_id, *, path=None):
    if tg_message_id is None:
        return None
    with closing(connect(path)) as conn:
        migrate(conn)
        row = conn.execute(
            "SELECT * FROM bridge_source WHERE broker_id=? AND channel=?"
            " AND tg_message_id=? ORDER BY created_at DESC,id DESC LIMIT 1",
            (int(broker_id), channel, int(tg_message_id))).fetchone()
        return dict(row) if row else None


def latest_source(broker_id: int, channel: str, *, path=None):
    with closing(connect(path)) as conn:
        migrate(conn)
        row = conn.execute(
            "SELECT * FROM bridge_source WHERE broker_id=? AND channel=?"
            " ORDER BY created_at DESC,id DESC LIMIT 1",
            (int(broker_id), channel)).fetchone()
        return dict(row) if row else None


def mark_review_told(draft_id: str, broker_id: int, *, now=None, path=None) -> bool:
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        cur = conn.execute(
            "INSERT OR IGNORE INTO bridge_review_notice(draft_id,broker_id,told_at)"
            " VALUES (?,?,?)", (str(draft_id), int(broker_id), stamp))
        conn.commit()
        return cur.rowcount == 1


def review_told(draft_id: str, broker_id: int, *, path=None) -> bool:
    with closing(connect(path)) as conn:
        migrate(conn)
        row = conn.execute(
            "SELECT 1 FROM bridge_review_notice WHERE draft_id=? AND broker_id=?",
            (str(draft_id), int(broker_id))).fetchone()
        return row is not None


def mark_text_wait_sent(draft_id: str, broker_id: int, *, now=None, path=None) -> bool:
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        cur = conn.execute(
            "INSERT OR IGNORE INTO bridge_text_wait(draft_id,broker_id,sent_at) VALUES (?,?,?)",
            (str(draft_id), int(broker_id), stamp))
        conn.commit()
        return cur.rowcount == 1


def text_wait_sent(draft_id: str, broker_id: int, *, path=None) -> bool:
    with closing(connect(path)) as conn:
        migrate(conn)
        row = conn.execute(
            "SELECT 1 FROM bridge_text_wait WHERE draft_id=? AND broker_id=?",
            (str(draft_id), int(broker_id))).fetchone()
        return row is not None


def add_relay(broker_id: int, channel: str, text: str, options: list,
              tg_message_id, *, now=None, path=None, quote_ref=None,
              styles_json=None, sent_at=None, require_session=True, keep_numbers=False) -> bool:
    """require_session=False (CHANNELQ /huy note): a one-off note to a channel without a
    live Q&A session; it does not open one."""
    stamp = time.time() if now is None else float(now)
    if not text:
        return False
    if require_session and active_channel(broker_id, channel=channel, now=stamp, path=path) is None:
        return False
    with closing(connect(path)) as conn:
        migrate(conn)
        if keep_numbers and all(isinstance(o, dict) and isinstance(o.get("n"), int) for o in options or []):
            opts = list(options or [])    # DUPQNUM: numbers continue across open messages
        else:
            opts = [{**o, "n": i} if isinstance(o, dict) else o
                    for i, o in enumerate(list(options or []), 1)]
        conn.execute(
            "INSERT INTO bridge_relay_out(broker_id,channel,text,options_json,"
            "tg_message_id,created_at,quote_ref,styles_json,sent_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (int(broker_id), channel, text,
             json.dumps(opts, ensure_ascii=False), tg_message_id, stamp,
             quote_ref, styles_json, sent_at))
        conn.commit()
    return True


def relay_by_ext_ids(broker_id: int, channel: str, ext_ids, *, path=None):
    """Row (any state) whose sent external message id is one of ext_ids."""
    ids = [str(i) for i in (ext_ids or []) if i not in (None, "")]
    if not ids:
        return None
    marks = ",".join("?" * len(ids))
    with closing(connect(path)) as conn:
        migrate(conn)
        row = conn.execute(
            "SELECT * FROM bridge_relay_out WHERE broker_id=? AND channel=?"
            f" AND ext_msg_id IN ({marks}) ORDER BY id DESC LIMIT 1",
            (int(broker_id), channel, *ids)).fetchone()
        return dict(row) if row else None


def channel_for_message(broker_id: int, tg_message_id, *, path=None):
    """Channel of the bridge post/question a Telegram message belongs to (BRIDGEFIX3):
    newest row of bridge_relay_out / bridge_source with this tg_message_id."""
    if tg_message_id is None:
        return None
    try:
        mid = int(tg_message_id)
    except (TypeError, ValueError):
        return None
    with closing(connect(path)) as conn:
        migrate(conn)
        best = None
        for table in ("bridge_relay_out", "bridge_source"):
            row = conn.execute(
                f"SELECT channel, created_at, id FROM {table} WHERE broker_id=?"
                " AND tg_message_id=? ORDER BY created_at DESC, id DESC LIMIT 1",
                (int(broker_id), mid)).fetchone()
            if row and (best is None or float(row["created_at"]) > best[0]):
                best = (float(row["created_at"]), row["channel"])
        return best[1] if best else None


def latest_version(broker_id: int, channel: str, tg_message_id, *, path=None):
    if tg_message_id is None:
        return None
    with closing(connect(path)) as conn:
        migrate(conn)
        row = conn.execute(
            "SELECT * FROM bridge_relay_out WHERE broker_id=? AND channel=?"
            " AND tg_message_id=? ORDER BY id DESC LIMIT 1",
            (int(broker_id), channel, int(tg_message_id))).fetchone()
        if not row:
            return None
        out = dict(row)
        out["options"] = _decode_options(out.get("options_json"))
        return out


def mark_row_answered(row_id: int, *, now=None, path=None) -> None:
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        conn.execute("UPDATE bridge_relay_out SET answered_at=? WHERE id=? AND answered_at IS NULL",
                     (stamp, int(row_id)))
        conn.commit()


def open_option_datas(broker_id: int, tg_message_id, *, path=None) -> list[str]:
    """Callback data of every still-open bridge option of this Telegram message, any channel."""
    if tg_message_id is None:
        return []
    try:
        mid = int(tg_message_id)
    except (TypeError, ValueError):
        return []
    with closing(connect(path)) as conn:
        migrate(conn)
        rows = conn.execute(
            "SELECT options_json FROM bridge_relay_out WHERE broker_id=? AND tg_message_id=?"
            " AND answered_at IS NULL AND options_json NOT IN ('', '[]')",
            (int(broker_id), mid)).fetchall()
    return [str(o.get("data") or "") for r in rows for o in _decode_options(r["options_json"])]


def mark_relay_answered(broker_id: int, tg_message_id: int, *, now=None, path=None) -> int:
    """Close every still-open row of this Telegram message (button tapped in Telegram)."""
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        cur = conn.execute(
            "UPDATE bridge_relay_out SET answered_at=? WHERE broker_id=? AND tg_message_id=?"
            " AND answered_at IS NULL", (stamp, int(broker_id), int(tg_message_id)))
        conn.commit()
        return cur.rowcount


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


def pending_relays(channel: str, *, now=None, path=None) -> list[dict]:
    """Unsent rows that are not failed and whose retry back-off has elapsed (WARETRY)."""
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        return [dict(r) for r in conn.execute(
            "SELECT * FROM bridge_relay_out WHERE channel=? AND sent_at IS NULL"
            " AND failed_at IS NULL AND (next_try_at IS NULL OR next_try_at<=?)"
            " ORDER BY id", (channel, stamp)).fetchall()]


RELAY_MAX_ATTEMPTS = 3
RELAY_RETRY_DELAYS = (5.0, 30.0)  # seconds after failure 1 and 2; the 3rd gives up


def record_relay_failure(row_id: int, code=None, *, permanent=False, now=None, path=None,
                         max_attempts=RELAY_MAX_ATTEMPTS) -> bool:
    """Count one failed send. Returns True when the row is now marked failed (permanent
    error, or max_attempts reached) and must not be sent again; False = retry later."""
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        row = conn.execute("SELECT attempts FROM bridge_relay_out WHERE id=? AND sent_at IS NULL"
                           " AND failed_at IS NULL", (int(row_id),)).fetchone()
        if row is None:
            return False
        attempts = int(row["attempts"] or 0) + 1
        code_s = "" if code in (None, "") else str(code)
        if permanent or attempts >= max_attempts:
            conn.execute("UPDATE bridge_relay_out SET attempts=?, failed_at=?, fail_code=?"
                         " WHERE id=?", (attempts, stamp, code_s, int(row_id)))
            failed = True
        else:
            delay = RELAY_RETRY_DELAYS[min(attempts, len(RELAY_RETRY_DELAYS)) - 1]
            conn.execute("UPDATE bridge_relay_out SET attempts=?, next_try_at=?, fail_code=?"
                         " WHERE id=?", (attempts, stamp + delay, code_s, int(row_id)))
            failed = False
        conn.commit()
        return failed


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


def mark_relay_sent(row_id: int, *, ext_msg_id=None, now=None, path=None) -> None:
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        conn.execute("UPDATE bridge_relay_out SET sent_at=? WHERE id=? AND sent_at IS NULL",
                     (stamp, int(row_id)))
        if ext_msg_id not in (None, ""):
            conn.execute("UPDATE bridge_relay_out SET ext_msg_id=? WHERE id=?",
                         (str(ext_msg_id), int(row_id)))
        conn.commit()


def purge(*, now=None, path=None) -> int:
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        cur = conn.execute(
            "DELETE FROM bridge_relay_out WHERE (sent_at IS NOT NULL AND sent_at<?)"
            " OR (failed_at IS NOT NULL AND failed_at<?)",
            (stamp - RELAY_RETENTION_SECONDS, stamp - RELAY_RETENTION_SECONDS))
        conn.execute("DELETE FROM bridge_sessions WHERE last_at<?",
                     (stamp - SESSION_SECONDS,))
        conn.commit()
        return cur.rowcount


# ---------------------------------------------------------------- bot heartbeat (SILENCE3)
# The main bot writes one row every ~30 s; the Zalo/WhatsApp bridges read it to tell a broker
# "em đang bận" when the bot is down. No row yet (fresh DB) means "unknown", never "down".
HEARTBEAT_STALE_SECONDS = 120
_HEARTBEAT_DDL = "CREATE TABLE IF NOT EXISTS bot_heartbeat (name TEXT PRIMARY KEY, at REAL NOT NULL)"


def beat(name: str = "bot", *, now=None, path=None) -> None:
    stamp = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        conn.execute(_HEARTBEAT_DDL)
        conn.execute("INSERT INTO bot_heartbeat(name, at) VALUES(?,?) "
                     "ON CONFLICT(name) DO UPDATE SET at=excluded.at", (name, stamp))
        conn.commit()


def last_beat(name: str = "bot", *, path=None):
    """Timestamp of the last heartbeat, or None when there never was one."""
    with closing(connect(path)) as conn:
        conn.execute(_HEARTBEAT_DDL)
        row = conn.execute("SELECT at FROM bot_heartbeat WHERE name=?", (name,)).fetchone()
        return float(row[0]) if row else None


def stale_beat(name: str = "bot", *, now=None, path=None):
    """The last heartbeat when older than HEARTBEAT_STALE_SECONDS, else None. The value doubles
    as the id of the outage (a new outage has a new last beat)."""
    stamp = time.time() if now is None else float(now)
    at = last_beat(name, path=path)
    if at is None or stamp - at <= HEARTBEAT_STALE_SECONDS:
        return None
    return at
