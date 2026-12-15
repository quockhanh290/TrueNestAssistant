"""SECEMBER 14/12 (Khanh): Telegram side of the secretary's auto-ask flow (rules in db.secretary_auto, R24).

The ONLY caller of feat_tg_business.auto_send / auto_edit.  Taps of the customer come to the broker bot (the message
was sent through the broker's business connection): the handler is here, it calls the shared renter rules through
db.secretary_auto and never imports the renter bot's handlers.  Only the customer's own tap (from.id == chat id)
counts; the broker's tap gets a polite toast and changes nothing.
"""
import asyncio
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import BadRequest, TelegramError
from telegram.ext import ApplicationHandlerStop

from broker_clients import feat_tg_business as tg_business
from core.utils import get_pronoun
from db import secretary, secretary_auto, vntime

log = logging.getLogger(__name__)

# Text for the BROKER (/thukyauto, test accounts on staging).  KHANH DUYET 14/12
T_STATUS = ("Tự hỏi khách: {state} · chờ {wait} phút · {hours}.\n"
            "Gõ /thukyauto on, /thukyauto off hoặc /thukyauto <số phút> để đổi.")
T_ON, T_OFF, T_ALL_DAY = "BẬT", "TẮT", "chưa cài khung giờ"


def markup(view):
    rows = (view or {}).get("buttons") or []
    if not rows:
        return None
    return InlineKeyboardMarkup([[InlineKeyboardButton(label, callback_data=data) for label, data in row]
                                 for row in rows])


async def send_view(bot, flow, view):
    """A new message of the flow in the customer's chat (silent in the quiet hours)."""
    now = vntime.to_ts(vntime.now())
    silent = await asyncio.to_thread(secretary_auto.is_quiet, now)
    sent = await tg_business.auto_send(bot, flow["connection_id"], flow["chat_id"], view["text"],
                                       reply_markup=markup(view), silent=silent)
    await asyncio.to_thread(secretary_auto.set_flow_message, flow["flow_id"], getattr(sent, "message_id", None))
    return sent


async def on_typed(ctx, result):
    """The customer typed an answer (db.secretary.receive_message said "auto")."""
    view = result.get("view")
    if not view:
        return
    flow = await asyncio.to_thread(secretary_auto.get_flow, result["flow_id"])
    if flow is None:
        return
    try:
        await send_view(ctx.bot, flow, view)
    except TelegramError:
        log.warning("secretary auto: send refused (flow %s)", flow["flow_id"])


async def sweep(ctx):
    """Flows whose wait ended: first question / "looking to rent?"; silent customers -> the broker's card."""
    try:
        items = await asyncio.to_thread(secretary_auto.due)
    except Exception:
        log.exception("secretary auto: sweep failed")
        return
    for item in items:
        flow = item["flow"]
        try:
            await send_view(ctx.bot, flow, item["view"])
        except TelegramError:
            log.warning("secretary auto: first question refused (flow %s)", flow["flow_id"])
            current = await asyncio.to_thread(secretary_auto.get_flow, flow["flow_id"])
            if current is not None:      # Telegram would not take it: the broker gets the card at once
                await asyncio.to_thread(secretary_auto.finish, current, confirmed=False,
                                        now=vntime.to_ts(vntime.now()))


async def send_tier_notice(bot, broker_id):
    """A Free broker connected the secretary: the shared Premium prompt and its button (account.feat_premium)."""
    from account import feat_premium
    await bot.send_message(broker_id, feat_premium.premium_gate_text(secretary_auto.FEATURE, get_pronoun(broker_id)),
                           parse_mode="HTML", reply_markup=feat_premium.premium_gate_kb())


async def _redraw(ctx, q, flow, view):
    """Edit the tapped message; when Telegram refuses (too old, deleted), send the view as a new message."""
    message_id = getattr(getattr(q, "message", None), "message_id", None) or flow.get("message_id")
    try:
        await tg_business.auto_edit(ctx.bot, flow["connection_id"], flow["chat_id"], message_id, view["text"],
                                    reply_markup=markup(view))
        return
    except BadRequest as exc:
        if "not modified" in str(exc).lower():
            return
    except TelegramError:
        pass
    current = await asyncio.to_thread(secretary_auto.get_flow, flow["flow_id"])
    try:
        await send_view(ctx.bot, current or flow, view)
    except TelegramError:
        log.warning("secretary auto: redraw refused (flow %s)", flow["flow_id"])


async def callback(update, ctx):
    q = update.callback_query
    parts = (q.data or "").split(":")
    try:
        flow = (await asyncio.to_thread(secretary_auto.get_flow, parts[1])) if len(parts) >= 3 else None
        if flow is None:
            await q.answer()
            raise ApplicationHandlerStop
        now = vntime.to_ts(vntime.now())
        res = await asyncio.to_thread(secretary_auto.on_tap, parts[1], q.from_user.id, parts[2],
                                      parts[3] if len(parts) > 3 else None, now)
        if res.get("refused"):
            await q.answer(secretary_auto.broker_toast(res["broker_id"]), show_alert=True)
            raise ApplicationHandlerStop
        await q.answer()
        if res.get("edit"):
            await _redraw(ctx, q, flow, res["edit"])
        elif res.get("clear_buttons"):
            message_id = getattr(getattr(q, "message", None), "message_id", None) or flow.get("message_id")
            try:
                await tg_business.auto_edit_markup(ctx.bot, flow["connection_id"], flow["chat_id"], message_id, None)
            except TelegramError:
                pass
    except ApplicationHandlerStop:
        raise
    except TelegramError:
        log.exception("secretary auto: callback failed")
    raise ApplicationHandlerStop


async def cmd_auto(update, ctx):
    """/thukyauto [on|off|<minutes>]: the test accounts switch auto-ask on staging (the mini app screen waits for an
    approved mock)."""
    from broker_clients import feat_secretary
    uid = update.effective_user.id
    pn = get_pronoun(uid)
    if not secretary._is_allowed(uid):
        await update.message.reply_text(feat_secretary.T_NOT_ALLOWED.format(pn=pn))
        return
    if not await asyncio.to_thread(secretary_auto.is_premium, uid):
        await send_tier_notice(ctx.bot, uid)
        return
    arg = (ctx.args or [""])[0].lower() if getattr(ctx, "args", None) else ""
    changes = {}
    if arg in ("on", "bat", "bật"):
        changes["enabled"] = True
    elif arg in ("off", "tat", "tắt"):
        changes["enabled"] = False
    elif arg.isdigit():
        changes["wait_minutes"] = max(secretary_auto.WAIT_MIN, min(secretary_auto.WAIT_MAX, int(arg)))
    settings = await asyncio.to_thread(secretary_auto.set_settings, uid, changes)
    hours = settings["hours"]
    await update.message.reply_text(T_STATUS.format(
        state=T_ON if settings["enabled"] else T_OFF, wait=settings["wait_minutes"],
        hours=f"{hours['start']}–{hours['end']}" if hours else T_ALL_DAY))
