"""Thin Telegram gate; all eligibility and durable throttling live in db.consent."""
from telegram.ext import ApplicationHandlerStop

from account.consent_text import TEXTS
from db import consent


def _lang(update):
    return "vi"   # TERMSLANG 07/07: the broker bot speaks Vietnamese only; Telegram's language_code is not used


def terms_markup(lang="vi"):
    from account.terms_text import terms_markup as _markup
    return _markup(TEXTS["BTN"][lang])


async def _grace_dm(context, uid, lang, deadline):
    import asyncio
    await asyncio.sleep(0)
    text = TEXTS["T-GRACE-DM"][lang].replace("{dd/mm}", deadline)
    await context.bot.send_message(chat_id=uid, text=text, reply_markup=terms_markup(lang))


async def gate(update, context):
    user = update.effective_user
    if user is None:
        return
    current = consent.state(user.id)
    lang = _lang(update)
    if current == "grace":
        app = getattr(context, "application", None)
        until = consent.grace_until(user.id)
        if app is not None and hasattr(app, "create_task") and until and consent.nudge_due(user.id, "grace"):
            from db import vntime
            deadline = vntime.fmt(until, "%d/%m")
            app.create_task(_grace_dm(context, user.id, lang, deadline))
        return
    if current != "required":
        return
    from db.brokers import get_broker, get_or_create_broker
    if not get_broker(user.id):
        get_or_create_broker(user.id)
    query = update.callback_query
    if query is not None:
        await query.answer(TEXTS["T-HOLD-SHORT"][lang])
        raise ApplicationHandlerStop
    message = update.effective_message
    if message is None:
        raise ApplicationHandlerStop
    text = (message.text or message.caption or "").strip()
    is_start = text == "/start" or text.startswith("/start ")
    if is_start:
        await message.reply_text(TEXTS["T-START"][lang], reply_markup=terms_markup(lang))
    else:
        kind = consent.hold_kind(user.id)
        if kind:
            code = "T-HOLD" if kind == "full" else "T-HOLD-SHORT"
            if getattr(message.chat, "type", "private") == "private":
                await message.reply_text(TEXTS[code][lang], reply_markup=terms_markup(lang))
            else:
                await context.bot.send_message(chat_id=user.id, text=TEXTS[code][lang],
                                               reply_markup=terms_markup(lang))
    raise ApplicationHandlerStop
