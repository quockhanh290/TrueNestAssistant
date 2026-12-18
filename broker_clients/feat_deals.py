"""Commission tracking."""
import asyncio
import datetime
import html
import json
import logging
import random
import re
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, Update, WebAppInfo
from tgkit.keyboard_policy import cap_rows, item_budget, numbered_label, with_app_hint
from core.utils import webapp_url
from telegram.ext import ContextTypes

from core import config
from tgkit import admin_notify
import db
import db.deals as deal_rules
from listings import write_core
from db.deal_source import deal_fee_vnd
from broker_clients.feat_clients import client_html, require_owned_client
from db import listing_rules, money, vntime
import db.send_rules as send_rules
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

def _month_bounds(yyyymm):
    """Epoch bounds of a calendar month in Vietnam time."""
    y, m = int(yyyymm[:4]), int(yyyymm[4:])
    start = datetime.datetime(y, m, 1)
    end = (datetime.datetime(y + 1, 1, 1) if m == 12
           else datetime.datetime(y, m + 1, 1))
    return vntime.to_ts(start), vntime.to_ts(end)


def _cur_yyyymm():
    return vntime.now().strftime("%Y%m")


def _fmt_month_vn(yyyymm):
    return f"THÁNG {int(yyyymm[4:])}/{yyyymm[:4]}"


def _fmt_money_full(v):
    return f"{int(v or 0):,}".replace(",", ".") + "đ"


def _deal_line(broker_id, d):
    dt = vntime.fmt(d["closed_at"], "%d/%m")
    lst = ""
    label = deal_rules.deal_listing_label(broker_id, d)
    if label:
        lst = f"🏠 {client_html(label)} - "
    cname = client_html(d.get("client_name") or "?")
    state = ("✅" if db.gate.deal_counts_as_settled(d)
             else ("⏳" if d.get("bill_sent_at") is not None else "🔴"))
    if not d.get("commission_vnd") and _deal_rent(d):    # NOCOMM N14: no commission amount -> the rent
        return (f"{state} {dt} - {lst}👤 {cname} - "
                f"Giá thuê mỗi tháng: {fmt_price(_deal_rent(d))}")
    return (f"{state} {dt} - {lst}👤 {cname} - "
            f"{fmt_price(d.get('commission_vnd'))}")


def _deal_rent(d):
    """The monthly rent of a deal: the one typed, else the base its fee was worked from (listed price)."""
    return int((d or {}).get("rent_price_vnd") or (d or {}).get("fee_base_vnd") or 0)


async def cmd_commission(update, ctx):
    """/commission command AND the menu:deals button (no update.message
    on a button tap — answer by editing the menu message instead)."""
    from account import feat_premium
    uid = update.effective_user.id
    q = update.callback_query
    if q is not None:
        await q.answer()
    if not feat_premium.requires_tier_readonly(uid, "commission"):
        if q is not None:
            await feat_premium.send_gate(q, "commission", uid, edit=True)
        else:
            await feat_premium.send_gate(update, "commission", uid)
        return
    if q is not None:
        await _send_commission(q, uid, _cur_yyyymm(), edit=True)
    else:
        await _send_commission(update.message, uid, _cur_yyyymm(), edit=False)




async def cms_more(update, ctx):
    q = update.callback_query
    await q.answer()
    yyyymm = q.data[len("cms:more:"):]
    y, m = int(yyyymm[:4]), int(yyyymm[4:])
    pm = datetime.datetime(y, m - 1, 1) if m > 1 else datetime.datetime(y - 1, 12, 1)
    await q.edit_message_text("Thao tác quản lý hoa hồng:", reply_markup=InlineKeyboardMarkup([
        [InlineKeyboardButton("Ghi giao dịch mới", callback_data="deal:new")],
        [InlineKeyboardButton("◀ Tháng trước", callback_data=f"cms:m:{pm.strftime('%Y%m')}")],
        [InlineKeyboardButton("Tháng này", callback_data="cms:cur")],
        [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")],
    ]))


async def cms_nav(update, ctx):
    q = update.callback_query
    await q.answer()
    from account import feat_premium
    uid = update.effective_user.id
    if not feat_premium.requires_tier_readonly(uid, "commission"):
        await feat_premium.send_gate(q, "commission", uid, edit=True)
        return
    rest = q.data[len("cms:"):]
    if rest.startswith("page:"):
        _, yyyymm, page_s = rest.split(":", 2)
        await _send_commission(q, update.effective_user.id, yyyymm,
                               edit=True, page=int(page_s))
        return
    if rest.startswith("more:"):
        await cms_more(update, ctx)
        return
    yyyymm = _cur_yyyymm() if rest == "cur" else rest[2:]
    await _send_commission(q, update.effective_user.id, yyyymm, edit=True)


_NOT_FOUND = "Giao dịch này không còn tồn tại."
_PAID = "Giao dịch này đã trả phí giới thiệu nên không sửa được. Cần chỉnh thì nhắn admin ạ."
_BILL_PENDING = "Bill của giao dịch này đang chờ admin duyệt, chờ admin xong hoặc nhắn admin ạ."

# Keep callback codes and writable fields in one table.  The card renderer and
# callback handler must never drift apart (notably ``amt`` versus ``am``).
_EDIT_FIELDS = {
    "commission_vnd": ("amt", "💵 Sửa số tiền"),
    "closed_at": ("dt", "📅 Sửa ngày chốt"),
    "notes": ("nt", "📝 Sửa ghi chú"),
}


def _edit_field_from_callback(code):
    return next((field for field, (callback_code, _) in _EDIT_FIELDS.items()
                 if callback_code == code), None)


def _deal_listing_label(broker_id, deal):
    return client_html(deal_rules.deal_listing_label(broker_id, deal) or "Không gắn căn")


def _deal_refusal(kind):
    return {"not_found": _NOT_FOUND, "deal_paid": _PAID,
            "bill_pending": _BILL_PENDING}.get(kind, _NOT_FOUND)


async def _edit_or_reply(q, text, markup=None, html_mode=False):
    await q.edit_message_text(text, reply_markup=markup,
                              parse_mode="HTML" if html_mode else None)


async def deal_edit_card(update, ctx):
    q, uid = update.callback_query, update.callback_query.from_user.id
    await q.answer()
    deal_id = q.data[len("deal:ed:"):]
    preview = write_core.preview_deal_edit(uid, deal_id, "notes", "")
    if not preview["ok"]:
        await _edit_or_reply(q, _deal_refusal(preview["kind"]), menu_button_keyboard())
        return
    text, kb = _deal_card_content(uid, preview["deal"])
    await _edit_or_reply(q, text, kb, html_mode=True)


def _deal_card_content(uid, deal):
    """Shared deal-card text and keyboard used before and after an edit."""
    from account import feat_payment
    deal_id = deal["id"]
    fee = deal_fee_vnd(deal)       # DEAL30: the fee stored on the deal; an own client has none
    fee_line = (f"Phí giới thiệu: {fmt_price(fee)}\n"
                if fee > 0 and feat_payment.fee_is_shown_for_deal(deal) else "")
    has_amount = bool(deal.get("commission_vnd"))
    amount_line = (f"Hoa hồng: {fmt_price(deal.get('commission_vnd'))}\n" if has_amount else
                   # NOCOMM N14: a deal with no commission amount shows the rent (mini app's approved label)
                   f"Giá thuê mỗi tháng: {fmt_price(_deal_rent(deal))}\n" if _deal_rent(deal) else "")
    text = (f"👤 {client_html(deal.get('client_name') or '?')} — 🏠 {_deal_listing_label(uid, deal)}\n"
            f"{amount_line}"
            f"{fee_line}"
            f"Ngày chốt: {vntime.fmt(deal['closed_at'])}\n"
            f"Ghi chú: {client_html(deal.get('notes') or '—')}")
    amount_code, amount_label = _EDIT_FIELDS["commission_vnd"]
    date_code, date_label = _EDIT_FIELDS["closed_at"]
    notes_code, notes_label = _EDIT_FIELDS["notes"]
    first_row = [InlineKeyboardButton(amount_label, callback_data=f"deal:{amount_code}:{deal_id}"),
                 InlineKeyboardButton(date_label, callback_data=f"deal:{date_code}:{deal_id}")]
    if not has_amount:                     # NOCOMM N15: no commission amount, no «Sửa số tiền» (rent/months: app)
        first_row = first_row[1:]
    kb = InlineKeyboardMarkup([
        first_row,
        [InlineKeyboardButton(notes_label, callback_data=f"deal:{notes_code}:{deal_id}"),
         InlineKeyboardButton("🗑 Xóa giao dịch", callback_data=f"deal:del:{deal_id}")],
        # APPLINK2 (Khanh 29/11): the whole deal form in one tap, beside the typed edits.
        [InlineKeyboardButton("📱 Sửa trong app", web_app=WebAppInfo(url=webapp_url(f"/deals/{deal_id}")))],
        [InlineKeyboardButton("⬅️ Quay lại", callback_data="cms:cur")],
    ])
    return text, kb


async def deal_edit_field(update, ctx):
    q, uid = update.callback_query, update.callback_query.from_user.id
    await q.answer()
    _, code, deal_id = q.data.split(":", 2)
    field = _edit_field_from_callback(code)
    if not field or db.owner_of("deal", deal_id) != uid:
        await _edit_or_reply(q, _NOT_FOUND, menu_button_keyboard())
        return
    ctx.user_data["editing_deal"] = {"deal_id": deal_id, "field": field}
    prompt = {"commission_vnd": "Nhập số tiền hoa hồng mới (ví dụ: 15tr5):",
              "closed_at": "Nhập ngày chốt mới (dd/mm/yyyy):",
              "notes": "Nhập ghi chú mới:"}[field]
    await _edit_or_reply(q, prompt, InlineKeyboardMarkup([[
        InlineKeyboardButton("❌ Hủy", callback_data="deal:nosave")]]))


async def _handle_edit_deal(update, ctx, state, text):
    """Typed edit step: validate and render preview; never writes here."""
    uid = update.effective_user.id
    try:
        result = write_core.preview_deal_edit(uid, state["deal_id"], state["field"], text)
    except db.FieldError as exc:
        prompts = {"commission_vnd": f"Số hoa hồng chưa đúng, {get_pronoun(uid)} nhập lại giúp em nhé.",
                   "closed_at": f"Ngày không hợp lệ hoặc nằm trong tương lai. {get_pronoun(uid)} nhập lại theo định dạng dd/mm/yyyy nhé.",
                   "notes": f"Ghi chú tối đa 500 ký tự, {get_pronoun(uid)} nhập lại giúp em nhé."}
        await update.message.reply_text(prompts.get(exc.field, "Dữ liệu chưa đúng."))
        return True
    if not result["ok"]:
        ctx.user_data.pop("editing_deal", None)
        await update.message.reply_text(_deal_refusal(result["kind"]), reply_markup=menu_button_keyboard())
        return True
    deal, value, field = result["deal"], result["value"], result["field"]
    preview_id = int(ctx.user_data.get("deal_preview_seq") or 0) + 1
    ctx.user_data["deal_preview_seq"] = preview_id
    ctx.user_data["editing_deal"] = {
        "deal_id": deal["id"], "field": field, "value": value,
        "preview_id": preview_id}
    if field == "commission_vnd":
        from account import feat_payment
        body = (f"Hoa hồng: {fmt_price(deal['commission_vnd'])} → {fmt_price(value)}")
        if deal_fee_vnd(deal) > 0 and feat_payment.fee_is_shown_for_deal(deal):
            body += (f"\nPhí giới thiệu: {fmt_price(deal_fee_vnd(deal))} → "
                     f"{fmt_price(deal_fee_vnd(deal, value))}")
    elif field == "closed_at":
        body = f"Ngày chốt: {vntime.fmt(deal['closed_at'])} → {vntime.fmt(value)}"
    else:
        body = "Ghi chú sẽ được cập nhật."
    await update.message.reply_text(body + "\n\nLưu thay đổi này?",
                                    reply_markup=InlineKeyboardMarkup([[
                                        InlineKeyboardButton("✅ Lưu", callback_data=f"deal:save:{preview_id}"),
                                        InlineKeyboardButton("❌ Hủy", callback_data=f"deal:nosave:{preview_id}"),
                                    ]]))
    return True


async def _notify_admin_from_audit(ctx, row):
    if not admin_notify.admin_id():
        return
    message = write_core.deal_admin_message(row)
    await admin_notify.send(message["text"], parse_mode=message["parse_mode"], bot=ctx.bot)


async def deal_save_edit(update, ctx):
    q, uid = update.callback_query, update.callback_query.from_user.id
    await q.answer()
    state = ctx.user_data.get("editing_deal")
    parts = q.data.split(":", 2)
    preview_id = parts[2] if len(parts) == 3 else None
    if (not state or "value" not in state or preview_id is None
            or preview_id != str(state.get("preview_id"))):
        await _edit_or_reply(
            q, f"Bản xem trước này đã cũ, {get_pronoun(uid)} bấm Lưu ở bản mới nhất nhé.")
        return
    ctx.user_data.pop("editing_deal", None)
    try:
        result = write_core.save_deal_edit(uid, state["deal_id"], uid, "bot",
                                           state["field"], state["value"])
    except db.DealConflictError as exc:
        await _edit_or_reply(q, _deal_refusal(exc.code), menu_button_keyboard())
        return
    if not result["ok"]:
        await _edit_or_reply(q, _deal_refusal(result["kind"]), menu_button_keyboard())
        return
    if state["field"] == "commission_vnd" and result["changed"]:
        rows = db.audit_for_admin(0, uid)
        await _notify_admin_from_audit(ctx, next(r for r in rows if r["deal_id"] == state["deal_id"] and r["field"] == "commission_vnd"))
    deal = db.get_deal(state["deal_id"])
    card_text, card_kb = _deal_card_content(uid, deal)
    await _edit_or_reply(q, "Đã sửa ✓\n\n" + card_text, card_kb, html_mode=True)


async def deal_delete_ask(update, ctx):
    q, uid = update.callback_query, update.callback_query.from_user.id
    await q.answer()
    deal_id = q.data[len("deal:del:"):]
    result = write_core.preview_deal_edit(uid, deal_id, "notes", "")
    if not result["ok"]:
        await _edit_or_reply(q, _deal_refusal(result["kind"]), menu_button_keyboard())
        return
    deal = result["deal"]
    from account import feat_payment
    fee_text = (f"\nPhí giới thiệu {fmt_price(deal_fee_vnd(deal))}"
                " sẽ không còn phải trả, admin sẽ được báo."
                if deal_fee_vnd(deal) > 0 and feat_payment.fee_is_shown_for_deal(deal) else "")
    ask = (f"Xóa giao dịch {client_html(deal.get('client_name') or '?')} — {_deal_listing_label(uid, deal)}, "
           f"hoa hồng {fmt_price(deal['commission_vnd'])}?{fee_text}" if deal.get("commission_vnd") else
           # NOCOMM N13: a deal saved without a commission amount
           f"Xóa giao dịch {client_html(deal.get('client_name') or '?')} — {_deal_listing_label(uid, deal)}?{fee_text}")
    await _edit_or_reply(q, ask,
                          InlineKeyboardMarkup([[InlineKeyboardButton("🗑 Xóa", callback_data=f"deal:delok:{deal_id}"),
                                                 InlineKeyboardButton("❌ Giữ lại", callback_data=f"deal:ed:{deal_id}")]]), True)


async def deal_delete_confirm(update, ctx):
    q, uid = update.callback_query, update.callback_query.from_user.id
    await q.answer()
    deal_id = q.data[len("deal:delok:"):]
    try:
        result = write_core.cancel_deal_with_client_status(uid, deal_id, uid, "bot")
    except db.DealConflictError as exc:
        await _edit_or_reply(q, _deal_refusal(exc.code), menu_button_keyboard())
        return
    if not result["ok"]:
        await _edit_or_reply(q, _deal_refusal(result["kind"]), menu_button_keyboard())
        return
    rows = db.audit_for_admin(0, uid)
    await _notify_admin_from_audit(ctx, next(r for r in rows if r["deal_id"] == deal_id and r["action"] == "delete"))
    # FLOWFIX-D F15: the home the deal forced to rented is asked about in its own message (one core: db.deals).
    reopen = deal_rules.reopen_question_after_delete(uid, result["deal"])
    if reopen:
        await ctx.bot.send_message(uid, reopen["text_vi"], reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton(reopen["free_vi"], callback_data=f"deal:ro:free:{reopen['listing_id']}"),
            InlineKeyboardButton(reopen["keep_vi"], callback_data=f"deal:ro:rented:{reopen['listing_id']}")]]))
    if result["ask_client_status"]:
        c = result["client"]
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("Đang đàm phán", callback_data=f"deal:st:{c['id']}:negotiating"),
                                    InlineKeyboardButton("Đã cọc", callback_data=f"deal:st:{c['id']}:deposited")],
                                   [InlineKeyboardButton("Giữ nguyên", callback_data=f"deal:st:{c['id']}:keep")]])
        await _edit_or_reply(q, f"Đã xóa ✓\n\nKhách {client_html(c.get('name') or '?')} đang là Đã thuê. Đổi lại thành:", kb, True)
    else:
        await _edit_or_reply(q, "Đã xóa ✓", InlineKeyboardMarkup([[
            InlineKeyboardButton("💰 Hoa hồng", callback_data="cms:cur")]]))


async def deal_reopen_cb(update, ctx):
    """deal:ro:<free|rented>:<listing_id> - FLOWFIX-D F15 answer to "Mở lại căn này?"."""
    q, uid = update.callback_query, update.callback_query.from_user.id
    await q.answer()
    choice, _, listing_id = q.data[len("deal:ro:"):].partition(":")
    result = deal_rules.answer_reopen_after_delete(uid, listing_id, choice, source="bot")
    if result["ok"]:
        text = (deal_rules.REOPEN_DONE_FREE_VI if result["kind"] == "reopened"
                else deal_rules.REOPEN_DONE_KEEP_VI)
    else:
        text = deal_rules.REOPEN_STALE_VI
    await _edit_or_reply(q, text, None)


async def deal_client_status_after_delete(update, ctx):
    from db import deal_outcome
    q, uid = update.callback_query, update.callback_query.from_user.id
    await q.answer()
    payload = q.data[len("deal:st:"):]
    client_id, separator, status = payload.rpartition(":")
    if not separator:
        await _edit_or_reply(q, _NOT_FOUND, menu_button_keyboard())
        return
    client = db.get_client(client_id, broker_id=uid)
    if not client:
        await _edit_or_reply(q, _NOT_FOUND, menu_button_keyboard())
        return
    if status in ("negotiating", "deposited"):
        changed = deal_outcome.change_rented_client_status(uid, client_id, status)
        text = ("Đã cập nhật trạng thái khách. ✓" if changed
                else f"{get_pronoun(uid).capitalize()}, trạng thái khách đã đổi rồi ạ.")
    else:
        text = "Đã giữ nguyên trạng thái khách ✓"
    await _edit_or_reply(q, text, InlineKeyboardMarkup([[
        InlineKeyboardButton("💰 Hoa hồng", callback_data="cms:cur")]]))


async def deal_cancel_edit(update, ctx):
    q = update.callback_query
    await q.answer()
    state = ctx.user_data.get("editing_deal")
    parts = q.data.split(":", 2)
    preview_id = parts[2] if len(parts) == 3 else None
    if preview_id is not None:
        if not state or preview_id != str(state.get("preview_id")):
            await _edit_or_reply(q, "Đã hủy thay đổi.", InlineKeyboardMarkup([[
                InlineKeyboardButton("💰 Hoa hồng", callback_data="cms:cur")]]))
            return
    elif state and "value" in state:
        await _edit_or_reply(q, "Đã hủy thay đổi.", InlineKeyboardMarkup([[
            InlineKeyboardButton("💰 Hoa hồng", callback_data="cms:cur")]]))
        return
    ctx.user_data.pop("editing_deal", None)
    await _edit_or_reply(q, "Đã hủy thay đổi.", InlineKeyboardMarkup([[
        InlineKeyboardButton("💰 Hoa hồng", callback_data="cms:cur")]]))


async def deal_new(update, ctx):
    """Smart deal entry: suggest (listing, client) pairs first."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    pairs = db.suggested_deal_pairs(uid)
    if not pairs:
        clients = db.list_clients(uid, limit=4)
        if not clients:
            await q.edit_message_text(
                f"{pn.capitalize()} chưa có khách ở trạng thái đàm phán/cọc/thuê "
                f"để nhập giao dịch. Thêm khách trước nhé!",
                reply_markup=menu_button_keyboard())
            return
        kb = [[InlineKeyboardButton(
            f"👤 {c.get('name') or '(chưa có tên)'}",
            callback_data=f"deal:mc:{c['id']}")] for c in clients]
        kb.append([InlineKeyboardButton("Xem thêm hoặc tạo trong ứng dụng", web_app=WebAppInfo(url=webapp_url("/deals/new")))])
        kb.append([InlineKeyboardButton("❌ Hủy", callback_data="cms:cur")])
        if sum(len(row) for row in kb) > 6:
            kb = cap_rows(kb, more_url=webapp_url("/deals"), keep_tail=1)
        await q.edit_message_text(
            "Chưa có cặp gợi ý. Chọn khách cho giao dịch này:",
            reply_markup=InlineKeyboardMarkup(kb))
        return
    st_label = {"rented": "đã thuê", "deposited": "đã cọc",
                "negotiating": "đàm phán"}
    lines = ["Chọn giao dịch cần ghi nhận:" if _rent_basis() else "Chọn giao dịch để nhập hoa hồng:"]   # NOCOMM N6
    kb = []
    for i, pr in enumerate(pairs[:item_budget(1)], 1):
        c, l = pr["client"], pr["listing"]
        p = l["parsed"]
        label = listing_rules.listing_display_name(p)
        cname = c.get("name") or "?"
        why = ("căn vừa cho thuê" if pr.get("rank") == -1 else
               f"trạng thái: {st_label.get(c['status'], CLIENT_STATUS_LABEL.get(c['status'], c['status']))}")
        lines.append(
            f"\n{i}. 🏠 {label} — 👤 {cname}\n"
            f"   ({why})")
        kb.append([InlineKeyboardButton(
            numbered_label(i, cname),
            callback_data=f"deal:pick:{c['id']}:{l['id']}")])
    kb.append([InlineKeyboardButton("❌ Hủy", callback_data="cms:cur")])
    kb = with_app_hint(kb, webapp_url("/deals/new"), keep_tail=1, force=True)
    await q.edit_message_text("\n".join(lines),
                              reply_markup=InlineKeyboardMarkup(kb))


def _parse_deal_pick(data):
    """'deal:pick:cli:xxx:tg:yyy' -> ('cli:xxx', 'tg:yyy')."""
    payload = data[len("deal:pick:"):]
    i = payload.find(":tg:")
    if i < 0:
        return None, None
    return payload[:i], payload[i + 1:]


async def deal_pick(update, ctx):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    client_id, listing_id = _parse_deal_pick(q.data)
    c = await require_owned_client(q, ctx, uid, client_id) \
        if client_id else None
    l = db.get_listing(listing_id) if listing_id else None
    if not c:
        return
    if not l or not deal_rules.usable_listing(uid, listing_id):
        await q.edit_message_text("Thông tin giao dịch không còn hợp lệ.",
                                  reply_markup=menu_button_keyboard())
        return
    await _ask_deal_amount(q, ctx, uid, c, l, edit=True)


async def deal_pick_client(update, ctx):
    """Manual flow step 1: client chosen, now pick a listing."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    client_id = q.data[len("deal:mc:"):]
    c = await require_owned_client(q, ctx, uid, client_id, "deal_new")
    if not c:
        return
    # Pre-fill: if this client already has a chosen listing, skip the pick.
    l = _get_client_choice_listing(c)
    if l and l.get("broker_id") == uid:
        await _ask_deal_amount(q, ctx, uid, c, l, edit=True)
        return
    ctx.user_data["deal_new"] = {"client_id": client_id}
    active = {row["id"]: row for row in db.search_listings(
        uid, {"status": "active"}, limit=1_000_000)}
    listings = [active[lid] for lid in send_rules.picker_listing_ids(
        uid, client_id, listings=active.values(), client_record=c)
                if lid in active]
    # BWFIX2 A: the home this client was sent / viewed / booked and that is now rented (or deposited,
    # negotiating) is the likely deal - it goes first, although the active-only picker never lists it.
    links = deal_rules.client_listing_links(c)
    closed = []
    for lid in sorted(links, key=lambda x: -links[x]):
        l = deal_rules.usable_listing(uid, lid)
        if l and l.get("status") in ("rented", "deposited", "negotiating"):
            closed.append(l)
    closed.sort(key=lambda l: l.get("status") != "rented")      # stable: rented first, then the rest
    listings = (closed + [l for l in listings if l["id"] not in {x["id"] for x in closed}])[:3]
    labels = listing_rules.picker_labels(listings)
    kb, item_lines = [], []
    for number, l in enumerate(listings, start=1):
        full = (labels[l["id"]] if labels[l["id"]] != listing_rules.listing_display_name(
            l.get("parsed") or {}) else listing_line(l).splitlines()[0])
        item_lines.append(f"{number}. {client_html(full)}")
        kb.append([InlineKeyboardButton(
            numbered_label(number, full), callback_data=f"deal:ml:{l['id']}")])
    kb.append([InlineKeyboardButton("Xem thêm hoặc tạo trong ứng dụng", web_app=WebAppInfo(url=webapp_url("/deals/new", client_id=client_id)))])
    kb.append([InlineKeyboardButton("Không gắn căn", callback_data="deal:ml:none")])
    kb.append([InlineKeyboardButton("❌ Hủy", callback_data="cms:cur")])
    if sum(len(row) for row in kb) > 6:
        kb = cap_rows(kb, more_url=webapp_url("/deals"), keep_tail=2)
    await q.edit_message_text(
        f"Giao dịch cho <b>{client_html(c.get('name'))}</b> — chọn tin:"
        + ("\n\n" + "\n".join(item_lines) if item_lines else ""),
        parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb))


async def deal_pick_listing(update, ctx):
    """Manual flow step 2: listing chosen, ask for the amount."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    dn = ctx.user_data.pop("deal_new", None)
    listing_id = q.data[len("deal:ml:"):]
    c = await require_owned_client(q, ctx, uid, dn.get("client_id"),
                                   "deal_new") if dn else None
    l = None if listing_id == "none" else db.get_listing(listing_id)
    if not c:
        if not dn:
            await q.edit_message_text("Thông tin giao dịch không còn hợp lệ.",
                                      reply_markup=menu_button_keyboard())
        return
    if listing_id != "none" and (not l or not deal_rules.usable_listing(uid, listing_id)):
        await q.edit_message_text("Thông tin giao dịch không còn hợp lệ.",
                                  reply_markup=menu_button_keyboard())
        return
    await _ask_deal_amount(q, ctx, uid, c, l, edit=True)


async def deal_vw_start(update, ctx):
    """deal:vw:<viewing id> - DEALBTN: "Ghi deal" under one finished viewing. The viewing already names the client and
    the home(s), so the broker does not pick them again: one home goes straight to the commission step, several
    homes show a short picker (deal:ml) limited to this viewing's homes."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    vid = q.data[len("deal:vw:"):]
    v = db.get_viewing(vid)
    if not v or v.get("broker_id") != uid or v.get("status") != "done" or not v.get("client_id"):
        await q.edit_message_text("Thông tin giao dịch không còn hợp lệ.", reply_markup=menu_button_keyboard())
        return
    c = await require_owned_client(q, ctx, uid, v["client_id"], "deal_new")
    if not c:
        return
    homes = [l for l in (deal_rules.usable_listing(uid, lid) for lid in (v.get("listing_ids") or [])) if l]
    if len(homes) <= 1:
        await _ask_deal_amount(q, ctx, uid, c, homes[0] if homes else None, edit=True)
        return
    ctx.user_data["deal_new"] = {"client_id": c["id"]}
    labels = listing_rules.picker_labels(homes)
    kb = [[InlineKeyboardButton(numbered_label(n, labels[l["id"]]), callback_data=f"deal:ml:{l['id']}")]
          for n, l in enumerate(homes[:3], start=1)]
    kb.append([InlineKeyboardButton("❌ Hủy", callback_data="cms:cur")])
    await q.edit_message_text(f"Giao dịch cho <b>{client_html(c.get('name'))}</b> — chọn tin:",
                              parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb))

async def deal_tn_start(update, ctx):
    """deal:tn:<viewing id>:<home index> - DEAL30 D6: the deal form at the commission step, with the TrueNest renter's
    client card and the home the broker said was closed already chosen."""
    from db import deal_outcome
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    parts = q.data.split(":")
    info = None
    try:
        index, vid = int(parts[-1]), ":".join(parts[2:-1])
        info = deal_outcome.truenest_viewing_info(uid, vid)
        listing_id = info["viewing"]["listing_ids"][index] if info and index >= 0 else None
    except (ValueError, IndexError):
        listing_id = None
    has_card = bool(info and listing_id and info["intent"].get("client_id"))
    c = await require_owned_client(q, ctx, uid, info["intent"]["client_id"], "deal_new") if has_card else None
    l = db.get_listing(listing_id) if listing_id else None
    if not c:
        if not (info and listing_id):
            await q.edit_message_text("Thông tin giao dịch không còn hợp lệ.", reply_markup=menu_button_keyboard())
        return
    if not l or not deal_rules.usable_listing(uid, listing_id):
        await q.edit_message_text("Thông tin giao dịch không còn hợp lệ.", reply_markup=menu_button_keyboard())
        return
    await _ask_deal_amount(q, ctx, uid, c, l, edit=True)


def _rent_basis():
    """NOCOMM 13/12: True while the fee is on rent (TRUENEST_FEE_ON_RENT) - the bot's deal words drop «hoa hồng»."""
    from db import deal_source
    return deal_source.fee_basis() == "rent"


def _rent_plan(uid, client_id, listing_id):
    """NOCOMM 13/12 (Khanh «Bỏ hỏi hoa hồng đi»): what the bot asks when a deal is recorded.
    "off"    fee on commission (TRUENEST_FEE_ON_RENT off): the old commission step, unchanged;
    "rent"   TrueNest renter, home with no listed rent, rent required (deal_source.RENT_REQUIRED_REASONS): B1 then B2;
    "rent_opt" same, free trial (RENT_ASKED_REASONS): B1 too, but «bỏ qua» still saves the deal (B2 next);
    "months" TrueNest renter whose fee the lease months move: B2 only;
    "save"   own client or fee switch off: nothing to ask, the deal is saved."""
    from db import deal_source
    if deal_source.fee_basis() != "rent":
        return "off"
    try:
        terms = deal_source.fee_terms(uid, client_id, listing_id, None)
    except Exception:  # noqa: BLE001 - never block a deal over the preview
        log.exception("nocomm: fee preview failed")
        return "save"
    if terms.get("source") != "truenest" or terms.get("fee_reason") == "switch_off":
        return "save"
    if terms.get("needs_rent"):
        return "rent"
    return "rent_opt" if terms.get("ask_rent") else "months"


# NOCOMM 13/12 N2: B1 (approved 11/12, webapp.api_clients_deals.RENT_REQUIRED_VI) + the mini app's rent example.
RENT_ASK_VI = "Nhập tiền nhà mỗi tháng để tính phí giới thiệu. (vd: 17tr)"
# NOCOMM 13/12 N7 (Khanh duyệt nguyên văn): the step is dropped (long message, or «bỏ qua» on a required rent).
PAUSE_VI = "Em tạm gác bước ghi giao dịch nhé — khi nào cần thì vào 💰 Hoa hồng ạ."


def _deal_head(c, l):
    """N1/N2 heading: «Ghi giao dịch 🎉» + client — home (the 📝 Ghi giao dịch button's own words)."""
    label = listing_rules.listing_display_name((l or {}).get("parsed") or {})
    return ("Ghi giao dịch 🎉\n"
            f"👤 {c.get('name') or '?'}" + (f" — 🏠 {label}" if l else " — Không gắn căn"))


def _rent_ask_markup(optional=False, uid=None):
    if optional:                                   # free trial: «Bỏ qua» (the months step's own label) keeps the deal
        from broker_clients import deal_months_text as dm
        return InlineKeyboardMarkup([[
            InlineKeyboardButton(dm.text_for(dm.step_lang(uid), dm.SKIP), callback_data="deal:rent_skip"),
            InlineKeyboardButton("❌ Hủy", callback_data="cms:cur")]])
    return InlineKeyboardMarkup([[InlineKeyboardButton("❌ Hủy", callback_data="cms:cur")]])


async def _ask_deal_amount(msg_or_q, ctx, uid, c, l, edit):
    p = (l or {}).get("parsed") or {}
    label = listing_rules.listing_display_name(p)
    ctx.user_data["adding_deal"] = {"client_id": c["id"],
                                    "listing_id": l["id"] if l else None,
                                    "client_name": c.get("name") or ""}
    plan = _rent_plan(uid, c["id"], l["id"] if l else None)
    if plan != "off":                                  # NOCOMM: fee on rent - the bot never asks the commission
        ad = ctx.user_data["adding_deal"]
        if plan == "save":
            if edit:
                await msg_or_q.edit_message_text(_deal_head(c, l))
            message = msg_or_q.message if edit else msg_or_q
            await _save_add_deal(message, ctx, uid, ad, c, None, None)
            return
        if plan in ("rent", "rent_opt"):
            ad["step"] = "rent"
            ad["rent_optional"] = plan == "rent_opt"
            text, kb = _deal_head(c, l) + "\n" + RENT_ASK_VI, _rent_ask_markup(plan == "rent_opt", uid)
        else:
            ad["step"] = "months"
            question, kb = _lease_question(uid)
            text = _deal_head(c, l) + "\n" + question
        if edit:
            await msg_or_q.edit_message_text(text, reply_markup=kb)
        else:
            await msg_or_q.reply_text(text, reply_markup=kb)
        return
    text = (f"Hoa hồng giao dịch này bao nhiêu ạ? 🎉\n"
            f"👤 {c.get('name') or '?'}" + (f" — 🏠 {label}" if l else " — Không gắn căn") + "\n"
            f"(vd: 15tr, hoặc gõ “bỏ qua”)")
    kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("❌ Hủy", callback_data="cms:cur")]])
    if edit:
        await msg_or_q.edit_message_text(text, reply_markup=kb)
    else:
        await msg_or_q.reply_text(text, reply_markup=kb)


# Words allowed next to the digits of a commission reply ("15tr",
# "1,5 tỷ", "500k", "7.500.000đ"). The list lives in db.money next to the
# reader itself, so the filter can never accept a unit the reader cannot
# turn into money (tests/test_money_premium.py pins this).
_AMOUNT_UNITS = money.AMOUNT_WORDS
_AMOUNT_MAX_LEN = 30


def _looks_like_amount(text):
    """True for a short, single-line money amount such as '15tr'."""
    return money.looks_like_amount(text, max_len=_AMOUNT_MAX_LEN)


async def _handle_add_deal(update, ctx, ad, text):
    """Commission-amount step. Returns True when the message was the
    answer (or a skip); False when it clearly is something else -- then the
    step is released and bot.on_text routes the message as usual, so e.g. a
    pasted listing is not booked as a commission because it mentions 8tr."""
    if ad.get("step") == "renew":                   # FEERENEW: typed months for the renewal question
        from broker_clients import feat_renewal
        return await feat_renewal.handle_text(update, ctx, ad, text)
    if ad.get("step") == "months":                  # DEALMONTHS: the amount is read, this answers the lease months
        return await _handle_lease_text(update, ctx, ad, text)
    if ad.get("step") == "rent":                    # NOCOMM: fee on rent, home with no listed rent - B1 in chat
        return await _handle_rent_text(update, ctx, ad, text)
    if ad.get("step") == "confirm":                 # NOCOMM: the own-client question waits for its button;
        ctx.user_data.pop("adding_deal", None)      # a typed message is not an answer - release, route as usual
        return False
    uid = update.effective_user.id
    t = text.strip().lower()
    plain_number = re.fullmatch(r"\d+(?:[.,]\d+)?", t)
    client_id = ad.get("client_id")
    c = await require_owned_client(update.message, ctx, uid, client_id,
                                   "adding_deal") if client_id else None
    if client_id and not c:
        return True
    if t in ("bỏ qua", "bo qua", "skip", "hủy", "huy", "cancel"):
        ctx.user_data.pop("adding_deal", None)
        await update.message.reply_text("Em sẽ không lưu giao dịch này.",
                                        reply_markup=menu_button_keyboard())
        return True
    if not _looks_like_amount(text) and not plain_number:
        if len(t) > _AMOUNT_MAX_LEN or "\n" in t:
            ctx.user_data.pop("adding_deal", None)
            await update.message.reply_text(
                "Em tạm gác bước nhập hoa hồng nhé — khi nào cần thì vào "
                "💰 Hoa hồng ạ.")
            return False
        await update.message.reply_text(
            f"Em chưa hiểu số tiền, {get_pronoun(uid)} nhập lại giúp em nhé? (vd: 15tr)")
        return True
    # db.money reads the WHOLE reply or nothing: "15tr5" is 15,5 triệu,
    # and an ambiguous reply ("7.500.000k") is asked again instead of being
    # booked as a shortened number.  A bare small number ("15") goes to the
    # shared commission_money check, which asks "Ý anh là 15 triệu?" (RD D1).
    val = money.parse_money(text)
    if val is None and plain_number:
        val = float(t.replace(",", "."))
    # Let the shared validator give its precise retry prompt for zero instead
    # of treating it as an unreadable amount.
    if val is None and re.fullmatch(r"0+(?:[.,]0+)?(?:\s*(?:k|nghìn|ngàn|nghin|ngan))?", t):
        val = 0
    if val is None:
        await update.message.reply_text(
            f"Em chưa hiểu số tiền, {get_pronoun(uid)} nhập lại giúp em nhé?"
            " (vd: 15tr, 15tr5, 500k, 1,5 tỷ)")
        return True
    try:
        deal_rules.deal_field_values(val)          # DEALMONTHS: a bad amount is refused before the months question
    except db.FieldError as exc:
        await update.message.reply_text(_amount_error_text(uid, exc))
        return True
    if _lease_moves_fee(uid, ad, val):
        ad["commission_vnd"] = val
        ad["step"] = "months"
        text, kb = _lease_question(uid)
        await update.message.reply_text(text, reply_markup=kb)
        return True
    return await _save_add_deal(update.message, ctx, uid, ad, c, val, None)


async def _handle_rent_text(update, ctx, ad, text):
    """NOCOMM 13/12: the monthly rent typed in chat (B1, required: a «bỏ qua» drops the deal with N7), then B2."""
    uid = update.effective_user.id
    pn = get_pronoun(uid)
    t = text.strip().lower()
    if t in ("hủy", "huy", "cancel"):
        ctx.user_data.pop("adding_deal", None)
        await update.message.reply_text("Em sẽ không lưu giao dịch này.", reply_markup=menu_button_keyboard())
        return True
    if t in ("bỏ qua", "bo qua", "skip"):
        if ad.get("rent_optional"):                 # free trial: no rent, the deal is still saved - on to the months
            ad["step"] = "months"
            question, kb = _lease_question(uid)
            await update.message.reply_text(question, reply_markup=kb)
            return True
        ctx.user_data.pop("adding_deal", None)
        await update.message.reply_text(PAUSE_VI, reply_markup=menu_button_keyboard())
        return True
    plain_number = re.fullmatch(r"\d+(?:[.,]\d+)?", t)
    if not _looks_like_amount(text) and not plain_number:
        if len(t) > _AMOUNT_MAX_LEN or "\n" in t:
            ctx.user_data.pop("adding_deal", None)
            await update.message.reply_text(PAUSE_VI)
            return False
        await update.message.reply_text(
            f"Em chưa hiểu số tiền, {get_pronoun(uid)} nhập lại giúp em nhé? (vd: 15tr)")
        return True
    val = money.parse_money(text)
    if val is None and plain_number:
        val = float(t.replace(",", "."))
    if val is None:
        await update.message.reply_text(
            f"Em chưa hiểu số tiền, {get_pronoun(uid)} nhập lại giúp em nhé? (vd: 15tr)")
        return True
    try:
        rent = deal_rules.deal_extra_value("rent_price_vnd", val)
    except db.FieldError as exc:
        if exc.reason == "price_maybe_millions":
            suggested = f"{exc.suggested_value / 1_000_000:g}" if exc.suggested_value else ""
            await update.message.reply_text(f"Ý {get_pronoun(uid)} là {suggested} triệu?")
        else:
            await update.message.reply_text(
                f"Giá trị này ngoài khoảng cho phép: 1 triệu đến 200 triệu/tháng. {pn.capitalize()} nhập lại nhé.")
        return True
    client_id = ad.get("client_id")
    if client_id and not await require_owned_client(update.message, ctx, uid, client_id, "adding_deal"):
        return True
    ad["rent_price_vnd"] = rent
    ad["step"] = "months"
    question, kb = _lease_question(uid)
    await update.message.reply_text(question, reply_markup=kb)
    return True


def _amount_error_text(uid, exc):
    if exc.reason == "must_be_positive":
        return f"Hoa hồng phải lớn hơn 0, {get_pronoun(uid)} nhập lại giúp em nhé."
    if exc.reason == "out_of_range":
        return f"Hoa hồng chỉ trong khoảng 100 nghìn đến 5 tỷ, {get_pronoun(uid)} nhập lại giúp em nhé."
    if exc.reason == "price_maybe_millions":
        suggested = f"{exc.suggested_value / 1_000_000:g}" if exc.suggested_value else ""
        return f"Ý {get_pronoun(uid)} là {suggested} triệu?"
    return f"Số hoa hồng chưa đúng, {get_pronoun(uid)} nhập lại giúp em nhé."


# ---------------------------------------------------------------- DEALMONTHS 12/12: lease months step

def _lease_moves_fee(uid, ad, commission_vnd):
    """True when the lease months change what this deal owes (or would owe in the free trial): a TrueNest renter's
    deal under the rent fee basis with a rent to work from. Same rule as the mini app's half-fee note (on_rent).
    Own clients and the commission basis are not asked: the months never move their fee."""
    from db import deal_source
    try:
        if deal_source.fee_basis() != "rent":
            return False
        terms = deal_source.fee_terms(uid, ad.get("client_id"), ad.get("listing_id"), commission_vnd,
                                      rent_price_vnd=ad.get("rent_price_vnd"))    # NOCOMM: preview on the typed rent
    except Exception:  # noqa: BLE001 - never block a deal over the question
        log.exception("dealmonths: fee preview failed")
        return False
    return (terms.get("source") == "truenest" and terms.get("fee_reason") != "switch_off"
            and not terms.get("needs_rent"))


def _lease_question(uid):
    """(text, keyboard) of the months step, in ONE language: English only once the question's English is approved."""
    from broker_clients import deal_months_text as dm
    lang = dm.step_lang(uid)
    short = int(db.settings.get("TRUENEST_FEE_SHORT_LEASE_MONTHS"))
    text = dm.text_for(lang, dm.QUESTION) + "\n" + dm.text_for(lang, dm.HALF_NOTE).replace("{n}", str(short))
    months = dm.text_for(lang, dm.MONTHS_LABEL)
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton(months.replace("{n}", str(n)), callback_data=f"deal:lm:{n}") for n in dm.QUICK_MONTHS],
        [InlineKeyboardButton(dm.text_for(lang, dm.SKIP), callback_data="deal:lm:skip"),
         InlineKeyboardButton("❌ " + dm.text_for(lang, dm.CANCEL), callback_data="cms:cur")]])
    return text, kb


def _lease_value(text):
    """1..60 for a typed number of months, "skip" for a skip word, None otherwise (same bounds as the mini app)."""
    t = text.strip().lower()
    if t in ("bỏ qua", "bo qua", "skip"):
        return "skip"
    m = re.fullmatch(r"(\d{1,3})\s*(?:tháng|thang|months?|m)?", t)
    if m and 1 <= int(m.group(1)) <= 60:
        return int(m.group(1))
    return None


async def _handle_lease_text(update, ctx, ad, text):
    """The months step answered by typing. False (step released) for a long or multi-line message, like the amount."""
    from broker_clients import deal_months_text as dm
    uid = update.effective_user.id
    t = text.strip().lower()
    if t in ("hủy", "huy", "cancel"):
        ctx.user_data.pop("adding_deal", None)
        await update.message.reply_text("Em sẽ không lưu giao dịch này.", reply_markup=menu_button_keyboard())
        return True
    value = _lease_value(text)
    if value is None:
        if len(t) > _AMOUNT_MAX_LEN or "\n" in t:
            ctx.user_data.pop("adding_deal", None)
            await update.message.reply_text(
                PAUSE_VI if _rent_basis() else "Em tạm gác bước nhập hoa hồng nhé — khi nào cần thì vào 💰 Hoa hồng ạ.")
            return False
        await update.message.reply_text(dm.text_for(dm.step_lang(uid), dm.LEASE_ERROR))
        return True
    client_id = ad.get("client_id")
    c = await require_owned_client(update.message, ctx, uid, client_id, "adding_deal") if client_id else None
    if client_id and not c:
        return True
    return await _save_add_deal(update.message, ctx, uid, ad, c, ad.get("commission_vnd"),
                                None if value == "skip" else value)


async def deal_lease_pick(update, ctx):
    """deal:lm:<months|skip> - a quick pick of the months step."""
    from broker_clients import deal_months_text as dm
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    ad = ctx.user_data.get("adding_deal")
    raw = q.data[len("deal:lm:"):]
    value = "skip" if raw == "skip" else _lease_value(raw)
    if not ad or ad.get("step") != "months" or value is None:
        await q.edit_message_text("Thông tin giao dịch không còn hợp lệ.", reply_markup=menu_button_keyboard())
        return
    client_id = ad.get("client_id")
    c = await require_owned_client(q, ctx, uid, client_id, "adding_deal") if client_id else None
    if client_id and not c:
        return
    lang = dm.step_lang(uid)
    chosen = "—" if value == "skip" else dm.text_for(lang, dm.MONTHS_LABEL).replace("{n}", str(value))
    await q.edit_message_text(f"{dm.text_for(lang, dm.LEASE_LABEL)}: {chosen}")
    await _save_add_deal(q.message, ctx, uid, ad, c, ad.get("commission_vnd"), None if value == "skip" else value)


async def _save_add_deal(message, ctx, uid, ad, c, val, lease_months):
    """Record the deal (amount already read) and send the saved line + payment text. `message` gets the replies."""
    client_id = ad.get("client_id")
    try:
        result = write_core.record_deal(
            uid, client_id=client_id, client_name=ad.get("client_name") or "",
            listing_id=ad.get("listing_id"), commission_vnd=val, lease_months=lease_months,
            rent_price_vnd=ad.get("rent_price_vnd"))
    except db.FieldError as exc:
        if exc.field == "rent_price_vnd" and exc.reason == "required":
            # FEERENT 5 (B1 + B4): a TrueNest client's deal needs the monthly rent; the bot does not ask for it,
            # it opens the full deal form in the mini app (client carried over).
            ctx.user_data.pop("adding_deal", None)
            from webapp.api_clients_deals import RENT_REQUIRED_VI      # one copy of the approved sentence (B1)
            await message.reply_text(
                RENT_REQUIRED_VI,
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(
                    "Mở phiếu đầy đủ", web_app=WebAppInfo(url=webapp_url("/deals/new", client_id=ad.get("client_id"))))]]))
            return True
        await message.reply_text(_amount_error_text(uid, exc))
        return True
    if result.get("kind") in ("client_match", "client_profile_required"):
        await message.reply_text(result["text_vi"])
        return True
    if result.get("kind") in ("not_found", "client_cancelled"):
        # Same refusal kinds as POST /api/deals (404 / 400); never "duplicate".
        ctx.user_data.pop("adding_deal", None)
        await message.reply_text(
            result.get("text_vi") or "Thông tin giao dịch không còn hợp lệ.",
            reply_markup=menu_button_keyboard())
        return True
    deal_id = result.get("deal_id")
    if not deal_id:
        ctx.user_data.pop("adding_deal", None)
        await message.reply_text(
            "Giao dịch này đã được lưu trước đó rồi ạ.", reply_markup=menu_button_keyboard())
        return True
    ctx.user_data.pop("adding_deal", None)
    client_name = ad.get("client_name") or (c or {}).get("name") or ""
    saved_text = (f"Đã lưu giao dịch {client_name}: "
                  f"hoa hồng {fmt_price(val)} 🎉") if val else f"Đã lưu giao dịch {client_name} 🎉"   # NOCOMM N4
    if result.get("listing_rented"):
        listing = db.get_listing(ad.get("listing_id")) or {}
        listing_name = listing_rules.listing_display_name(
            listing.get("parsed") or {})
        saved_text += (f" Căn {listing_name} đã chuyển sang "
                       "Đã cho thuê.")
    if result.get("owner_asked_text"):
        saved_text += "\n" + result["owner_asked_text"]
    await message.reply_text(
        saved_text, reply_markup=menu_button_keyboard())
    # Ask for the platform fee transfer + receipt photo.
    from account import feat_payment  # lazy: avoid cycle
    deal_id = result.get("deal_id")
    deal = db.get_deal(deal_id) or result.get("deal")
    if deal and feat_payment.fee_is_shown_for_deal(deal):
        await message.reply_text(
            feat_payment.payment_instructions_text(deal),
            parse_mode="HTML", reply_markup=feat_payment.payment_instructions_markup(deal))
    return True


# ---------------------------------------------------------------- auto prompt

# Statuses that trigger the automatic commission prompt.
COMMISSION_TRIGGER_STATUSES = ("contracted", "rented")


def _get_client_choice_listing(c):
    """Return the listing from client_choice, or None.

    Defensive: client_choice column/function may not exist in older DBs.
    choice format: {"id": "tg:xxx", "chosen_at": ...} or plain id string.
    """
    if not c:
        return None
    choice = c.get("client_choice")
    if not choice:
        return None
    if isinstance(choice, str):
        try:
            choice = json.loads(choice)
        except (json.JSONDecodeError, ValueError):
            pass  # plain string id
    lid = choice.get("id") if isinstance(choice, dict) else choice
    if not lid:
        return None
    try:
        return db.get_listing(lid)
    except Exception:
        return None


def _listing_short(l):
    """Short listing label: '2PN An Thượng, 15tr'."""
    p = l.get("parsed") or {}
    label = html.escape(listing_rules.listing_display_name(p))
    price = p.get("price")
    price_s = f", {fmt_price(price)}" if price else ""
    return f"{label}{price_s}"


async def prompt_commission_for_client(uid, client_id, ctx, new_status=None):
    """Auto-prompt for commission when a client reaches contracted/rented.

    Called from client_set_status hook. If the client has a chosen listing
    (client_choice), we already know the pair — just ask for the amount.
    Otherwise fall back to the manual pick flow.
    """
    pn = get_pronoun(uid)
    c = db.get_client(client_id, broker_id=uid)
    if not c:
        return
    st_label = {"contracted": "kí HĐ", "rented": "hoàn thành"}.get(
        new_status or c.get("status"), "chốt giao dịch")

    l = _get_client_choice_listing(c)
    cname = c.get("name") or "Khách"

    if l and l.get("broker_id") == uid:
        # We know the pair — ask for amount directly.
        ctx.user_data["adding_deal"] = {
            "client_id": c["id"],
            "listing_id": l["id"],
            "client_name": cname,
        }
        plan = _rent_plan(uid, c["id"], l["id"])
        if plan != "off":                          # NOCOMM N5: fee on rent - congratulate, then B2 / B1 / ask first
            ad = ctx.user_data["adding_deal"]
            head = (f"🎉 Chúc mừng {pn}!\n"
                    f"Khách <b>{client_html(cname)}</b> đã {st_label} căn "
                    f"<b>{_listing_short(l)}</b>!\n\n")
            if plan == "months":
                ad["step"] = "months"
                question, kb = _lease_question(uid)
            elif plan in ("rent", "rent_opt"):
                ad["step"] = "rent"
                ad["rent_optional"] = plan == "rent_opt"
                question = RENT_ASK_VI
                kb = (_rent_ask_markup(True, uid) if plan == "rent_opt" else
                      InlineKeyboardMarkup([[InlineKeyboardButton("⏭️ Bỏ qua", callback_data="deal:skip_auto")]]))
            else:                                  # own client / switch off: Khanh «Hỏi trước» 13/12
                ad["step"] = "confirm"
                question = "Ghi nhận giao dịch cho khách này?"
                kb = InlineKeyboardMarkup([[InlineKeyboardButton("📝 Ghi giao dịch", callback_data="deal:save_auto"),
                                            InlineKeyboardButton("⏭️ Bỏ qua", callback_data="deal:skip_auto")]])
            await ctx.bot.send_message(uid, head + html.escape(question), parse_mode="HTML", reply_markup=kb)
            return
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("⏭️ Bỏ qua",
                                 callback_data="deal:skip_auto")]])
        await ctx.bot.send_message(
            uid,
            f"🎉 Chúc mừng {pn}!\n"
            f"Khách <b>{client_html(cname)}</b> đã {st_label} căn "
            f"<b>{_listing_short(l)}</b>!\n\n"
            f"Hoa hồng giao dịch này bao nhiêu ạ?\n"
            f"(Gõ số tiền, vd: 7500000)",
            parse_mode="HTML",
            reply_markup=kb)
    else:
        # No known listing — fall back to manual pick.
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("📝 Nhập giao dịch thủ công",
                                  callback_data="deal:new")],
            [InlineKeyboardButton("⏭️ Bỏ qua",
                                  callback_data="deal:skip_auto")],
        ])
        await ctx.bot.send_message(
            uid,
            f"🎉 Chúc mừng {pn}! Khách <b>{client_html(cname)}</b> "
            f"đã {st_label}!\n\n"
            f"Em chưa biết căn nào, {pn} chọn giúp em nhé:",
            parse_mode="HTML",
            reply_markup=kb)


async def deal_skip_auto(update, ctx):
    """Broker skipped the auto commission prompt."""
    q = update.callback_query
    await q.answer()
    ctx.user_data.pop("adding_deal", None)
    await q.edit_message_text("Ok ạ! Khi nào muốn ghi thì vào 💰 Hoa hồng nhé." if _rent_basis()     # NOCOMM N11
                              else "Ok ạ! Khi nào muốn nhập thì vào 💰 Hoa hồng nhé.",
                              reply_markup=menu_button_keyboard())


async def deal_rent_skip(update, ctx):
    """deal:rent_skip - free trial: «Bỏ qua» under the rent question keeps the deal and goes on to the months."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    ad = ctx.user_data.get("adding_deal")
    if not ad or ad.get("step") != "rent" or not ad.get("rent_optional"):
        await q.edit_message_text("Thông tin giao dịch không còn hợp lệ.", reply_markup=menu_button_keyboard())
        return
    ad["step"] = "months"
    question, kb = _lease_question(uid)
    await q.edit_message_text(question, reply_markup=kb)


async def deal_save_auto(update, ctx):
    """deal:save_auto - NOCOMM 13/12: «📝 Ghi giao dịch» under «Ghi nhận giao dịch cho khách này?» (own client)."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    ad = ctx.user_data.get("adding_deal")
    if not ad or ad.get("step") != "confirm":
        await q.edit_message_text("Thông tin giao dịch không còn hợp lệ.", reply_markup=menu_button_keyboard())
        return
    client_id = ad.get("client_id")
    c = await require_owned_client(q, ctx, uid, client_id, "adding_deal") if client_id else None
    if client_id and not c:
        return
    await q.edit_message_reply_markup(reply_markup=None)
    await _save_add_deal(q.message, ctx, uid, ad, c, None, None)


# ---------------------------------------------------------------- router


async def _send_commission(msg_or_q, uid, yyyymm, edit, page=0):
    from account import feat_payment
    summary = deal_rules.month_summary(uid, f"{yyyymm[:4]}-{yyyymm[4:]}")
    deals = summary.get("deals") or []
    visible = deals[page * 4:(page + 1) * 4]
    lines = [f"<b>THÁNG {yyyymm[4:]}/{yyyymm[:4]} — Hoa hồng ({len(deals)}):</b>",
             f"Tổng hoa hồng: {_fmt_money_full(summary.get('total_commission_vnd', 0))}",
             f"Phí giới thiệu đã trả: {_fmt_money_full(summary.get('fee_paid_vnd', 0))} / còn nợ: {_fmt_money_full(summary.get('fee_owed_vnd', 0))}"]
    if not feat_payment.fee_is_shown(uid):
        lines.pop()
    rows = []
    for i, d in enumerate(visible, page * 4 + 1):
        lines.append(f"{i}. {_deal_line(uid, d)}")
        edit_label = f"{i}. ✏️ Sửa / xóa giao dịch"
        rows.append([InlineKeyboardButton(edit_label, callback_data=f"deal:ed:{d['id']}")])
    if len(deals) > 4:
        lines.append(f"\nCòn {len(deals) - 4} giao dịch khác — xem toàn bộ trong app web.")
    if not deals:
        # BWFIX2 F (broker-walk 28/11): an empty month says how to write the first one.
        pn = get_pronoun(uid)
        if _rent_basis():                          # NOCOMM N12: no commission to type any more
            lines.append(f"\nTháng này chưa có giao dịch nào. Khi khách chốt thuê, {pn} bấm "
                         f"<b>📝 Ghi giao dịch</b> bên dưới, chọn khách và căn là xong. "
                         f"Báo em «căn … cho thuê rồi» thì em cũng hỏi ghi giao dịch luôn.")
        else:
            lines.append(f"\nTháng này chưa có giao dịch nào. Khi khách chốt thuê, {pn} bấm "
                     f"<b>📝 Ghi giao dịch</b> bên dưới, chọn khách và căn rồi gõ số hoa hồng "
                     f"(vd: 8tr), em cộng tổng giúp {pn}. "
                     f"Báo em «căn … cho thuê rồi» thì em cũng hỏi ghi giao dịch luôn.")
        rows.append([InlineKeyboardButton("📝 Ghi giao dịch", callback_data="deal:new")])
    rows.append([InlineKeyboardButton("Xem tất cả trong app", web_app=WebAppInfo(url=webapp_url("/deals")))])
    rows.append([InlineKeyboardButton("Thêm thao tác", callback_data=f"cms:more:{yyyymm}")])
    markup = InlineKeyboardMarkup(rows)
    text = "\n".join(lines)
    if edit:
        await msg_or_q.edit_message_text(text, parse_mode="HTML", reply_markup=markup)
    else:
        await msg_or_q.reply_text(text, parse_mode="HTML", reply_markup=markup)
