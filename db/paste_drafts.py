"""Durable broker-owned paste/photo drafts (kept outside listing tables)."""
from contextlib import closing
import json
import time
import uuid

from .core import connect

PASTE_DRAFT_TTL = 3 * 86400
PASTE_DRAFT_MAX = 5
FORWARD_JOIN_WINDOW = 5
FORWARD_ORIGIN_GAP = 120


def _forward_state_valid(state, *, source, origin_ts, now):
    """Return whether an in-memory forward hint may auto-join this post."""
    if not state or state.get("source") != source:
        return False
    if now - (state.get("at") or 0) > FORWARD_JOIN_WINDOW:
        return False
    previous_origin = state.get("origin_ts")
    if (previous_origin is not None and origin_ts is not None
            and abs(origin_ts - previous_origin) > FORWARD_ORIGIN_GAP):
        return False
    return True


def forward_photo_action(state, *, is_album, source, origin_ts, now=None):
    """Choose the domain action for one loose forwarded photo unit."""
    if now is None:
        from .core import _now
        now = _now()
    if not _forward_state_valid(
            state, source=source, origin_ts=origin_ts, now=now):
        return "route"
    kind = state.get("kind")
    if kind == "text":
        return "join_text" if state.get("burst", 1) == 1 else "route"
    if kind == "photos":
        return "add_draft" if not is_album and not state.get("album") else "start"
    if kind == "open":
        return "attach_open" if not is_album else "start"
    if kind == "held":
        return "extend_hold" if not is_album else "start"
    if kind == "stray":
        return "extend_stray" if not is_album else "start"
    return "start"


def forward_text_action(state, *, source, origin_ts, now=None):
    """Choose the domain action for forwarded text."""
    if now is None:
        from .core import _now
        now = _now()
    if (_forward_state_valid(state, source=source, origin_ts=origin_ts, now=now)
            and state.get("kind") == "photos"):
        return "complete_photos"
    if (_forward_state_valid(state, source=source, origin_ts=origin_ts, now=now)
            and state.get("kind") == "text"):
        return "keep_text_again"
    return "keep_text"


def _row(row):
    if row is None:
        return None
    item = dict(row)
    try:
        item["photo_file_ids"] = json.loads(item.get("photo_file_ids") or "[]")
    except (TypeError, ValueError):
        item["photo_file_ids"] = []
    return item


def create_paste_draft(broker_id, chat_id, raw_text="", photo_file_ids=(),
                       source="text", forward_source=None,
                       reply_to_message_id=None, now=None):
    """Store one kept post and return ``(row, dropped_oldest)``."""
    now = time.time() if now is None else now
    draft_id = "pd:" + uuid.uuid4().hex[:16]
    with closing(connect()) as conn:
        conn.execute(
            "INSERT INTO paste_drafts "
            "(id, broker_id, chat_id, raw_text, photo_file_ids, source, "
            "forward_source, reply_to_message_id, created_at, expires_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (draft_id, broker_id, chat_id, raw_text,
             json.dumps(list(photo_file_ids), ensure_ascii=False), source,
             forward_source, reply_to_message_id, now, now + PASTE_DRAFT_TTL),
        )
        old = []
        while conn.execute(
                "SELECT COUNT(*) FROM paste_drafts "
                "WHERE broker_id = ? AND expires_at > ?",
                (broker_id, now)).fetchone()[0] > PASTE_DRAFT_MAX:
            row = conn.execute(
                "SELECT id FROM paste_drafts WHERE broker_id = ? "
                "AND expires_at > ? ORDER BY created_at ASC, rowid ASC LIMIT 1",
                (broker_id, now)
            ).fetchone()
            old.append(row)
            conn.execute("DELETE FROM paste_drafts WHERE id = ?", (row["id"],))
        conn.commit()
    return get_paste_draft(draft_id), bool(old)


def list_paste_drafts(broker_id, now=None):
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM paste_drafts WHERE broker_id = ? AND expires_at > ? "
            "ORDER BY created_at ASC, id ASC", (broker_id, now)).fetchall()
    return [_row(row) for row in rows]


def get_paste_draft(draft_id, broker_id=None, now=None):
    now = time.time() if now is None else now
    sql = "SELECT * FROM paste_drafts WHERE id = ? AND expires_at > ?"
    values = [draft_id, now]
    if broker_id is not None:
        sql += " AND broker_id = ?"
        values.append(broker_id)
    with closing(connect()) as conn:
        return _row(conn.execute(sql, values).fetchone())


def delete_paste_draft(draft_id, broker_id=None):
    sql = "DELETE FROM paste_drafts WHERE id = ?"
    values = [draft_id]
    if broker_id is not None:
        sql += " AND broker_id = ?"
        values.append(broker_id)
    with closing(connect()) as conn:
        cur = conn.execute(sql, values)
        conn.commit()
        return cur.rowcount


def expire_paste_drafts_for_broker(broker_id, now=None):
    """Compatibility wrapper; callers should read then mark after sending."""
    rows = expired_for_digest(broker_id, now)
    mark_expiry_told(broker_id, [row["id"] for row in rows])
    return rows


def route_photo(broker_id, photo_file_ids, caption="", now=None, draft=None):
    """Choose the durable paste row a captionless photo should complete."""
    if (caption or "").strip():
        return {"kind": "none"}
    if draft is not None:
        return {"kind": "attach" if (draft.get("raw_text") or "").strip()
                else "join_photo_first", "row": draft}
    rows = list_paste_drafts(broker_id, now=now)
    text_rows = [row for row in rows if (row.get("raw_text") or "").strip()]
    if len(text_rows) == 1:
        return {"kind": "attach", "row": text_rows[0]}
    if len(text_rows) > 1:
        return {"kind": "ask", "rows": text_rows}
    photo_rows = [row for row in rows if row.get("photo_file_ids")]
    if len(photo_rows) == 1:
        return {"kind": "join_photo_first", "row": photo_rows[0]}
    return {"kind": "none"}


def hold_photos_for_choice(broker_id, photo_file_ids, now=None):
    """Persist album photos until the broker selects a kept text post."""
    now = time.time() if now is None else now
    hold_id = "ph:" + uuid.uuid4().hex[:16]
    with closing(connect()) as conn:
        conn.execute(
            "INSERT INTO paste_photo_holds "
            "(id, broker_id, photo_file_ids, created_at, expires_at) VALUES (?, ?, ?, ?, ?)",
            (hold_id, broker_id, json.dumps(list(photo_file_ids), ensure_ascii=False),
             now, now + PASTE_DRAFT_TTL))
        conn.commit()
    return hold_id


def take_held_photos(broker_id, hold_id, now=None):
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT * FROM paste_photo_holds WHERE id = ? AND broker_id = ? "
            "AND expires_at > ?", (hold_id, broker_id, now)).fetchone()
        if not row:
            return None
        conn.execute("DELETE FROM paste_photo_holds WHERE id = ?", (hold_id,))
        conn.commit()
    try:
        return json.loads(row["photo_file_ids"] or "[]")
    except (TypeError, ValueError):
        return []


def add_photos_to_hold(broker_id, hold_id, photo_file_ids, now=None):
    """Append photos to an unexpired broker-owned choice hold."""
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT photo_file_ids FROM paste_photo_holds "
            "WHERE id = ? AND broker_id = ? AND expires_at > ?",
            (hold_id, broker_id, now)).fetchone()
        if not row:
            return None
        try:
            photos = json.loads(row["photo_file_ids"] or "[]")
        except (TypeError, ValueError):
            photos = []
        photos.extend(list(photo_file_ids or []))
        conn.execute(
            "UPDATE paste_photo_holds SET photo_file_ids = ? "
            "WHERE id = ? AND broker_id = ?",
            (json.dumps(photos, ensure_ascii=False), hold_id, broker_id))
        conn.commit()
    return photos


def route_text(broker_id, now=None):
    """Return the sole photo-first row that a new description completes."""
    rows = list_paste_drafts(broker_id, now=now)
    candidates = [row for row in rows
                  if not (row.get("raw_text") or "").strip()
                  and row.get("photo_file_ids")]
    return candidates[0] if len(candidates) == 1 else None


def should_keep_buffer(texts, photos, *, guided=False):
    """Return whether an incomplete manual collection belongs in the store."""
    raw = "\n".join(text for text in (texts or []) if text)
    return not guided and bool(raw.strip()) != bool(list(photos or []))


def buffer_ready(texts, photos, *, guided=False):
    """Return whether a manual buffer has both sides needed for processing."""
    raw = "\n".join(text for text in (texts or []) if text)
    return not guided and bool(raw.strip()) and bool(list(photos or []))


def should_keep_text_buffer_before_next_text(texts, photos, *, guided=False):
    """Return whether a text-only buffer must be kept before new text starts."""
    return should_keep_buffer(texts, photos, guided=guided) and not photos


def keep_buffer(broker_id, chat_id, texts, photos, forward_source=None,
                reply_to_message_id=None, now=None, guided=False):
    """Keep an incomplete collection and apply the live five-post cap."""
    raw = "\n".join(text for text in (texts or []) if text)
    photos = list(photos or [])
    if not should_keep_buffer(texts, photos, guided=guided):
        return None, False
    return create_paste_draft(
        broker_id, chat_id, raw, photos,
        source="forward" if forward_source else ("photo" if photos and not raw else "text"),
        forward_source=forward_source,
        reply_to_message_id=reply_to_message_id,
        now=now)


def finish_kept(broker_id, draft_id):
    return delete_paste_draft(draft_id, broker_id=broker_id)


def add_photos_to_draft(broker_id, draft_id, photo_file_ids, now=None):
    row = get_paste_draft(draft_id, broker_id=broker_id, now=now)
    if not row:
        return None
    photos = list(row.get("photo_file_ids") or []) + list(photo_file_ids or [])
    with closing(connect()) as conn:
        conn.execute("UPDATE paste_drafts SET photo_file_ids = ? "
                     "WHERE id = ? AND broker_id = ?",
                     (json.dumps(photos, ensure_ascii=False), draft_id, broker_id))
        conn.commit()
    return get_paste_draft(draft_id, broker_id=broker_id, now=now)


def expired_for_digest(broker_id, now=None):
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM paste_drafts WHERE broker_id = ? AND expires_at <= ? "
            "ORDER BY expires_at ASC, id ASC", (broker_id, now)).fetchall()
    return [_row(row) for row in rows]


def mark_expiry_told(broker_id, draft_ids):
    ids = list(draft_ids or [])
    if not ids:
        return 0
    with closing(connect()) as conn:
        cur = conn.executemany(
            "DELETE FROM paste_drafts WHERE broker_id = ? AND id = ?",
            [(broker_id, draft_id) for draft_id in ids])
        conn.commit()
        return cur.rowcount
