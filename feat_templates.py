"""Message templates."""
import asyncio
import html
import logging
import random
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, Update
from keyboard_policy import cap_rows
from utils import webapp_url
from telegram.ext import ContextTypes

import config
import db
import templates_core
import parser as listing_parser
from normalize import normalize_phone

from utils import (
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

TPL_BUILTINS = {key: (item["label"], item["content"])
                for key, item in templates_core.BUILTINS.items()}


def _fill_tpl(content, broker, client=None, listing=None):
    return templates_core.render(content, broker, client, listing)


async def cmd_templates(update, ctx):
    await _tpl_list_send(update.message, update.effective_user.id,
                         "-", edit=False)


async def _tpl_list_send(msg_or_q, uid, client_id, edit):
    customs = db.list_templates(uid)
    kb = []
    for key, (label, _) in TPL_BUILTINS.items():
        kb.append([InlineKeyboardButton(
            label, callback_data=f"tpl:use:{key}@{client_id}")])
    for t in customs:
        kb.append([InlineKeyboardButton(
            f"📝 {t['name']}", callback_data=f"tpl:use:{t['id']}@{client_id}")])
    kb.append([InlineKeyboardButton("➕ Thêm mẫu mới",
                                    callback_data="tpl:new")])
    if client_id != "-":
        kb.append([InlineKeyboardButton(
            "⬅️ Quay lại", callback_data=f"client:{client_id}:0:a:a")])
    else:
        kb.append([InlineKeyboardButton("⬅️ Menu", callback_data="menu:back")])
    if sum(len(row) for row in kb) > 6:
        kb = cap_rows(kb, more_url=webapp_url("/tools/templates"), keep_tail=2)
    markup = InlineKeyboardMarkup(kb)
    text = "💬 <b>Mẫu tin nhắn:</b>\nChọn mẫu để điền thông tin và copy nhé."
    if edit:
        await msg_or_q.edit_message_text(text, parse_mode="HTML",
                                         reply_markup=markup)
    else:
        await msg_or_q.reply_text(text, parse_mode="HTML", reply_markup=markup)


async def tpl_list_cb(update, ctx):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    _, client_id = _parse_tpl_cb(q.data)
    await _tpl_list_send(q, uid, client_id or "-", edit=True)


def _parse_tpl_cb(data):
    rest = data[len("tpl:"):]
    act, _, payload = rest.partition(":")
    return act, payload


async def tpl_use(update, ctx):
    """Fill a template with broker/client/listing context and show it."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    _, payload = _parse_tpl_cb(q.data)
    key, _, client_id = payload.partition("@")
    client_id = client_id or "-"
    broker = db.get_broker(uid) or {}
    client, listing, _ = templates_core.resolve_context(
        uid, None if client_id == "-" else client_id)
    template = templates_core.find(uid, key)
    if not template:
        await q.edit_message_text("Mẫu này không còn nữa.", reply_markup=menu_button_keyboard())
        return
    label, content = template["name"], template["content"]
    can_delete = not template["builtin"]
    filled = templates_core.render(content, broker, client, listing)
    kb = []
    if can_delete:
        kb.append([InlineKeyboardButton(
            "🗑 Xóa mẫu này", callback_data=f"tpl:del:{key}")])
    kb.append([InlineKeyboardButton(
        "⬅️ Danh sách mẫu",
        callback_data=f"tpl:list:{client_id}")])
    await q.edit_message_text(
        f"{html.escape(str(label))}:\n\n{html.escape(filled)}\n\n<i>👆 Copy đoạn trên gửi cho khách nhé</i>",
        parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb))


async def tpl_new(update, ctx):
    q = update.callback_query
    await q.answer()
    if db.gate.feature_refusal(q.from_user.id, "templates"):
        import feat_premium
        await feat_premium.send_gate(q, "templates", q.from_user.id, edit=True)
        return
    ctx.user_data["adding_template"] = {"step": "name"}
    await q.edit_message_text(
        "Tên mẫu mới là gì? (vd: Follow-up sau khi xem nhà)",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("❌ Hủy", callback_data="tpl:list:-")]]))


async def _handle_add_template(update, ctx, at, text):
    uid = update.effective_user.id
    t = text.strip()
    if t.lower() in ("hủy", "huy", "cancel"):
        ctx.user_data.pop("adding_template", None)
        await update.message.reply_text("Đã hủy ạ.", reply_markup=menu_button_keyboard())
        return
    if at["step"] == "name":
        errors = [reason for field, reason in templates_core.validate(t, "x", 0)
                  if field == "name"]
        if errors:
            await update.message.reply_text("Tên mẫu chưa hợp lệ: " + " ".join(errors))
            return
        at["name"] = t
        at["step"] = "content"
        await update.message.reply_text(
            "Nội dung mẫu là gì?\n"
            "Dùng {client_name}, {broker_name}, {bedrooms}, {district}, "
            "{price}, {time}, {date} để em tự điền nhé.")
        return
    errors = templates_core.validate(at["name"], t, db.count_templates(uid))
    if errors:
        await update.message.reply_text("Nội dung mẫu chưa hợp lệ: " +
                                        " ".join(reason for _, reason in errors))
        return
    if db.gate.feature_refusal(uid, "templates"):
        ctx.user_data.pop("adding_template", None)
        import feat_premium
        await feat_premium.send_gate(update, "templates", uid)
        return
    db.create_template(uid, at["name"], t)
    ctx.user_data.pop("adding_template", None)
    await update.message.reply_text(f"Đã lưu mẫu “{at['name']}” ✓",
                                    reply_markup=menu_button_keyboard())


async def tpl_delete(update, ctx):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    if db.gate.feature_refusal(uid, "templates"):
        import feat_premium
        await feat_premium.send_gate(q, "templates", uid, edit=True)
        return
    _, tpl_id = _parse_tpl_cb(q.data)
    db.delete_template(tpl_id, broker_id=uid)
    await _tpl_list_send(q, uid, "-", edit=True)


# ================================================================ refresh

