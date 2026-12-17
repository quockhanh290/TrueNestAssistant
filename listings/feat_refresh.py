"""Old-listing refresh suggestions."""
import asyncio
import logging
import random
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, Update
from telegram.ext import ContextTypes

from core import config
import db
import db.money as money
import db.listing_rules as listing_rules
from intake import parser as listing_parser
from intake.normalize import normalize_phone

from core.utils import (
    menu_button_keyboard, STATUS_EMOJI, STATUS_LABEL, LIST_FILTERS,
    CLIENT_STATUS_EMOJI, CLIENT_STATUS_LABEL,
    COMPLETENESS_FIELDS, completeness_score, freshness_badge, get_pronoun,
    DISTRICT_CODES, PRICE_RANGES, BR_OPTIONS,
    _parse_filter_str, _build_filter_str, _filters_to_search,
    _describe_ui_filters, rel_time, parse_listing_cb,
    _buffers, COLLECT_WINDOW, _media_groups, MEDIA_GROUP_WINDOW,
    _addphoto_pending, ADD_PHOTO_WINDOW,
    natural_delay, PROCESSING_HINTS, react_heart,
    maybe_send_hint, maybe_send_hint_to_chat,
    fmt_price, listing_line, _confirm_summary,
)

log = logging.getLogger("linh")

async def rf_action(update, ctx):
    """Old-listing refresh buttons sent by the reminder job."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    rest = q.data[len("rf:"):]
    act, _, listing_id = rest.partition(":")
    if act == "skip" or not listing_id:
        ctx.user_data.pop("refresh_discount", None)
        await q.edit_message_text("Ok ạ, em sẽ nhắc lại sau 👋",
                                  reply_markup=menu_button_keyboard())
        return False
    l = listing_rules.usable_listing(uid, listing_id)
    if not l:
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return False
    if act == "renew":
        result = listing_rules.refresh_listing(uid, listing_id, "available", source="bot")
        if result.get("kind") == "debt_overdue":
            # DEBTGATE: a re-post refused for an overdue fee says why and opens /v3/pay, never "đã xác nhận".
            from account import debt_text
            await q.edit_message_text(listing_rules.listing_status_refusal_text("debt_overdue", uid),
                                      reply_markup=debt_text.pay_markup())
            return False
        if not result.get("ok"):
            await q.edit_message_text("Em chưa cập nhật được tin này, " + pn + " mở tin trong app kiểm tra lại giúp em nhé.",
                                      reply_markup=menu_button_keyboard())
            return False
        await q.edit_message_text(
            "Em đã xác nhận căn còn trống. ✓",
            reply_markup=menu_button_keyboard())
        return True
    elif act == "rented":
        rented = listing_rules.change_listing_status(uid, listing_id, "rented", source="bot")
        await q.edit_message_text(
            f"Đã đánh dấu đã cho thuê ✓ Chúc mừng {pn}!",
            reply_markup=menu_button_keyboard())
        from listings import feat_rented_by      # DEAL30 D7
        await feat_rented_by.ask_after_rented(getattr(ctx, "bot", None), uid, listing_id, rented.get("kind"))
        return True
    elif act == "discount":
        ctx.user_data["refresh_discount"] = {"listing_id": listing_id}
        p = l["parsed"]
        cur = (fmt_price(p.get("price_vnd")) + "/tháng"
               if p.get("price_vnd") else "chưa có")
        await q.edit_message_text(
            f"Giá hiện tại: {cur}. Giá mới bao nhiêu ạ? (vd: 11tr)",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("❌ Hủy", callback_data="rf:skip:")]]))
        return False


async def _handle_refresh_discount(update, ctx, rd, text):
    uid = update.effective_user.id
    t = text.strip().lower()
    if t in ("hủy", "huy", "cancel"):
        ctx.user_data.pop("refresh_discount", None)
        await update.message.reply_text("Em sẽ giữ nguyên giá thuê.",
                                        reply_markup=menu_button_keyboard())
        return
    val = money.parse_price_answer(text)
    if not val or val <= 0:
        await update.message.reply_text(
            f"Em chưa hiểu giá, {get_pronoun(uid)} nhập lại giúp em nhé? (vd: 11tr)")
        return
    try:
        result = listing_rules.edit_listing_field(uid, rd["listing_id"], "price_vnd", val, source="bot")
        if not result["ok"]:
            raise db.FieldError("price_vnd", "required")
    except db.FieldError as exc:
        from intake.feat_intake import bot_field_error_message
        await update.message.reply_text(bot_field_error_message(exc, val))
        return
    ctx.user_data.pop("refresh_discount", None)
    await update.message.reply_text(
        f"Em cập nhật giá mới {fmt_price(val)}/tháng rồi nhé ✓",
        reply_markup=menu_button_keyboard())


# ================================================================ deals

