"""7-day stale listing refresh — per-listing availability check.

The reminder jobs send one batched message per broker:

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
import logging
import time
import db.listing_rules as listing_rules

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

import db
from db import vntime
from db import stale_review
import db.today as today
from account import feat_premium
from listings import feat_write
from db import deals
from core.utils import menu_button_keyboard, get_pronoun, natural_delay, fmt_price, listing_line

STALE_DAYS = today.REFRESH_AFTER_DAYS
STALE_STATUSES = today.PUBLISHED_LISTING_STATUSES
PAGE_SIZE = 10
_STALE_SESSIONS = {}
_LOG = logging.getLogger(__name__)


def _write_succeeded(result):
    """Accept the historical void return used by older test doubles."""
    if result is None:
        return True
    if isinstance(result, bool):
        return result
    if isinstance(result, dict):
        return bool(result["ok"]) if "ok" in result else True
    return bool(result)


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
    label = listing_rules.listing_display_name(p)
    price = p.get("price_vnd")
    price_s = f"{price / 1_000_000:g}tr" if price else "?/tháng"
    now_ts = time.time() if now is None else (
        vntime.to_ts(now) if hasattr(now, "tzinfo") else now)
    days = int((now_ts - db.confirmed_ts(l)) / 86400)
    return f"🏠 {label}, {price_s} — {days} ngày chưa update"


def _stale_session_key(q, uid):
    message = getattr(q, "message", None)
    message_id = getattr(message, "message_id", None)
    if message_id is None:
        message_id = id(message)
    return uid, message_id


def _new_stale_session(uid, message_id):
    saved = stale_review.get_round(uid, message_id)
    if saved and saved.get("expired"):
        return None
    if saved:
        saved["durable"] = True
        return saved
    return {
        "ids": [l["id"] for l in _stale_for_broker(uid)],
        "skipped": set(),
        "passed": set(),
        "skipped_ids": set(),
        "updated": 0,
        "skipped_count": 0,
        "durable": False,
    }


def _save_stale_session(uid, session):
    session["passed"] = set(session.get("passed", session.get("skipped", set())))
    session["skipped"] = session["passed"]
    stale_review.save_round(uid, session["message_id"], session)


def _mark_passed(uid, session, listing_id, *, skipped=False):
    passed = session.setdefault("passed", session.get("skipped", set()))
    if listing_id in passed:
        return
    passed.add(listing_id)
    session["skipped"] = passed
    if skipped:
        session["skipped_ids"].add(listing_id)
        session["skipped_count"] += 1
    _save_stale_session(uid, session)


def _mark_updated(uid, session, listing_id):
    if listing_id in session["skipped_ids"]:
        session["skipped_ids"].remove(listing_id)
        session["skipped_count"] -= 1
        session["updated"] += 1
    elif listing_id not in session["passed"]:
        session["passed"].add(listing_id)
        session["updated"] += 1
    _save_stale_session(uid, session)


def _stale_session_for_callback(uid, key, listing_id):
    """Get a session, rebuilding progress from the callback after a restart.

    The message callback contains the listing currently shown.  When the
    process has restarted, listings before that one in the current stale
    ordering have necessarily already been passed in this message, so they
    can be reconstructed as skipped.  No in-memory session is required for
    the callback to keep moving forward.
    """
    session = _STALE_SESSIONS.get(key)
    saved = stale_review.get_round(uid, key[1])
    if saved and saved.get("expired"):
        _STALE_SESSIONS.pop(key, None)
        return None
    if session is not None:
        return session

    session = _new_stale_session(uid, key[1])
    if session is None:
        return None
    session["message_id"] = key[1]
    try:
        position = session["ids"].index(listing_id)
    except ValueError:
        position = 0
    else:
        if not session.get("durable"):
            session["skipped"].update(session["ids"][:position])
            session["passed"].update(session["ids"][:position])
            session["skipped_ids"].update(session["ids"][:position])
            session["skipped_count"] = position
    _save_stale_session(uid, session)
    _STALE_SESSIONS[key] = session
    return session


def _start_stale_session(uid, key):
    session = _new_stale_session(uid, key[1])
    if session is None:
        return None
    session["message_id"] = key[1]
    _STALE_SESSIONS[key] = session
    _save_stale_session(uid, session)
    return session



def _debt_refused(result):
    return isinstance(result, dict) and result.get("kind") == "debt_overdue"


async def _send_debt_refusal(q, uid):
    """DEBTGATE: the overdue-fee reason plus the 'Đã thanh toán' button (same as listings.feat_listings)."""
    from account import debt_text   # the callback was already answered at the top of stale_action_cb
    await q.message.reply_text(listing_rules.listing_status_refusal_text("debt_overdue", uid),
                               reply_markup=debt_text.pay_markup())

async def _stale_callback_expired(q):
    """Give old/invalid stale buttons a visible, harmless response."""
    await q.answer("Phiên cập nhật tin cũ đã hết hoặc tin không còn nữa.",
                   show_alert=True)
    if _is_morning_brief(q):
        return
    await q.edit_message_text(
        "Phiên cập nhật tin cũ đã hết. Hãy mở lại mục Tin cũ trong Menu.",
        reply_markup=menu_button_keyboard())


def _add_rewrite_row(text, kb, rewrite_row):
    """Keep the paid rewrite action, including on the final listing."""
    if not rewrite_row or kb is None:
        return kb
    # python-telegram-bot 21.6 exposes inline_keyboard as a tuple.
    rows = list(kb.inline_keyboard)
    return InlineKeyboardMarkup(list(rows[:-1]) + [rewrite_row]
                                + list(rows[-1:]))


def _stale_session_view(uid, key, session, *, include_other=True):
    """Return the next unskipped stale listing for one message session."""
    passed = set(session.get("passed", set())).intersection(session["ids"])
    skipped_ids = set(session.get("skipped_ids", set())).intersection(passed)
    normalized_updated = len(passed - skipped_ids)
    normalized_skipped = len(skipped_ids)
    if (session.get("updated"), session.get("skipped_count")) != (
            normalized_updated, normalized_skipped):
        _LOG.warning("repairing stale review counts for broker=%s message=%s",
                     uid, session["message_id"])
        session["passed"] = passed
        session["skipped"] = passed
        session["skipped_ids"] = skipped_ids
        session["updated"] = normalized_updated
        session["skipped_count"] = normalized_skipped
        _save_stale_session(uid, session)
    current = {l["id"]: l for l in _stale_for_broker(uid)}
    other_passed = (stale_review.active_passed_ids(uid, session["message_id"])
                    if include_other else set())
    newly_hidden = other_passed.intersection(session["ids"]) - session["passed"]
    if newly_hidden:
        session["passed"].update(newly_hidden)
        session["skipped"].update(newly_hidden)
        session["skipped_ids"].update(newly_hidden)
        session["skipped_count"] += len(newly_hidden)
        _save_stale_session(uid, session)
    for position, listing_id in enumerate(session["ids"]):
        if listing_id in session["passed"]:
            continue
        listing = current.get(listing_id)
        if not listing:
            continue
        text, kb, _ = _build_stale_item(
            uid, listing, position, len(session["ids"]))
        return text, kb

    _STALE_SESSIONS.pop(key, None)
    stale_review.delete_round(uid, session["message_id"])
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
        [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")]]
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


def _is_morning_brief(q):
    message = getattr(q, "message", None)
    text = getattr(message, "text", "") or ""
    return text.startswith("☀️ Chào buổi sáng ")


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
        if page == 0:
            if _is_morning_brief(q):
                ids = [l["id"] for l in _stale_for_broker(uid)]
                if ids:
                    text, kb, _ = build_stale_batch(uid, index=0)
                else:
                    text, kb = ("Hết tin cũ rồi ạ, tất cả đã cập nhật ✓",
                                menu_button_keyboard())
                new_message = await q.message.reply_text(
                    text, parse_mode="HTML", reply_markup=kb)
                new_id = getattr(new_message, "message_id", None)
                if ids and new_id is not None:
                    new_key = (uid, new_id)
                    session = _new_stale_session(uid, new_id)
                    session["message_id"] = new_id
                    _STALE_SESSIONS[new_key] = session
                    _save_stale_session(uid, session)
                return
            key = _stale_session_key(q, uid)
            session = _start_stale_session(uid, key)
            if session is None:
                await _stale_callback_expired(q)
                return
            if not session["ids"]:
                _STALE_SESSIONS.pop(key, None)
                stale_review.delete_round(uid, key[1])
                text, kb = ("Hết tin cũ rồi ạ, tất cả đã cập nhật ✓",
                            menu_button_keyboard())
            else:
                text, kb = _stale_session_view(uid, key, session,
                                                include_other=False)
            total = len(session["ids"])
        else:
            text, kb, total = build_stale_batch(uid, index=page * PAGE_SIZE)
        if text is None:
            text = "Hết tin cũ rồi ạ, tất cả đã cập nhật ✓"
            kb = menu_button_keyboard()
        if _is_morning_brief(q):
            await q.message.reply_text(text, parse_mode="HTML",
                                       reply_markup=kb)
        elif text is not None:
            if text == "Hết tin cũ rồi ạ, tất cả đã cập nhật ✓":
                await q.edit_message_text(text, reply_markup=kb)
            else:
                await q.edit_message_text(text, parse_mode="HTML",
                                          reply_markup=kb)
        return

    if act == "skip":
        listing_id = rest
        key = _stale_session_key(q, uid)
        if db.get_listing(listing_id) is None:
            await _stale_callback_expired(q)
            return
        session = _stale_session_for_callback(uid, key, listing_id)
        if session is None:
            await _stale_callback_expired(q)
            return
        if listing_id in session["ids"]:
            _mark_passed(uid, session, listing_id, skipped=True)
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
            await q.answer(f"Tin n\u00e0y kh\u00f4ng thu\u1ed9c v\u1ec1 {pn} ho\u1eb7c kh\u00f4ng c\u00f2n n\u1eefa.",
                           show_alert=True)
            return
        # rewriting for repost confirms availability
        result = listing_rules.refresh_listing(uid, listing_id, "available", source="bot")
        if _debt_refused(result):
            await _send_debt_refusal(q, uid)
            return
        if not _write_succeeded(result):
            await q.answer("Em chưa cập nhật được tin này, " + pn + " mở tin trong app kiểm tra lại giúp em nhé.",
                           show_alert=True)
            return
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
        await q.answer("Tin n\u00e0y kh\u00f4ng c\u00f2n n\u1eefa.", show_alert=True)
        return

    # Telegram buttons can outlive a web edit, deletion, or another bot
    # action.  Re-read the DB-backed stale list immediately before writing.
    # The earlier read above is intentionally not trusted for this check.
    if listing_id not in {item["id"] for item in _stale_for_broker(uid)}:
        key = _stale_session_key(q, uid)
        session = _stale_session_for_callback(uid, key, listing_id)
        if session is None:
            await _stale_callback_expired(q)
            return
        _mark_passed(uid, session, listing_id, skipped=True)
        text, kb = _stale_session_view(uid, key, session)
        await q.answer("Tin n\u00e0y \u0111\u00e3 thay \u0111\u1ed5i \u1edf n\u01a1i kh\u00e1c, em chuy\u1ec3n sang tin ti\u1ebfp theo nh\u00e9.")
        await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
        return

    key = _stale_session_key(q, uid)
    session = _stale_session_for_callback(uid, key, listing_id)
    if session is None:
        if act == "ok" and l.get("status") == "uncertain":
            # Decision 48: "Còn trống" from "chưa chắc" brings the listing back even when the round already ended.
            result = listing_rules.refresh_listing(uid, listing_id, "available", source="bot")
            if _debt_refused(result):
                await _send_debt_refusal(q, uid)
                return
            if _write_succeeded(result):
                await q.answer("Đã cập nhật: vẫn còn trống ✓")
                if not _is_morning_brief(q):
                    await q.edit_message_text("Đã cập nhật: vẫn còn trống ✓", reply_markup=menu_button_keyboard())
                return
        await _stale_callback_expired(q)
        return

    brief = _listing_brief(l)
    if act == "ok":
        result = listing_rules.refresh_listing(uid, listing_id, "available", source="bot")
        if _debt_refused(result):
            # DEBTGATE: an "uncertain" home said available again is a re-post; say why, keep the round going.
            _mark_passed(uid, session, listing_id, skipped=True)
            await _send_debt_refusal(q, uid)
            text, kb = _stale_session_view(uid, key, session)
            await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
            return
        if not _write_succeeded(result):
            _mark_passed(uid, session, listing_id, skipped=True)
            await q.answer("Không thể cập nhật tin này vì tin không còn tồn tại hoặc đã thay đổi.",
                           show_alert=True)
            text, kb = _stale_session_view(uid, key, session)
            await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
            return
        toast = "Đã cập nhật: vẫn còn trống ✓"
    elif act == "rented":
        result = listing_rules.change_listing_status(uid, listing_id, "rented", source="bot")
        if not _write_succeeded(result):
            _mark_passed(uid, session, listing_id, skipped=True)
            await q.answer("Không thể cập nhật tin này vì tin không còn tồn tại hoặc đã thay đổi.",
                           show_alert=True)
            text, kb = _stale_session_view(uid, key, session)
            await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
            return
        toast = f"Đã đánh dấu đã cho thuê ✓ Chúc mừng {pn}!"
    elif act == "unsure":
        result = listing_rules.change_listing_status(uid, listing_id, "uncertain", source="bot")
        if not _write_succeeded(result):
            _mark_passed(uid, session, listing_id, skipped=True)
            await q.answer("Không thể cập nhật tin này vì tin không còn tồn tại hoặc đã thay đổi.",
                           show_alert=True)
            text, kb = _stale_session_view(uid, key, session)
            await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
            return
        toast = "Đã đánh dấu chưa chắc. Khi chắc căn còn trống, bấm Còn trống."
    else:
        return

    await q.answer(toast)

    # Rebuild this message's pass; decided listing drops out automatically.
    if act in ("ok", "rented"):
        _mark_updated(uid, session, listing_id)
    else:
        # uncertain remains in the broker's stale query, so explicitly pass
        # it in this review round just like OK and Skip do.
        _mark_passed(uid, session, listing_id, skipped=True)
    text, kb = _stale_session_view(uid, key, session)
    rewrite_row = None
    if act == "ok" and feat_premium.requires_tier(uid, "refresh"):
        # Pro: offer to rewrite the just-confirmed listing for reposting
        rewrite_row = [InlineKeyboardButton(
            "✍️ Viết lại tin vừa rồi để đăng",
            callback_data=f"stale:rewrite:{listing_id}")]
    kb = _add_rewrite_row(text, kb, rewrite_row)
    if act == "rented" and deals.offer_deal_after_status(
            uid, "rented", result.get("kind")):
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("📝 Ghi giao dịch", callback_data="deal:new")]
        ] + list(kb.inline_keyboard))
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
    if act == "rented":
        from listings import feat_rented_by      # DEAL30 D7
        await feat_rented_by.ask_after_rented(getattr(ctx, "bot", None), uid, listing_id, result.get("kind"))
