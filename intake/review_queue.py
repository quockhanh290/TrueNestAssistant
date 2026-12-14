"""CANXEM 08/11/2026: the one place that lists and settles what the bot is holding.

Everything the bot keeps for a broker (a post waiting for photos, photos waiting for text,
photos that need a home, a duplicate question, an unsaved draft) is shown on the "Cần xem"
screen. The bot buttons and the mini app buttons call the SAME function here, and whoever
gets there first wins: every action claims its record with one conditional SQL statement and
the second caller gets ``reason == "gone"``. No Telegram and no HTTP in this module (rule R24).

Every action returns ``{"ok": True, ...}`` or ``{"ok": False, "reason": ..., "text_vi": ...}``
with reason one of: gone, not_found, bad_target, empty_text, rate_limited, photo_cap,
not_rental, field_error.
"""
import asyncio
import copy
import hashlib
import json
import logging
import threading
import time
from contextlib import closing

import db
import db.listing_dupupdate as dupupdate
import db.listing_rules as listing_rules
import db.paste_drafts as paste_drafts
from db import listing_history
from media import listing_photos
from intake import bundle70
from intake import parser as listing_parser
from media import photo_rules

log = logging.getLogger("linh")

DAY = 86400.0
HOLD_TTL = paste_drafts.PASTE_DRAFT_TTL          # 5 days, kept posts and photo holds
DUP_TTL = dupupdate.DUPLICATE_HOLD_TTL           # 3 days, duplicate questions
SOON = DAY                                       # "Còn 1 ngày" from day 2
DRAFT_STATUSES = ("draft", "pending_info")
KINDS = ("hold", "photohold", "stray", "dup", "draft", "cap")
# CANXEM2 (Khanh 18/11): `kind` routes the actions; `group` is the section a broker sees, decided once here
# so the page, the bot /huy digest and the reminders count the same way.
GROUPS = ("cap", "bundle", "hold", "photohold", "straypick", "strayattach", "dup", "draft", "draftold")
GROUP_NAMES = {
    "cap": "Chờ trả lời", "bundle": "Bài nhiều loại căn", "hold": "Bài chờ ảnh", "photohold": "Ảnh chờ chữ",
    "straypick": "Ảnh chờ chọn bài", "strayattach": "Ảnh thêm cho căn đã lưu",
    "dup": "Tin trùng", "draft": "Căn nháp", "draftold": "Nháp cũ",
}
DRAFT_NUDGE_DAYS = 7     # untouched this long: the bot reminds once
DRAFT_OLD_DAYS = 30      # untouched this long: the draft moves to "Nháp cũ" (never deleted)
# Fields compared on the duplicate screen (names only, the page words them).
DIFF_FIELDS = ("price_vnd", "bedrooms", "bathrooms", "district", "property_type",
               "furnishing", "available_from", "min_lease_months", "deposit_months",
               "pet_policy")

_TEXTS = {
    "gone": "Mục này đã được xử lý hoặc đã hết hạn rồi ạ.",
    "not_found": "Em không tìm thấy mục này.",
    "bad_target": "Chỗ chọn để ghép không dùng được.",
    "empty_text": "Cần dán chữ mô tả của căn trước ạ.",
    "photo_cap": "Tin chưa có ảnh hoặc đã đủ giới hạn ảnh.",
    "rate_limited": "Đã gửi quá nhiều tin trong giờ này, nghỉ một chút rồi thử lại ạ.",
    "not_rental": "Chữ này chưa giống tin cho thuê.",
    "field_error": "Có thông tin chưa hợp lệ.",
}


def _fail(reason, text_vi=None, **extra):
    out = {"ok": False, "reason": reason, "text_vi": text_vi or _TEXTS.get(reason, "")}
    out.update(extra)
    return out


def _now(now):
    return time.time() if now is None else now


def _label(target):
    try:
        return paste_drafts.photo_target_label(target)
    except Exception:  # a label must never break the list
        log.debug("canxem label failed", exc_info=True)
        return ""


# ------------------------------------------------------------------ list
def _held_thumbs(kind, raw_id, count, broker_id, token):
    """Signed temporary URLs for the photos of a held record (no token: none)."""
    if not token:
        return []
    from media import photo_store
    return [photo_store.held_photo_url(kind, raw_id, i, broker_id, token)
            for i in range(count)]


def _listing_thumbs(row, broker_id, token):
    """Same rule as listing_summary_fields: stored photo thumbnail, else a signed URL."""
    if not token:
        return []
    from media import photo_store
    from media import photos
    out = []
    for entry in listing_photos.list_entries(row):
        url = listing_photos.web_url(entry)
        if url:
            out.append(photos.thumb_url(url))
        elif entry.get("telegram_file_id"):
            out.append(photo_store.broker_photo_url(row["id"], entry["id"], broker_id, token))
        else:
            out.append(None)
    return out


def _item(kind, raw_id, received_at, expires_at, now, *, photo_count, title, sub,
          source=None, thumbs=None, group=None, **extra):
    soon = expires_at is not None and (expires_at - now) <= SOON
    out = {"kind": kind, "group": group or kind, "id": raw_id, "received_at": received_at,
           "expires_at": expires_at, "expiring_soon": bool(soon),
           "photo_count": photo_count, "source": source or None,
           "title": title or "", "sub": sub or "",
           "_thumbs": [u for u in (thumbs or []) if u]}
    out["thumb"] = out["_thumbs"][0] if out["_thumbs"] else None
    out.update(extra)
    return out


def _photos_word(n):
    return f"{n} ảnh"


def channel_of_source(forward_source):
    """BRIDGEFIX3: forward_source 'Zalo' / 'WhatsApp' / anything else (NULL) -> channel."""
    return {"zalo": "zalo", "whatsapp": "whatsapp"}.get(
        str(forward_source or "").strip().lower(), "telegram")


def bridge_join_candidates(broker_id, received_at, now=None, channel=None):
    """Text-bearing posts before an incoming photo, nearest first.  With ``channel``
    only posts of that same channel qualify; a listing of unknown channel
    (source_channel NULL) never does (BRIDGEFIX3, Khanh 27/11: chi ghep cung kenh)."""
    stamp = float(received_at or 0)
    rows = []
    for row in paste_drafts.list_paste_drafts(broker_id, now=_now(now)):
        if channel is not None and channel_of_source(row.get("forward_source")) != channel:
            continue
        if ((row.get("raw_text") or "").strip() and row.get("source") != "duplicate_hold"
                and float(row.get("created_at") or 0) <= stamp):
            rows.append({"target_kind": "hold", "target_id": row["id"],
                         "received_at": float(row.get("created_at") or 0),
                         "label": _label(row), "row": row})
    for row in db.list_broker_listings(
            broker_id, limit=1000, statuses=["submitted", "draft", "pending_info"]):
        row_channel = row.get("source_channel")
        if row_channel == "app":    # SRCINFO 13/12: a mini-app home belongs to the Telegram chat, as before
            row_channel = "telegram"
        if channel is not None and row_channel != channel:
            continue
        created = float(row.get("created_at") or 0)
        if created and created <= stamp:
            rows.append({"target_kind": "listing", "target_id": row["id"],
                         "received_at": created, "label": _label(row), "row": row})
    for candidate in rows:
        candidate["gap_s"] = max(0, int(round(stamp - candidate["received_at"])))
    rows.sort(key=lambda x: (x["received_at"], str(x["target_id"])), reverse=True)
    return rows


def bridge_suggestion(broker_id, received_at, now=None, channel=None):
    from intake import bridge_relay
    candidates = bridge_join_candidates(broker_id, received_at, now=now, channel=channel)
    within = [x for x in candidates
              if x["gap_s"] <= bridge_relay.BRIDGE_JOIN_SUGGEST_S]
    if within:
        best = within[0]
        return ({key: best[key] for key in ("target_kind", "target_id", "gap_s", "label")},
                {"nearest_gap_s": best["gap_s"], "count": len(within)})
    return None, {"nearest_gap_s": candidates[0]["gap_s"] if candidates else None,
                  "count": 0}


def _dup_post(hold, broker_id, now):
    """The record behind an open duplicate question, or None when it is gone."""
    if hold.get("held_kind") == "paste_draft":
        return paste_drafts.get_paste_draft(hold["draft_id"], broker_id=broker_id, now=now)
    row = db.get_listing(hold["draft_id"])
    if not row or row.get("broker_id") != broker_id or row.get("status") == "deleted":
        return None
    return row


def list_items(broker_id, now=None, photo_token=None):
    """Every held item of this broker, newest first (spec section 2)."""
    items = _collect(broker_id, _now(now), photo_token)
    for item in items:
        item.pop("_thumbs", None)
    return items


def _collect(broker_id, now, photo_token):
    token = photo_token
    items = []
    held_listings = set()
    for hold in dupupdate.list_open_duplicate_holds(broker_id, now=now):
        post = _dup_post(hold, broker_id, now)
        if post is None:
            continue
        if hold.get("held_kind") != "paste_draft":
            held_listings.add(hold["draft_id"])
        if hold.get("held_kind") == "paste_draft":
            photos = len(post.get("photo_file_ids") or [])
        else:
            photos = listing_photos.photo_count(listing_photos.list_entries(post))
        old = _old_record(broker_id, (hold.get("old_ids") or [None])[0], now)
        items.append(_item(
            "dup", hold["token"], hold["created_at"], hold["created_at"] + DUP_TTL, now,
            photo_count=photos, title=_label(post),
            sub=("giống " + _label(old)) if old else "tin trùng",
            source=post.get("forward_source"),
            thumbs=(_held_thumbs("dup", hold["token"], photos, broker_id, token)
                    if hold.get("held_kind") == "paste_draft"
                    else _listing_thumbs(post, broker_id, token))))
    for row in paste_drafts.list_paste_drafts(broker_id, now=now):
        if row.get("source") == "duplicate_hold":
            continue
        photos = len(row.get("photo_file_ids") or [])
        text = (row.get("raw_text") or "").strip()
        if text:
            label = _label(row)
            items.append(_item(
                "hold", row["id"], row["created_at"], row["expires_at"], now,
                photo_count=photos, title=label or "Bài chờ ảnh",
                sub=(_photos_word(photos) if photos else "chưa có ảnh"),
                source=row.get("forward_source"),
                thumbs=_held_thumbs("hold", row["id"], photos, broker_id, token)))
        elif photos:
            suggest, no_suggest = bridge_suggestion(
                broker_id, row["created_at"], now=now,
                channel=channel_of_source(row.get("forward_source")))
            items.append(_item(
                "photohold", row["id"], row["created_at"], row["expires_at"], now,
                photo_count=photos, title="Ảnh chờ chữ mô tả", sub=_photos_word(photos),
                source=row.get("forward_source"), suggest=suggest,
                no_suggest_reason=None if suggest else no_suggest,
                thumbs=_held_thumbs("photohold", row["id"], photos, broker_id, token)))
    for hold in paste_drafts.list_photo_holds(broker_id, now=now):
        photos = len(hold.get("photo_file_ids") or [])
        suggested = hold.get("suggested_listing_id")
        listing = db.get_listing(suggested) if suggested else None
        if listing and listing.get("broker_id") != broker_id:
            listing = None
        title = ("Ảnh cho " + _label(listing) + "?") if listing else "Ảnh chờ chọn bài"
        suggest, no_suggest = bridge_suggestion(
            broker_id, hold["created_at"], now=now,
            channel=channel_of_source(hold.get("forward_source")))
        items.append(_item(
            "stray", hold["id"], hold["created_at"], hold["expires_at"], now,
            group="strayattach" if suggested else "straypick",
            photo_count=photos, title=title, sub=_photos_word(photos),
            source=hold.get("forward_source"), suggest=suggest,
            no_suggest_reason=None if suggest else no_suggest,
            thumbs=_held_thumbs("stray", hold["id"], photos, broker_id, token)))
    for row in db.list_broker_listings(broker_id, limit=1000, statuses=list(DRAFT_STATUSES)):
        if row["id"] in held_listings:
            continue
        missing = listing_rules.missing_required_fields(row, allow_legacy_pet_friendly=True)
        ask = bundle70.pending_question(broker_id, row)
        if ask:
            # SPLIT70: a post with several home types waits for the one question (bot b70: buttons = these options).
            items.append(_item(
                "draft", row["id"], row.get("created_at") or 0, None, now, group="bundle",
                photo_count=listing_photos.photo_count(listing_photos.list_entries(row)),
                title=ask["text"], sub=f"{len(ask['options'])} loại căn", source=None,
                missing_count=len(missing), old_id=None, multi=ask["multi"],
                options=[{"key": key, "label": label} for label, key in ask["buttons"]],
                thumbs=_listing_thumbs(row, broker_id, token)))
            continue
        match = draft_match(broker_id, row)
        old = _old_record(broker_id, match["old_ids"][0], now) if match else None
        touched = row.get("updated_at") or row.get("created_at") or 0
        items.append(_item(
            "draft", row["id"], row.get("created_at") or 0, None, now,
            group=("dup" if old else "draftold" if touched and now - touched > DRAFT_OLD_DAYS * DAY else "draft"),
            photo_count=listing_photos.photo_count(listing_photos.list_entries(row)),
            title=_label(row) or "Căn nháp",
            sub=(("giống " + _label(old)) if old else
                 (f"thiếu {len(missing)} mục" if missing else "chưa lưu")),
            source=None, missing_count=len(missing),
            old_id=(old["id"] if old else None),
            thumbs=_listing_thumbs(row, broker_id, token)))
    for row in paste_drafts.list_cap_pending(broker_id, now=now):
        new, old = paste_drafts.cap_labels(row, broker_id, now=now)
        items.append(_item(
            "cap", row["id"], row["created_at"], row["expires_at"], now,
            photo_count=len(row.get("photo_file_ids") or []), title=new, sub="bỏ " + old + "?",
            source=row.get("forward_source"), thumbs=[]))
    items.sort(key=lambda item: (item["received_at"] or 0, str(item["id"])), reverse=True)
    _mark_left_for_later(broker_id, items)
    return items


def _mark_left_for_later(broker_id, items):
    """PENDSKIP: an item whose question the broker left for later carries `skipped_at` + `skipped_label` (C13),
    its draft line becomes C14 «còn hỏi: …» and a held duplicate gets C15; such items come first in their group
    (the page keeps the server order inside a group)."""
    try:
        from intake import pending_ask
        marks = pending_ask.canxem_marks(broker_id)
    except Exception:
        log.debug("pending asks mark failed", exc_info=True)
        return
    for item in items:
        mark = marks.get(str(item.get("id")))
        if not mark:
            continue
        item["skipped_at"] = mark["skipped_at"]
        item["skipped_label"] = mark["label"]
        if mark.get("sub") and item.get("kind") == "draft" and not item.get("old_id"):
            item["sub"] = mark["sub"]
        elif mark.get("sub_add"):
            item["sub"] = " · ".join(x for x in (item.get("sub"), mark["sub_add"]) if x)
    items.sort(key=lambda item: 0 if item.get("skipped_at") else 1)   # stable: newest first inside each part


def count_items(broker_id, now=None):
    return len(list_items(broker_id, now=now))


# ------------------------------------------------------------------ detail
def _old_record(broker_id, old_id, now):
    if not old_id:
        return None
    if str(old_id).startswith("pd:"):
        return paste_drafts.get_paste_draft(old_id, broker_id=broker_id, now=now)
    row = db.get_listing(old_id)
    if row and row.get("broker_id") == broker_id and row.get("status") != "deleted":
        return row
    return None


def _parsed_of(record):
    if not record:
        return {}
    if record.get("parsed") is not None:
        return record.get("parsed") or {}
    return listing_parser.parse_listing(record.get("raw_text") or "").get("fields") or {}


def _readable(parsed):
    keys = ("price_vnd", "district", "bedrooms", "bathrooms", "property_type",
            "furnishing", "available_from", "pet_policy")
    return {key: parsed.get(key) for key in keys if parsed.get(key) not in (None, "", [])}


# DUPCMP 12/11/2026: the compare table is computed here, once, for bot and web.
COMPARE_FIELDS = ("price_vnd", "address", "district", "bedrooms", "bathrooms", "property_type",
                  "area_m2", "floor_number", "furnishing", "available_from", "deposit_months",
                  "min_lease_months", "pet_policy")
PINNED_FIELDS = ("price_vnd", "address")
_STATUS_LABELS = {
    "submitted": "Đang đăng", "active": "Đang đăng", "rented": "Đã thuê",
    "negotiating": "Đang thương lượng", "deposited": "Đã cọc", "draft": "Nháp",
    "pending_info": "Nháp", "expired": "Hết hạn", "uncertain": "Chưa xác nhận",
}
_KEPT_POST_LABEL = "Bài chờ ảnh"


def _empty(value):
    return value is None or value == "" or value == []


def _fold(text):
    import unicodedata
    text = unicodedata.normalize("NFD", str(text or "").lower().replace("đ", "d"))
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return " ".join(text.split())


def _address_of(parsed):
    parts = [str(parsed.get("building_name") or "").strip(),
             ("căn " + str(parsed.get("unit_number")).strip()) if parsed.get("unit_number") else "",
             str(parsed.get("street") or "").strip(), str(parsed.get("ward") or "").strip()]
    return ", ".join(part for part in parts if part)


def _same_value(key, new, old):
    if key == "address":
        a, b = _fold(new), _fold(old)
        return a in b or b in a
    if (isinstance(new, (int, float)) and isinstance(old, (int, float))
            and not isinstance(new, bool) and not isinstance(old, bool)):
        return float(new) == float(old)
    return new == old


def compare_rows(new_parsed, old_parsed, labels=None):
    """The compare table for one new post against one old home (spec DUPCMP section 1).
    Rows: pinned first, then the differences, then the rest, each in COMPARE_FIELDS order."""
    new_parsed, old_parsed = new_parsed or {}, old_parsed or {}
    rows = []
    for key in COMPARE_FIELDS:
        if key == "address":
            new, old = _address_of(new_parsed) or None, _address_of(old_parsed) or None
        else:
            new, old = new_parsed.get(key), old_parsed.get(key)
            new = None if _empty(new) else new
            old = None if _empty(old) else old
        differs = new is not None and old is not None and not _same_value(key, new, old)
        group = "pin" if key in PINNED_FIELDS else ("diff" if differs else "same")
        label = (labels or {}).get(key) or ("Địa chỉ" if key == "address"
                                            else listing_rules.listing_field_label(key))
        rows.append({"key": key, "label": label, "new": new, "old": old,
                     "differs": differs, "group": group})
    return ([r for r in rows if r["group"] == "pin"] + [r for r in rows if r["group"] == "diff"]
            + [r for r in rows if r["group"] == "same"])


def _date_label(ts):
    if not ts:
        return ""
    from db import vntime
    return vntime.fmt(ts, "%d/%m")


def _compare_fields(parsed):
    out = _readable(parsed)
    for key in ("area_m2", "floor_number", "deposit_months", "min_lease_months"):
        if not _empty(parsed.get(key)):
            out[key] = parsed.get(key)
    address = _address_of(parsed)
    if address:
        out["address"] = address
    return out


def _olds(broker_id, old_ids, new_parsed, labels, now, token):
    """One entry per old record this broker owns, in old_ids order (foreign ones left out)."""
    out = []
    for old_id in old_ids or []:
        rec = _old_record(broker_id, old_id, now)
        if not rec:
            continue
        is_hold = str(old_id).startswith("pd:")
        parsed = _parsed_of(rec)
        if is_hold:
            count = len(rec.get("photo_file_ids") or [])
            thumbs = _held_thumbs("hold", old_id, count, broker_id, token)
            status, status_label = "hold", _KEPT_POST_LABEL
        else:
            count = listing_photos.photo_count(listing_photos.list_entries(rec))
            thumbs = _listing_thumbs(rec, broker_id, token)
            status = rec.get("status")
            status_label = _STATUS_LABELS.get(status, "")
        rows = compare_rows(new_parsed, parsed, labels)
        out.append({
            "id": old_id, "kind": "hold" if is_hold else "listing", "title": _label(rec),
            "status": status, "status_label": status_label,
            "date_label": _date_label(rec.get("created_at")),
            "photo_count": count, "thumbs": thumbs, "raw_text": rec.get("raw_text") or "",
            "fields": _compare_fields(parsed), "rows": rows,
            "diff": [r["key"] for r in rows if r["differs"]],
            "diff_count": sum(1 for r in rows if r["group"] == "diff"),
            "same_count": sum(1 for r in rows if r["group"] == "same")})
    return out


def _new_block(post, new_parsed, item):
    return {"title": _label(post), "fields": _readable(new_parsed),
            "photo_count": item["photo_count"], "thumbs": list(item["thumbs"]),
            "raw_text": (post or {}).get("raw_text") or "",
            "date_label": _date_label(item.get("received_at"))}


def stray_candidates(broker_id, hold, now=None, limit=3):
    """Where a loose photo could go: the bot's guess first, at most three."""
    now = _now(now)
    suggested = hold.get("suggested_listing_id")
    out, seen = [], set()

    def add(kind, raw_id, label):
        if (kind, raw_id) not in seen and len(out) < limit:
            seen.add((kind, raw_id))
            out.append({"kind": kind, "id": raw_id, "label": label})

    guess = db.get_listing(suggested) if suggested else None
    if guess and guess.get("broker_id") == broker_id and guess.get("status") != "deleted":
        add("listing", guess["id"], _label(guess))
    listings = [row for row in db.list_broker_listings(
        broker_id, limit=3, statuses=["submitted", "draft", "pending_info"])]
    kept = [row for row in paste_drafts.list_paste_drafts(broker_id, now=now)
            if (row.get("raw_text") or "").strip() and row.get("source") != "duplicate_hold"]
    kept.sort(key=lambda row: row.get("created_at") or 0, reverse=True)
    groups = ([("hold", kept), ("listing", listings)] if not suggested
              else [("listing", listings), ("hold", kept)])
    for kind, rows in groups:
        for row in rows:
            add(kind, row["id"], _label(row))
    return out


def get_item(broker_id, kind, raw_id, now=None, photo_token=None):
    """The list entry plus what the detail screen needs (spec section 5)."""
    now = _now(now)
    found = [item for item in _collect(broker_id, now, photo_token)
             if item["kind"] == kind and str(item["id"]) == str(raw_id)]
    if not found and kind == "draft":
        prow = db.get_listing(raw_id)
        if prow and prow.get("broker_id") == broker_id and _published_match(broker_id, prow):
            found = [_item("draft", prow["id"], prow.get("created_at") or 0, None, now, group="dup",
                           photo_count=listing_photos.photo_count(listing_photos.list_entries(prow)),
                           title=_label(prow) or "Căn đã đăng", sub="", published=True,
                           thumbs=_listing_thumbs(prow, broker_id, photo_token))]
    if not found:
        return _fail("not_found")
    item = dict(found[0])
    item["thumbs"] = item.pop("_thumbs", [])
    item["ok"] = True
    item["labels"] = {key: listing_rules.listing_field_label(key) for key in DIFF_FIELDS}
    item["labels"].update({key: listing_rules.listing_field_label(key)
                           for key in ("bedrooms", "bathrooms", "property_type", "furnishing",
                                       "available_from", "pet_policy", "district", "price_vnd")})
    if kind == "cap":
        row = next((r for r in paste_drafts.list_cap_pending(broker_id, now=now)
                    if r["id"] == raw_id), {})
        new, old = paste_drafts.cap_labels(row, broker_id, now=now)
        item["new_label"], item["old_label"] = new, old
        item["question_vi"] = cap_question_text(row, broker_id, now=now)
        item["raw_text"] = row.get("raw_text") or ""
        item["fields"] = _readable(_parsed_of(row))
    elif kind == "hold":
        row = paste_drafts.get_paste_draft(raw_id, broker_id=broker_id, now=now) or {}
        item["raw_text"] = row.get("raw_text") or ""
        item["fields"] = _readable(_parsed_of(row))
    elif kind in ("stray", "photohold"):
        hold = (paste_drafts.get_photo_hold(broker_id, raw_id, now=now) or {}
                if kind == "stray" else
                paste_drafts.get_paste_draft(raw_id, broker_id=broker_id, now=now) or {})
        item["candidates"] = (stray_candidates(broker_id, hold, now=now)
                              if kind == "stray" else [])
        item["suggested_listing_id"] = hold.get("suggested_listing_id")
        item["caption"] = hold.get("caption") or ""
        candidates = bridge_join_candidates(
            broker_id, item["received_at"], now=now,
            channel=channel_of_source(item.get("source")))
        candidates = [c for c in candidates if (
            c["target_kind"] == "hold"
            or (c["row"].get("status") in DRAFT_STATUSES)
            or now - float(c["received_at"] or 0) <= DAY)]
        targets = [{"target_kind": c["target_kind"], "target_id": c["target_id"],
                    "label": c["label"], "suggested": False} for c in candidates]
        suggestion = item.get("suggest")
        if suggestion:
            for target in targets:
                if (target["target_kind"], target["target_id"]) == (
                        suggestion["target_kind"], suggestion["target_id"]):
                    target["suggested"] = True
            targets.sort(key=lambda x: not x["suggested"])
        item["targets"] = targets
        timeline = []
        for c in candidates:
            if abs(c["received_at"] - item["received_at"]) > 3600:
                continue
            row = c["row"]
            timeline.append({"block_kind": "text", "kind": c["target_kind"],
                             "id": c["target_id"], "received_at": c["received_at"],
                             "source": row.get("forward_source"), "title": c["label"],
                             "photo_count": 0, "thumbs": []})
        timeline.append({"block_kind": "photos", "kind": kind, "id": item["id"],
                         "received_at": item["received_at"], "source": item.get("source"),
                         "title": item["title"], "photo_count": item["photo_count"],
                         "thumbs": list(item.get("thumbs") or [])})
        item["timeline"] = sorted(timeline, key=lambda x: x["received_at"], reverse=True)[:10]
    elif kind == "dup":
        hold = dupupdate.get_duplicate_hold(broker_id, raw_id) or {}
        post = _dup_post(hold, broker_id, now) if hold else None
        new_parsed = _parsed_of(post)
        olds = _olds(broker_id, hold.get("old_ids"), new_parsed, item["labels"], now, photo_token)
        for old in olds:        # DUPUPDATE2 L3: the change list the bot message shows
            if old["kind"] == "listing" and hold:
                old["preview"] = dup_preview(broker_id, raw_id, old["id"], now=now)
        item["new"] = _new_block(post, new_parsed, item)
        item["olds"] = olds
        item["old"] = ({k: olds[0][k] for k in ("id", "title", "fields", "kind", "status")}
                       if olds else {"id": None, "title": "", "fields": {}})
        item["old_ids"] = list(hold.get("old_ids") or [])
        item["diff"] = list(olds[0]["diff"]) if olds else []
    elif kind == "draft":
        row = db.get_listing(raw_id) or {}
        missing = listing_rules.missing_required_fields(row, allow_legacy_pet_friendly=True)
        item["missing"] = [{"field": m["field"], "label": m.get("label", "")} for m in missing]
        item["form"] = _form_path(row)
        match = _match_for(broker_id, row)
        old = _old_record(broker_id, match["old_ids"][0], now) if match else None
        new_parsed, old_parsed = _parsed_of(row), _parsed_of(old)
        item["new"] = _new_block(row, new_parsed, item)
        item["olds"] = (_olds(broker_id, match["old_ids"], new_parsed, item["labels"], now, photo_token)
                        if match else [])
        item["old"] = ({"id": old["id"], "title": _label(old), "fields": _readable(old_parsed),
                        "kind": "listing", "status": old.get("status")} if old else None)
        item["old_ids"] = list(match["old_ids"]) if old else []
        item["match_by"] = match["match_by"] if old else None
        item["diff"] = (list(item["olds"][0]["diff"]) if item["olds"] else
                        [key for key in DIFF_FIELDS
                         if new_parsed.get(key) not in (None, "", [])
                         and old_parsed.get(key) not in (None, "", [])
                         and new_parsed.get(key) != old_parsed.get(key)])
    return item


# ------------------------------------------------------------------ the shared create core
def read_intake(raw, photo_count):
    """Parse one post. Synchronous: the bot runs it in a thread, the web calls it directly."""
    from ai import listing_ai
    if not db.settings.get("LISTING_AI"):
        return listing_parser.parse_listing(raw, photo_count=photo_count)
    return listing_ai.read_listing(raw, photo_count=photo_count)


def create_draft_listing(uid, texts, photos, result, *, paste_draft_id=None,
                         duplicate_of=None, forward_source=None):
    """Everything between 'the post is read' and 'the draft row exists'.

    The one place that turns text + photos into an unsaved listing; ``bot.py`` reaches it
    through ``feat_intake._process_buffer`` and the mini app through the functions below.
    ``result`` is the parser/AI answer (``fields``, ``missing``, ``confidence``).
    """
    from db.listings import _check_parsed_value
    from core.utils import content_hash_for_listing
    texts = [t for t in (texts or [])]
    raw = "\n".join(texts)
    photos = list(photos or [])
    fields = dict(result.get("fields") or {})
    missing = list(result.get("missing") or [])
    result["fields"], result["missing"] = fields, missing
    broker_phone = db.get_broker_phone(uid)
    phone_autofilled = False
    if broker_phone and not fields.get("primary_phone"):
        fields["primary_phone"] = broker_phone
        result["missing"] = missing = [m for m in missing if m != "primary_phone"]
        phone_autofilled = True
    # List fields are strict on every create path: do this before the lenient parser write
    # (lenient=True would otherwise drop the field and leave a silently incomplete draft).
    for field in ("amenities", "highlights"):
        if field in fields:
            try:
                _check_parsed_value(field, fields[field])
            except db.FieldError as exc:
                return _fail("field_error", error=exc, value=fields[field])
    chash = content_hash_for_listing(texts, photos)
    source_fields, area_notice = listing_rules.listing_area_notice(dict(fields), uid)
    # BRIDGEQA2 M3: the one point every intake path passes - fill the broker's defaults for
    # terms the post left empty, before the missing-field check, so they are never asked.
    from db import listing_defaults
    defaulted = listing_defaults.apply_defaults(uid, source_fields)
    if defaulted:
        result["missing"] = missing = [m for m in missing if m not in defaulted]
    guessed = [field for field in listing_rules.guessed_area_fields(result.get("confidence"))
               if source_fields.get(field)]
    if (result.get("confidence") or {}).get("price_vnd") == "words" and source_fields.get("price_vnd"):
        guessed.append("price_vnd")      # SEC-R20 Q6: a rent read from words; the card says so until the broker edits it
    if guessed:
        source_fields["guessed_fields"] = guessed
    else:
        source_fields.pop("guessed_fields", None)
    result["fields"] = source_fields
    entries = []
    for file_id in photos:
        entries = listing_photos.add_entry(entries, telegram_file_id=file_id)
    listing_id, dropped = db.create_listing(
        uid, raw_text=raw, photos=entries, parsed=source_fields, missing_fields=missing,
        status="draft", content_hash=chash, lenient=True,
        source_channel=channel_of_source(forward_source))
    if duplicate_of:
        with listing_history.change_source("dedup_merge", actor_id=uid, src_listing_id=duplicate_of):
            db.update_listing(listing_id, duplicate_of=duplicate_of)
    if paste_draft_id:
        db.finish_kept(uid, paste_draft_id)
    return {"ok": True, "listing_id": listing_id, "dropped": dropped,
            "source_fields": source_fields, "area_notice": area_notice,
            "phone_autofilled": phone_autofilled, "entries": entries, "result": result,
            "raw": raw}


def _make_listing_from(uid, raw_text, photo_ids, *, duplicate_of=None):
    """Read + create for the actions below (photo cap, then the core). The caller has already
    passed the hourly listing limit before it claimed anything."""
    accepted, _refused = photo_rules.can_add(0, len(photo_ids))
    photos = list(photo_ids)[:accepted]
    ok, _reason = photo_rules.can_save(photos)
    if not ok:
        return _fail("photo_cap")
    result = read_intake(raw_text, len(photos))
    made = create_draft_listing(uid, [raw_text], photos, result, duplicate_of=duplicate_of)
    if not made.get("ok"):
        return made
    made["open"] = f"/listings/{made['listing_id']}"
    return made


def _exists_for_other(kind_table, raw_id, broker_id):
    """True when the record exists but belongs to someone else (answer 404, not 409)."""
    from contextlib import closing
    table, col = kind_table
    with closing(db.connect()) as conn:
        row = conn.execute(f"SELECT broker_id FROM {table} WHERE {col} = ?",
                           (raw_id,)).fetchone()
    return bool(row) and row["broker_id"] != broker_id


def _gone_or_foreign(kind_table, raw_id, broker_id):
    return _fail("not_found" if _exists_for_other(kind_table, raw_id, broker_id) else "gone")


_DRAFT_TABLE = ("paste_drafts", "id")
_HOLD_TABLE = ("paste_photo_holds", "id")
_DUP_TABLE = ("listing_duplicate_holds", "token")


# ------------------------------------------------------------------ actions
def cancel(broker_id, kind, raw_id, *, source, now=None):
    """Throw a kept post / kept photos / a loose-photo question away."""
    if kind in ("hold", "photohold"):
        kept = paste_drafts.get_paste_draft(raw_id, broker_id=broker_id, now=now)
        if paste_drafts.claim_paste_draft(broker_id, raw_id, now=now) is None:
            return _gone_or_foreign(_DRAFT_TABLE, raw_id, broker_id)
        if kept and (kept.get("raw_text") or "").strip():      # GROUPPACK: a cancelled kept post may come in again
            from core import group_intake
            group_intake.forget_post(broker_id, kept["raw_text"])
        return {"ok": True}
    if kind == "stray":
        if paste_drafts.claim_photo_hold(broker_id, raw_id, now=now) is None:
            return _gone_or_foreign(_HOLD_TABLE, raw_id, broker_id)
        return {"ok": True}
    return _fail("bad_target")


def merge(broker_id, raw_id, *, source, now=None):
    """Kept post with photos -> one unsaved listing."""
    row = paste_drafts.get_paste_draft(raw_id, broker_id=broker_id, now=now)
    if row is None:
        return _gone_or_foreign(_DRAFT_TABLE, raw_id, broker_id)
    if not (row.get("raw_text") or "").strip():
        return _fail("bad_target")
    if not row.get("photo_file_ids"):
        return _fail("photo_cap")
    return _create_from_kept(broker_id, raw_id, row["raw_text"], None, source=source, now=now)


def add_text(broker_id, raw_id, text, *, source, now=None):
    """Kept photos + the description -> one unsaved listing."""
    text = (text or "").strip()
    if not text:
        return _fail("empty_text")
    row = paste_drafts.get_paste_draft(raw_id, broker_id=broker_id, now=now)
    if row is None:
        return _gone_or_foreign(_DRAFT_TABLE, raw_id, broker_id)
    if not row.get("photo_file_ids"):
        return _fail("photo_cap")
    if (row.get("raw_text") or "").strip():
        return _fail("bad_target")
    verdict, reason = listing_parser.intake_verdict(text, photo_context=True)
    if verdict != "listing":
        return _fail("not_rental", f"Tin này em thấy {reason}, nên chưa nhận được ạ.")
    return _create_from_kept(broker_id, raw_id, text, None, source=source, now=now)


def _create_from_kept(broker_id, raw_id, text, extra_photos, *, source, now=None):
    """Claim the kept post, build the listing, put the post back if building fails."""
    refusal = listing_rules.listing_rate_limit_attempt(
        broker_id, source=source, album_key=raw_id, subject="Ảnh")
    if refusal:
        return _fail("rate_limited", refusal.get("text_vi"))
    row = paste_drafts.claim_paste_draft(broker_id, raw_id, now=now)
    if row is None:
        return _gone_or_foreign(_DRAFT_TABLE, raw_id, broker_id)
    photos = list(row.get("photo_file_ids") or []) + list(extra_photos or [])
    try:
        made = _make_listing_from(broker_id, text, photos,
                                  duplicate_of=row.get("duplicate_of"))
    except Exception:
        paste_drafts.restore_paste_draft(row)
        raise
    if not made.get("ok"):
        paste_drafts.restore_paste_draft(row)
    return made


def attach(broker_id, raw_id, target_kind, target_id, *, source, now=None):
    """Put the photos of a loose-photo question into a listing or a kept post."""
    if target_kind not in ("listing", "hold") or not target_id:
        return _fail("bad_target")
    hold = paste_drafts.get_photo_hold(broker_id, raw_id, now=now)
    if hold is None:
        return _gone_or_foreign(_HOLD_TABLE, raw_id, broker_id)
    pending = list(hold.get("photo_file_ids") or [])
    if target_kind == "listing":
        listing = db.get_listing(target_id)
        if (not listing or listing.get("broker_id") != broker_id
                or listing.get("status") == "deleted"):
            return _fail("bad_target")
        accepted, refused = photo_rules.can_add(photo_rules.photo_count(listing), len(pending))
        if not accepted:
            return _fail("photo_cap", photo_rules.REASON_MESSAGES.get(refused))
        if paste_drafts.claim_photo_hold(broker_id, raw_id, now=now) is None:
            return _gone_or_foreign(_HOLD_TABLE, raw_id, broker_id)
        entries = listing_photos.list_entries(listing)
        for file_id in pending[:accepted]:
            entries = listing_photos.add_entry(entries, telegram_file_id=file_id)
        db.update_listing(target_id, photos=entries)
        return {"ok": True, "listing_id": target_id, "added": accepted,
                "left": len(pending) - accepted, "total": len(entries),
                "entry_ids": [e["id"] for e in entries[-accepted:]],
                "text_vi": photo_rules.REASON_MESSAGES.get(refused, "") if refused else "",
                "open": f"/listings/{target_id}"}
    target = paste_drafts.get_paste_draft(target_id, broker_id=broker_id, now=now)
    if (target is None or not (target.get("raw_text") or "").strip()
            or target.get("source") == "duplicate_hold"):
        return _fail("bad_target")
    claimed = paste_drafts.claim_photo_hold(broker_id, raw_id, now=now)
    if claimed is None:
        return _gone_or_foreign(_HOLD_TABLE, raw_id, broker_id)
    made = _create_from_kept(broker_id, target_id, target["raw_text"], pending,
                             source=source, now=now)
    if not made.get("ok"):
        paste_drafts.restore_photo_hold(claimed)
    return made


def make_new(broker_id, raw_id, *, source, chat_id=None, now=None, allow_park=True):
    """Loose photos are not for any listing: keep them as a post waiting for its text."""
    hold = paste_drafts.claim_photo_hold(broker_id, raw_id, now=now)
    if hold is None:
        return _gone_or_foreign(_HOLD_TABLE, raw_id, broker_id)
    caption = (hold.get("caption") or "").strip()
    try:
        row, dropped = paste_drafts.create_paste_draft(
            broker_id, chat_id or hold.get("chat_id") or broker_id, raw_text=caption,
            photo_file_ids=list(hold.get("photo_file_ids") or []),
            source="text" if caption else "photo", return_dropped_row=True)
    except Exception:
        paste_drafts.restore_photo_hold(hold)
        raise
    if not allow_park and paste_drafts.is_cap_pending(row):
        # V5c: the mini app has no way to ask the cap question, so it never parks a post.
        paste_drafts.resolve_cap_pending(broker_id, row["id"], False)
        paste_drafts.restore_photo_hold(hold)
        return {"ok": False, "reason": "cap_full",
                "text_vi": f"Đang có {paste_drafts.PASTE_DRAFT_MAX} bài chờ ảnh rồi ạ. "
                           "Gửi ảnh cho một bài đang chờ hoặc hủy bớt một bài trước nhé."}
    return {"ok": True, "draft_id": row["id"], "row": row, "dropped": dropped,
            "kind": "hold" if caption else "photohold"}


def new_post(broker_id, raw_id, *, source, now=None):
    """Keep loose photos as a photo-first draft (F11 public action)."""
    result = make_new(broker_id, raw_id, source=source, now=now, allow_park=False)
    if result.get("ok"):
        result["hold_id"] = result.get("draft_id")
    return result


def take_stray(broker_id, raw_id, *, now=None):
    """Claim a loose-photo question and hand its content to the caller (bot with a caption)."""
    hold = paste_drafts.claim_photo_hold(broker_id, raw_id, now=now)
    if hold is None:
        return _gone_or_foreign(_HOLD_TABLE, raw_id, broker_id)
    return {"ok": True, "hold": hold}


def _queue_dup_closed(hold, broker_id, token, source, action, old_id=None):
    """FIXPACK (c2): a duplicate question answered off the bot (mini app) tells the bot, through
    the outbox, to take the buttons off its chat messages. The bot's own answers edit the tapped
    message themselves, so source 'bot' queues nothing. Never raises."""
    if source == "bot" or not (hold or {}).get("messages"):
        return
    try:
        notice = dupupdate.is_notice_hold(hold)
        old = db.get_listing(old_id or (hold.get("old_ids") or [None])[0]) if notice else None
        old_is_draft = bool(old and old.get("status") in DRAFT_STATUSES)
        if action == "update":
            words = "Gộp vào nháp kia" if old_is_draft else "Cập nhật căn cũ"
        elif action == "keep_old":
            words = "Bỏ tin mới, giữ căn cũ"
        else:
            words = ("Giữ riêng" if old_is_draft else "Vẫn giữ tin mới") if notice else "Tạo tin mới"
        db.queue_notification("dup_question_closed", payload={
            "broker_id": broker_id, "token": token, "note": f"Đã xử lý trên app: {words}"})
    except Exception:
        log.debug("could not queue duplicate question close", exc_info=True)


def _dup_inputs(hold, post, *, photo_hashes=None, read_ai=True):
    """What a duplicate question's post brings to the old home: parsed fields, raw text,
    photos and their hashes, and the record to retire. Shared by preview and update."""
    raw_text = post.get("raw_text") or ""
    file_ids = list(post.get("photo_file_ids") or [])
    if hold.get("held_kind") == "paste_draft":
        if read_ai:
            from ai import listing_ai
            parsed = listing_ai.read_listing(raw_text, photo_count=len(file_ids)).get("fields") or {}
        else:
            parsed = _parsed_of(post)
        photos, source_listing_id, paste_draft_id = file_ids, None, hold["draft_id"]
    else:
        parsed = post.get("parsed") or {}
        photos, source_listing_id, paste_draft_id = (post.get("photos") or []), hold["draft_id"], None
    hashes = {}
    if hold.get("held_kind") != "paste_draft":
        hashes.update(listing_photo_hashes(post))      # CXDRAFT: hashes already stored
    else:
        # DUPHASH 02/12: hashes the bot computed when it held the post. Without them a
        # re-forwarded identical album was announced as "+5 ảnh mới" and then added 0.
        hashes.update(paste_drafts.paste_draft_photo_hashes(post))
    hashes.update(photo_hashes or {})
    return {"parsed": parsed, "raw_text": raw_text, "file_ids": file_ids, "photos": photos,
            "photo_hashes": hashes, "source_listing_id": source_listing_id,
            "paste_draft_id": paste_draft_id}


def dup_preview(broker_id, token, old_id=None, *, photo_hashes=None, now=None):
    """DUPUPDATE2 L3: the change list of one open duplicate question against one old home
    (``dupupdate.dup_update_preview``), the same for the bot message and the mini app.
    None when the question or the old home is gone or not this broker's."""
    hold = dupupdate.get_duplicate_hold(broker_id, token)
    if not hold or hold.get("status") != "open":
        return None
    old_ids = list(hold.get("old_ids") or [])
    old_id = old_id or (old_ids[0] if old_ids else None)
    if not old_id or str(old_id).startswith("pd:") or (old_ids and old_id not in old_ids):
        return None
    old = db.get_listing(old_id)
    if not old or old.get("broker_id") != broker_id:
        return None
    post = _dup_post(hold, broker_id, _now(now))
    if post is None:
        return None
    # The paste-draft post is read by the rule parser here (no AI call per question); the
    # update reads it with the AI, as before.
    got = _dup_inputs(hold, post, photo_hashes=photo_hashes, read_ai=False)
    return dupupdate.dup_update_preview(got["parsed"], got["photos"], old_id,
                                        photo_hashes=got["photo_hashes"])


_MONEY_FIELDS = ("price_vnd", "management_fee", "deposit", "electricity_price", "water_price")


def _preview_value(field, value):
    from db import money
    if isinstance(value, (list, tuple)):
        return ", ".join(str(v) for v in value)
    if isinstance(value, bool):
        return "có" if value else "không"
    if field in _MONEY_FIELDS and isinstance(value, (int, float)):
        return money.format_vnd(value) or str(value)
    if field == "area_m2" and isinstance(value, (int, float)):
        return f"{value:g}m²"
    if isinstance(value, float):
        return f"{value:g}"
    # L4b: coded values read as words, from the one table the web screen also says (db/listing_rules.py)
    return str(listing_rules.listing_value_label(field, value))


def preview_lines(preview):
    """The bot's change list ("Giá: 8,6tr → 9,6tr", "+3 ảnh mới"), plain text, one per line.
    English source of the wording (the broker bot speaks Vietnamese only, no phrase table):
    "<Field>: old → new", "<Field>: new (added)", "+N new photos", "N photos already there, skipped"."""
    if not preview:
        return []
    lines = [f"{c['label']}: {_preview_value(c['field'], c['old'])} → "
             f"{_preview_value(c['field'], c['new'])}" for c in preview.get("change") or []]
    lines += [f"{f['label']}: {_preview_value(f['field'], f['value'])} (thêm mới)"
              for f in preview.get("fill") or []]
    if preview.get("photos_new"):
        lines.append(f"+{preview['photos_new']} ảnh mới")
    if preview.get("photos_dup"):
        lines.append(f"{preview['photos_dup']} ảnh đã có, bỏ qua")
    return lines


def dup_update(broker_id, token, old_id=None, *, source, photo_hashes=None, now=None,
               accept_fields=dupupdate.ALL_CHANGES, accept_fill=None, add_photos=True):
    """'Cập nhật tất cả': add the new photos, fill what the old home lacks and take the new
    value of every changed field (DUPUPDATE2 L3; ``accept_fields`` = a set picks fields,
    None = the old per-field conflict questions). L4b: ``accept_fill`` (set of empty fields to
    fill, None = all) and ``add_photos`` are the mini app's "Sẽ tự thêm" ticks."""
    hold = dupupdate.get_duplicate_hold(broker_id, token)
    if hold is None:
        return _gone_or_foreign(_DUP_TABLE, token, broker_id)
    if hold.get("status") != "open":
        return _fail("gone")
    old_ids = list(hold.get("old_ids") or [])
    old_id = old_id or (old_ids[0] if old_ids else None)
    if not old_id or (old_ids and old_id not in old_ids):
        return _fail("bad_target")
    post = _dup_post(hold, broker_id, _now(now))
    if post is None:
        return _fail("gone")
    if not dupupdate.claim_duplicate_hold(broker_id, token):
        return _fail("gone")
    got = _dup_inputs(hold, post, photo_hashes=photo_hashes)
    parsed, raw_text, file_ids, photos = got["parsed"], got["raw_text"], got["file_ids"], got["photos"]
    source_listing_id, paste_draft_id = got["source_listing_id"], got["paste_draft_id"]
    target = db.get_listing(old_id) if not str(old_id).startswith("pd:") else None
    # CXDRAFT: a draft target is kept a draft for the new questions (notice / Cần xem: chat_id NULL).
    # Questions the bot asked before saving (chat_id set) keep DUPUPDATE Q4: the filled draft is published.
    into_draft = bool(target and target.get("status") in DRAFT_STATUSES
                      and dupupdate.is_notice_hold(hold))
    try:
        result = db.update_listing_from_duplicate(
            broker_id, old_id, parsed=parsed, raw_text=raw_text, photos=photos,
            photo_hashes=got["photo_hashes"], source=source,
            source_listing_id=source_listing_id, paste_draft_id=paste_draft_id,
            publish=not into_draft, accept_fields=accept_fields, accept_fill=accept_fill,
            add_photos=add_photos)
    except Exception:
        dupupdate.reopen_duplicate_hold(broker_id, token)
        raise
    if not result.get("ok"):
        dupupdate.reopen_duplicate_hold(broker_id, token)
        return _fail("bad_target", "Tin cũ không còn nữa.")
    if not into_draft and (db.get_listing(old_id) or {}).get("status") == "submitted":
        # Khanh 20/11: sending the home again is a fresh "still free" confirmation, even when
        # the update did not reopen it (a reopen already stamps confirmed_at).
        db.refresh_listing(old_id, broker_id, "available", source=source, avail_kind="repost")
    opened = _form_path(db.get_listing(old_id)) if into_draft else f"/listings/{old_id}"
    _queue_dup_closed(hold, broker_id, token, source, "update", old_id)
    return {"ok": True, "listing_id": old_id, "result": result, "file_ids": file_ids,
            "paste_draft_id": paste_draft_id, "open": opened, "into_draft": into_draft}


def dup_new(broker_id, token, *, source, now=None):
    """'Vẫn tạo tin mới': the held post becomes its own unsaved listing; the question is
    always closed (spec section 1: it used to stay open after a bot restart)."""
    hold = dupupdate.get_duplicate_hold(broker_id, token)
    if hold is None:
        return _gone_or_foreign(_DUP_TABLE, token, broker_id)
    if hold.get("status") != "open":
        return _fail("gone")
    post = _dup_post(hold, broker_id, _now(now))
    if post is None:
        dupupdate.claim_duplicate_hold(broker_id, token)
        return _fail("gone")
    if hold.get("held_kind") == "paste_draft":
        photos = list(post.get("photo_file_ids") or [])
        if photos:
            refusal = listing_rules.listing_rate_limit_attempt(
                broker_id, source=source, album_key=post["id"], subject="Ảnh")
            if refusal:
                return _fail("rate_limited", refusal.get("text_vi"))
    if not dupupdate.claim_duplicate_hold(broker_id, token):
        return _fail("gone")
    if hold.get("held_kind") != "paste_draft":
        _queue_dup_closed(hold, broker_id, token, source, "new")
        return {"ok": True, "listing_id": hold["draft_id"], "kept": False,
                "open": f"/listings/{hold['draft_id']}"}
    if not photos:
        # Nothing to build a listing from yet: the post goes back to waiting for photos.
        paste_drafts.set_paste_draft_duplicate_of(broker_id, hold["draft_id"], None)
        _queue_dup_closed(hold, broker_id, token, source, "new")
        return {"ok": True, "listing_id": None, "kept": True, "draft_id": hold["draft_id"]}
    row = paste_drafts.claim_paste_draft(broker_id, hold["draft_id"], now=now)
    if row is None:
        dupupdate.reopen_duplicate_hold(broker_id, token)
        return _fail("gone")
    try:
        made = _make_listing_from(broker_id, row.get("raw_text") or "", photos)
    except Exception:
        paste_drafts.restore_paste_draft(row)
        dupupdate.reopen_duplicate_hold(broker_id, token)
        raise
    if not made.get("ok"):
        paste_drafts.restore_paste_draft(row)
        dupupdate.reopen_duplicate_hold(broker_id, token)
        return made
    made["kept"] = False
    made["paste_draft_id"] = row["id"]
    _carry_answer(broker_id, made.get("listing_id"), hold.get("old_ids") or [])
    _queue_dup_closed(hold, broker_id, token, source, "new")
    return made


STILL_FREE_QUESTION = "Căn này vẫn còn trống phải không ạ?"


def dup_keep_old(broker_id, token, old_id=None, *, still_available, source, now=None):
    """'Bỏ tin mới, giữ căn cũ' (Khanh 20/11), the one rule for the bot and the mini app.

    The held new post is dropped (paste draft deleted, unsaved listing removed, a saved one
    marked deleted as a duplicate of the old home), the question closes (it leaves Cần xem), and
    the old home's data stays as it is. The broker's answer to "Căn này vẫn còn trống?" is then
    recorded on the old home: still_available=True -> db.refresh_listing (confirmed_at = now,
    audit-logged); False -> the usual 'rented' status change (listing_rules.change_listing_status)."""
    if not isinstance(still_available, bool):
        return _fail("bad_target")
    hold = dupupdate.get_duplicate_hold(broker_id, token)
    if hold is None:
        return _gone_or_foreign(_DUP_TABLE, token, broker_id)
    if hold.get("status") != "open":
        return _fail("gone")
    old_ids = list(hold.get("old_ids") or [])
    old_id = old_id or (old_ids[0] if old_ids else None)
    if not old_id or str(old_id).startswith("pd:") or (old_ids and old_id not in old_ids):
        return _fail("bad_target")
    old = db.get_listing(old_id)
    if not old or old.get("broker_id") != broker_id or old.get("status") == "deleted":
        return _fail("bad_target", "Tin cũ không còn nữa.")
    if still_available and old.get("status") != "submitted":
        # DEBTGATE (gate review 01/12): "still available" puts a rented/expired home back on the market; a broker
        # with an overdue fee is refused BEFORE the hold is claimed, so the question stays open after paying.
        refusal = listing_rules.debt_refusal(broker_id)
        if refusal:
            return {**refusal, "reason": "debt_overdue", "listing_id": old_id,
                    "text_vi": listing_rules.listing_status_refusal_text("debt_overdue", broker_id)}
    if not dupupdate.claim_duplicate_hold(broker_id, token):
        return _fail("gone")
    draft_id = hold.get("draft_id")
    if hold.get("held_kind") == "paste_draft":
        paste_drafts.delete_paste_draft(draft_id, broker_id=broker_id)
    else:
        new = db.get_listing(draft_id)
        if (new and new.get("broker_id") == broker_id and new.get("status") != "deleted"
                and not db.discard_unsubmitted_draft(draft_id, broker_id)):
            with listing_history.change_source("dedup_merge", actor_id=broker_id, src_listing_id=old_id,
                                               src_broker_id=broker_id):
                db.update_listing(draft_id, status="deleted", duplicate_of=old_id)
            dupupdate.close_holds_for_gone_listing(draft_id)
    if still_available:
        status_result = {"ok": True, "kind": "refreshed"}
        if old.get("status") == "rented":
            status_result = listing_rules.change_listing_status(
                broker_id, old_id, "submitted", source=source)
        if status_result.get("ok"):
            db.refresh_listing(old_id, broker_id, "available", source=source, avail_kind="repost")
            status_result = {"ok": True, "kind": "refreshed"}
    else:
        status_result = listing_rules.change_listing_status(broker_id, old_id, "rented", source=source)
    _queue_dup_closed(hold, broker_id, token, source, "keep_old", old_id)
    return {"ok": True, "listing_id": old_id, "kind": "rented" if not still_available else "available",
            "status_result": status_result, "dropped_id": draft_id,
            "held_kind": hold.get("held_kind"), "open": f"/listings/{old_id}"}


def dup_drop(broker_id, token, *, source, now=None):
    """Discard a held same-post copy without changing the old listing."""
    hold = dupupdate.get_duplicate_hold(broker_id, token)
    if hold is None:
        return _gone_or_foreign(_DUP_TABLE, token, broker_id)
    if hold.get("status") != "open" or hold.get("question_kind") != "same_post":
        return _fail("gone")
    if not dupupdate.claim_duplicate_hold(broker_id, token):
        return _fail("gone")
    draft_id = hold.get("draft_id")
    if hold.get("held_kind") == "paste_draft":
        paste_drafts.delete_paste_draft(draft_id, broker_id=broker_id)
    else:
        draft = db.get_listing(draft_id)
        if (draft and draft.get("broker_id") == broker_id
                and draft.get("status") != "deleted"):
            if not db.discard_unsubmitted_draft(draft_id, broker_id):
                db.update_listing(draft_id, status="deleted")
                dupupdate.close_holds_for_gone_listing(draft_id)
    _queue_dup_closed(hold, broker_id, token, source, "drop")
    return {"ok": True, "dropped_id": draft_id,
            "held_kind": hold.get("held_kind")}


def dup_sibling(broker_id, token, answer, *, source, now=None):
    """Make the held post a distinct home after reading its unit or floor."""
    parsed_answer = listing_parser.parse_listing(answer or "").get("fields") or {}
    unit_number = parsed_answer.get("unit_number")
    if not unit_number:
        from intake.normalize import extract_unit
        unit_number = extract_unit(answer or "")
    floor_number = parsed_answer.get("floor_number")
    if unit_number in (None, "") and floor_number in (None, ""):
        return _fail("empty_text")
    hold = dupupdate.get_duplicate_hold(broker_id, token)
    if hold is None:
        return _gone_or_foreign(_DUP_TABLE, token, broker_id)
    if hold.get("status") != "open" or hold.get("question_kind") != "same_post":
        return _fail("gone")
    old_ids = list(hold.get("old_ids") or [])
    post = _dup_post(hold, broker_id, _now(now))
    if post is None or not dupupdate.claim_duplicate_hold(broker_id, token):
        return _fail("gone")
    if hold.get("held_kind") == "paste_draft":
        row = paste_drafts.claim_paste_draft(broker_id, hold["draft_id"], now=now)
        if row is None:
            dupupdate.reopen_duplicate_hold(broker_id, token)
            return _fail("gone")
        made = _make_listing_from(
            broker_id, row.get("raw_text") or "", row.get("photo_file_ids") or [])
        if not made.get("ok"):
            paste_drafts.restore_paste_draft(row)
            dupupdate.reopen_duplicate_hold(broker_id, token)
            return made
        listing_id = made["listing_id"]
    else:
        listing_id = hold.get("draft_id")
        row = db.get_listing(listing_id)
        if not row or row.get("broker_id") != broker_id:
            dupupdate.reopen_duplicate_hold(broker_id, token)
            return _fail("gone")
        made = {"ok": True, "listing_id": listing_id}
    listing = db.get_listing(listing_id)
    parsed = dict((listing or {}).get("parsed") or {})
    if unit_number not in (None, ""):
        parsed["unit_number"] = unit_number
    if floor_number not in (None, ""):
        parsed["floor_number"] = floor_number
    db.update_listing(listing_id, parsed=parsed)
    _carry_answer(broker_id, listing_id, old_ids)
    _queue_dup_closed(hold, broker_id, token, source, "new")
    return {**made, "ok": True, "listing_id": listing_id,
            "open": f"/listings/{listing_id}"}


# ------------------------------------------------------------------ CXDRAFT
def _form_path(row):
    """The confirm form of an unsaved listing (first missing field highlighted)."""
    missing = listing_rules.missing_required_fields(row, allow_legacy_pet_friendly=True)
    field = f"?field={missing[0]['field']}" if missing else ""
    return f"/listings/{row['id']}/edit{field}"


def listing_photo_hashes(row):
    """Stored hashes of a listing's photos keyed like ``dupupdate._photo_key(entry)``.

    photo_store saves a hash under the photo's web_url; a photo that is still Telegram-only
    may be keyed ``telegram:<file_id>`` or the bare file id.
    """
    dhashes = dict(row.get("photo_hashes") or {})
    phashes = dict(row.get("photo_phashes") or {})
    out = {}
    for entry in listing_photos.list_entries(row):
        file_id = entry.get("telegram_file_id")
        for cand in (entry.get("web_url"), ("telegram:" + file_id) if file_id else None, file_id):
            if not cand:
                continue
            pair = tuple(v for v in (dhashes.get(cand), phashes.get(cand)) if v)
            if pair:
                out[dupupdate._photo_key(entry)] = pair
                break
    return out


def _hash_groups(row):
    return db.listing_hash_groups(row)


def _age_key(row):
    return (row.get("created_at") or 0, str(row.get("id")))


def _find_match(broker_id, row):
    """The one rule (db.find_duplicate_listing), published homes first.

    Pass 1 skips drafts. A draft with no published match gets pass 2 over every home and keeps
    only an OLDER draft (the newer one asks, so a pair is asked once). A listing that is already
    published only takes pass 1: a draft like it asks on itself, naming it.
    """
    kwargs = dict(parsed=row.get("parsed") or {}, raw_text=row.get("raw_text") or "",
                  photo_hashes=_hash_groups(row), exclude_id=row["id"])
    found = db.find_duplicate_listing(broker_id, skip_statuses=DRAFT_STATUSES, **kwargs)
    if found:
        ids = [c["id"] for c in (found.get("candidates") or [found])
               if c.get("status") not in DRAFT_STATUSES]
        ids = list(dict.fromkeys([found["id"]] + ids))
        return {"old_ids": ids[:3], "match_by": found.get("match_by"), "into_draft": False}
    if row.get("status") not in DRAFT_STATUSES:
        return None
    found = db.find_duplicate_listing(broker_id, **kwargs)
    if not found:
        return None
    me = _age_key(row)

    def older_draft(cand):
        return cand.get("status") in DRAFT_STATUSES and _age_key(cand) < me
    if not older_draft(found):
        return None
    ids = list(dict.fromkeys([found["id"]] + [c["id"] for c in (found.get("candidates") or [])
                                               if older_draft(c)]))
    return {"old_ids": ids[:3], "match_by": found.get("match_by"), "into_draft": True}


def _asked_before(broker_id, listing_id, statuses):
    return any(h.get("status") in statuses
               for h in dupupdate.list_holds_for_draft(broker_id, listing_id))


def _carry_answer(broker_id, listing_id, old_ids):
    """The question about (this post, these old homes) was answered while the post was still a
    paste draft; write it on the new listing as an answered row so the after-save check knows."""
    if not listing_id or not old_ids:
        return
    try:
        new = dupupdate.create_duplicate_hold(broker_id, listing_id, "listing", old_ids)
        dupupdate.mark_duplicate_hold(broker_id, new["token"], status="answered")
    except Exception:
        log.warning("carry of the answered duplicate question failed for %s", listing_id,
                    exc_info=True)


def _answered_old_ids(broker_id, listing_id):
    """Old homes already asked about and answered/kept for this listing."""
    ids = set()
    for h in dupupdate.list_holds_for_draft(broker_id, listing_id):
        if h.get("status") in ("answered", "kept"):
            ids.update(h.get("old_ids") or [])
    return ids


def answered_old_ids(broker_id, listing_id):
    """Durable old-home decisions shared by every duplicate entry point.

    Keep the status rule in ``_answered_old_ids`` so web, bot and after-save
    checks cannot drift apart or fall back to Telegram ``user_data``.
    """
    return _answered_old_ids(broker_id, listing_id)


def drop_answered(broker_id, listing_id, dup):
    """REASKFIX: the one filter every ask-path runs before asking. ``dup`` is a
    ``find_duplicate_listing`` result (or None); drop old homes the broker already
    answered "căn khác"/kept for this listing. Returns the narrowed result or None."""
    if not dup:
        return dup
    covered = answered_old_ids(broker_id, listing_id)
    if not covered:
        return dup
    candidates = dup.get("candidates") or [dup]
    fresh = [c for c in candidates if c.get("id") not in covered]
    if not fresh:
        return None
    if len(fresh) == len(candidates):
        return dup
    out = dict(fresh[0])
    if len(fresh) > 1:
        out["candidates"] = fresh
    return out


# DUPEXP 21/11: statuses of a question that ran out of time without losing the post.
PARKED_STATUSES = ("parked", "expired")


def possible_duplicate(broker_id, row):
    """The label of a home whose duplicate question was never answered (``None`` when there is none):
    ``{"old_id", "old_title", "label_vi"}``.  One rule for the bot, Nháp, the detail and Cần xem.

    The old home is the first one the closed question named that still exists; a draft that has no such
    question falls back to what the shared check (``draft_match``) finds.  A broker's answer ("Căn
    khác" / "Cùng căn") removes the label; publishing a draft removes it too, but a home that was
    already published when its question ran out keeps it."""
    try:
        if not row or row.get("broker_id") != broker_id:
            return None
        status = row.get("status")
        if status not in DRAFT_STATUSES + ("submitted",):
            return None
        holds = dupupdate.list_holds_for_draft(broker_id, row["id"])
        if any(h.get("status") in ("answered", "kept") for h in holds):
            return None
        wanted = ("parked_pub",) if status == "submitted" else PARKED_STATUSES + ("parked_pub",)
        closed = [h for h in holds if h.get("status") in wanted]
        old = None
        for hold in reversed(closed):
            for old_id in hold.get("old_ids") or []:
                if str(old_id).startswith("pd:") or old_id == row["id"]:
                    continue
                old = _old_record(broker_id, old_id, None)
                if old:
                    break
            if old:
                break
        if old is None and status in DRAFT_STATUSES and not closed:
            return None
        if old is None:
            match = draft_match(broker_id, row) if status in DRAFT_STATUSES else None
            old = _old_record(broker_id, match["old_ids"][0], None) if match else None
        if old is None:
            return None
        name = listing_rules.listing_display_name(old.get("parsed") or {})
        action = "compare" if status == "submitted" else "canxem"  # the UI only draws the button named here
        return {"old_id": old["id"], "old_title": name, "label_vi": "Có thể trùng căn " + name,
                "action": action}
    except Exception:  # a label must never break a list
        log.debug("possible_duplicate failed for %s", (row or {}).get("id"), exc_info=True)
        return None


_MATCH_CACHE = {}          # TODAYFIX 13/12: in-process only, no table
_MATCH_CACHE_MAX = 512
_MATCH_CACHE_LOCK = threading.Lock()


def _catalog_signature(broker_id):
    """What the broker's home list looks like: count + newest updated_at + sizes of the fields the
    duplicate rule reads. Any add, edit, status change or photo-hash change moves it."""
    with closing(db.connect()) as conn:
        return tuple(conn.execute(
            "SELECT COUNT(*), MAX(updated_at), SUM(LENGTH(parsed)), SUM(LENGTH(raw_text)),"
            " SUM(LENGTH(COALESCE(photo_hashes,''))), SUM(LENGTH(COALESCE(photo_phashes,''))),"
            " SUM(LENGTH(status)), SUM(LENGTH(COALESCE(duplicate_of,'')))"
            " FROM tg_listings WHERE broker_id = ? AND status != 'deleted'", (broker_id,)).fetchone())


def _draft_signature(row):
    blob = json.dumps([row.get("id"), row.get("updated_at"), row.get("status"), row.get("duplicate_of"),
                       row.get("raw_text"), row.get("parsed"), _hash_groups(row)],
                      sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()


def _find_match_cached(broker_id, row):
    """_find_match, remembered until the draft or the broker's home list changes (same result as before)."""
    from core import config
    key = (config.DB_PATH, broker_id, row["id"], _draft_signature(row))
    sig = _catalog_signature(broker_id)
    with _MATCH_CACHE_LOCK:
        hit = _MATCH_CACHE.get(key)
    if hit is not None and hit[0] == sig:
        return copy.deepcopy(hit[1])
    found = _find_match(broker_id, row)
    with _MATCH_CACHE_LOCK:
        if len(_MATCH_CACHE) >= _MATCH_CACHE_MAX:
            _MATCH_CACHE.pop(next(iter(_MATCH_CACHE)))
        _MATCH_CACHE[key] = (sig, copy.deepcopy(found))
    return found


def draft_match(broker_id, row):
    """Does this unsaved draft look like another home of the broker? None or
    ``{"old_ids", "match_by", "into_draft"}``. The only place Cần xem asks."""
    if (not row or row.get("broker_id") != broker_id or row.get("status") not in DRAFT_STATUSES
            or row.get("duplicate_of")):
        return None
    if _asked_before(broker_id, row["id"], ("open", "answered", "kept")):
        return None
    try:
        return _find_match_cached(broker_id, row)
    except Exception:
        log.warning("draft_match failed for %s", row.get("id"), exc_info=True)
        return None


def _published_match(broker_id, row):
    """DUPEXP 21/11: a PUBLISHED home that carries the label "có thể trùng căn ..." compares with that
    old home on the same screen as a draft (Cần xem never lists it).  None when it has no label."""
    if not row or row.get("status") != "submitted":
        return None
    label = possible_duplicate(broker_id, row)
    if not label:
        return None
    return {"old_ids": [label["old_id"]], "match_by": "parked", "into_draft": False}


def _match_for(broker_id, row):
    return draft_match(broker_id, row) or _published_match(broker_id, row)


def notice_duplicate(broker_id, listing_id):
    """Report-after-saving check for a new listing of any status (CXDRAFT). Writes ONE durable
    question (a ``listing_duplicate_holds`` row) per new listing and returns it, else None.
    Never raises and never waits: a failing check means no question, the post stays saved."""
    try:
        row = db.get_listing(listing_id)
        if (not row or row.get("broker_id") != broker_id or row.get("duplicate_of")
                or row.get("status") not in DRAFT_STATUSES + ("submitted",)):
            return None
        if _asked_before(broker_id, listing_id, ("open", "expired", "parked", "parked_pub")):
            return None
        holds = dupupdate.list_holds_for_draft(broker_id, listing_id)
        if holds and all(h.get("status") == "stale" for h in holds):
            # TAIL4: every earlier question was closed by the system (stale, e.g. asked on info before the
            # photos landed): ask once more, naming only an old home no earlier question named.
            named = {i for h in holds for i in (h.get("old_ids") or [])}
            match = _find_match(broker_id, row)
            fresh = [i for i in (match or {}).get("old_ids", []) if i not in named]
            if not fresh:
                return None
            return dupupdate.create_duplicate_hold(broker_id, listing_id, "listing", fresh)
        covered = _answered_old_ids(broker_id, listing_id)
        if _asked_before(broker_id, listing_id, ("answered", "kept")) and not covered:
            return None
        same = db.find_same_post(
            broker_id, raw_text=row.get("raw_text") or "",
            photo_hashes=db.listing_hash_groups(row), exclude_id=listing_id)
        if same and not covered:
            return dupupdate.create_duplicate_hold_once(
                broker_id, listing_id, [same["id"]], question_kind="same_post")
        match = _find_match(broker_id, row)
        if not match:
            return None
        if covered:
            # Answered already (e.g. on the paste draft): only a DIFFERENT old home asks again.
            fresh = [i for i in match["old_ids"] if i not in covered]
            if not fresh:
                return None
            return dupupdate.create_duplicate_hold(broker_id, listing_id, "listing", fresh)
        return dupupdate.create_duplicate_hold_once(broker_id, listing_id, match["old_ids"])
    except Exception:
        log.warning("notice_duplicate failed for %s", listing_id, exc_info=True)
        return None


_notifier = None


def set_duplicate_notifier(fn):
    """The bot registers ``async fn(broker_id, hold)`` here; None turns it off."""
    global _notifier
    _notifier = fn


def get_duplicate_notifier():
    return _notifier


async def notice_and_notify(broker_id, listing_id):
    """notice_duplicate, then tell the broker through the registered notifier (never raises).
    No notifier registered = off: nothing is written, so the next checker can still tell the broker."""
    if _notifier is None:
        return None
    hold = await asyncio.to_thread(notice_duplicate, broker_id, listing_id)
    if hold and _notifier is not None:
        try:
            await _notifier(broker_id, hold)
        except Exception:
            log.warning("duplicate notifier failed for %s", listing_id, exc_info=True)
    return hold


def _own_draft(broker_id, listing_id, allow_published=False):
    row = db.get_listing(listing_id)
    if not row or row.get("broker_id") != broker_id:
        return None, _fail("not_found")
    if row.get("status") not in DRAFT_STATUSES and not (
            allow_published and _published_match(broker_id, row)):
        return None, _fail("gone")
    return row, None


def draft_update(broker_id, listing_id, old_id=None, *, source, now=None):
    """'Cập nhật căn cũ' / 'Gộp vào nháp kia' on an unsaved draft: the same dup_update."""
    row, err = _own_draft(broker_id, listing_id, allow_published=True)
    if err:
        return err
    match = _match_for(broker_id, row)
    if not match:
        return _fail("gone")
    old_id = old_id or match["old_ids"][0]
    if old_id not in match["old_ids"]:
        return _fail("bad_target")
    hold = dupupdate.create_duplicate_hold(broker_id, listing_id, "listing", match["old_ids"])
    try:
        result = dup_update(broker_id, hold["token"], old_id, source=source, now=now,
                            photo_hashes=listing_photo_hashes(row))
    except Exception:
        dupupdate.claim_duplicate_hold(broker_id, hold["token"], status="expired")
        raise
    if not result.get("ok"):
        dupupdate.claim_duplicate_hold(broker_id, hold["token"], status="expired")
    return result


def draft_keep(broker_id, listing_id, *, source, now=None):
    """'Giữ làm căn mới' / 'Giữ riêng': the question is closed for good, the draft stays."""
    row, err = _own_draft(broker_id, listing_id, allow_published=True)
    if err:
        return err
    dupupdate.keep_draft_hold(broker_id, listing_id)
    return {"ok": True, "listing_id": listing_id, "open": _form_path(row)}


def delete_draft(broker_id, listing_id, *, source):
    """Throw an unsaved draft away; a published listing is refused."""
    listing = db.get_listing(listing_id)
    if not listing or listing.get("broker_id") != broker_id or listing.get("status") == "deleted":
        return _fail("not_found" if listing and listing.get("broker_id") != broker_id else "gone")
    if listing.get("status") not in DRAFT_STATUSES:
        return _fail("bad_target", "Căn này đã đăng, không xóa ở đây được ạ.")
    done = listing_rules.change_listing_status(broker_id, listing_id, "deleted", source=source)
    if not done.get("ok"):
        return _fail("gone")
    return {"ok": True}


# ------------------------------------------------------------------ the 5-post-cap question (V5c)
def cap_question_text(row, broker_id, now=None):
    """Words of the question, one place for the bot message and the web detail."""
    from core.utils import get_pronoun
    new, old = paste_drafts.cap_labels(row, broker_id, now=now)
    pn = get_pronoun(broker_id)
    return (f"{pn.capitalize()} đang có {paste_drafts.PASTE_DRAFT_MAX} bài chờ ảnh rồi nên em chưa giữ "
            f"thêm được bài này: {new}.\nEm bỏ bài cũ nhất ({old}) để giữ bài mới nhé?")


CAP_CLOSED_YES = "Đã trả lời trên ứng dụng: bỏ bài cũ, giữ bài mới."
CAP_CLOSED_NO = "Đã trả lời trên ứng dụng: giữ như cũ, không lưu bài mới."


def cap_answer(broker_id, draft_id, accept, *, source, now=None):
    """Answer the cap question (web). Same store call as the bot buttons; the bot messages that
    carry the question lose their buttons through the outbox."""
    done = paste_drafts.resolve_cap_pending(broker_id, draft_id, accept, now=now)
    if done is None:
        return _gone_or_foreign(_DRAFT_TABLE, draft_id, broker_id)
    if source != "bot" and done.get("messages"):
        db.queue_notification("cap_question_closed", payload={
            "broker_id": broker_id, "messages": done["messages"],
            "note": CAP_CLOSED_YES if accept else CAP_CLOSED_NO})
    return {"ok": True, "kept": bool(accept)}


# ------------------------------------------------------------------ stale drafts (CANXEM2)
def draft_nudge_text(count):
    return (f"Còn {count} căn nháp chưa xong từ hơn {DRAFT_NUDGE_DAYS} ngày trước. "
            "Mở Cần xem để hoàn tất hoặc xóa nhé, em chỉ nhắc một lần thôi ạ.")


def draft_nudges_due(now=None):
    """[{broker_id, count}]: brokers with draft listings untouched >= 7 days that were never nudged.
    Each draft is nudged once, ever; ``count`` is every stale draft of that broker (one merged message)."""
    now = _now(now)
    from contextlib import closing
    cutoff = now - DRAFT_NUDGE_DAYS * DAY
    per = {}
    with closing(db.connect()) as conn:
        rows = conn.execute(
            "SELECT l.id, l.broker_id, COALESCE(l.updated_at, l.created_at) AS touched, "
            "(SELECT 1 FROM draft_nudges n WHERE n.listing_id = l.id) AS done "
            "FROM tg_listings l WHERE l.status IN ('draft', 'pending_info')").fetchall()
        for row in rows:
            if row["touched"] is None or row["touched"] > cutoff:
                continue
            slot = per.setdefault(row["broker_id"], {"count": 0, "fresh": []})
            slot["count"] += 1
            if not row["done"]:
                slot["fresh"].append(row["id"])
        out = []
        for broker_id, slot in per.items():
            if not slot["fresh"]:
                continue
            conn.executemany(
                "INSERT OR IGNORE INTO draft_nudges (listing_id, broker_id, nudged_at) VALUES (?, ?, ?)",
                [(lid, broker_id, now) for lid in slot["fresh"]])
            out.append({"broker_id": broker_id, "count": slot["count"]})
        conn.commit()
    return out


# ------------------------------------------------------------------ expiry
def _park_expired_hold(hold, now):
    """AICAP 03/12: called by an hourly job with no caller; the AI read of the parked post counts for its owner."""
    from ai import ai_budget
    with ai_budget.owner_context(hold.get("broker_id")):
        return _park_expired_hold_inner(hold, now)


def _park_expired_hold_inner(hold, now):
    """DUPEXP 21/11: a duplicate question nobody answered in 3 days never loses the post.
    A post still kept as a paste draft becomes a draft listing (through the shared core); a draft
    listing stays a draft; a published listing stays published.  The closed question keeps the old home so the label
    can name it.  Returns ``{"parked": "draft"|"published", "listing_id", "label"}`` or None
    (nothing could be saved: the paste draft is left untouched)."""
    broker_id = hold["broker_id"]
    if hold.get("held_kind") == "paste_draft":
        draft = paste_drafts.get_paste_draft(hold["draft_id"], broker_id=broker_id, now=0)
        if not draft:
            return None
        raw = draft.get("raw_text") or ""
        photos = list(draft.get("photo_file_ids") or [])
        accepted, _refused = photo_rules.can_add(0, len(photos))
        photos = photos[:accepted]
        made = create_draft_listing(
            broker_id, [raw], photos, read_intake(raw, len(photos)),
            paste_draft_id=draft["id"], forward_source=draft.get("forward_source"))
        if not made.get("ok"):
            return None
        listing_id = made["listing_id"]
        dupupdate.park_hold(broker_id, hold["token"], listing_id, "parked")
        row = db.get_listing(listing_id)
        return {"parked": "draft", "listing_id": listing_id, "entry_ids": [e["id"] for e in made["entries"]],
                "label": (_label(row) if row else "") or "tin trùng"}
    row = db.get_listing(hold["draft_id"])
    if not row or row.get("broker_id") != broker_id or row.get("status") == "deleted":
        return None
    if row.get("status") == "submitted":
        dupupdate.park_hold(broker_id, hold["token"], row["id"], "parked_pub")
        return {"parked": "published", "listing_id": row["id"], "label": _label(row) or "tin trùng"}
    if row.get("status") in DRAFT_STATUSES:
        return {"parked": "draft", "listing_id": row["id"], "label": _label(row) or "tin trùng"}
    return None


def expire_due(now=None):
    """Close what passed its time limit (5 days kept photos, 3 days duplicate questions); every item is returned exactly once (the bot tells the broker).

    Kept posts are closed by the older digest path (``expired_for_digest``), drafts never expire.
    """
    now = _now(now)
    told = []
    for hold in paste_drafts.expire_photo_holds(now=now):
        suggested = hold.get("suggested_listing_id")
        listing = db.get_listing(suggested) if suggested else None
        label = ("ảnh cho " + _label(listing)) if listing and _label(listing) else (
            "%s lẻ chờ chọn bài" % _photos_word(len(hold.get("photo_file_ids") or [])))
        told.append({"broker_id": hold["broker_id"], "kind": "stray", "id": hold["id"],
                     "label": label})
    for hold in dupupdate.expire_duplicate_holds_listed(now=now):
        try:
            post = _dup_post(hold, hold["broker_id"], now)
        except Exception:  # a label must never break the expiry
            post = None
        item = {"broker_id": hold["broker_id"], "kind": "dup", "id": hold["token"],
                "messages": hold.get("messages") or [],
                "label": (_label(post) if post else "") or "tin trùng"}
        try:
            parked = _park_expired_hold(hold, now)
        except Exception:  # the post stays where it is: nothing is lost
            log.warning("parking an expired duplicate question failed", exc_info=True)
            parked = None
        if parked:
            item.update(parked)
        told.append(item)
    return told


def expiry_notice(count, labels=None, *, parked=None, published=None, pn=None):
    """One merged text; with ``labels`` it names each item (at most 3, rest counted).

    ``count``/``labels`` are what was DROPPED.  ``parked`` are the post names that went to Nháp
    (DUPEXP 21/11: a duplicate question nobody answered never loses the post), ``published`` the
    published homes that stay published with the label.  The expiry job closes every row exactly
    once, so a label is never announced twice."""
    def _names(values):
        names = []
        for label in values or []:
            label = " ".join(str(label or "").split())
            if label and label not in names:
                names.append(label[:60])
        return names

    def _listed(names, n):
        shown = names[:3]
        more = n - len(shown)
        return "; ".join(shown) + (("; " + f"và {more} tin khác") if more > 0 else "")

    pn = (pn + " ") if pn else ""
    parts = []
    kept = _names(parked)
    if kept:
        if len(kept) == 1:
            parts.append(f"tin {kept[0]} chờ trả lời quá 3 ngày, em để vào Nháp rồi ạ. "
                         f"Khi rảnh {pn}mở Cần xem để quyết nhé.")
        else:
            parts.append(f"{len(kept)} tin chờ trả lời quá 3 ngày, em để vào Nháp rồi ạ: "
                         f"{_listed(kept, len(kept))}. Khi rảnh {pn}mở Cần xem để quyết nhé.")
    live = _names(published)
    if live:
        parts.append(("tin " + live[0] if len(live) == 1 else f"{len(live)} tin ({_listed(live, len(live))})")
                     + f" chờ trả lời quá 3 ngày, em giữ nguyên bản đã đăng và gắn nhãn \"có thể trùng\" ạ.")
    cap = lambda text: text[0].upper() + text[1:]
    if parts and not count:
        return " ".join([parts[0]] + [cap(x) for x in parts[1:]])
    names = _names(labels)
    if not names:
        dropped = f"{count} tin chờ đã hết hạn, em đã bỏ rồi ạ."
    else:
        shown = names[:3]
        more = count - len(shown)
        tail = ("; " + f"và {more} tin khác") if more > 0 else ""
        dropped = f"{count} tin chờ đã hết hạn, em đã bỏ rồi ạ: " + "; ".join(shown) + tail + "."
    if parts:
        return " ".join([parts[0]] + [cap(x) for x in parts[1:]] + [cap(dropped)])
    return dropped


# ------------------------------------------------------------------ restart migration
def migrate_legacy_strays(user_data_by_user, now=None):
    """Loose-photo questions that only lived in the bot's memory (older versions) get a row.

    Entries made by this version carry ``hold_id`` and are skipped, so a question the broker
    settled on the web is never brought back by a restart. Time of creation = time of moving.
    """
    moved = 0
    now = _now(now)
    for uid, data in (user_data_by_user or {}).items():
        entries = (data or {}).get("stray_photos")
        if not isinstance(entries, dict):
            continue
        for listing_id, entry in entries.items():
            if not isinstance(entry, dict) or entry.get("hold_id"):
                continue
            ids = list(entry.get("file_ids") or ([entry["file_id"]] if entry.get("file_id") else []))
            if not ids:
                continue
            try:
                hold, _created = paste_drafts.store_stray_photos(
                    uid, listing_id, ids, caption=entry.get("caption") or "",
                    chat_id=entry.get("chat_id"), now=now)
            except Exception:
                log.warning("stray migration failed", exc_info=True)
                continue
            entry["hold_id"] = hold["id"]
            moved += 1
    return moved
