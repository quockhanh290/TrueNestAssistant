"""Durable broker-owned paste/photo drafts (kept outside listing tables)."""
from contextlib import closing
import json
import re
import time
import uuid

from .core import _now, connect

PASTE_DRAFT_TTL = 5 * 86400
PASTE_DRAFT_MAX = 5
# V5c (Khanh 17/11): at the cap nothing is deleted silently. The 6th post is parked as
# 'cap_pending:<source>' (not counted, not listed) for CAP_PENDING_TTL while the broker is asked.
CAP_PENDING_PREFIX = "cap_pending:"
CAP_PENDING_TTL = 600
_NOT_PENDING = "source NOT LIKE 'cap_pending:%'"
FORWARD_JOIN_WINDOW = 5
FORWARD_ORIGIN_GAP = 120
# btn14 07/11: a restart held the text of an album 12 s, so it missed the 5 s
# window measured on arrival. When both messages carry Telegram's send time
# the window is measured on that; arrival may then lag up to this long.
FORWARD_ARRIVAL_GRACE = 60
LATE_PHOTO_AUTO_WINDOW = 10 * 60


def _migrate_paste_drafts(conn):
    """Add durable decision fields to paste drafts idempotently."""
    cols = {row["name"] for row in conn.execute(
        "PRAGMA table_info(paste_drafts)")}
    if "duplicate_of" not in cols:
        conn.execute("ALTER TABLE paste_drafts ADD COLUMN duplicate_of TEXT")
    if "forward_origin_key" not in cols:
        conn.execute(
            "ALTER TABLE paste_drafts ADD COLUMN forward_origin_key TEXT")
    if "photo_declined" not in cols:  # PHOTOFIX6 review #5: "Không phải bài này" refusal of a recent attach
        conn.execute("ALTER TABLE paste_drafts ADD COLUMN photo_declined INTEGER")
    if "msgs" not in cols:  # CANXEM2: the bot messages that carry the 5-post-cap question
        conn.execute("ALTER TABLE paste_drafts ADD COLUMN msgs TEXT")
    if "photo_hashes" not in cols:  # DUPHASH 02/12: {file_id: [dhash, phash]} of a held duplicate post
        conn.execute("ALTER TABLE paste_drafts ADD COLUMN photo_hashes TEXT")
    # CANXEM2: a stale draft is nudged once, ever (one row per listing)
    conn.execute("CREATE TABLE IF NOT EXISTS draft_nudges ("
                 "listing_id TEXT PRIMARY KEY, broker_id INTEGER NOT NULL, nudged_at REAL NOT NULL)")


def duplicate_age_days(created_at, now=None):
    """Whole-day age for a duplicate candidate; open buffers are age zero."""
    if created_at is None:
        return 0
    now = _now() if now is None else now
    return int((now - created_at) / 86400)


def _forward_state_valid(state, *, source, origin_ts, now, sent_at=None):
    """Return whether an in-memory forward hint may auto-join this post."""
    if not state or state.get("source") != source:
        return False
    previous_sent = state.get("sent_at")
    if previous_sent is not None and sent_at is not None:
        if sent_at - previous_sent > FORWARD_JOIN_WINDOW:
            return False
        if now - (state.get("at") or 0) > FORWARD_ARRIVAL_GRACE:
            return False
    elif now - (state.get("at") or 0) > FORWARD_JOIN_WINDOW:
        return False
    previous_origin = state.get("origin_ts")
    if (previous_origin is not None and origin_ts is not None
            and abs(origin_ts - previous_origin) > FORWARD_ORIGIN_GAP):
        return False
    return True


def forward_photo_action(state, *, is_album, source, origin_ts, now=None,
                         album_starts_new=False,
                         has_matching_text_draft=False, sent_at=None):
    """Choose the domain action for one loose forwarded photo unit."""
    if now is None:
        from .core import _now
        now = _now()
    if is_album and album_starts_new:
        return "route" if has_matching_text_draft else "start"
    if not _forward_state_valid(
            state, source=source, origin_ts=origin_ts, now=now, sent_at=sent_at):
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


def matching_forward_text_drafts(broker_id, forward_origin_key, now=None):
    """Return this person's live text-only drafts, oldest first."""
    if not forward_origin_key:
        return []
    return [
        row for row in list_paste_drafts(broker_id, now=now)
        if row.get("forward_origin_key") == forward_origin_key
        and (row.get("raw_text") or "").strip()
        and not row.get("photo_file_ids")
    ]


def forward_text_action(state, *, source, origin_ts, now=None, sent_at=None):
    """Choose the domain action for forwarded text."""
    if now is None:
        from .core import _now
        now = _now()
    if (_forward_state_valid(state, source=source, origin_ts=origin_ts, now=now,
                                 sent_at=sent_at)
            and state.get("kind") == "photos"):
        return "complete_photos"
    if (_forward_state_valid(state, source=source, origin_ts=origin_ts, now=now,
                                 sent_at=sent_at)
            and state.get("kind") == "text"):
        return "keep_text_again"
    return "keep_text"


def _migrate_photo_holds(conn):
    """CANXEM 08/11: a photo hold also carries the bot's 'is this photo for
    listing X?' question (suggested listing, chat, caption) and the time the
    broker was told it expired."""
    cols = {row["name"] for row in conn.execute(
        "PRAGMA table_info(paste_photo_holds)")}
    for name, ddl in (("suggested_listing_id", "TEXT"), ("chat_id", "INTEGER"),
                      ("caption", "TEXT"), ("told_at", "REAL"),
                      # PRODFIX K4 19/11: the paged "which post?" buttons, so
                      # "▸" still works after a restart while the photos are held.
                      ("choice_json", "TEXT"),
                      ("forward_source", "TEXT"),
                      # FIX4-4 (L5-E): the 30-minute "which post?" question: where it was asked and when its
                      # buttons go, so a bot restart does not lose the deadline.
                      ("question_chat_id", "INTEGER"), ("question_message_id", "INTEGER"),
                      ("question_due", "REAL"), ("question_stray", "TEXT")):
        if name not in cols:
            conn.execute(
                f"ALTER TABLE paste_photo_holds ADD COLUMN {name} {ddl}")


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
                       reply_to_message_id=None, now=None,
                       forward_origin_key=None, return_dropped_row=False):
    """Store one kept post and return ``(row, False)``.

    At the five-post cap the post is parked as ``cap_pending:<source>`` (``is_cap_pending(row)``) and
    NOTHING is deleted: the caller asks the broker, then ``resolve_cap_pending`` applies the answer."""
    now = time.time() if now is None else now
    draft_id = "pd:" + uuid.uuid4().hex[:16]
    with closing(connect()) as conn:
        conn.execute("DELETE FROM paste_drafts WHERE source LIKE 'cap_pending:%' AND expires_at <= ?", (now,))
        live = conn.execute(
            "SELECT COUNT(*) FROM paste_drafts WHERE broker_id = ? AND expires_at > ? AND " + _NOT_PENDING,
            (broker_id, now)).fetchone()[0]
        parked = live >= PASTE_DRAFT_MAX and not str(source).startswith(CAP_PENDING_PREFIX)
        stored_source = CAP_PENDING_PREFIX + str(source) if parked else source
        ttl = CAP_PENDING_TTL if parked else PASTE_DRAFT_TTL
        conn.execute(
            "INSERT INTO paste_drafts "
            "(id, broker_id, chat_id, raw_text, photo_file_ids, source, "
            "forward_source, forward_origin_key, reply_to_message_id, "
            "created_at, expires_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (draft_id, broker_id, chat_id, raw_text,
             json.dumps(list(photo_file_ids), ensure_ascii=False), stored_source,
             forward_source, forward_origin_key, reply_to_message_id,
             now, now + ttl),
        )
        conn.commit()
    return get_paste_draft(draft_id, now=now), False


def is_cap_pending(row):
    return str((row or {}).get("source") or "").startswith(CAP_PENDING_PREFIX)


def list_cap_pending(broker_id, now=None):
    """Cap questions still waiting for their answer (10 minutes), oldest first."""
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM paste_drafts WHERE broker_id = ? AND expires_at > ? "
            "AND source LIKE 'cap_pending:%' ORDER BY created_at ASC, id ASC", (broker_id, now)).fetchall()
    return [_row(row) for row in rows]


def _cap_msgs(raw):
    try:
        msgs = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return []
    return [m for m in msgs if isinstance(m, dict) and m.get("message_id")]


def record_cap_message(draft_id, chat_id, message_id, text=""):
    """Remember a bot message that asks this cap question, so the other side can take its buttons off."""
    if not (draft_id and message_id):
        return
    with closing(connect()) as conn:
        row = conn.execute("SELECT msgs FROM paste_drafts WHERE id = ?", (draft_id,)).fetchone()
        if row is None:
            return
        msgs = [m for m in _cap_msgs(row["msgs"]) if m.get("message_id") != message_id]
        msgs.append({"chat_id": chat_id, "message_id": message_id, "text": text or ""})
        conn.execute("UPDATE paste_drafts SET msgs = ? WHERE id = ?",
                     (json.dumps(msgs, ensure_ascii=False), draft_id))
        conn.commit()


def cap_labels(row, broker_id, now=None):
    """(label of the parked post, label of the oldest kept post) - the words of the cap question."""
    new = (photo_target_label(row) if (row.get("raw_text") or "").strip() else "") or "ảnh vừa gửi"
    oldest = oldest_kept(broker_id, now=now)
    old = (photo_target_label(oldest) if oldest and (oldest.get("raw_text") or "").strip() else "") \
        or "bài gửi trước đó"
    return new, old


def oldest_kept(broker_id, now=None):
    """The oldest real kept post (what 'bo bai cu nhat' would remove), or None."""
    rows = list_paste_drafts(broker_id, now=now)
    return rows[0] if rows else None


def resolve_cap_pending(broker_id, draft_id, accept, now=None):
    """Answer to the cap question. Accept: drop the oldest kept post and promote the parked one
    (returns ``{"row", "dropped"}``). Refuse: delete only the parked post (``{"row": None, "refused": <row>}``).
    ``None`` when the parked post is gone (expired / already answered)."""
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        pend = conn.execute(
            "SELECT * FROM paste_drafts WHERE id = ? AND broker_id = ? AND expires_at > ? "
            "AND source LIKE 'cap_pending:%'", (draft_id, broker_id, now)).fetchone()
        if pend is None:
            return None
        pend = _row(pend)
        if not accept:
            conn.execute("DELETE FROM paste_drafts WHERE id = ?", (draft_id,))
            conn.commit()
            return {"row": None, "refused": pend, "messages": _cap_msgs(pend.get("msgs"))}
        dropped = None
        live = conn.execute(
            "SELECT * FROM paste_drafts WHERE broker_id = ? AND expires_at > ? AND " + _NOT_PENDING
            + " ORDER BY created_at ASC, rowid ASC", (broker_id, now)).fetchall()
        while len(live) >= PASTE_DRAFT_MAX:
            old = live.pop(0)
            dropped = dropped or _row(old)
            conn.execute("DELETE FROM paste_drafts WHERE id = ?", (old["id"],))
        conn.execute(
            "UPDATE paste_drafts SET source = ?, created_at = ?, expires_at = ? WHERE id = ?",
            (pend["source"][len(CAP_PENDING_PREFIX):], now, now + PASTE_DRAFT_TTL, draft_id))
        conn.commit()
    return {"row": get_paste_draft(draft_id, now=now), "dropped": dropped,
            "messages": _cap_msgs(pend.get("msgs"))}


def list_paste_drafts(broker_id, now=None):
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM paste_drafts WHERE broker_id = ? AND expires_at > ? AND " + _NOT_PENDING
            + " ORDER BY created_at ASC, id ASC", (broker_id, now)).fetchall()
    return [_row(row) for row in rows]


def late_photo_choice_drafts(drafts, waiting_listing):
    """Return text-only drafts created after the persisted waiting listing."""
    if not waiting_listing or waiting_listing.get("created_at") is None:
        return []
    listing_created_at = waiting_listing["created_at"]
    return [row for row in drafts
            if row.get("created_at") is not None
            and row["created_at"] > listing_created_at
            and (row.get("raw_text") or "").strip()
            and row.get("source") != "duplicate_hold"
            and not row.get("photo_file_ids")]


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
    text_rows = [row for row in rows
                 if (row.get("raw_text") or "").strip()
                 and row.get("source") != "duplicate_hold"]
    if len(text_rows) == 1:
        return {"kind": "attach", "row": text_rows[0]}
    if len(text_rows) > 1:
        # Newest first: the post the broker just pasted is the likeliest target.
        newest_first = list(reversed(text_rows))
        newest = newest_first[0]
        now_ts = time.time() if now is None else now
        no_photo = [row for row in text_rows if not row.get("photo_file_ids")]
        # Khanh 20/11 (replaces owner 5/11 here): two or more kept posts still WITHOUT photos -> ask.
        # PHOTOFIX6 (Khanh 29/11, "bài vừa dán thắng"): the newest post still without photos, kept within
        # LATE_PHOTO_AUTO_WINDOW, takes the photo when EVERY other post waiting for a photo is older than the window
        # (an 8-hour-old waiting post is not a rival).  Two waiting posts both inside the window still ask / hold quietly.
        # Review 29/11 #7: the rule looks at the newest post WAITING for a photo, not the newest post of any kind.
        newest = no_photo[-1] if no_photo else newest
        others_stale = all(now_ts - (row.get("created_at") or 0) > LATE_PHOTO_AUTO_WINDOW
                           for row in no_photo if row is not newest)
        if (not newest.get("photo_file_ids") and not newest.get("photo_declined")
                and newest.get("created_at") is not None
                and now_ts - newest["created_at"] <= LATE_PHOTO_AUTO_WINDOW and others_stale):
            # Owner 5/11: a photo soon after a paste belongs to that paste;
            # the broker can still say "Không phải bài này".
            return {"kind": "attach_recent", "row": newest, "rows": newest_first}
        return {"kind": "ask", "rows": newest_first}
    photo_rows = [row for row in rows if row.get("photo_file_ids")]
    if len(photo_rows) == 1:
        return {"kind": "join_photo_first", "row": photo_rows[0]}
    return {"kind": "none"}


def mark_photo_declined(draft_id):
    """The broker said "Không phải bài này" for this post: it never counts as the newest-post-wins target again."""
    with closing(connect()) as conn:
        conn.execute("UPDATE paste_drafts SET photo_declined = 1 WHERE id = ?", (draft_id,))
        conn.commit()


def waiting_photo_posts(broker_id, now=None):
    """PHOTOFIX6: the kept text posts of this broker that still wait for a photo."""
    return [row for row in list_paste_drafts(broker_id, now=now)
            if (row.get("raw_text") or "").strip() and not row.get("photo_file_ids")
            and row.get("source") != "duplicate_hold"]


def photo_target_label(target):
    """Return a named listing/draft label for Telegram photo choices."""
    from .listing_rules import listing_display_name
    from core.utils import fmt_price
    if target.get("parsed") is not None:
        parsed = target.get("parsed") or {}
    else:
        from intake import parser as listing_parser
        parsed = (listing_parser.parse_listing(
            target.get("raw_text") or "").get("fields") or {})
    name = listing_display_name(parsed)
    price = parsed.get("price_vnd")
    return " · ".join(x for x in (name, fmt_price(price) if price else "") if x)


def photo_choice_targets(rows):
    """Label kept posts for a photo choice; equal labels get their paste time."""
    from .vntime import fmt
    # 20/11: bai dan gan nhat dung dau (moi -> cu); hoa thi giu thu tu vao.
    rows = [row for _, row in sorted(
        enumerate(rows), key=lambda p: (p[1].get("created_at") or 0, p[0]),
        reverse=True)]
    base = [photo_target_label(row) for row in rows]
    labels = list(base)
    for pattern in ("%H:%M", "%H:%M:%S"):
        repeated = {label for label in labels if labels.count(label) > 1}
        if not repeated:
            break
        labels = [
            " · ".join(x for x in (name, "dán " + fmt(row["created_at"], pattern)) if x)
            if label in repeated and row.get("created_at") is not None else label
            for row, name, label in zip(rows, base, labels)]
    return [{"kind": "draft", "id": row["id"], "label": label}
            for row, label in zip(rows, labels)]


def summary_photo_targets(current_listing, queued_listings, drafts):
    """Build eligible named targets for a captionless summary-time photo."""
    targets, stamps = [], []
    if current_listing:
        targets.append({"kind": "listing", "id": current_listing["id"],
                        "label": photo_target_label(current_listing)})
        stamps.append(current_listing.get("created_at") or 0)
    seen = {item["id"] for item in targets}
    for listing in queued_listings or []:
        if listing and listing.get("id") not in seen:
            targets.append({"kind": "listing", "id": listing["id"],
                            "label": photo_target_label(listing)})
            stamps.append(listing.get("created_at") or 0)
            seen.add(listing["id"])
    eligible = [row for row in drafts or []
                if row.get("source") != "duplicate_hold"
                and (row.get("raw_text") or "").strip()
                and not row.get("photo_file_ids")]
    by_id = {row["id"]: row.get("created_at") or 0 for row in eligible}
    for target in photo_choice_targets(eligible):  # da moi -> cu
        targets.append(target)
        stamps.append(by_id.get(target["id"], 0))
    # 20/11: moi nhat dung dau; hoa thi giu thu tu hien co (sort on dinh).
    order = sorted(range(len(targets)), key=lambda i: -stamps[i])
    return [targets[i] for i in order]


def hold_photos_for_choice(broker_id, photo_file_ids, now=None, forward_source=None):
    """Persist album photos until the broker selects a kept text post."""
    now = time.time() if now is None else now
    hold_id = "ph:" + uuid.uuid4().hex[:16]
    with closing(connect()) as conn:
        conn.execute(
            "INSERT INTO paste_photo_holds "
            "(id, broker_id, photo_file_ids, created_at, expires_at, forward_source)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (hold_id, broker_id, json.dumps(list(photo_file_ids), ensure_ascii=False),
             now, now + PASTE_DRAFT_TTL, forward_source))
        conn.commit()
    return hold_id


def save_hold_choice(hold_id, choice):
    """PRODFIX K4: keep the paged photo-choice buttons beside the held photos."""
    with closing(connect()) as conn:
        conn.execute(
            "UPDATE paste_photo_holds SET choice_json = ? WHERE id = ?",
            (json.dumps(choice, ensure_ascii=False), str(hold_id)))
        conn.commit()


def hold_choice(broker_id, hold_id, now=None):
    """The saved photo-choice buttons of a live hold owned by ``broker_id``."""
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT choice_json FROM paste_photo_holds "
            "WHERE id = ? AND broker_id = ? AND expires_at > ?",
            (hold_id, broker_id, now)).fetchone()
    if not row or not row["choice_json"]:
        return None
    try:
        return json.loads(row["choice_json"])
    except (TypeError, ValueError):
        return None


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


def photo_hold_expired(broker_id, hold_id, now=None):
    """True only when the hold row is still in the table but past its expiry (not yet swept). A hold taken by
    a button, or already swept, has no row: those cannot be told apart from here."""
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT expires_at FROM paste_photo_holds WHERE id = ? AND broker_id = ?",
            (hold_id, broker_id)).fetchone()
    return bool(row and row["expires_at"] <= now)


def peek_held_photos(broker_id, hold_id, now=None):
    """Read an unexpired broker-owned photo hold without consuming it."""
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT photo_file_ids FROM paste_photo_holds "
            "WHERE id = ? AND broker_id = ? AND expires_at > ?",
            (hold_id, broker_id, now)).fetchone()
    if not row:
        return None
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


def photo_first_text_route(broker_id, now=None):
    """Choose whether a sole photo-first draft auto-attaches or needs consent."""
    row = route_text(broker_id, now=now)
    if not row:
        return {"kind": "none"}
    now_ts = time.time() if now is None else now
    age = now_ts - (row.get("created_at") or 0)
    return {"kind": "attach" if age <= LATE_PHOTO_AUTO_WINDOW else "ask",
            "row": row}


def photo_belongs_to_refusal(refused_at, now, caption):
    """Return whether a captionless photo belongs to a just-refused text."""
    if refused_at is None or (caption or "").strip():
        return False
    age = now - refused_at
    return 0 <= age <= 15


def refusal_opens_photo_window(text, reason):
    """Return whether this refusal kind owns subsequent captionless photos."""
    from intake import parser as listing_parser

    if reason in (
        listing_parser.SALE_REASON,
        "là nội dung xe máy",
        "là nhu cầu tìm thuê nhà",
    ):
        return True
    folded = listing_parser._strip_accents(str(text or "")).lower()
    return bool(re.search(
        r"\b(?:xe\s+(?:may|so|ga)|o\s*to|oto|motor)\b", folded))


def should_keep_buffer(texts, photos, *, guided=False, processing_failed=False):
    """Return whether an incomplete manual collection belongs in the store."""
    raw = "\n".join(text for text in (texts or []) if text)
    if processing_failed:
        return not guided and bool(raw.strip() or list(photos or []))
    return not guided and bool(raw.strip()) != bool(list(photos or []))


def buffer_ready(texts, photos, *, guided=False):
    """Return whether a manual buffer has both sides needed for processing."""
    raw = "\n".join(text for text in (texts or []) if text)
    return not guided and bool(raw.strip()) and bool(list(photos or []))


def should_keep_text_buffer_before_next_text(texts, photos, *, guided=False):
    """Return whether a text-only buffer must be kept before new text starts."""
    return should_keep_buffer(texts, photos, guided=guided) and not photos


def intake_route(text, *, photo_context=False):
    """Choose the intake action without exposing verdict display text as logic."""
    from intake import parser as listing_parser
    from . import listing_rules
    kind, reason = listing_parser.intake_verdict(
        text, photo_context=photo_context)
    if kind == "renter_request":
        return "renter_request", reason
    if kind == "not_rental" and (
            listing_rules.post_is_full_post(text)
            or reason == listing_parser.SALE_REASON):
        return "not_rental", reason
    if kind == "listing" and listing_rules.post_is_full_post(text):
        return "new_post", reason
    return "correction", reason


def next_post_action(texts, photos, new_text, *, guided=False,
                     photo_context=False, album_receipt_reply=False):
    """Choose whether new text joins an open basket or starts another intake."""
    if album_receipt_reply and not guided and buffer_ready(
            texts, photos, guided=guided):
        return "join", ""
    caption_can_split_text = (photo_context and not guided
                              and bool("\n".join(texts or []).strip()))
    if (not buffer_ready(texts, photos, guided=guided)
            and not caption_can_split_text):
        return "join", ""
    action, reason = intake_route(new_text, photo_context=photo_context)
    return ("join", reason) if action == "correction" else (action, reason)


def _normal_intake_text(text):
    """Canonical text used only for the ten-minute bot intake window."""
    return " ".join((text or "").casefold().split())


def _stored_photo_ids(value):
    if isinstance(value, list):
        return value
    try:
        return json.loads(value or "[]")
    except (TypeError, ValueError):
        return []


def recent_same_intake(broker_id, text, photo_file_ids=(), *, now=None):
    """Return the same broker content seen during the last ten minutes.

    Text is deliberately compared independently of photo ids.  ``kind`` is
    ``same`` when both text and photos match, otherwise ``different_photos``.
    Web duplicate handling is intentionally not routed through this helper.
    """
    from .core import _now

    wanted = _normal_intake_text(text)
    if not wanted:
        return None
    now = _now() if now is None else now
    cutoff = now - 600
    current_photos = list(photo_file_ids or [])
    with closing(connect()) as conn:
        listings = conn.execute(
            "SELECT id, raw_text, photo_file_ids, created_at FROM tg_listings "
            "WHERE broker_id = ? AND created_at >= ? AND status != 'deleted' "
            "ORDER BY created_at DESC",
            (broker_id, cutoff)).fetchall()
        drafts = conn.execute(
            "SELECT id, raw_text, photo_file_ids, created_at FROM paste_drafts "
            "WHERE broker_id = ? AND created_at >= ? AND expires_at > ? "
            "AND source != 'duplicate_hold' AND " + _NOT_PENDING + " "
            "ORDER BY created_at DESC",
            (broker_id, cutoff, now)).fetchall()
    for record_kind, row in [
            *(("listing", row) for row in listings),
            *(("paste_draft", row) for row in drafts)]:
        if _normal_intake_text(row["raw_text"]) != wanted:
            continue
        old_photos = _stored_photo_ids(row["photo_file_ids"])
        return {
            "kind": ("same" if old_photos == current_photos
                     else "different_photos"),
            "id": row["id"],
            "raw_text": row["raw_text"],
            "photo_file_ids": old_photos,
            "created_at": row["created_at"],
            "record_kind": record_kind,
        }
    return None


def _is_home_statement(text):
    from moderation import broker_offtopic      # SEC-R20 3.3: a line about the home joins the open basket, no fix question
    return broker_offtopic.is_home_statement(text)


def _photos_uncoded(listing):
    """The listing has photos but none has a hash yet (stored later by the photo store)."""
    if listing.get("photo_hashes") or listing.get("photo_phashes"):
        return False
    return bool(listing.get("photo_file_ids") or listing.get("photos"))


def route_intake(text, broker_id, context=None, forwarded=False,
                 has_photos=False):
    """Choose exactly one domain action for a broker-listing intake unit.

    ``context`` contains facts assembled by the UI layer; this function owns
    the ordering between verdict, repeat, search, full-post and open-flow
    handling.  It intentionally returns action data, never Telegram objects.
    """
    from intake import parser as listing_parser
    from . import listing_rules

    context = context or {}
    text = text or ""
    raw_kind, raw_reason = listing_parser.intake_verdict(text)
    action, reason = intake_route(text, photo_context=bool(has_photos))
    is_new_full_post = (action == "new_post" or (
        raw_kind == "listing" and listing_rules.post_is_full_post(text)))
    if (not is_new_full_post and context.get("pending_listing") and raw_kind == "listing"
            and not context.get("field_answer") and listing_rules.pending_card_new_post(text)):
        is_new_full_post = True

    if ((context.get("field_name") == "available_from"
         or context.get("pending_listing"))
            and listing_rules.occupied_until_date(text)
            and not is_new_full_post):
        return "context", raw_reason

    # Explicit natural-language queries keep search ownership even when the
    # broad renter-request classifier also recognizes words such as "tìm".
    if (context.get("allow_search")
            and listing_rules.search_step_applies(text, raw_kind)):
        return "search", raw_reason

    # Sale and renter posts always escape listing-edit flows.  A guided flow
    # accepts other prose as an answer, including long prose the parser cannot
    # read, but these two post types still leave it.
    if raw_kind == "renter_request" or action == "renter_request":
        return "renter_request", raw_reason
    if raw_reason == listing_parser.SALE_REASON:
        return "refuse", raw_reason
    if context.get("guided") and not (
            raw_kind == "listing" and listing_rules.post_is_full_post(text)):
        if has_photos and not context.get("guided_photo_step") and text.strip():
            return "new_post", raw_reason
        return "context", raw_reason
    if (context.get("highlights_stage") and len(text) >= 40
            and raw_kind == "not_rental"):
        parsed_fields = listing_parser.parse_listing(text).get("fields") or {}
        if parsed_fields.get("primary_phone") or parsed_fields.get("price_vnd"):
            return "fixask", raw_reason

    if (context.get("pending_listing") and len(text) >= 120
            and raw_kind == "not_rental"):
        return "fixask", raw_reason

    if raw_kind == "not_rental" and listing_rules.post_is_full_post(text):
        return "refuse", raw_reason

    duplicate = None
    wanted = _normal_intake_text(text)
    current_photos = list(context.get("photo_file_ids") or [])
    for existing in context.get("existing_units") or ():
        if _normal_intake_text(existing.get("text")) != wanted:
            continue
        old_photos = list(existing.get("photos") or [])
        duplicate = {
            "kind": ("same" if (existing.get("same_unit")
                                  or old_photos == current_photos)
                     else "different_photos"),
            "id": existing.get("id"),
            "raw_text": existing.get("text") or "",
            "photo_file_ids": old_photos,
            "created_at": existing.get("created_at"),
        }
        break
    if duplicate is None:
        duplicate = recent_same_intake(
            broker_id, text, current_photos)
    if duplicate:
        if duplicate["kind"] == "same":
            return "repeat", duplicate
        if duplicate["kind"] == "different_photos" and is_new_full_post:
            # REFWD-10P: the same post re-sent inside the 10-minute window
            # with other file ids is a re-forward of a posted listing, hand
            # or forwarded alike.  Photos are compared by hash, never by id.
            if not has_photos or context.get("photo_hashes"):
                import db as db_module
                same = db_module.find_same_post(
                    broker_id, raw_text=text,
                    photo_hashes=context.get("photo_hashes") or ())
                if same:
                    open_hold = db_module.listing_dupupdate.find_open_same_post_hold(
                        broker_id, same["id"])
                    if open_hold:
                        return "same_post_waiting", {**same, "hold": open_hold}
                    return "same_post", same
        return "duplicate_ask", duplicate

    if (is_new_full_post and not context.get("basket_open")
            and not context.get("pending_listing")):
        import db as db_module
        from .listings import find_duplicate_listing
        # DUPEXP 21/11: the same post sent again is recognised for hand-pasted posts too
        # (before, only forwards were checked, so a paste after the 10-minute window made a second
        # home).  A captioned photo post is checked only after its hashes are ready;
        # otherwise an unknown new picture would look like the empty subset.
        if not has_photos or context.get("photo_hashes"):
            same = db_module.find_same_post(
                broker_id, raw_text=text,
                photo_hashes=context.get("photo_hashes") or ())
            if same is None and context.get("photo_hashes"):
                # The old home's photos have no codes yet (the receipt-time storage has not
                # landed): identical text and unit is all there is to compare, still the same post.
                pending = db_module.find_same_post(broker_id, raw_text=text)
                if pending and _photos_uncoded(pending):
                    same = pending
            if same:
                open_hold = db_module.listing_dupupdate.find_open_same_post_hold(
                    broker_id, same["id"])
                if open_hold:
                    return "same_post_waiting", {**same, "hold": open_hold}
                return "same_post", same
        # NOPHOTODUP 16/12 (Khanh): a post with NO photo yet (hand-pasted, group) is judged by the same field
        # rule as a forward, so a text-only repost with another photo later is still asked, never merged.
        # Posts with photos keep the photo tier (already asked at the photo step); the Zalo/WA bridge keeps
        # WAFIX4 (only the exact same post is asked).
        if forwarded or (not has_photos and not context.get("skip_field_dup")):
            parsed = listing_parser.stated_fields(listing_parser.parse_listing(text))
            duplicate = find_duplicate_listing(
                broker_id, parsed=parsed, raw_text=text,
                photo_hashes=context.get("photo_hashes") or ())
            if duplicate:
                return "duplicate_ask", duplicate

    # A missing-field prompt can coexist with the listing summary.  When the
    # broker names a different listing field (for example "giá 13tr" while
    # area is being asked), that is a correction to the pending listing, not
    # a malformed answer to the prompt.
    field_name = context.get("field_name")
    if (context.get("pending_listing") and context.get("field_answer")
            and field_name and len(text.strip()) < 40):
        parsed_fields = listing_parser.stated_fields(listing_parser.parse_listing(text))
        if parsed_fields and field_name not in parsed_fields:
            return "pending_correction", raw_reason

    pending_fix = (context.get("pending_listing")
                   or context.get("basket_open"))
    if (not context.get("field_answer") and pending_fix
            and len(text) >= 40 and raw_kind == "not_rental"
            and not (context.get("basket_open") and not context.get("pending_listing")
                     and _is_home_statement(text))):
        return "fixask", raw_reason

    # A live photo-only basket owns ordinary short text or captions as the
    # same intake unit.  Keep this after the long-not-rental correction
    # question: S05 must not turn prose the parser cannot read into a listing
    # merely because a photo is waiting.
    if (context.get("basket_mode") == "photo"
            and not context.get("guided")):
        return "context", raw_reason

    # A reply to the receipt for a still-open own album supplies the full
    # caption for that album.  The receipt exists before any summary card.
    if (context.get("album_receipt_reply")
            and context.get("basket_mode") == "full"):
        return "context", raw_reason

    if is_new_full_post:
        return "new_post", raw_reason

    if context.get("basket_mode") == "full":
        basket_action, basket_reason = next_post_action(
            context.get("basket_texts"), context.get("basket_photos"), text,
            guided=False, photo_context=bool(has_photos),
            album_receipt_reply=context.get("album_receipt_reply", False))
        if basket_action == "join":
            return "context", basket_reason
        return basket_action, basket_reason

    if (context.get("persisted_photo_waiting")
            and (raw_kind != "not_rental" or len(text) < 40)):
        return "context", raw_reason

    if context.get("accept_context"):
        return "context", raw_reason
    if has_photos and text.strip():
        # A caption alone does not make the photo unit a complete post.  Let
        # the open photo collector retain incomplete listing-like captions;
        # full posts were returned above, while sale/renter/refusal outcomes
        # were handled before duplicate and context routing.
        return "context", raw_reason
    if raw_kind == "not_rental":
        return "refuse", raw_reason
    return "context", reason


def keep_buffer(broker_id, chat_id, texts, photos, forward_source=None,
                reply_to_message_id=None, now=None, guided=False,
                forward_origin_key=None, return_dropped_row=False,
                processing_failed=False):
    """Keep an incomplete collection and apply the live five-post cap."""
    raw = "\n".join(text for text in (texts or []) if text)
    photos = list(photos or [])
    if not should_keep_buffer(
            texts, photos, guided=guided,
            processing_failed=processing_failed):
        return None, False
    return create_paste_draft(
        broker_id, chat_id, raw, photos,
        source="forward" if forward_source else ("photo" if photos and not raw else "text"),
        forward_source=forward_source,
        forward_origin_key=forward_origin_key,
        reply_to_message_id=reply_to_message_id,
        now=now, return_dropped_row=return_dropped_row)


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


def remove_photo_from_drafts(broker_id, file_id, now=None):
    """DEBTPHOTO: take one photo back out of this broker's kept drafts (it was a bill). Returns the drafts touched."""
    touched = 0
    for row in list_paste_drafts(broker_id, now=now):
        photos = list(row.get("photo_file_ids") or [])
        if file_id not in photos:
            continue
        photos = [p for p in photos if p != file_id]
        with closing(connect()) as conn:
            conn.execute("UPDATE paste_drafts SET photo_file_ids = ? WHERE id = ? AND broker_id = ?",
                         (json.dumps(photos, ensure_ascii=False), row["id"], broker_id))
            conn.commit()
        touched += 1
    return touched


def remove_photo_from_holds(broker_id, file_id, now=None):
    """BILLBTN2: take one photo out of this broker's "which post?" holds (it was a bill); an emptied hold is deleted."""
    touched = 0
    for row in list_photo_holds(broker_id, now=now):
        photos = list(row.get("photo_file_ids") or [])
        if file_id not in photos:
            continue
        photos = [p for p in photos if p != file_id]
        with closing(connect()) as conn:
            if photos:
                conn.execute("UPDATE paste_photo_holds SET photo_file_ids = ? WHERE id = ? AND broker_id = ?",
                             (json.dumps(photos, ensure_ascii=False), row["id"], broker_id))
            else:
                conn.execute("DELETE FROM paste_photo_holds WHERE id = ? AND broker_id = ?", (row["id"], broker_id))
            conn.commit()
        touched += 1
    return touched


def paste_draft_photo_hashes(row):
    """{file_id: (dhash, phash)} stored on a paste draft (DUPHASH), {} when none."""
    try:
        raw = json.loads((row or {}).get("photo_hashes") or "{}")
    except (TypeError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    return {str(k): tuple(v for v in (vals if isinstance(vals, (list, tuple)) else [vals]) if v)
            for k, vals in raw.items() if vals}


def add_paste_draft_photo_hashes(broker_id, draft_id, hashes):
    """DUPHASH 02/12: remember the photo hashes the bot already computed for a held post, so
    the duplicate question counts photos the old home has as "đã có" instead of "ảnh mới"."""
    hashes = {str(k): [v for v in (vals or ()) if v] for k, vals in (hashes or {}).items()}
    hashes = {k: v for k, v in hashes.items() if v}
    if not hashes:
        return False
    with closing(connect()) as conn:
        row = conn.execute("SELECT photo_hashes FROM paste_drafts WHERE id = ? AND broker_id = ?",
                           (draft_id, broker_id)).fetchone()
        if row is None:
            return False
        merged = {k: list(v) for k, v in paste_draft_photo_hashes(dict(row)).items()}
        merged.update(hashes)
        conn.execute("UPDATE paste_drafts SET photo_hashes = ? WHERE id = ? AND broker_id = ?",
                     (json.dumps(merged), draft_id, broker_id))
        conn.commit()
    return True


def set_paste_draft_duplicate_of(broker_id, draft_id, duplicate_of):
    """Persist the broker's duplicate decision on an owned draft."""
    with closing(connect()) as conn:
        cur = conn.execute(
            "UPDATE paste_drafts SET duplicate_of = ?, "
            "source = CASE WHEN source = 'duplicate_hold' THEN 'text' ELSE source END "
            "WHERE id = ? AND broker_id = ?",
            (duplicate_of, draft_id, broker_id))
        conn.commit()
    if not cur.rowcount:
        return None
    return get_paste_draft(draft_id, broker_id=broker_id)


def expired_for_digest(broker_id, now=None):
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM paste_drafts WHERE broker_id = ? AND expires_at <= ? AND " + _NOT_PENDING
            + " ORDER BY expires_at ASC, id ASC", (broker_id, now)).fetchall()
    return [_row(row) for row in rows]


# ---------------------------------------------------------------- FLOWFIX-D F18 (Khanh 29/11)
# A kept text post without a photo lives 5 days.  The broker gets ONE own message on day 4 (not tied to
# notify_digest) and, when it expires, ONE sentence with a short summary of each post BEFORE it is deleted.
PASTE_REMIND_BEFORE_S = 86400
EXPIRY_SOON_VI = ("Các tin dưới đây chưa có ảnh và sẽ hết hạn trong vòng 24 giờ:\n{lines}\n"
                  "{Pn} có thể gửi thêm ảnh cho em hoặc mở mục Cần xem trong ứng dụng để hoàn tất.")
EXPIRED_VI = ("Các tin dưới đây đã được xóa vì chưa được bổ sung ảnh sau 5 ngày:\n{lines}\n"
              "Nếu vẫn muốn đăng, {pn} vui lòng gửi lại tin kèm ảnh nhé.")


def _ensure_expiry_notice(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS paste_expiry_notice (draft_id TEXT NOT NULL, kind TEXT NOT NULL,"
                 " told_at REAL NOT NULL, PRIMARY KEY (draft_id, kind))")


def _text_only(row):
    return bool((row.get("raw_text") or "").strip()) and not row.get("photo_file_ids")


def post_summary(row, limit=60):
    """One line of the post for the broker: its first words, no line breaks."""
    text = " ".join((row.get("raw_text") or "").split())
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def expiry_window_open(hours, now=None):
    """True when the Vietnam-time hour is inside [hours[0], hours[1]) (own messages never at night)."""
    from db import vntime
    now = time.time() if now is None else now
    return hours[0] <= vntime.from_ts(now).hour < hours[1]


def expiry_notice_candidates(now=None):
    """{"soon": [rows], "expired": [rows]} of text-only kept posts across brokers: "soon" = expires within
    PASTE_REMIND_BEFORE_S and not yet told; "expired" = past expiry (still stored, so the broker can be told)."""
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        _ensure_expiry_notice(conn)
        rows = [_row(r) for r in conn.execute(
            "SELECT * FROM paste_drafts WHERE expires_at <= ? AND " + _NOT_PENDING
            + " ORDER BY expires_at ASC, id ASC", (now + PASTE_REMIND_BEFORE_S,)).fetchall()]
        told = {r["draft_id"] for r in conn.execute(
            "SELECT draft_id FROM paste_expiry_notice WHERE kind = 'soon'").fetchall()}
    rows = [r for r in rows if _text_only(r)]
    return {"soon": [r for r in rows if r["expires_at"] > now and r["id"] not in told],
            "expired": [r for r in rows if r["expires_at"] <= now]}


def mark_expiry_soon_told(draft_ids, now=None):
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        _ensure_expiry_notice(conn)
        conn.executemany("INSERT OR IGNORE INTO paste_expiry_notice (draft_id, kind, told_at) VALUES (?, 'soon', ?)",
                         [(d, now) for d in draft_ids])
        conn.commit()


def expiry_text(kind, pronoun, rows, show=3):
    """The Vietnamese sentence for a day-4 reminder (kind "soon") or an expiry notice ("expired")."""
    lines = ["• «%s»" % post_summary(r) for r in rows[:show]]
    if len(rows) > show:
        lines.append("• Và %d tin khác" % (len(rows) - show))
    template = EXPIRY_SOON_VI if kind == "soon" else EXPIRED_VI
    return template.format(lines="\n".join(lines), Pn=pronoun.capitalize(), pn=pronoun)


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


# ---------------------------------------------------------------- CANXEM 08/11
# Claim = one conditional DELETE and a rowcount check: whoever deletes the row
# owns the effect, the other surface (bot button or mini app) sees "gone".

def claim_paste_draft(broker_id, draft_id, now=None):
    """Delete an unexpired owned kept post and return it, or None."""
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT * FROM paste_drafts WHERE id = ? AND broker_id = ? "
            "AND expires_at > ?", (draft_id, broker_id, now)).fetchone()
        if row is None:
            return None
        cur = conn.execute(
            "DELETE FROM paste_drafts WHERE id = ? AND broker_id = ? "
            "AND expires_at > ?", (draft_id, broker_id, now))
        conn.commit()
        if cur.rowcount != 1:
            return None
    return _row(row)


def restore_paste_draft(row):
    """Put back a claimed kept post whose effect failed (same id and times)."""
    if not row:
        return
    with closing(connect()) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO paste_drafts "
            "(id, broker_id, chat_id, raw_text, photo_file_ids, source, "
            "forward_source, forward_origin_key, reply_to_message_id, "
            "duplicate_of, created_at, expires_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (row["id"], row["broker_id"], row["chat_id"], row.get("raw_text") or "",
             json.dumps(list(row.get("photo_file_ids") or []), ensure_ascii=False),
             row.get("source") or "text", row.get("forward_source"),
             row.get("forward_origin_key"), row.get("reply_to_message_id"),
             row.get("duplicate_of"), row["created_at"], row["expires_at"]))
        conn.commit()


def _photo_hold_row(row):
    if row is None:
        return None
    item = dict(row)
    try:
        item["photo_file_ids"] = json.loads(item.get("photo_file_ids") or "[]")
    except (TypeError, ValueError):
        item["photo_file_ids"] = []
    return item


def list_photo_holds(broker_id, now=None):
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM paste_photo_holds WHERE broker_id = ? "
            "AND expires_at > ? ORDER BY created_at DESC, id ASC",
            (broker_id, now)).fetchall()
    return [_photo_hold_row(row) for row in rows]


def get_photo_hold(broker_id, hold_id, now=None):
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT * FROM paste_photo_holds WHERE id = ? AND broker_id = ? "
            "AND expires_at > ?", (hold_id, broker_id, now)).fetchone()
    return _photo_hold_row(row)


def set_photo_question_due(broker_id, hold_id, chat_id, message_id, wait_s, stray_listing_id=None):
    """FIX4-4: remember the question message of an owned hold and that its buttons come off ``wait_s`` seconds from
    now (the clock is read here, in the core layer). True when stored."""
    due = time.time() + wait_s
    with closing(connect()) as conn:
        cur = conn.execute(
            "UPDATE paste_photo_holds SET question_chat_id = ?, question_message_id = ?, question_due = ?,"
            " question_stray = ? WHERE id = ? AND broker_id = ?",
            (chat_id, message_id, float(due), None if stray_listing_id is None else str(stray_listing_id),
             hold_id, broker_id))
        conn.commit()
        return cur.rowcount == 1


def clear_photo_question_due(broker_id, hold_id):
    """FIX4-4: the question was answered or its buttons are off. True when a deadline was cleared."""
    with closing(connect()) as conn:
        cur = conn.execute(
            "UPDATE paste_photo_holds SET question_due = NULL WHERE id = ? AND broker_id = ?"
            " AND question_due IS NOT NULL", (hold_id, broker_id))
        conn.commit()
        return cur.rowcount == 1


def list_photo_questions_due(now=None):
    """FIX4-4: every live hold whose question still has a deadline, oldest deadline first (read at start-up).
    Each row carries ``question_left``: seconds to the deadline (<= 0 = already past)."""
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM paste_photo_holds WHERE question_due IS NOT NULL AND question_message_id IS NOT NULL"
            " AND expires_at > ? ORDER BY question_due ASC", (now,)).fetchall()
    out = [_photo_hold_row(row) for row in rows]
    for item in out:
        item["question_left"] = item["question_due"] - now
    return out


def claim_photo_hold(broker_id, hold_id, now=None):
    """Delete an unexpired owned photo hold and return it, or None."""
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT * FROM paste_photo_holds WHERE id = ? AND broker_id = ? "
            "AND expires_at > ?", (hold_id, broker_id, now)).fetchone()
        if row is None:
            return None
        cur = conn.execute(
            "DELETE FROM paste_photo_holds WHERE id = ? AND broker_id = ? "
            "AND expires_at > ?", (hold_id, broker_id, now))
        conn.commit()
        if cur.rowcount != 1:
            return None
    return _photo_hold_row(row)


def restore_photo_hold(row, photo_file_ids=None):
    """Put back a claimed photo hold (optionally with only the photos left)."""
    if not row:
        return
    photos = row.get("photo_file_ids") if photo_file_ids is None else photo_file_ids
    with closing(connect()) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO paste_photo_holds "
            "(id, broker_id, photo_file_ids, created_at, expires_at, "
            "suggested_listing_id, chat_id, caption, told_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (row["id"], row["broker_id"],
             json.dumps(list(photos or []), ensure_ascii=False),
             row["created_at"], row["expires_at"], row.get("suggested_listing_id"),
             row.get("chat_id"), row.get("caption"), row.get("told_at")))
        conn.commit()


def stray_hold_for_listing(broker_id, listing_id, now=None):
    """The open 'is this photo for listing X?' hold of this broker, or None."""
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT * FROM paste_photo_holds WHERE broker_id = ? "
            "AND suggested_listing_id = ? AND expires_at > ? "
            "ORDER BY created_at DESC LIMIT 1",
            (broker_id, listing_id, now)).fetchone()
    return _photo_hold_row(row)


def latest_stray_hold(broker_id, now=None):
    """The newest open stray question (callbacks without a listing id)."""
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT * FROM paste_photo_holds WHERE broker_id = ? "
            "AND suggested_listing_id IS NOT NULL AND expires_at > ? "
            "ORDER BY created_at DESC LIMIT 1", (broker_id, now)).fetchone()
    return _photo_hold_row(row)


def fresh_stray_hold(broker_id, max_age, now=None):
    """PHOTOFIX7 A(2): the newest open stray question with photos, asked at most ``max_age`` seconds ago, else None.
    An older one (kept 5 days for Cần xem) never takes a new post's text."""
    now = time.time() if now is None else now
    hold = latest_stray_hold(broker_id, now=now)
    if not hold or not hold.get("photo_file_ids"):
        return None
    if now - float(hold.get("created_at") or 0) > max_age:
        return None
    return hold


def store_stray_photos(broker_id, listing_id, photo_file_ids, *, caption="",
                       chat_id=None, now=None, forward_source=""):
    """Append to this listing's open question or open a new one.

    Returns ``(hold_row, created)``. The hold lives 5 days like every kept item.
    forward_source (NOCROSSJOIN, WAFIX4): 'Zalo'/'WhatsApp' when the photos came over that bridge, '' when
    typed on Telegram; a question of another channel is never appended to.
    """
    now = time.time() if now is None else now
    photo_file_ids = list(photo_file_ids or [])
    existing = stray_hold_for_listing(broker_id, listing_id, now=now)
    if existing and (existing.get("forward_source") or "") != (forward_source or ""):
        existing = None
    if existing:
        photos = list(existing["photo_file_ids"]) + photo_file_ids
        merged = existing.get("caption") or ""
        if caption:
            merged = f"{merged}\n{caption}" if merged else caption
        with closing(connect()) as conn:
            conn.execute(
                "UPDATE paste_photo_holds SET photo_file_ids = ?, caption = ? "
                "WHERE id = ? AND broker_id = ?",
                (json.dumps(photos, ensure_ascii=False), merged,
                 existing["id"], broker_id))
            conn.commit()
        return get_photo_hold(broker_id, existing["id"], now=now), False
    hold_id = "ph:" + uuid.uuid4().hex[:16]
    with closing(connect()) as conn:
        conn.execute(
            "INSERT INTO paste_photo_holds (id, broker_id, photo_file_ids, "
            "created_at, expires_at, suggested_listing_id, chat_id, caption, forward_source) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (hold_id, broker_id, json.dumps(photo_file_ids, ensure_ascii=False),
             now, now + PASTE_DRAFT_TTL, listing_id, chat_id, caption or "", forward_source or ""))
        conn.commit()
    return get_photo_hold(broker_id, hold_id, now=now), True


def add_photos_to_stray(broker_id, listing_id, photo_file_ids, now=None):
    """Late album members for a stray question; None when it is gone."""
    hold = stray_hold_for_listing(broker_id, listing_id, now=now)
    if not hold:
        return None
    return add_photos_to_hold(broker_id, hold["id"], photo_file_ids, now=now)


def expire_photo_holds(now=None):
    """Delete expired photo holds once and return them (the broker is told)."""
    now = time.time() if now is None else now
    out = []
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM paste_photo_holds WHERE expires_at <= ?", (now,)).fetchall()
        for row in rows:
            cur = conn.execute(
                "DELETE FROM paste_photo_holds WHERE id = ? AND expires_at <= ?",
                (row["id"], now))
            if cur.rowcount == 1:
                out.append(_photo_hold_row(row))
        conn.commit()
    return out
