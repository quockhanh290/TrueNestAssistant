"""7-day stale listing refresh — per-listing availability check.

The reminder job in feat_remind_backlog.py sends one batched message per broker:

    📋 Anh có 47 tin cũ cần cập nhật (đang hiện 1-10):
    1. 🏠 2PN An Thượng, 12tr — 12 ngày chưa update
    ...

    Mỗi tin chọn 1 nhé 👇
    [1 ✅] [1 ❌] [1 ❓]
    ...
    [Xem thêm 10 tin]

Callbacks (all stateless — re-query on each tap):
  stale:ok:<id>       -> still available, bump updated_at
  stale:rented:<id>   -> mark rented
  stale:unsure:<id>   -> mark uncertain (still in matches, with ⚠️ warning)
  stale:more:<page>   -> legacy next page callback
  stale:skip:<id>     -> skip this listing and show the next one
  stale:rewrite:<id>  -> Pro: regenerate fresh FB post for reposting
"""

import json
import time
import db.listing_rules as listing_rules

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

import db
from db import vntime
import db.today as today
import feat_premium
import feat_write
from utils import menu_button_keyboard, get_pronoun, natural_delay, fmt_price, listing_line

STALE_DAYS = today.REFRESH_AFTER_DAYS
STALE_STATUSES = today.PUBLISHED_LISTING_STATUSES
PAGE_SIZE = 10
_STALE_SESSIONS = {}


def _stale_for_broker(uid, path=None, *, now=None):
    """Stale listings for one broker, most-active first.

    Wholesalers may have hundreds — order by recent activity
    (inquiries + views) so the important ones surface first.
    """
    mine = today.listings_to_refresh(uid, limit=None, now=(
        vntime.to_ts(now) if hasattr(now, "tzinfo") else now), path=path)
    mine.sort(key=lambda l: (l.get("inquiry_count", 0) * 10 +
                             l.get("view_count", 0)),
             reverse=True)
    return mine


def _listing_brief(l, *, now=None):
    """One-line summary: 🏠 2PN An Thượng, 12tr — 12 ngày chưa update."""
    p = l.get("parsed") or {}
    if isinstance(p, str):
        try:
            p = json.loads(p)
        except (TypeError, ValueError):
            p = {}
    br = p.get("bedrooms")
    br_s = "Studio" if br == 0.0 else (f"{int(br)}PN" if br else "?PN")
    loc = p.get("building_name") or p.get("district") or "?"
    price = p.get("price_vnd")
    price_s = f"{price / 1_000_000:g}tr" if price else "?/tháng"
    now_ts = time.time() if now is None else (
        vntime.to_ts(now) if hasattr(now, "tzinfo") else now)
    days = int((now_ts - db.confirmed_ts(l)) / 86400)
    return f"🏠 {br_s} {loc}, {price_s} — {days} ngày chưa update"


def _stale_session_key(q, uid):
    message = getattr(q, "message", None)
    message_id = getattr(message, "message_id", None)
    if message_id is None:
        message_id = id(message)
    return uid, message_id


def _new_stale_session(uid):
    return {
        "ids": [l["id"] for l in _stale_for_broker(uid)],
        "skipped": set(),
        "updated": 0,
        "skipped_count": 0,
    }


def _stale_session_for_callback(uid, key, listing_id):
    """Get a session, rebuilding progress from the callback after a restart.

    The message callback contains the listing currently shown.  When the
    process has restarted, listings before that one in the current stale
    ordering have necessarily already been passed in this message, so they
    can be reconstructed as skipped.  No in-memory session is required for
    the callback to keep moving forward.
    """
    session = _STALE_SESSIONS.get(key)
    if session is not None:
        return session

    session = _new_stale_session(uid)
    try:
        position = session["ids"].index(listing_id)
    except ValueError:
        return None
    session["skipped"].update(session["ids"][:position])
    session["skipped_count"] = position
    _STALE_SESSIONS[key] = session
    return session


async def _stale_callback_expired(q):
    """Give old/invalid stale buttons a visible, harmless response."""
    await q.answer("Phiên cập nhật tin cũ đã hết hoặc tin không còn nữa.",
                   show_alert=True)
    await q.edit_message_text(
        "Phiên cập nhật tin cũ đã hết. Hãy mở lại mục Tin cũ trong Menu.",
        reply_markup=menu_button_keyboard())


def _add_rewrite_row(text, kb, rewrite_row):
    """Keep the Pro rewrite action, including on the final listing."""
    if not rewrite_row or kb is None:
        return kb
    # python-telegram-bot 21.6 exposes inline_keyboard as a tuple.
    rows = list(kb.inline_keyboard)
    return InlineKeyboardMarkup(list(rows[:-1]) + [rewrite_row]
                                + list(rows[-1:]))


def _stale_session_view(uid, key, session):
    """Return the next unskipped stale listing for one message session."""
    current = {l["id"]: l for l in _stale_for_broker(uid)}
    for position, listing_id in enumerate(session["ids"]):
        if listing_id in session["skipped"]:
            continue
        listing = current.get(listing_id)
        if not listing:
            continue
        text, kb, _ = _build_stale_item(
            uid, listing, position, len(session["ids"]))
        return text, kb

    _STALE_SESSIONS.pop(key, None)
    return (f"Xong! Đã cập nhật {session['updated']} tin, "
            f"bỏ qua {session['skipped_count']} tin.",
            menu_button_keyboard())


def _build_stale_item(uid, listing, position, total, *, now=None):
    pn = get_pronoun(uid)
    lines = [f"📋 {pn.capitalize()} có <b>{total}</b> tin cũ cần cập nhật "
             f"(đang hiện {position + 1}/{total}):", "",
             f"{position + 1}. {_listing_brief(listing, now=now)}", "",
             "Chọn trạng thái hoặc bỏ qua tin này nhé 👇",
             "✅ Còn trống · ❌ Đã cho thuê · ❓ Ko chắc"]
    kb = [[
        InlineKeyboardButton(f"{position + 1} ✅",
                             callback_data=f"stale:ok:{listing['id']}"),
        InlineKeyboardButton(f"{position + 1} ❌",
                             callback_data=f"stale:rented:{listing['id']}"),
        InlineKeyboardButton(f"{position + 1} ❓",
                             callback_data=f"stale:unsure:{listing['id']}"),
    ], [InlineKeyboardButton("➡️ Bỏ qua",
                             callback_data=f"stale:skip:{listing['id']}")],
        [InlineKeyboardButton("⬅️ Menu", callback_data="menu:back")]]
    return "\n".join(lines), InlineKeyboardMarkup(kb), total


def build_stale_batch(uid, page=0, path=None, *, now=None, index=None):
    """Build one stale listing and its bounded keyboard.

    ``page`` remains accepted for old ``stale:more`` callbacks.  New callers
    use the zero-based ``index`` within the current stale list.
    Returns (text, InlineKeyboardMarkup, total_count).
    """
    stale = _stale_for_broker(uid, path=path, now=now)
    total = len(stale)
    start = page * PAGE_SIZE if index is None else index
    if start >= total:
        return None, None, total
    text, kb, _ = _build_stale_item(uid, stale[start], start, total, now=now)
    return text, kb, total


async def stale_action_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Handle stale:* callbacks, preserving progress for this message."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    data = q.data[len("stale:"):]
    act, _, rest = data.partition(":")

    if act == "more":
        try:
            page = int(rest)
        except ValueError:
            page = 0
        text, kb, total = build_stale_batch(uid, index=page * PAGE_SIZE)
        if text is None:
            await q.edit_message_text("Hết tin cũ rồi ạ, tất cả đã cập nhật ✓",
                                      reply_markup=menu_button_keyboard())
        else:
            await q.edit_message_text(text, parse_mode="HTML",
                                      reply_markup=kb)
        return

    if act == "skip":
        listing_id = rest
        key = _stale_session_key(q, uid)
        session = _stale_session_for_callback(uid, key, listing_id)
        if session is None:
            await _stale_callback_expired(q)
            return
        if listing_id in session["ids"] and listing_id not in session["skipped"]:
            session["skipped"].add(listing_id)
            session["skipped_count"] += 1
        text, kb = _stale_session_view(uid, key, session)
        await q.edit_message_text(text, parse_mode="HTML",
                                  reply_markup=kb)
        return

    if act == "rewrite":
        # Pro: regenerate fresh FB post for reposting
        if not feat_premium.requires_tier(uid, "refresh"):
            await feat_premium.send_gate(q, "refresh", uid, edit=True)
            return
        listing_id = rest
        l = db.get_listing(listing_id)
        if not l or l["broker_id"] != uid:
            await q.answer("Tin này không còn nữa.", show_alert=True)
            return
        # rewriting for repost confirms availability
        listing_rules.refresh_listing(uid, listing_id, "available", source="bot")
        post = feat_write.generate_post(l, lang="vi")
        await q.message.reply_text(
            f"✍️ Bài đăng mới cho tin này:\n\n{post}\n\n"
            f"{pn.capitalize()} copy đăng lại nhé!",
            reply_markup=menu_button_keyboard())
        return

    # ok / rented / unsure — listing_id follows (ids contain ':', split once)
    listing_id = rest
    l = db.get_listing(listing_id)
    if not l or l["broker_id"] != uid:
        await q.answer("Tin này không còn nữa.", show_alert=True)
        return

    key = _stale_session_key(q, uid)
    session = _stale_session_for_callback(uid, key, listing_id)
    if session is None:
        await _stale_callback_expired(q)
        return

    brief = _listing_brief(l)
    if act == "ok":
        listing_rules.refresh_listing(uid, listing_id, "available", source="bot")
        toast = "Đã cập nhật: vẫn còn trống ✓"
    elif act == "rented":
        listing_rules.change_listing_status(uid, listing_id, "rented", source="bot")
        toast = f"Đã đánh dấu đã cho thuê ✓ Chúc mừng {pn}!"
    elif act == "unsure":
        listing_rules.change_listing_status(uid, listing_id, "uncertain", source="bot")
        toast = "Đã đánh dấu ko chắc — tin vẫn hiện nhưng có cảnh báo ⚠️"
    else:
        return

    await q.answer(toast)

    # Rebuild this message's pass; decided listing drops out automatically.
    session["updated"] += 1
    text, kb = _stale_session_view(uid, key, session)
    rewrite_row = None
    if act == "ok" and feat_premium.requires_tier(uid, "refresh"):
        # Pro: offer to rewrite the just-confirmed listing for reposting
        rewrite_row = [InlineKeyboardButton(
            "✍️ Viết lại tin vừa rồi để đăng",
            callback_data=f"stale:rewrite:{listing_id}")]
    kb = _add_rewrite_row(text, kb, rewrite_row)
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
