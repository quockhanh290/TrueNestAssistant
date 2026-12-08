"""Consent gate for the renter bot and renter mini app."""
import time
from contextlib import closing

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

GATE_GROUP = -3
NOTICE_GAP = 60
START_TTL = 30 * 60


def _language(code):
    from renter import renter_rules
    return renter_rules.language_from_code(code)


def _shown_language(update, context):
    chosen = context.user_data.get("consent_lang")
    if chosen in ("vi", "en", "ru", "zh", "ko"):
        return chosen
    known = _language(getattr(getattr(update, "effective_user", None), "language_code", None))
    return known or "en"


def _legal_url(lang):
    from core import config
    return (config.WEBAPP_URL or "http://localhost:8080").rstrip("/") + "/legal/privacy?lang=" + lang


def markup(lang, choose=False):
    from renter import renter_consent_text as copy
    rows = [
        [InlineKeyboardButton(copy.get("RC2", lang), callback_data="rc:ok")],
        [InlineKeyboardButton(copy.get("RC3", lang), url=_legal_url(lang))],
    ]
    if choose:
        labels = {"vi": "Tiếng Việt", "en": "English", "ru": "Русский", "zh": "中文", "ko": "한국어"}
        rows.append([InlineKeyboardButton(labels[item], callback_data="rc:l:" + item) for item in labels])
    return InlineKeyboardMarkup(rows)


def _prompt(lang, choose=False):
    from renter import renter_consent_text as copy
    body = copy.get("RC1", lang)
    if choose:
        from renter import renter_text
        body += "\n\n" + renter_text.get("choose_lang", "en")
    return body


def _now():
    from db import vntime
    return vntime.now().timestamp()


def _nudge_due(uid):
    from db.core import connect
    stamp = _now()
    with closing(connect()) as db:
        db.execute("CREATE TABLE IF NOT EXISTS renter_consent_nudge "
                   "(renter_telegram_id INTEGER PRIMARY KEY, sent_at REAL NOT NULL)")
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT sent_at FROM renter_consent_nudge WHERE renter_telegram_id=?", (uid,)).fetchone()
        if row and stamp - float(row[0]) < NOTICE_GAP:
            db.rollback()
            return False
        db.execute("INSERT INTO renter_consent_nudge(renter_telegram_id,sent_at) VALUES (?,?) "
                   "ON CONFLICT(renter_telegram_id) DO UPDATE SET sent_at=excluded.sent_at", (uid, stamp))
        db.commit()
    return True


def app_refusal():
    from renter import renter_consent_text as copy
    return {"error": "renter_consent_required", "error_vi": copy.get("RC9", "vi"),
            "error_en": copy.get("RC9", "en")}


def write_allowed(uid, path=None):
    from db import renter_consent
    return (not renter_consent.enabled(path)) or renter_consent.has_current(uid, path)


async def bot_gate(update, context):
    from core import config
    from db import renter_consent
    from renter import renter_consent_text as copy
    from telegram.ext import ApplicationHandlerStop

    if not renter_consent.enabled():
        return
    user = getattr(update, "effective_user", None)
    chat = getattr(update, "effective_chat", None)
    message = getattr(update, "message", None) or getattr(update, "edited_message", None)
    query = getattr(update, "callback_query", None)
    if user is None or (message is None and query is None):
        return
    if chat is not None and getattr(chat, "type", "private") != "private":
        return
    if config.is_admin(user.id) or renter_consent.has_current(user.id):
        return
    if query is not None and str(getattr(query, "data", "")).startswith("rc:"):
        return
    lang = _shown_language(update, context)
    if query is not None:
        if str(getattr(query, "data", "")).startswith("rb:"):
            await query.answer(copy.get("RC5", lang))
        else:
            await query.answer()
        raise ApplicationHandlerStop
    text = str(getattr(message, "text", "") or "")
    parts = text.split(None, 1)
    command = parts[0].split("@", 1)[0] if parts else ""
    if command == "/me":
        return
    known = _language(getattr(user, "language_code", None))
    if command == "/start":
        args = list(getattr(context, "args", None) or [])
        context.user_data["consent_start"] = {"args": args, "at": _now()}
        context.user_data["consent_lang"] = known or "en"
        await message.reply_text(_prompt(known or "en", choose=known is None),
                                 reply_markup=markup(known or "en", choose=known is None))
    elif _nudge_due(user.id):
        await message.reply_text(copy.get("RC4", lang), reply_markup=markup(lang))
    raise ApplicationHandlerStop


async def on_callback(update, context):
    from db import renter_consent
    from renter import renter_consent_text as copy
    query = update.callback_query
    data = str(query.data or "")
    lang = _shown_language(update, context)
    if data.startswith("rc:l:"):
        selected = data[5:]
        if selected not in ("vi", "en", "ru", "zh", "ko"):
            return await query.answer()
        context.user_data["consent_lang"] = selected
        await query.answer()
        return await query.edit_message_text(_prompt(selected), reply_markup=markup(selected))
    if data != "rc:ok":
        return await query.answer()
    await query.answer()
    renter_consent.accept(update.effective_user.id, lang, now=_now())
    await query.edit_message_text(copy.get("RC6", lang))
    kept = context.user_data.pop("consent_start", None) or {}
    context.user_data.pop("consent_lang", None)
    args = kept.get("args") if _now() - float(kept.get("at") or 0) <= START_TTL else []
    context.args = list(args or [])
    from renter import feat_renter
    return await feat_renter.on_start(update, context)


def install(app):
    from telegram import Update
    from telegram.ext import TypeHandler
    app.add_handler(TypeHandler(Update, bot_gate), group=GATE_GROUP)
