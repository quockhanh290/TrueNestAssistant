"""Duplicate-listing update and durable held-decision rules."""
from contextlib import closing
import json
import time
import uuid

from media.listing_photos import add_entry, list_entries
from media.photo_rules import MAX_PHOTOS

from .core import connect
from .listings import _hamming_hex


def _migrate_duplicate_holds(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS listing_duplicate_holds ("
        "token TEXT PRIMARY KEY, broker_id INTEGER NOT NULL, draft_id TEXT NOT NULL, "
        "held_kind TEXT NOT NULL, old_ids TEXT NOT NULL DEFAULT '[]', "
        "status TEXT NOT NULL DEFAULT 'open', reminded INTEGER NOT NULL DEFAULT 0, "
        "chat_id INTEGER, question_kind TEXT NOT NULL DEFAULT 'duplicate', "
        "created_at REAL NOT NULL, updated_at REAL NOT NULL)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_duplicate_holds_broker_status "
        "ON listing_duplicate_holds(broker_id, status, created_at)"
    )
    # FIXPACK (c2): the bot messages that carry this question (first question, 10-minute
    # reminder, after-save notice) so they can lose their buttons when the question closes.
    # ALTER is guarded, so old databases migrate in place and old rows stay valid (NULL).
    have = {r[1] for r in conn.execute("PRAGMA table_info(listing_duplicate_holds)").fetchall()}
    if "message_id" not in have:
        conn.execute("ALTER TABLE listing_duplicate_holds ADD COLUMN message_id INTEGER")
    if "msgs" not in have:
        conn.execute("ALTER TABLE listing_duplicate_holds ADD COLUMN msgs TEXT")
    if "question_kind" not in have:
        conn.execute("ALTER TABLE listing_duplicate_holds ADD COLUMN question_kind TEXT NOT NULL DEFAULT 'duplicate'")


def _hold_row(row):
    if not row:
        return None
    value = dict(row)
    try:
        value["old_ids"] = json.loads(value.get("old_ids") or "[]")
    except (TypeError, ValueError):
        value["old_ids"] = []
    try:
        msgs = json.loads(value.get("msgs") or "[]")
    except (TypeError, ValueError):
        msgs = []
    value["messages"] = [m for m in msgs if isinstance(m, dict) and m.get("message_id")]
    return value


def record_duplicate_message(broker_id, token, message_id, text, chat_id=None):
    """Remember one bot message that shows this question (text = what was sent, HTML).

    The first one also fills ``message_id``. ``chat_id`` defaults to the hold's chat, else the
    broker's own chat (the after-save notice is always sent there; its ``chat_id`` column stays
    NULL on purpose, see ``is_notice_hold``). Same message recorded twice = text replaced.
    """
    if not token or message_id is None:
        return
    with closing(connect()) as conn:
        _migrate_duplicate_holds(conn)
        row = conn.execute(
            "SELECT chat_id, message_id, msgs FROM listing_duplicate_holds "
            "WHERE broker_id=? AND token=?", (broker_id, token)).fetchone()
        if row is None:
            return
        try:
            msgs = json.loads(row["msgs"] or "[]")
        except (TypeError, ValueError):
            msgs = []
        chat = int(chat_id if chat_id is not None else (row["chat_id"] if row["chat_id"] is not None else broker_id))
        msgs = [m for m in msgs if not (m.get("chat_id") == chat and m.get("message_id") == message_id)]
        msgs.append({"chat_id": chat, "message_id": int(message_id), "text": text or ""})
        first = row["message_id"] if row["message_id"] is not None else int(message_id)
        conn.execute(
            "UPDATE listing_duplicate_holds SET message_id=?, msgs=? WHERE broker_id=? AND token=?",
            (first, json.dumps(msgs, ensure_ascii=False), broker_id, token))
        conn.commit()


def broker_separate_pairs(conn, listing_ids=None):
    """Pairs {frozenset({new_id, old_id})} (ids as str) the broker was asked about and answered "post as new"
    (Khanh 29/11: the broker knows better, so the kho follows). The other answers delete the held post, so a hold
    answered/kept with BOTH listings still alive is exactly "Van tao tin moi". No new table: reads the hold rows."""
    try:
        rows = conn.execute(
            "SELECT draft_id, old_ids FROM listing_duplicate_holds "
            "WHERE held_kind='listing' AND status IN ('answered','kept')").fetchall()
    except Exception:
        return set()          # table not created yet = nobody was ever asked
    wanted = None if listing_ids is None else {str(i) for i in listing_ids}
    out = set()
    for row in rows:
        try:
            olds = json.loads(row[1] or "[]")
        except (TypeError, ValueError):
            continue
        for old in olds:
            if wanted is None or (str(row[0]) in wanted and str(old) in wanted):
                out.add(frozenset((str(row[0]), str(old))))
    return out


def create_duplicate_hold(broker_id, draft_id, held_kind, old_ids, *, chat_id=None,
                          question_kind="duplicate"):
    token = uuid.uuid4().hex[:12]
    now = time.time()
    with closing(connect()) as conn:
        _migrate_duplicate_holds(conn)
        conn.execute(
            "INSERT INTO listing_duplicate_holds "
            "(token, broker_id, draft_id, held_kind, old_ids, status, reminded, "
            "chat_id, question_kind, created_at, updated_at) VALUES (?, ?, ?, ?, ?, 'open', 0, ?, ?, ?, ?)",
            (token, broker_id, draft_id, held_kind,
             json.dumps(list(old_ids), ensure_ascii=False), chat_id, question_kind, now, now))
        conn.commit()
    return get_duplicate_hold(broker_id, token)


def find_open_same_post_hold(broker_id, old_id):
    """Newest open same-post question about ``old_id``, if one exists."""
    with closing(connect()) as conn:
        _migrate_duplicate_holds(conn)
        rows = conn.execute(
            "SELECT * FROM listing_duplicate_holds WHERE broker_id=? "
            "AND status='open' AND question_kind='same_post' ORDER BY created_at DESC",
            (broker_id,)).fetchall()
    for row in rows:
        hold = _hold_row(row)
        if old_id in (hold.get("old_ids") or []):
            return hold
    return None


def is_notice_hold(hold):
    """A report-after-saving question (review_queue.notice_duplicate): the listing is already
    saved, so answering only closes the question. Its ``chat_id`` is NULL by design."""
    return bool(hold) and hold.get("held_kind") == "listing" and hold.get("chat_id") is None


def list_holds_for_draft(broker_id, draft_id):
    """Every duplicate question ever written for this listing, whatever its status."""
    with closing(connect()) as conn:
        _migrate_duplicate_holds(conn)
        rows = conn.execute(
            "SELECT * FROM listing_duplicate_holds WHERE broker_id=? AND draft_id=? "
            "AND held_kind='listing' ORDER BY created_at", (broker_id, draft_id)).fetchall()
    return [_hold_row(row) for row in rows]


def create_duplicate_hold_once(broker_id, draft_id, old_ids, *, chat_id=None,
                               question_kind="duplicate"):
    """CXDRAFT: one question per new listing. Insert only when no row exists for it
    (any status, one statement); returns the new hold or None."""
    token = uuid.uuid4().hex[:12]
    now = time.time()
    with closing(connect()) as conn:
        _migrate_duplicate_holds(conn)
        cur = conn.execute(
            "INSERT INTO listing_duplicate_holds "
            "(token, broker_id, draft_id, held_kind, old_ids, status, reminded, "
            "chat_id, question_kind, created_at, updated_at) "
            "SELECT ?, ?, ?, 'listing', ?, 'open', 0, ?, ?, ?, ? WHERE NOT EXISTS ("
            " SELECT 1 FROM listing_duplicate_holds WHERE broker_id=? AND draft_id=? "
            " AND held_kind='listing')",
            (token, broker_id, draft_id, json.dumps(list(old_ids), ensure_ascii=False),
             chat_id, question_kind, now, now, broker_id, draft_id))
        conn.commit()
        created = cur.rowcount == 1
    return get_duplicate_hold(broker_id, token) if created else None


def keep_draft_hold(broker_id, draft_id):
    """'Giữ làm căn mới' / 'Giữ riêng': close the open question as 'kept', or write a
    closed one when there was none (an expired row does not count). Idempotent."""
    now = time.time()
    with closing(connect()) as conn:
        _migrate_duplicate_holds(conn)
        cur = conn.execute(
            "UPDATE listing_duplicate_holds SET status='kept', updated_at=? "
            "WHERE broker_id=? AND draft_id=? AND held_kind='listing' AND status='open'",
            (now, broker_id, draft_id))
        if cur.rowcount == 0 and not conn.execute(
                "SELECT 1 FROM listing_duplicate_holds WHERE broker_id=? AND draft_id=? "
                "AND held_kind='listing' AND status IN ('answered','kept')",
                (broker_id, draft_id)).fetchone():
            conn.execute(
                "INSERT INTO listing_duplicate_holds "
                "(token, broker_id, draft_id, held_kind, old_ids, status, reminded, "
                "chat_id, created_at, updated_at) VALUES (?, ?, ?, 'listing', '[]', 'kept', 0, "
                "NULL, ?, ?)", (uuid.uuid4().hex[:12], broker_id, draft_id, now, now))
        conn.commit()


def park_hold(broker_id, token, listing_id, status="parked"):
    """DUPEXP 21/11: a question that ran out of time is closed WITHOUT losing the post.  The row now
    points at the listing the post became (or already was) and keeps the old home(s) it was asked
    about, so the label "có thể trùng căn ..." can still be shown.  ``parked``: the label shows while
    the listing is a draft; ``parked_pub``: the listing was already published, the label stays."""
    with closing(connect()) as conn:
        _migrate_duplicate_holds(conn)
        conn.execute(
            "UPDATE listing_duplicate_holds SET draft_id=?, held_kind='listing', status=?, "
            "updated_at=? WHERE broker_id=? AND token=?",
            (listing_id, status, time.time(), broker_id, token))
        conn.commit()


def get_duplicate_hold(broker_id, token=None):
    with closing(connect()) as conn:
        _migrate_duplicate_holds(conn)
        if token:
            row = conn.execute(
                "SELECT * FROM listing_duplicate_holds WHERE broker_id=? AND token=?",
                (broker_id, token)).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM listing_duplicate_holds WHERE broker_id=? AND status='open' "
                "ORDER BY created_at DESC LIMIT 1", (broker_id,)).fetchone()
    return _hold_row(row)


def mark_duplicate_hold(broker_id, token, *, status=None, reminded=None,
                        question_kind=None):
    updates, values = [], []
    if status is not None:
        updates.append("status=?")
        values.append(status)
    if reminded is not None:
        updates.append("reminded=?")
        values.append(int(bool(reminded)))
    if question_kind is not None:
        updates.append("question_kind=?")
        values.append(question_kind)
    if not updates:
        return get_duplicate_hold(broker_id, token)
    updates.append("updated_at=?")
    values.extend([time.time(), broker_id, token])
    with closing(connect()) as conn:
        _migrate_duplicate_holds(conn)
        conn.execute(
            f"UPDATE listing_duplicate_holds SET {', '.join(updates)} "
            "WHERE broker_id=? AND token=?", values)
        conn.commit()
    return get_duplicate_hold(broker_id, token)


DUPLICATE_HOLD_TTL = 3 * 86400


def expire_duplicate_holds(now=None, max_age=DUPLICATE_HOLD_TTL):
    """Close open duplicate questions older than 3 days or whose post is gone.

    Research 6/11: holds had no end, and 21 were left open after their
    drafts were deleted. Same 3-day life as kept posts (paste_drafts).
    """
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        _migrate_duplicate_holds(conn)
        cur = conn.execute(
            "UPDATE listing_duplicate_holds SET status='expired', updated_at=? "
            "WHERE status='open' AND (created_at < ? OR ("
            " NOT EXISTS (SELECT 1 FROM tg_listings l WHERE l.id = draft_id)"
            " AND NOT EXISTS (SELECT 1 FROM paste_drafts p WHERE p.id = draft_id)))",
            (now, now - max_age))
        conn.commit()
        return cur.rowcount


def list_open_duplicate_holds(broker_id, now=None, max_age=DUPLICATE_HOLD_TTL):
    """Open duplicate questions younger than 3 days, newest first (CANXEM)."""
    now = time.time() if now is None else now
    with closing(connect()) as conn:
        _migrate_duplicate_holds(conn)
        rows = conn.execute(
            "SELECT * FROM listing_duplicate_holds WHERE broker_id=? AND status='open' "
            "AND created_at > ? ORDER BY created_at DESC", (broker_id, now - max_age)
        ).fetchall()
    return [_hold_row(row) for row in rows]


def claim_duplicate_hold(broker_id, token, status="answered"):
    """Close an open question in one conditional UPDATE; True for the one winner."""
    with closing(connect()) as conn:
        _migrate_duplicate_holds(conn)
        cur = conn.execute(
            "UPDATE listing_duplicate_holds SET status=?, updated_at=? "
            "WHERE broker_id=? AND token=? AND status='open'",
            (status, time.time(), broker_id, token))
        conn.commit()
        return cur.rowcount == 1


def reopen_duplicate_hold(broker_id, token):
    """Undo a claim whose effect failed."""
    with closing(connect()) as conn:
        _migrate_duplicate_holds(conn)
        conn.execute(
            "UPDATE listing_duplicate_holds SET status='open', updated_at=? "
            "WHERE broker_id=? AND token=? AND status='answered'",
            (time.time(), broker_id, token))
        conn.commit()


def expire_duplicate_holds_listed(now=None, max_age=DUPLICATE_HOLD_TTL, *,
                                  broker_id=None, token=None):
    """Same closing rule as expire_duplicate_holds, but returns each closed hold once.

    ``broker_id`` and ``token`` let an answer button close its own overdue
    question immediately.  The expiry job omits them and keeps its global
    behaviour.
    """
    now = time.time() if now is None else now
    out = []
    with closing(connect()) as conn:
        _migrate_duplicate_holds(conn)
        filters = []
        values = [now - max_age]
        if broker_id is not None:
            filters.append("broker_id=?")
            values.append(broker_id)
        if token is not None:
            filters.append("token=?")
            values.append(token)
        narrowed = "".join(f" AND {item}" for item in filters)
        rows = conn.execute(
            "SELECT * FROM listing_duplicate_holds WHERE status='open' AND (created_at < ? OR ("
            " NOT EXISTS (SELECT 1 FROM tg_listings l WHERE l.id = draft_id)"
            " AND NOT EXISTS (SELECT 1 FROM paste_drafts p WHERE p.id = draft_id)))" + narrowed,
            values).fetchall()
        for row in rows:
            cur = conn.execute(
                "UPDATE listing_duplicate_holds SET status='expired', updated_at=? "
                "WHERE token=? AND status='open'", (now, row["token"]))
            if cur.rowcount == 1:
                out.append(_hold_row(row))
        conn.commit()
    return out


def _missing(value):
    return value is None or value == "" or value == [] or value == {}


def _photo_key(entry):
    if entry.get("telegram_file_id"):
        return "telegram:" + entry["telegram_file_id"]
    return entry.get("web_url") or entry.get("id")


def _plan_photos(old, photos, photo_hashes):
    """Which incoming photos the old home would gain (one rule for preview and apply).

    Returns (entries after adding, [(key, hash values)] added, skipped as duplicate,
    skipped because the album is full)."""
    incoming = list_entries({"photos": photos}) if photos else []
    if photos and not incoming:
        for value in photos:
            incoming = add_entry(incoming, telegram_file_id=value)
    hashes = dict(photo_hashes or {})
    existing_hashes = dict(old.get("photo_hashes") or {})
    existing_phashes = dict(old.get("photo_phashes") or {})
    existing_values = list(existing_hashes.values()) + list(existing_phashes.values())
    entries = list_entries(old)
    added_keys = []
    dup = over_cap = 0
    for entry in incoming:
        key = _photo_key(entry)
        value = hashes.get(key)
        if value is None and entry.get("telegram_file_id"):
            value = hashes.get(entry["telegram_file_id"])
        values = list(value) if isinstance(value, (tuple, list)) else [value]
        values = [item for item in values if item]
        duplicate = bool(values and any(
            _hamming_hex(item, previous) <= 5
            for item in values for previous in existing_values))
        if duplicate or any(_photo_key(item) == key for item in entries):
            dup += 1
            continue
        if len(entries) >= MAX_PHOTOS:
            over_cap += 1
            continue
        entries = add_entry(
            entries, telegram_file_id=entry.get("telegram_file_id"),
            web_url=entry.get("web_url"))
        added_keys.append((key, values))
        existing_values.extend(values)
    return entries, added_keys, dup, over_cap


_PLACE_FIELDS = ("street", "ward", "district", "building_name", "location")


def _place_key(value):
    """DUPDIFF 02/12: a place name folded for comparing only (no accents, d for đ, lower case,
    one space, punctuation dropped). Reuses the compare table's fold (intake.review_queue)."""
    import re
    from intake.review_queue import _fold   # lazy: review_queue imports this module
    key = " ".join(re.sub(r"[^\w]+", " ", _fold(value)).split())
    # the field editor stores "Đường X" where a post says "X": the prefix word is not a difference
    return re.sub(r"^(duong|phuong|quan) (?=\S)", "", key)


def _same_field_value(field, previous, value):
    """DUPDIFF 02/12: True when ``value`` is no real change over ``previous``: equal, a place
    name differing only by accents / case / spacing / punctuation (the old text is kept, even
    when it has no accents and the new one has), or a list with the same items in another order."""
    if previous == value:
        return True
    if field in _PLACE_FIELDS and isinstance(previous, str) and isinstance(value, str):
        return _place_key(previous) == _place_key(value)
    if isinstance(previous, (list, tuple)) and isinstance(value, (list, tuple)):
        return {str(x).strip() for x in previous} == {str(x).strip() for x in value}
    return False


def _plan_fields(parsed, current_parsed):
    """DUPUPDATE2 L3: split the incoming fields into ``fill`` (the old home has nothing there,
    always applied) and ``change`` (the old home has another value). One rule for preview
    and apply; machine-read amenities merge separately and are never a change."""
    from . import listing_rules
    fill, change = [], []
    for field, value in dict(parsed or {}).items():
        if field not in listing_rules.EDITABLE_LISTING_FIELDS or _missing(value):
            continue
        if field == "amenities":      # PARSEA: machine-read amenities merge below, never conflict / overwrite
            continue
        previous = (current_parsed or {}).get(field)
        if _same_field_value(field, previous, value):
            continue
        if _missing(previous):
            fill.append({"field": field, "value": value})
        else:
            change.append({"field": field, "old": previous, "new": value})
    return fill, change


ALL_CHANGES = "all"


def choice_from_request(body):
    """DUPUPDATE2 L4b: the broker's ticks sent by the mini app (both web doors), checked once.

    Returns ``{"accept_fill": set|None, "add_photos": bool}`` or None when a value is malformed.
    Not sent = None / True: fill every empty field and add the photos, as before."""
    fill = body.get("accept_fill")
    photos = body.get("add_photos", True)
    if fill is not None and (not isinstance(fill, list) or not all(isinstance(f, str) for f in fill)):
        return None
    if not isinstance(photos, bool):
        return None
    return {"accept_fill": None if fill is None else set(fill), "add_photos": photos}


def dup_update_preview(new_parsed, new_photos, old_id, *, photo_hashes=None):
    """DUPUPDATE2 L3: what "update the old home" would do, without doing it (bot and web).

    ``rows`` is the shared compare table; ``fill`` the fields the old home lacks (always
    applied); ``change`` the fields with another value, old -> new (applied only when chosen);
    ``photos_new`` the photos it would gain, ``photos_dup`` the ones dropped as the same picture.
    None when the old home is gone."""
    import db
    from . import listing_rules
    from intake.review_queue import compare_rows   # lazy: review_queue imports this module

    old = db.get_listing(old_id)
    if not old or old.get("status") == "deleted":
        return None
    old_parsed = dict(old.get("parsed") or {})
    _entries, added, dup, over_cap = _plan_photos(old, new_photos, photo_hashes)
    fill, change = _plan_fields(new_parsed, old_parsed)
    for item in fill + change:
        item["label"] = listing_rules.listing_field_label(item["field"])
    return {"listing_id": old_id, "rows": compare_rows(new_parsed, old_parsed),
            "fill": fill, "change": change,
            "photos_new": len(added), "photos_dup": dup, "photos_over_cap": over_cap,
            "nothing_new": nothing_new(change, fill, len(added))}


def nothing_new(change, fill, photos_new):
    """Khanh 20/11: a duplicate that brings no changed field, no empty field to fill and no new
    photo most likely means "the home is still free"; bot and web then ask "Căn này vẫn còn
    trống phải không ạ?" (Còn trống / Đã thuê) instead of the update buttons. The one rule."""
    return not change and not fill and not photos_new


def update_listing_from_duplicate(broker_id, old_id, **kw):
    """LISTINGHIST: every write of a duplicate update (fields, photos, text, reopen, the new copy
    marked deleted) is history source 'dedup_merge', with the new post and its broker as the source."""
    from . import listing_history
    with listing_history.change_source("dedup_merge", actor_id=broker_id,
                                       src_listing_id=kw.get("source_listing_id"), src_broker_id=broker_id):
        return _update_listing_from_duplicate(broker_id, old_id, **kw)


def _update_listing_from_duplicate(broker_id, old_id, *, parsed, raw_text="",
                                  photos=(), photo_hashes=None, source,
                                  source_listing_id=None, paste_draft_id=None,
                                  publish=True, accept_fields=None, accept_fill=None,
                                  add_photos=True):
    """Merge non-conflicting data into an owned old home in one workflow.

    ``publish=False`` (CXDRAFT: merging into an older draft) keeps a draft target a
    draft: it is not reopened to ``submitted`` and filling its last missing field
    does not auto-submit it. Default keeps the old behaviour.

    ``accept_fields`` (DUPUPDATE2 L3): a set of field names, or ``ALL_CHANGES``. Empty old
    fields are always filled; a field with another value is overwritten only when chosen,
    and a field not chosen keeps its value without a conflict. ``None`` keeps the old
    behaviour (each changed field becomes a supplement conflict).

    ``accept_fill`` / ``add_photos`` (DUPUPDATE2 L4b, Khanh 19/11): the "Sẽ tự thêm" ticks.
    ``accept_fill`` None = fill every empty field (the bot's "Cập nhật tất cả"), a set = only
    those empty fields (one not chosen stays empty); ``add_photos=False`` adds no photo.
    """
    import db
    from . import listing_rules

    old = db.get_listing(old_id)
    if not old or old.get("broker_id") != broker_id or old.get("status") == "deleted":
        return {"ok": False, "kind": "not_found", "listing_id": old_id,
                "updated": [], "conflicts": [], "photos_added": 0,
                "photos_skipped": 0, "reactivated": False}

    entries, added_keys, dup, over_cap = _plan_photos(
        old, photos if add_photos else (), photo_hashes)
    skipped = dup + over_cap
    if added_keys:
        db.update_listing(old_id, photos=entries)
        for key, values in added_keys:
            db.add_photo_hash(old_id, key, values[0] if values else None,
                              values[1] if len(values) > 1 else None)

    updated, conflicts, kept, left_empty = [], [], [], []
    current = db.get_listing(old_id)
    current_parsed = dict(current.get("parsed") or {})
    fill, change = _plan_fields(parsed, current_parsed)
    order = list(dict(parsed or {}))
    for item in sorted(fill + change, key=lambda one: order.index(one["field"])):
        field = item["field"]
        if "old" in item:
            if accept_fields is None:
                token = db.create_supplement_conflict(
                    broker_id, old_id, field, item["new"])
                conflicts.append({"field": field, "current": item["old"],
                                  "value": item["new"], "token": token})
                continue
            if accept_fields != ALL_CHANGES and field not in accept_fields:
                kept.append(field)
                continue
            value = item["new"]
        else:
            if accept_fill is not None and field not in accept_fill:
                left_empty.append(field)
                continue
            value = item["value"]
        result = listing_rules.edit_listing_field(
            broker_id, old_id, field, value, source=source, publish=publish)
        if result.get("ok") and result.get("kind") != "unchanged":
            updated.append(field)
            current_parsed[field] = value

    if (parsed or {}).get("amenities_auto") and listing_rules.apply_reread_amenities(
            old_id, parsed.get("amenities_auto")):
        updated.append("amenities")

    fresh = db.get_listing(old_id)
    if raw_text and raw_text.strip() and raw_text.strip() not in (fresh.get("raw_text") or ""):
        db.update_listing(old_id, raw_text=(
            (fresh.get("raw_text") or "") + "\n" + raw_text.strip()).strip())

    reactivated = False
    fresh = db.get_listing(old_id)
    reopen = ("rented", "negotiating", "deposited", "expired", "uncertain")
    if publish:
        reopen += ("draft", "pending_info")
    if fresh.get("status") in reopen:
        result = listing_rules.change_listing_status(
            broker_id, old_id, "submitted", source=source)
        reactivated = bool(result.get("ok") and db.get_listing(old_id).get("status") == "submitted")

    if source_listing_id and source_listing_id != old_id:
        source_row = db.get_listing(source_listing_id)
        if source_row and source_row.get("broker_id") == broker_id:
            db.update_listing(source_listing_id, status="deleted", duplicate_of=old_id)
            close_holds_for_gone_listing(source_listing_id)
    if paste_draft_id:
        db.delete_paste_draft(paste_draft_id, broker_id=broker_id)

    kind = "conflict" if conflicts else (
        "updated" if updated or added_keys or reactivated else "unchanged")
    return {"ok": True, "kind": kind, "listing_id": old_id,
            "updated": updated, "conflicts": conflicts, "kept": kept, "left_empty": left_empty,
            "photos_added": len(added_keys), "photos_skipped": skipped,
            "photos_dup": dup,
            "reactivated": reactivated}


GONE_NOTE = "Tin đã xóa, em đóng câu hỏi này."


def close_holds_for_gone_listing(listing_id):
    """PHOTOFIX2: a listing became ``deleted``. Open questions about it close ('stale', closed by the
    machine, same word as DUPFIX2) or, when only one of several old homes is gone, lose that home.

    The bot messages of a closed question lose their buttons through the outbox, whoever deleted
    the listing. Returns the closed holds."""
    import db as _db
    closed = []
    with closing(connect()) as conn:
        _migrate_duplicate_holds(conn)
        rows = conn.execute(
            "SELECT * FROM listing_duplicate_holds WHERE status='open' AND held_kind='listing'"
            " AND (draft_id=? OR old_ids LIKE ?)", (listing_id, '%"' + str(listing_id) + '"%')).fetchall()
        now = time.time()
        for row in rows:
            hold = _hold_row(row)
            left = [o for o in hold["old_ids"] if o != listing_id]
            if row["draft_id"] == listing_id or not left:
                done = conn.execute(
                    "UPDATE listing_duplicate_holds SET status='stale', updated_at=? WHERE token=? AND status='open'",
                    (now, row["token"]))
                if done.rowcount:
                    closed.append(hold)
            elif left != hold["old_ids"]:
                conn.execute("UPDATE listing_duplicate_holds SET old_ids=?, updated_at=? WHERE token=?",
                             (json.dumps(left), now, row["token"]))
        conn.commit()
    for hold in closed:
        if hold.get("messages"):
            _db.queue_notification("dup_question_closed", payload={
                "broker_id": hold["broker_id"], "token": hold["token"], "note": GONE_NOTE})
    return closed
