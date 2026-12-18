"""Message templates."""
import asyncio
import html
import logging
import random
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, Update
from telegram.ext import ContextTypes

from core import config
import db
from listings import templates_core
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

TPL_BUILTINS = {key: (item["label"], item["content"])
                for key, item in templates_core.BUILTINS.items()}
_TPL_PAGE_SIZE = 3


def _fill_tpl(content, broker, client=None, listing=None):
    return templates_core.render(content, broker, client, listing)


async def cmd_templates(update, ctx):
    await _tpl_list_send(update.message, update.effective_user.id,
                         "-", edit=False)


async def _tpl_list_send(msg_or_q, uid, client_id, edit, page=0):
    customs = db.list_templates(uid)
    choices = []
    for key, (label, _) in TPL_BUILTINS.items():
        choices.append(InlineKeyboardButton(
            label, callback_data=f"tpl:use:{key}@{client_id}"))
    for t in customs:
        choices.append(InlineKeyboardButton(
            f"📝 {t['name']}", callback_data=f"tpl:use:{t['id']}@{client_id}"))
    last_page = max(0, (len(choices) - 1) // _TPL_PAGE_SIZE)
    page = max(0, min(int(page or 0), last_page))
    start = page * _TPL_PAGE_SIZE
    kb = [[button] for button in choices[start:start + _TPL_PAGE_SIZE]]
    nav = []
    if page:
        nav.append(InlineKeyboardButton(
            "⬅️ Trước", callback_data=f"tpl:list:{client_id}|{page - 1}"))
    if page < last_page:
        nav.append(InlineKeyboardButton(
            "Sau ➡️", callback_data=f"tpl:list:{client_id}|{page + 1}"))
    if nav:
        kb.append(nav)
    if page == last_page:
        kb.append([InlineKeyboardButton("➕ Thêm mẫu mới",
                                        callback_data="tpl:new")])
    if client_id != "-":
        kb.append([InlineKeyboardButton(
            "⬅️ Quay lại", callback_data=f"client:{client_id}:0:a:a")])
    else:
        kb.append([InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")])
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
    _, payload = _parse_tpl_cb(q.data)
    client_id, page = _parse_tpl_list_payload(payload)
    await _tpl_list_send(q, uid, client_id, edit=True, page=page)


def _parse_tpl_cb(data):
    rest = data[len("tpl:"):]
    act, _, payload = rest.partition(":")
    return act, payload


def _parse_tpl_list_payload(payload):
    client_id, sep, page = str(payload or "-").rpartition("|")
    if not sep:
        return payload or "-", 0
    try:
        return client_id or "-", max(0, int(page))
    except ValueError:
        return payload or "-", 0


async def tpl_use(update, ctx):
    """Fill a template with broker/client/listing context and show it."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    _, payload = _parse_tpl_cb(q.data)
    key, _, client_payload = payload.partition("@")
    # BWFIX2 E: "...~vi!c" = the Sao chép button: the filled text alone, plain, ready to copy/forward.
    client_payload, _, flag = client_payload.partition("!")
    client_id, separator, lang = client_payload.partition("~")
    client_id = client_id or "-"
    result = templates_core.fill(
        uid, key, client_id=None if client_id == "-" else client_id,
        lang=lang if separator else None)
    if not result:
        await q.edit_message_text("Mẫu này không còn nữa.", reply_markup=menu_button_keyboard())
        return
    filled = result["filled"]
    if flag == "c":
        await ctx.bot.send_message(q.from_user.id, filled)     # no HTML: copy or forward as is
        return
    template = result["template"]
    label = template["name"]
    can_delete = not template["builtin"]
    pn = get_pronoun(uid)
    here = f"{key}@{client_id}~{result['lang']}"
    kb = [[InlineKeyboardButton("📋 Sao chép tin nhắn", callback_data=f"tpl:use:{here}!c")]]
    blanks = result.get("blanks") or []
    hint = ""
    if blanks and client_id == "-":
        # BWFIX2 E (broker-walk 28/11): "chọn mẫu để điền thông tin" - pick the client, em fills the
        # blanks from the home sent to / viewed by him.
        recent = db.list_clients(uid, limit=3, following_only=True)
        for c in recent:
            kb.append([InlineKeyboardButton(
                f"👤 Điền cho {c.get('name') or 'khách'}",
                callback_data=f"tpl:use:{key}@{c['id']}~{result['lang']}")])
        hint = (f"\n\n<i>Chọn khách bên dưới để em điền {', '.join(dict.fromkeys(blanks))} nhé.</i>"
                if recent else f"\n\n<i>Chỗ {', '.join(dict.fromkeys(blanks))} {pn} điền trước khi gửi nhé.</i>")
    elif blanks:
        hint = f"\n\n<i>Chỗ {', '.join(dict.fromkeys(blanks))} em chưa có thông tin, {pn} điền trước khi gửi nhé.</i>"
    if len(result["langs"]) > 1:
        next_lang = "vi" if result["lang"] == "en" else "en"
        switch_label = "🇻🇳 Tiếng Việt" if next_lang == "vi" else "🇬🇧 English"
        kb.append([InlineKeyboardButton(
            switch_label, callback_data=f"tpl:use:{key}@{client_id}~{next_lang}")])
    if can_delete:
        kb.append([InlineKeyboardButton(
            "🗑 Xóa mẫu này", callback_data=f"tpl:del:{key}")])
    kb.append([InlineKeyboardButton(
        "⬅️ Danh sách mẫu",
        callback_data=f"tpl:list:{client_id}")])
    await q.edit_message_text(
        f"{html.escape(str(label))}:\n\n{html.escape(filled)}{hint}\n\n"
        f"<i>👆 Bấm 📋 Sao chép để em gửi riêng đoạn trên, {pn} giữ tay để copy hoặc chuyển tiếp cho khách.</i>",
        parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb))


async def tpl_new(update, ctx):
    q = update.callback_query
    await q.answer()
    if db.gate.feature_refusal(q.from_user.id, "templates"):
        from account import feat_premium
        await feat_premium.send_gate(q, "templates", q.from_user.id, edit=True)
        return
    ctx.user_data["adding_template"] = {"step": "name"}
    await q.edit_message_text(
        "Tên mẫu mới là gì? (vd: Hỏi ý kiến sau khi xem nhà)",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("❌ Hủy", callback_data="tpl:list:-")]]))


async def _handle_add_template(update, ctx, at, text):
    uid = update.effective_user.id
    t = text.strip()
    if t.lower() in ("hủy", "huy", "cancel"):
        ctx.user_data.pop("adding_template", None)
        await update.message.reply_text("Đã hủy thao tác.", reply_markup=menu_button_keyboard())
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
        from account import feat_premium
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
        from account import feat_premium
        await feat_premium.send_gate(q, "templates", uid, edit=True)
        return
    _, tpl_id = _parse_tpl_cb(q.data)
    db.delete_template(tpl_id, broker_id=uid)
    await _tpl_list_send(q, uid, "-", edit=True)


# ================================================================ refresh

