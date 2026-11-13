"""Premium entitlement and upgrade flow."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import html as _html

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

import config
import db
import db.gate as gate
import db.brokers as brokers
from db import vntime
from utils import menu_button_keyboard, get_pronoun, natural_delay

TIER_LABEL = {"free": "Free", "premium": "Premium 💎",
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


async def cmd_pilot_mode(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Admin-only /pilotmode [on|off], backed by the shared DB switch."""
    uid = update.effective_user.id
    args = getattr(ctx, "args", None) or []
    if args and args[0].lower() in ("on", "off"):
        result = gate.set_pilot_mode(uid, args[0].lower() == "on")
        await update.message.reply_text(result.get("text_vi") or _pilot_text(result["enabled"]))
        return
    if not gate.is_admin(uid):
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
            "Tắt chế độ dùng thử? Các deal đã ghi vẫn được miễn phí sàn.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("Xác nhận tắt", callback_data="pilotmode:off:confirm"),
                InlineKeyboardButton("Huỷ", callback_data="pilotmode:cancel"),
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
    rows = [
        [InlineKeyboardButton("💎 Xem các gói",
                              callback_data="premium:plans")],
    ]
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


def _plans_text(uid, pn):
    tier = gate.effective_tier(uid)
    lines = [f"💎 <b>NÂNG CẤP PREMIUM</b>\n"]
    cards = brokers.plan_cards()
    for card in cards:
        mark = " ✅ <i>(đang dùng)</i>" if tier == card["tier"] else ""
        price = "Miễn phí" if not card["price_vnd"] else f"{card['price_vnd'] // 1000}k/tháng"
        lines.append(f"\n<b>{TIER_LABEL[card['tier']]} — {price}</b>{mark}\n" +
                     f"\n".join(f"• {_html.escape(item)}" for item in card["benefits_vi"]))
    lines.append(f"\n💳 <b>Chuyển khoản tới:</b>\n{_html.escape(cards[0]['transfer_info'])}\nNội dung: <code>{uid}</code>\n\nChuyển xong bấm nút bên dưới nhé 👇")
    return f"\n".join(lines)


def _plans_kb(uid):
    tier = gate.effective_tier(uid)
    kb = []
    if gate.personal_trial_available(uid):
        kb.append([InlineKeyboardButton(f"🎁 Dùng thử {trial_days()} ngày", callback_data="premium:trial")])
    if tier == "free":
        kb.append([InlineKeyboardButton(f"💎 Đăng ký Premium ({tier_price_k()['premium']})",
                                        callback_data="premium:want:premium")])
    kb.append([InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")])
    return InlineKeyboardMarkup(kb)


async def cmd_premium(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """/premium — show tier plans and upgrade instructions."""
    uid = update.effective_user.id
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
    if config.ADMIN_TELEGRAM_ID:
        try:
            await ctx.bot.send_message(
                config.ADMIN_TELEGRAM_ID,
                f"💰 <b>Yêu cầu premium mới</b>\n\n"
                f"👤 {uname} {('(' + dname + ')') if dname else ''}\n"
                f"🆔 <code>{uid}</code>\n"
                f"📦 Gói: <b>{TIER_LABEL.get(tier)}</b>\n"
                f"🔑 Request: <code>{rid}</code>\n\n"
                f"Duyệt: <code>/approve {uid} {tier}</code>",
                parse_mode="HTML")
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
    if not config.ADMIN_TELEGRAM_ID or uid != config.ADMIN_TELEGRAM_ID:
        await update.message.reply_text("Lệnh này chỉ dành cho admin ạ 😊")
        return
    args = (ctx.args or [])
    if len(args) < 2:
        pending = db.list_pending_premium_requests()
        if not pending:
            await update.message.reply_text(
                "Cú pháp: /approve &lt;telegram_id&gt; premium",
                parse_mode="HTML")
            return
        lines = ["⏳ <b>Yêu cầu đang chờ:</b>"]
        for r in pending[:10]:
            lines.append(
                f"• <code>{r['broker_id']}</code> —"
                f" {TIER_LABEL.get(r['tier_requested'])}"
                f" (<code>/approve {r['broker_id']}"
                f" {r['tier_requested']}</code>)")
        await update.message.reply_text(f"\n".join(lines), parse_mode="HTML")
        return
    try:
        target = int(args[0])
    except ValueError:
        await update.message.reply_text("ID không hợp lệ.")
        return
    tier = db.brokers.TIER_ALIASES.get(args[1].lower(), args[1].lower())
    if tier != "premium":
        await update.message.reply_text("Gói phải là Premium.")
        return
    broker = db.get_broker(target)
    if not broker:
        await update.message.reply_text("Không tìm thấy broker này.")
        return
    # Grant exactly once, with the tier the ADMIN typed. Closing the pending
    # request used to grant a second time with the tier the broker asked
    # for, silently overriding the admin.
    req = db.get_pending_premium_request(target)
    conv_left = conv_credit = 0.0
    conv_from = None
    if req:
        decided = db.decide_premium_request(req["id"], True, tier=tier,
                                            days=30)
        exp = decided.get("expires_at")
        # paid Pro -> Max: the Pro days left were converted by price
        conv_from = decided.get("converted_from_tier")
        conv_left = decided.get("converted_days_left") or 0.0
        conv_credit = decided.get("converted_credit_days") or 0.0
    else:
        exp = db.set_tier(target, tier, days=30)
    exp_txt = vntime.fmt(exp) if exp else "không giới hạn"
    conv_txt = ""
    if conv_credit > 0:
        old_name = (TIER_LABEL.get(conv_from) or conv_from or "").split()[0]
        new_name = (TIER_LABEL.get(tier) or tier).split()[0]
        conv_txt = (
            f"{_days_vi(conv_left)} ngày {old_name} còn lại được quy đổi"
            f" thành {_days_vi(conv_credit)} ngày {new_name}"
            f" (theo giá {tier_price_k().get(conv_from)} /"
            f" {tier_price_k().get(tier)}), cộng thêm vào 30 ngày.")
    try:
        await ctx.bot.send_message(
            target,
            f"🎉 Gói <b>{TIER_LABEL.get(tier)}</b> của {get_pronoun(target)} đã được kích hoạt!\n"
            + (f"{conv_txt}\n" if conv_txt else "")
            + f"Dùng tới {exp_txt}. Dùng /premium để xem chi tiết nhé 😊",
            parse_mode="HTML")
    except Exception:
        pass
    await update.message.reply_text(
        f"Đã kích hoạt {TIER_LABEL.get(tier)} cho {target}"
        f" (hết hạn {exp_txt}) ✅"
        + (f"\n{conv_txt}" if conv_txt else ""))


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
        await update.message.reply_text(
            result["text_vi"] if result["kind"] != "ok" else _test_tier_text(result))
        return
    if not config.ADMIN_TELEGRAM_ID or uid != config.ADMIN_TELEGRAM_ID:
        result = brokers.set_test_tier(uid, "free")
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
