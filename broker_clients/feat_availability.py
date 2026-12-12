"""AVAIL L3 (Khanh 10/12/2026): Telegram side of the availability questions A13 (after an inline send) and A1c (a client
said the home is rented). Rules and approved sentences live in db/availability.py and db/availability_text.py; this file
only sends the question with its two buttons and routes the tap to availability.answer_ask."""
import asyncio
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import TelegramError

from core.broker_lang import broker_lang
from db import availability

log = logging.getLogger(__name__)

_ANSWER = {"a": "available", "r": "rented"}


def ask_markup(ask_id, lang="vi"):
    from db.availability_text import text
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(text("A3", lang), callback_data=f"avl:{int(ask_id)}:a"),
        InlineKeyboardButton(text("A2", lang), callback_data=f"avl:{int(ask_id)}:r")]])


async def send_ask(ctx, chat_id, payload):
    """send_queue kind avail_ask: one message, only while the question is still open and the feature is on."""
    ask_id = int(payload.get("ask_id") or 0)
    if not ask_id or not await asyncio.to_thread(availability.enabled):
        return
    lang = await asyncio.to_thread(broker_lang, chat_id)
    built = await asyncio.to_thread(availability.ask_message, ask_id, lang)
    if not built:
        return
    await ctx.bot.send_message(chat_id=chat_id, text=built["text"], reply_markup=ask_markup(ask_id, lang))


async def callback(update, ctx):
    """avl:<ask_id>:<a|r>. Only the broker the question was asked of can answer (answer_ask checks it)."""
    q = update.callback_query
    parts = (q.data or "").split(":")
    try:
        ask_id, answer = int(parts[1]), _ANSWER[parts[2]]
    except (IndexError, KeyError, ValueError):
        await q.answer()
        return
    uid = q.from_user.id
    lang = await asyncio.to_thread(broker_lang, uid)
    try:
        result = await asyncio.to_thread(availability.answer_ask, uid, ask_id, answer, lang)
    except Exception:
        log.exception("availability answer failed")
        await q.answer()
        return
    text = result.get("text") or ""
    if not result.get("ok") and not text:      # refused by a rule (e.g. overdue fees): the rule's own refusal words
        from db.listing_rules import listing_status_refusal_text
        text = await asyncio.to_thread(listing_status_refusal_text, result.get("kind"), uid) or ""
    try:
        if not result.get("ok"):
            await q.answer(text, show_alert=bool(text))
        else:
            await q.answer()
        if result.get("ok"):
            await q.edit_message_text(result["text"])
    except TelegramError as exc:
        log.info("availability answer not shown: %s", exc)

