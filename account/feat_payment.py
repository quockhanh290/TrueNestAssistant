"""Payment flows: premium upgrades + deal platform-fee collection.

=====================================================================
FLOW A — PREMIUM UPGRADE (bot)
=====================================================================
1. /premium -> feat_premium.cmd_premium (bot.py:1216 CommandHandler)
   shows plans + bank info + [Đăng ký Pro/Max] buttons
2. Click [Đăng ký Pro] -> callback "premium:want:pro"
   -> feat_premium.premium_want_cb (bot.py:876)
   stores wanted_tier in ctx.user_data, shows transfer instructions
3. Broker transfers -> clicks [Tôi đã chuyển khoản] -> "premium:paid"
   -> feat_premium.premium_paid_cb (bot.py:878)
   - db.create_premium_request(uid, tier)  [db/brokers.py]
   - DM to ADMIN_TELEGRAM_ID with "/approve <uid> <tier>" instructions
4. Khanh types /approve <id> <pro|max> -> feat_premium.cmd_approve
   (bot.py:1217 CommandHandler, admin-only check inside)
   - db.set_tier(target, tier, days=30)    [db/brokers.py]
   - db.decide_premium_request(req_id, True)
   - DM to broker: "Gói Pro đã được kích hoạt!"

=====================================================================
FLOW B — PREMIUM UPGRADE (web app)
=====================================================================
1. Upgrade view -> [Nâng cấp] -> POST /api/premium/request {tier}
   -> webapp/server.py:332 routes to api_clients_deals.request_premium_api
2. request_premium_api:
   - db.create_premium_request(broker_id, tier)
   - db.queue_notification("premium_request", ...)  [db/notify.py]
     (FIX 2026-10-16: previously silent — Khanh never knew)
3. Bot poller -> feat_match.process_outbox_notifications (bot.py:1235)
   handles ntype="premium_request": DM to ADMIN_TELEGRAM_ID with
   "/approve <id> <tier>" instructions
4. Same /approve path as Flow A step 4.

=====================================================================
FLOW C — DEAL PLATFORM FEE (20% commission)
=====================================================================
1. Deal recorded -> feat_payment.payment_instructions_text()
   bot sends bank details + fee amount + deal short_id
2. (DEBTGATE 01/12/2026) The bot no longer asks whether a photo is a bill: the broker pays in the mini app
   screen /v3/pay (POST /api/pay/bill), which sends ONE bill for every overdue fee to the ops bot.
   The callbacks below stay only for buttons sent before that change.
3a. [Đúng là bill] -> "pay:receipt_yes" -> receipt_yes_cb (bot.py:1013)
    -> một khoản: forward_receipt_to_admin()
    -> nhiều khoản: hỏi khoản nào, "pay:pick:<mã>:<chọn>" -> bill_pick_cb
       -> "Tất cả" gửi một ảnh và ghi một bill group
    -> admin nhận photo + [Đã nhận tiền]/[Chưa thấy]
3b. [Không, ảnh tin đăng] -> "pay:receipt_no" -> receipt_no_cb (bot.py:1015)
    -> re-runs normal single-photo listing flow
4a. Khanh taps [Đã nhận tiền] -> "pay:confirm:<deal_id>.<bill_token>"
    -> pay_confirm_cb (bot.py:1017, admin-only)
    -> admin_billing.decide_bill("confirm", deal_id, bill_token)
    -> DM to broker: "Đã xác nhận thanh toán"
4b. Khanh taps [Chưa thấy] -> "pay:reject:<deal_id>.<bill_token>"
    -> pay_reject_cb (bot.py:1019, admin-only)
    -> admin_billing.decide_bill("reject", deal_id, bill_token)
    -> DM to broker: "kiểm tra lại giúp em"

All callbacks registered in bot.py on_callback_query router.
All DB functions verified in db/ package (brokers.py, deals.py, notify.py).
"""
import html
import logging
import os
import re
import secrets

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, WebAppInfo
from telegram.ext import ContextTypes

from account import admin_billing
from account import fee_bill
from core import config
from tgkit import admin_notify
import db
import db.listing_rules as listing_rules
from db import vntime
from db.deal_source import deal_fee_vnd, fee_rate_of
from db.money import format_vnd_full
from core.utils import menu_button_keyboard, fmt_price, get_pronoun, webapp_url

log = logging.getLogger("linh")
_ASCII_NUMBER_RE = re.compile(r"^[0-9]+$")


def platform_fee_for(deal):
    """The platform fee stored on a deal (DEAL30): 0 for an own client, rate frozen at creation for a TrueNest one."""
    return deal_fee_vnd(deal)


def fee_is_shown(broker_id):
    """Compatibility re-export for the shared domain gate."""
    return db.gate.fee_is_shown(broker_id)


def fee_is_shown_for_deal(deal):
    """Compatibility re-export for the shared domain gate."""
    return db.gate.fee_is_shown_for_deal(deal)


def pilot_ended_text(plan, pronoun=None, *, broker_id=None):
    """Return the side-effect-free end-of-pilot message for a real plan."""
    if pronoun is None:
        pronoun = get_pronoun(broker_id)
    return (f"Giai đoạn thử nghiệm đã kết thúc, {pronoun} nhé. {pronoun.capitalize()} đang dùng gói {plan}. "
            f"Các giao dịch {pronoun} ghi nhận trong giai đoạn thử nghiệm vẫn được miễn phí giới thiệu; "
            "em không tính phí cho các giao dịch đó.")


def payment_instructions_text(deal):
    """Bank details + amount message sent right after a deal is recorded."""
    if db.gate.deal_fee_waived(deal) or (not fee_is_shown_for_deal(deal) and deal.get("fee_basis") == "rent"):
        # NOCOMM 13/12 N18: a fee-on-rent deal has no commission total to mention - same sentence as the waived deal
        return "Đã ghi nhận giao dịch. Trong giai đoạn thử nghiệm, TrueNest miễn phí giới thiệu khách ạ."
    if not fee_is_shown_for_deal(deal):
        return "Đã ghi nhận giao dịch và tổng hoa hồng rồi ạ. Trong giai đoạn thử nghiệm, phí giới thiệu được miễn."
    fee = deal_fee_vnd(deal)
    if fee <= 0:
        from db.deal_source import NO_FEE_NOTE_VI
        return f"Đã ghi nhận giao dịch. {NO_FEE_NOTE_VI[:-1]} ạ."   # own client, switch off: nothing to pay, no bank text
    short_id = (deal.get("id") or "")[-6:]
    pronoun = get_pronoun(deal.get("broker_id"))
    pct = round(fee_rate_of(deal) * 100)
    # FEERENT 5: the sentence follows the basis saved ON THE DEAL, not the live switch
    # FEEMONTH 13/12 (C8, Khanh duyệt nguyên văn): a deal on the by-month rule names its lease months (blank = 12)
    months = (deal.get("lease_months") or deal.get("fee_full_months")) if deal.get("fee_full_months") else None
    head = (f"💰 {pronoun.capitalize()} chuyển phí giới thiệu ({pct}% một tháng tiền nhà, hợp đồng {months} tháng) giúp em nhé:\n\n"
            if deal.get("fee_basis") == "rent" and months else
            f"💰 {pronoun.capitalize()} chuyển phí giới thiệu ({pct}% một tháng tiền nhà) giúp em nhé:\n\n"
            if deal.get("fee_basis") == "rent" else
            f"💰 {pronoun.capitalize()} chuyển phí platform ({pct}% hoa hồng) giúp em nhé:\n\n")
    return (
        head +
        f"🏦 {db.settings.get('PAYMENT_BANK')}\n"
        f"📱 MoMo: {db.settings.get('PAYMENT_MOMO')}\n"
        f"💵 Số tiền: <b>{fmt_price(fee)}</b>\n"
        f"📝 Nội dung: <code>{short_id}</code>\n\n"
        f"Chuyển xong {pronoun} bấm «Gửi bill» bên dưới để gửi ảnh bill cho admin. "
        f"Ảnh gửi vào khung chat này em sẽ hiểu là ảnh căn ạ."
    )


def payment_instructions_markup(deal):
    """PRIVACYBILL (Khanh 04/12/2026, option A): the fee message carries «Gửi bill», a WebApp button to /v3/pay, the
    only bill door (a photo sent to the chat is a listing photo since DEBTGATE). None when the message asks no fee."""
    if db.gate.deal_fee_waived(deal) or not fee_is_shown_for_deal(deal) or deal_fee_vnd(deal) <= 0:
        return None
    from account import debt_text
    return debt_text.pay_markup(deal.get("broker_id"), label="Gửi bill")


def deal_label(deal):
    """Short label: 'Anh Tuấn - 2PN An Thượng'."""
    cname = deal.get("client_name") or "Khách"
    linfo = ""
    lid = deal.get("listing_id")
    if lid:
        try:
            l = db.get_listing(lid)
            if l:
                p = l.get("parsed") or {}
                linfo = f" - {listing_rules.listing_display_name(p)}"
        except Exception:
            pass
    return f"{cname}{linfo}"


async def photo_is_bill_cb(update, ctx):
    """DEBTGATE (Khanh 01/12/2026): the "Đây là bill chuyển khoản" button no longer exists (a photo sent to the bot is
    never a bill). A button sent before the change answers softly and points to the pay screen."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    from account import debt_text
    try:
        await q.edit_message_text(
            f"Gửi bill thanh toán phí trong mini app giúp em nhé, {get_pronoun(uid)}.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(
                "Thanh toán phí", web_app=WebAppInfo(url=debt_text.pay_url()))]]))
    except Exception:
        log.warning("old bill button answer failed", exc_info=True)


def _billable_deals(broker_id):
    """Bot candidates use the shared bill refusals; pending stays replaceable."""
    return [deal for deal in db.unpaid_deals(broker_id)
            if fee_bill.bill_refusal(deal) in (None, "already_sent")]


async def receipt_yes_cb(update, ctx):
    """Broker confirmed the photo is a transfer receipt -> forward to admin."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pend = ctx.user_data.pop("receipt_pending", None)
    if not pend:
        await q.edit_message_text(f"Hết hạn rồi, {get_pronoun(uid)} up lại ảnh giúp em nhé.")
        return
    debts = _billable_deals(uid)
    if not debts:
        await q.edit_message_text(
            f"{get_pronoun(uid).capitalize()} không còn công nợ nào. Ảnh này em bỏ qua nhé 😊",
            reply_markup=menu_button_keyboard())
        return
    if len(debts) > 1:
        state = _remember_bill_question(ctx, pend["file_id"], debts)
        await _edit_bill_question(q, uid, state, 0)
        return
    deal = debts[0]
    await q.edit_message_text("Em đã gửi bill cho admin kiểm tra rồi nhé ⏳")
    await forward_receipt_to_admin(ctx, uid, deal, pend["file_id"])


def _one_line(value, limit=120):
    text = " ".join(str(value or "").split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


def _u16_len(value):
    return len(value.encode("utf-16-le")) // 2


def _pick_snapshot(debts):
    return [{"id": deal["id"], "fee": int(deal_fee_vnd(deal)),
             "bill_sent_at": deal.get("bill_sent_at"), "label": _one_line(deal_label(deal))}
            for deal in debts]


def _remember_bill_question(ctx, file_id, debts):
    picks = ctx.user_data.setdefault("bill_picks", {})
    nonce = secrets.token_hex(4)
    while nonce in picks:
        nonce = secrets.token_hex(4)
    state = {"file_id": file_id, "deals": _pick_snapshot(debts),
             "hide_fee": not fee_is_shown(debts[0]["broker_id"]), "used": False,
             "nonce": nonce}
    picks[nonce] = state
    while len(picks) > 5:
        picks.pop(next(iter(picks)))
    return state


def _bill_question_text(uid, state, page):
    items = state["deals"]
    lines = []
    for index, item in enumerate(items):
        amount = "" if state["hide_fee"] else f": {format_vnd_full(item['fee'])}"
        pending = " (đang chờ duyệt bill)" if item["bill_sent_at"] is not None else ""
        lines.append(f"{index + 1}. {item['label']}{amount}{pending}")
    head = f"{get_pronoun(uid).capitalize()} ơi, bill này cho khoản nào ạ?"
    text = head + "\n\n" + "\n".join(lines)
    if _u16_len(text) > 4096:
        start = page * 3
        lines = lines[start:start + 3]
        text = head + "\n\n" + "\n".join(lines)
    return text


def _bill_question_keyboard(state, page):
    items = state["deals"]
    nonce = state["nonce"]
    if len(items) >= 6:
        start = page * 3
        visible = list(enumerate(items[start:start + 3], start=start))
    else:
        visible = list(enumerate(items))
    rows = []
    for index, item in visible:
        label = str(index + 1) if state["hide_fee"] else f"{index + 1} · {format_vnd_full(item['fee'])}"
        rows.append([InlineKeyboardButton(label, callback_data=f"pay:pick:{nonce}:{index}")])
    if len(items) >= 6:
        pages = (len(items) + 2) // 3
        rows.append([InlineKeyboardButton("Xem thêm", callback_data=f"pay:pick:{nonce}:p{(page + 1) % pages}")])
        rows.append([InlineKeyboardButton(
            "Mở dashboard", web_app=WebAppInfo(url=webapp_url("/dashboard")))])
    total = "Tất cả" if state["hide_fee"] else f"Tất cả · {format_vnd_full(sum(i['fee'] for i in items))}"
    rows.append([InlineKeyboardButton(total, callback_data=f"pay:pick:{nonce}:all")])
    return InlineKeyboardMarkup(rows)


async def _edit_bill_question(q, uid, state, page):
    await q.edit_message_text(
        _bill_question_text(uid, state, page),
        reply_markup=_bill_question_keyboard(state, page))


def _same_pick(item, deal):
    return (item["id"] == deal.get("id") and item["fee"] == int(deal_fee_vnd(deal))
            and item["bill_sent_at"] == deal.get("bill_sent_at"))


async def _redraw_or_expire(q, ctx, uid, file_id, debts):
    if len(debts) >= 2:
        await _edit_bill_question(q, uid, _remember_bill_question(ctx, file_id, debts), 0)
    elif len(debts) == 1:
        await q.edit_message_text(f"Hết hạn rồi, {get_pronoun(uid)} up lại ảnh giúp em nhé.")
    else:
        await q.edit_message_text(
            f"{get_pronoun(uid).capitalize()} không còn công nợ nào. Ảnh này em bỏ qua nhé 😊",
            reply_markup=menu_button_keyboard())


async def bill_pick_cb(update, ctx):
    """Choose the debt snapshot belonging to one receipt question."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    parts = q.data.split(":", 3)
    if len(parts) != 4:
        return
    nonce, choice = parts[2], parts[3]
    state = ctx.user_data.get("bill_picks", {}).get(nonce)
    if not state:
        await q.edit_message_text(f"Hết hạn rồi, {get_pronoun(uid)} up lại ảnh giúp em nhé.")
        return
    if state["used"]:
        return
    if choice.startswith("p") and _ASCII_NUMBER_RE.fullmatch(choice[1:]) and len(state["deals"]) >= 6:
        pages = (len(state["deals"]) + 2) // 3
        page = int(choice[1:])
        if page < pages:
            await _edit_bill_question(q, uid, state, page)
        return
    if choice != "all" and not _ASCII_NUMBER_RE.fullmatch(choice):
        return
    if _ASCII_NUMBER_RE.fullmatch(choice) and int(choice) >= len(state["deals"]):
        return
    state["used"] = True
    debts = _billable_deals(uid)
    if choice == "all":
        valid = len(debts) == len(state["deals"]) and all(
            _same_pick(item, deal) for item, deal in zip(state["deals"], debts))
        selected = debts
    else:
        item = state["deals"][int(choice)]
        selected = [deal for deal in debts if deal.get("id") == item["id"]]
        valid = len(selected) == 1 and _same_pick(item, selected[0])
    if not valid:
        await _redraw_or_expire(q, ctx, uid, state["file_id"], debts)
        return
    await q.edit_message_text("Em đã gửi bill cho admin kiểm tra rồi nhé ⏳")
    if choice == "all":
        await forward_group_receipt_to_admin(ctx, uid, selected, state["file_id"], state["deals"])
    else:
        await forward_receipt_to_admin(ctx, uid, selected[0], state["file_id"])


async def receipt_no_cb(update, ctx):
    """Not a receipt — continue the normal single-photo listing flow."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pend = ctx.user_data.pop("receipt_pending", None)
    if not pend:
        await q.edit_message_text("Không còn ảnh nào đang chờ xử lý.", reply_markup=menu_button_keyboard())
        return
    # Re-run the normal single-photo path with the stashed file_id.
    from intake.feat_intake import _handle_single_photo  # lazy: avoid cycle
    fake_msg = q.message  # has .chat for chat_id
    await q.edit_message_text("Em sẽ xử lý ảnh này như ảnh tin đăng nhé. 📸")
    # Callback updates have no ``message``.  Re-entry needs the callback's
    # message as the reply surface used by the normal photo pipeline.
    from types import SimpleNamespace
    photo_update = SimpleNamespace(
        message=fake_msg, effective_user=update.effective_user,
        effective_chat=update.effective_chat,
        callback_query=update.callback_query)
    await _handle_single_photo(
        photo_update, ctx, uid, fake_msg, pend["file_id"],
        caption=pend.get("caption") or "")


_ENV_NAME = re.compile(r"^[a-z][a-z0-9]{0,20}$")


async def _send_bill_to_ops_bot(ctx, target_id, file_id, caption, sent_at):
    """OPSBOT2b 15.4: send the receipt through the ops bot when it is configured.

    The broker bot's file_id means nothing to the ops bot, so the photo is
    downloaded and uploaded again. Returns True only when the ops bot took it;
    any failure returns False -> old path.
    """
    env = os.environ.get("TRUENEST_ENV", "").strip()
    if not os.environ.get("OPS_BOT_TOKEN", "").strip() or not _ENV_NAME.fullmatch(env):
        return False
    try:
        tg_file = await ctx.bot.get_file(file_id)
        photo = bytes(await tg_file.download_as_bytearray())
        if str(target_id).startswith("many:"):
            # OPSACT 2c: a grouped bill has no deal row; send its own caption
            # with ops buttons on the group id (QA3 routed only deals here).
            token = admin_billing.bill_token(sent_at)
            return bool(await admin_notify.send_photo(
                photo, caption, parse_mode="HTML",
                buttons=[[("✅ Đã nhận tiền", f"bill:{env}:confirm:{target_id}.{token}")],
                         [("❌ Chưa thấy", f"bill:{env}:reject:{target_id}.{token}")]]))
        deal = db.get_deal(target_id)
        if not deal:
            return False
        sent = fee_bill.send_bill_bytes(
            deal.get("broker_id"), deal, photo, sent_at=sent_at,
            broker_fallback=False, mark_sent=False) == "sent"
    except Exception as e:
        log.warning("bill photo to ops bot failed: %s", e)
        return False
    return bool(sent)


async def forward_receipt_to_admin(ctx, broker_id, deal, file_id):
    """Send the receipt photo to Khanh with confirm/reject buttons."""
    admin_id = config.ADMIN_TELEGRAM_ID
    if not admin_id:
        log.warning("ADMIN_TELEGRAM_ID not set; cannot forward receipt")
        try:
            await ctx.bot.send_message(
                chat_id=broker_id,
                text="Em chưa gửi được bill cho admin (chưa cấu hình)."
                     f" {get_pronoun(broker_id).capitalize()} liên hệ trực tiếp nhé.",
                reply_markup=menu_button_keyboard())
        except Exception:
            pass
        return
    caption = fee_bill.bill_caption(
        broker_id, deal, deal_label_fn=deal_label)
    sent_at = admin_billing.bill_sent_now()
    token = admin_billing.bill_token(sent_at)
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton(button["text"], callback_data=button["callback_data"])
         for button in row]
        for row in fee_bill.broker_buttons(deal["id"], token)["inline_keyboard"]
    ])
    if await _send_bill_to_ops_bot(ctx, deal["id"], file_id, caption, sent_at):
        db.set_deal_bill_sent(deal["id"], sent_at)
        return
    try:
        await ctx.bot.send_photo(chat_id=admin_id, photo=file_id,
                                 caption=caption, parse_mode="HTML",
                                 reply_markup=kb)
        db.set_deal_bill_sent(deal["id"], sent_at)
    except Exception as e:
        log.warning("forward receipt to admin failed: %s", e)
        await _tell_bill_send_failed(ctx, broker_id)


def _group_caption(broker_name, admin_id, snapshots):
    total = format_vnd_full(sum(item["fee"] for item in snapshots))
    prefix = (
        f"💰 Broker <b>{html.escape(_one_line(broker_name, 100))}</b> vừa up bill chuyển khoản!\n\n"
        f"💵 Số tiền: <b>{html.escape(total)}</b>\n")
    suffix = f"\n\n{get_pronoun(admin_id).capitalize()} check tài khoản giúp em nhé 👇"
    lines = [f"📝 Deal: {html.escape(_one_line(item['label'], 120))}: "
             f"{html.escape(format_vnd_full(item['fee']))}" for item in snapshots]
    kept = []
    for line in lines:
        tail = "\n".join(kept + [line])
        if _u16_len(prefix + tail + suffix) <= 960:
            kept.append(line)
        else:
            break
    if len(kept) < len(lines):
        while kept and _u16_len(prefix + "\n".join(kept + ["…"]) + suffix) > 960:
            kept.pop()
        kept.append("…")
    return prefix + "\n".join(kept) + suffix


async def _tell_bill_send_failed(ctx, broker_id):
    try:
        await ctx.bot.send_message(
            chat_id=broker_id,
            text=f"Em chưa gửi được bill. {get_pronoun(broker_id).capitalize()} thử up lại giúp em nhé.",
            reply_markup=menu_button_keyboard())
    except Exception:
        pass


async def forward_group_receipt_to_admin(ctx, broker_id, deals, file_id, snapshots):
    """Send one photo for an immutable debt snapshot, then persist its group."""
    admin_id = config.ADMIN_TELEGRAM_ID
    if not admin_id:
        log.warning("ADMIN_TELEGRAM_ID not set; cannot forward grouped receipt")
        try:
            await ctx.bot.send_message(
                chat_id=broker_id,
                text="Em chưa gửi được bill cho admin (chưa cấu hình)."
                     f" {get_pronoun(broker_id).capitalize()} liên hệ trực tiếp nhé.",
                reply_markup=menu_button_keyboard())
        except Exception:
            pass
        return
    broker = db.get_broker(broker_id) or {}
    bname = broker.get("display_name") or broker.get("username") or f"ID {broker_id}"
    sent_at = admin_billing.bill_sent_now()
    group_id = db.new_bill_group_id()
    token = admin_billing.bill_token(sent_at)
    caption = _group_caption(bname, admin_id, snapshots)
    delivered = await _send_bill_to_ops_bot(ctx, group_id, file_id, caption, sent_at)
    if not delivered:
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Đã nhận tiền",
                                  callback_data=f"pay:confirm:{group_id}.{token}")],
            [InlineKeyboardButton("❌ Chưa thấy",
                                  callback_data=f"pay:reject:{group_id}.{token}")],
        ])
        try:
            await ctx.bot.send_photo(chat_id=admin_id, photo=file_id, caption=caption,
                                     parse_mode="HTML", reply_markup=kb)
            delivered = True
        except Exception as exc:
            log.warning("forward grouped receipt to admin failed: %s", exc)
    if not delivered:
        await _tell_bill_send_failed(ctx, broker_id)
        return
    try:
        recorded = db.record_bill_group(group_id, broker_id, sent_at, snapshots)
    except Exception as exc:
        log.warning("record grouped receipt failed: %s", exc)
        recorded = False
    if not recorded:
        await _tell_bill_send_failed(ctx, broker_id)


def _is_admin(uid):
    return config.is_admin(uid)


def notice_markup(notice):
    """DEBTGATE: an inline keyboard carried in a notice as a Telegram JSON dict (queued notices are JSON), or None."""
    from account import debt_text as _debt_text
    raw = (notice or {}).get("reply_markup")
    if not isinstance(raw, dict) or not raw.get("inline_keyboard"):
        return None
    rows = []
    for row in raw["inline_keyboard"]:
        buttons = []
        for b in row:
            # The payload can never choose an arbitrary callback or URL: only our own pay page and the two draft buttons.
            if (b.get("web_app") or {}).get("url") == _debt_text.pay_url():
                buttons.append(InlineKeyboardButton(b["text"], web_app=WebAppInfo(url=b["web_app"]["url"])))
            elif re.fullmatch(r"cfm:(save|edit):[A-Za-z0-9:_.\-]{1,40}", str(b.get("callback_data") or "")):
                buttons.append(InlineKeyboardButton(b["text"], callback_data=b["callback_data"]))
        if buttons:
            rows.append(buttons)
    return InlineKeyboardMarkup(rows) if rows else None


async def _notify_broker(ctx, notice):
    try:
        await ctx.bot.send_message(
            chat_id=notice["broker_id"], text=notice["text"],
            parse_mode=notice.get("parse_mode"),
            reply_markup=notice_markup(notice) or menu_button_keyboard())
    except Exception as e:
        log.warning("notify broker failed: %s", e)


async def _bill_decision_cb(update, ctx, fn, done_text):
    q = update.callback_query
    if not _is_admin(q.from_user.id):
        await q.answer("Chỉ admin mới xác nhận được ạ.", show_alert=True)
        return
    target = q.data.split(":", 2)[2] if q.data.count(":") >= 2 else ""
    deal_id, mark, token = target.rpartition(".")
    if not mark:
        deal_id, token = target, None
    res = admin_billing.decide_bill(fn, deal_id, token)
    if not res["ok"]:
        await q.answer(res["text"], show_alert=True)
        return
    await q.answer()
    await q.edit_message_caption(
        html.escape(q.message.caption or "") + f"\n\n{done_text}", parse_mode="HTML")
    if res["notice"]:
        await _notify_broker(ctx, res["notice"])


async def pay_confirm_cb(update, ctx):
    """Khanh tapped 'Đã nhận tiền' -> mark paid once, notify broker once."""
    await _bill_decision_cb(update, ctx, "confirm",
                            "✅ <b>Đã xác nhận nhận tiền</b>")


async def pay_reject_cb(update, ctx):
    """Khanh tapped 'Chưa thấy' -> ask broker to re-check (once)."""
    await _bill_decision_cb(update, ctx, "reject",
                            "❌ <b>Chưa thấy tiền về</b>")
