"""Premium entitlement and upgrade flow."""
import html as _html

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from account import admin_billing
from core import config
from tgkit import admin_notify
import db
import db.gate as gate
import db.brokers as brokers
from db import vntime
from db import paysafe_text
from core.utils import menu_button_keyboard, get_pronoun, natural_delay

TIER_LABEL = {"free": "Miễn phí", "premium": "Premium 💎",
              "p" + "ro": "Premium 💎", "m" + "ax": "Premium 💎"}
# Labels built from the one price table in db (also used to convert the
# Pro days left on a paid Pro -> Max upgrade).
def tier_price_k():
    """Labels like "149k", rebuilt on each call so a price changed on the admin page shows at once."""
    return {t: f"{db.tier_price_vnd(t) // 1000}k" for t in db.TIER_PRICE_VND}


def tier_price():
    return {t: f"{k}/tháng" for t, k in tier_price_k().items()}


def trial_days():
    return db.settings.get("PERSONAL_TRIAL_DAYS")


def _days_vi(d):
    """4.97 -> '5,0' (one decimal, Vietnamese comma)."""
    return f"{d:.1f}".replace(".", ",")

FEATURE_TIER = gate.FEATURE_TIER
FEATURE_NAME_VI = gate.FEATURE_NAME_VI


def requires_tier(uid, feature):
    """True if the broker's tier unlocks this feature."""
    return gate.requires_tier(uid, feature, source="bot")


def requires_tier_readonly(uid, feature):
    return gate.requires_tier_readonly(uid, feature, source="bot")


def _pilot_text(enabled):
    return "Đã bật chế độ dùng thử: mọi broker được dùng tính năng Premium." if enabled else "Đã tắt chế độ dùng thử. Các broker trở về đúng gói thật."


def _pilot_keyboard():
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("Bật chế độ dùng thử", callback_data="pilotmode:on"),
        InlineKeyboardButton("Tắt chế độ dùng thử", callback_data="pilotmode:off"),
    ]])


def _note_nonadmin(uid):
    """OPS2 06/12: count a non-admin typing an admin command (bot-ops alert from the 3rd in 10 minutes)."""
    try:
        from webapp import public_rate
        public_rate.note_nonadmin_command(uid)
    except Exception:
        pass


async def cmd_pilot_mode(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Admin-only /pilotmode [on|off], backed by the shared DB switch."""
    uid = update.effective_user.id
    args = getattr(ctx, "args", None) or []
    if args and args[0].lower() in ("on", "off"):
        result = gate.set_pilot_mode(uid, args[0].lower() == "on")
        if result.get("kind") == "not_admin":
            _note_nonadmin(uid)
        await update.message.reply_text(result.get("text_vi") or _pilot_text(result["enabled"]))
        return
    if not gate.is_admin(uid):
        _note_nonadmin(uid)
        await update.message.reply_text("Lệnh này chỉ dành cho admin ạ 😊")
        return
    await update.message.reply_text(
        "Chế độ dùng thử đang " + ("bật." if gate.pilot_mode_status()["enabled"] else "tắt.") +
        " Chọn trạng thái:", reply_markup=_pilot_keyboard())


async def pilot_mode_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    value = (q.data or "").rsplit(":", 1)[-1].lower()
    uid = q.from_user.id
    if value in ("off", "confirm", "cancel") and not gate.is_admin(uid):
        await q.answer("Lệnh này chỉ dành cho admin ạ.", show_alert=True)
        return
    await q.answer()
    if value == "off":
        gate.begin_pilot_off_confirmation(uid)
        await q.edit_message_text(
            "Kết thúc giai đoạn thử nghiệm? Các giao dịch đã ghi vẫn được miễn phí giới thiệu.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("Xác nhận tắt", callback_data="pilotmode:off:confirm"),
                InlineKeyboardButton("Hủy", callback_data="pilotmode:cancel"),
            ]]))
        return
    if value == "cancel":
        gate.cancel_pilot_off_confirmation(uid)
        await q.edit_message_text("Đã giữ nguyên chế độ dùng thử.", reply_markup=_pilot_keyboard())
        return
    if value == "confirm" and not gate.consume_pilot_off_confirmation(uid):
        await q.edit_message_text("Yêu cầu tắt chế độ dùng thử đã hết hạn.", reply_markup=_pilot_keyboard())
        return
    result = gate.set_pilot_mode(uid, value == "on")
    await q.edit_message_text(result.get("text_vi") or _pilot_text(result["enabled"]),
                              reply_markup=_pilot_keyboard() if result["kind"] == "ok" else None)


def premium_gate_text(feature, pn=None):
    """Upgrade prompt shown when a free user hits a paid feature."""
    return gate.premium_gate_text(feature, pn or get_pronoun(None), TIER_LABEL, tier_price())


def premium_gate_kb(manual_client_id=None):
    rows = []
    if not gate.payment_safe_mode():    # PAYSAFE (P5): no way to the price screen while safe mode is on
        rows.append([InlineKeyboardButton("💎 Xem các gói",
                                          callback_data="premium:plans")])
    if manual_client_id is not None:
        rows.append([InlineKeyboardButton(
            "\U0001f4cb Sao ch\u00e9p tay",
            callback_data=f"client:manual:{manual_client_id}:0")])
    rows.append([InlineKeyboardButton("\u2b05\ufe0f Menu", callback_data="menu:back")])
    return InlineKeyboardMarkup(rows)


async def send_gate(update_or_q, feature, uid, edit=False):
    """Show the upgrade gate for a gated feature."""
    pn = get_pronoun(uid)
    text = premium_gate_text(feature, pn)
    data = getattr(update_or_q, "data", "") or ""
    manual_client_id = None
    if feature == "send2client" and data.startswith("send2client:start:"):
        manual_client_id = data[len("send2client:start:"):]
    kb = premium_gate_kb(manual_client_id)
    await gate.send_gate(update_or_q, feature, uid, text=text,
                         reply_markup=kb, edit=edit)


def _safe_plans_text(uid, pn, tier):
    """PAYSAFE (P1): status + Premium benefits + account code; no price, no way to pay."""
    who = pn.capitalize()
    if tier == "free":
        status = paysafe_text.R1_FREE_VI.format(pn=who)
    else:
        expires = (db.get_broker(uid) or {}).get("tier_expires_at")
        status = (paysafe_text.R1_PREMIUM_VI.format(pn=who, date=vntime.fmt(expires)) if expires
                  else paysafe_text.R1_PREMIUM_NODATE_VI.format(pn=who))
    premium = next(card for card in brokers.plan_cards() if card["tier"] == "premium")
    benefits = "\n".join(f"• {_html.escape(item)}" for item in premium["benefits_vi"])
    return (f"{status}\n\n{paysafe_text.R1_BENEFITS_HEAD_VI}\n{benefits}\n\n"
            f"{paysafe_text.R1_CODE_VI.format(code=uid)}")


def _plans_text(uid, pn):
    tier = gate.effective_tier(uid)
    if gate.payment_safe_mode():
        return _safe_plans_text(uid, pn, tier)
    lines = [f"💎 <b>NÂNG CẤP PREMIUM</b>\n"]
    cards = brokers.plan_cards()
    for card in cards:
        mark = " ✅ <i>(đang dùng)</i>" if tier == card["tier"] else ""
        price = "0 ₫" if not card["price_vnd"] else f"{card['price_vnd']:,}".replace(",", ".") + " ₫/tháng"
        lines.append(f"\n<b>{TIER_LABEL[card['tier']]} — {price}</b>{mark}\n" +
                     f"\n".join(f"• {_html.escape(item)}" for item in card["benefits_vi"]) +
                     (f"\n⚠️ <i>{_html.escape(card['note_vi'])}</i>" if card.get("note_vi") and card["tier"] == "premium" else ""))
    lines.append("\nThanh toán trước theo chu kỳ 30 ngày, không tự động gia hạn và không hoàn tiền cho kỳ đã thanh toán.")
    if tier == "free":
        lines.append(f"\n💳 <b>Chuyển khoản tới:</b>\n{_html.escape(cards[0]['transfer_info'])}\nNội dung: <code>{uid}</code>\n\nChuyển xong bấm nút bên dưới nhé 👇")
    else:    # Khanh 05/12: Premium has no pay button, so no transfer block; only the expiry, in the sentence safe mode uses
        expires = (db.get_broker(uid) or {}).get("tier_expires_at")
        lines.append("\n" + (paysafe_text.R1_PREMIUM_VI.format(pn=pn.capitalize(), date=vntime.fmt(expires)) if expires
                             else paysafe_text.R1_PREMIUM_NODATE_VI.format(pn=pn.capitalize())))
    return f"\n".join(lines)


def _plans_kb(uid):
    tier = gate.effective_tier(uid)
    kb = []
    if gate.personal_trial_available(uid):
        kb.append([InlineKeyboardButton(f"🎁 Dùng thử {trial_days()} ngày", callback_data="premium:trial")])
    if tier == "free" and not gate.payment_safe_mode():
        kb.append([InlineKeyboardButton("💎 Đăng ký Premium (" + f"{db.tier_price_vnd('premium'):,}".replace(",", ".") + " ₫)",
                                        callback_data="premium:want:premium")])
    kb.append([InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")])
    return InlineKeyboardMarkup(kb)


async def cmd_premium(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """/premium — show tier plans and upgrade instructions."""
    uid = update.effective_user.id
    from core.utils import start_if_new
    if await start_if_new(update, ctx):  # MENUGATE
        return
    db.get_or_create_broker(uid, update.effective_user.username,
                            update.effective_user.full_name)
    pn = get_pronoun(uid)
    await natural_delay(update)
    text = _plans_text(uid, pn)
    kb = _plans_kb(uid)
    if update.callback_query:
        q = update.callback_query
        await q.answer()
        await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
    else:
        await update.message.reply_text(text, parse_mode="HTML", reply_markup=kb)


async def premium_plans_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    await q.edit_message_text(
        _plans_text(uid, pn), parse_mode="HTML",
        reply_markup=_plans_kb(uid))


async def premium_want_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Broker picked a tier — remember it for the pending request."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    if gate.payment_safe_mode():    # PAYSAFE (P2): an old button answers quietly, shows no transfer
        await q.edit_message_text(paysafe_text.R0_VI, reply_markup=menu_button_keyboard())
        return
    tier = q.data.rsplit(":", 1)[-1]
    if tier != "premium":
        return
    ctx.user_data["wanted_tier"] = tier
    pn = get_pronoun(uid)
    tlabel = TIER_LABEL.get(tier, tier)
    transfer_info = next(card["transfer_info"] for card in brokers.plan_cards()
                         if card["tier"] == tier)
    await q.edit_message_text(
        f"{pn.capitalize()} chọn gói <b>{tlabel}</b> nhé 💎\n\n"
        f"💳 Chuyển khoản tới:\n"
        f"{_html.escape(transfer_info)}\n"
        f"Nội dung: <code>{uid}</code>\n\n"
        f"Chuyển xong bấm nút bên dưới, em kích hoạt ngay ạ 👇",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Tôi đã chuyển khoản",
                                  callback_data=f"premium:paid:{tier}")],
            [InlineKeyboardButton("⬅️ Xem lại các gói",
                                  callback_data="premium:plans")],
        ]))


async def premium_trial_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Start the one-time personal trial through the shared domain function."""
    q = update.callback_query
    await q.answer()
    result = gate.start_personal_trial(q.from_user.id)
    if result["kind"] == "started":
        text = f"Đã bắt đầu {trial_days()} ngày dùng thử Premium."
    else:
        text = result["text_vi"]
    await q.edit_message_text(text, reply_markup=_plans_kb(q.from_user.id))


async def premium_paid_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Broker says they transferred — create pending request, notify admin."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    if gate.payment_safe_mode():    # PAYSAFE (P2): no request, no admin message
        await q.edit_message_text(paysafe_text.R0_VI, reply_markup=menu_button_keyboard())
        return
    pn = get_pronoun(uid)
    # The chosen tier travels in the button itself (premium:paid:<tier>) so
    # it survives a bot restart; user_data is only a fallback for buttons
    # sent before this change.
    parts = (q.data or "").split(":")
    tier = parts[2] if len(parts) > 2 else ctx.user_data.get("wanted_tier")
    refusal = brokers.premium_request_refusal(uid, tier)
    if refusal:
        await q.edit_message_text(refusal["text_vi"], reply_markup=menu_button_keyboard())
        return
    rid = db.create_premium_request(uid, tier_requested=tier)
    # notify admin
    broker = db.get_broker(uid) or {}
    uname = f"@{broker.get('username')}" if broker.get("username") else str(uid)
    dname = _html.escape(str(broker.get("display_name") or broker.get("name") or ""))
    if admin_notify.admin_id():
        try:
            with admin_notify.topic_scope("premium"):       # OPSTHREAD: topic Cần xử lý
                await admin_notify.send(
                    f"💰 <b>Yêu cầu premium mới</b>\n\n"
                    f"👤 {uname} {('(' + dname + ')') if dname else ''}\n"
                    f"🆔 <code>{uid}</code>\n"
                    f"📦 Gói: <b>{TIER_LABEL.get(tier)}</b>\n"
                    f"🔑 Request: <code>{rid}</code>\n\n"
                    f"Duyệt trong bot điều hành: <code>/approve {uid} {tier}</code>",
                    parse_mode="HTML", bot=ctx.bot)
        except Exception:
            pass
    ctx.user_data.pop("wanted_tier", None)
    await q.edit_message_text(
        f"Em đã ghi nhận rồi ạ ✅\n\n"
        f"Gói <b>{TIER_LABEL.get(tier)}</b> sẽ được kích hoạt ngay sau khi"
        f" em xác nhận chuyển khoản. {pn.capitalize()} đợi em chút nhé 😊",
        parse_mode="HTML", reply_markup=menu_button_keyboard())


async def cmd_approve(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Admin activates Premium for 30 days."""
    uid = update.effective_user.id
    if not config.is_admin(uid):
        _note_nonadmin(uid)
        await update.message.reply_text("Lệnh này chỉ dành cho admin ạ 😊")
        return
    args = (ctx.args or [])
    if len(args) < 2:
        await update.message.reply_text(admin_billing.pending_premium_text())
        return
    try:
        target = int(args[0])
    except ValueError:
        await update.message.reply_text("ID không hợp lệ.")
        return
    # Same rule as the ops bot: one atomic decision, the broker is told once.
    res = admin_billing.approve_premium(target, args[1])
    notice = res["notice"]
    if notice:
        try:
            await ctx.bot.send_message(
                notice["broker_id"], notice["text"],
                parse_mode=notice.get("parse_mode"))
        except Exception:
            pass
    await update.message.reply_text(res["text"])


def _test_tier_text(result):
    if result["tier"] == "free":
        return "Đã chuyển sang gói Free (test)."
    return (f"Đã chuyển sang gói {result['tier'].capitalize()} (test) đến "
            f"{vntime.fmt(result['expires_at'])}.")


def _test_tier_keyboard():
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("Free", callback_data="testtier:free"),
        InlineKeyboardButton("Premium", callback_data="testtier:premium"),
    ]])


async def cmd_test_tier(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Owner-only self-service test tier."""
    uid = update.effective_user.id
    args = getattr(ctx, "args", None) or []
    if args:
        result = brokers.set_test_tier(uid, args[0].lower())
        if result.get("kind") == "not_admin":
            _note_nonadmin(uid)
        await update.message.reply_text(
            result["text_vi"] if result["kind"] != "ok" else _test_tier_text(result))
        return
    if not config.is_admin(uid):
        result = brokers.set_test_tier(uid, "free")
        _note_nonadmin(uid)
        await update.message.reply_text(result["text_vi"])
        return
    current = gate.effective_tier(uid)
    pn = get_pronoun(uid)
    await update.message.reply_text(
        f"{pn.capitalize()} đang dùng gói {current.capitalize()} (test). Chọn gói muốn thử:",
        reply_markup=_test_tier_keyboard())


async def test_tier_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    tier = (q.data or "").split(":", 1)[-1].lower()
    result = brokers.set_test_tier(q.from_user.id, tier)
    await q.edit_message_text(
        result["text_vi"] if result["kind"] != "ok" else _test_tier_text(result),
        reply_markup=_test_tier_keyboard() if result["kind"] == "ok" else None)
