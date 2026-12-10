"""Thin Telegram gate; all eligibility and durable throttling live in db.consent."""
from telegram.ext import ApplicationHandlerStop

from account.consent_text import TEXTS
from db import consent


def _lang(update):
    """BOTLANG (Khanh 09/12 bỏ TERMSLANG): the language the broker chose in the mini app (brokers.ui_lang, default vi).
    Telegram's language_code is still never used. Every T-* code sent by this gate has an approved English text."""
    from core.broker_lang import broker_lang
    user = getattr(update, "effective_user", None)
    return broker_lang(getattr(user, "id", None))


def code_lang(broker_id, code):
    """The broker's language for one consent_text code, Vietnamese when the code has no approved English
    (T-RECONSENT-FEE), so the text and its button stay in one language."""
    from core.broker_lang import broker_lang
    lang = broker_lang(broker_id)
    return lang if TEXTS.get(code, {}).get(lang) else "vi"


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
    if current not in ("grace", "required"):
        return
    lang = _lang(update)      # BOTLANG: read only when the gate speaks (cached 60 s in core.broker_lang)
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
