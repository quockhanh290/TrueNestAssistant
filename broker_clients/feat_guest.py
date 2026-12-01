"""GUESTMODE 29/11: handler for Telegram guest mode (broker mentions @bot in a chat the bot is not in).

Layer: Telegram I/O only. The rules live in db.guest_reply; the wire format in broker_clients.feat_guest_wire.
At most one answer per guest query; the bot never reads chat history and never writes to the chat
except that one answer. DB work runs in a worker thread.
"""
import asyncio
import logging
import secrets

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationHandlerStop

from broker_clients import feat_guest_wire as tg_guest
from db import guest_reply

log = logging.getLogger(__name__)

SAVE_LABEL = "Lưu khách này"
NOTE_NONE = {
    "vi": "Có khách vừa nhờ em tìm nhà, nhưng hiện {pn} chưa có căn nào phù hợp.\nNhu cầu của khách: {need}",
    "en": "A client asked me to search but nothing in your stock matches.\nRequest I read: {need}",
}


def register(app):
    # Group -6: before the group gate (-5) and every other handler; a guest update never goes further.
    app.add_handler(tg_guest.GuestHandler(on_guest_update), group=-6)


async def on_guest_update(update, ctx):
    try:
        await _answer(update, ctx)
    except Exception:
        log.exception("guest query failed")
    raise ApplicationHandlerStop


async def _answer(update, ctx):
    gq = tg_guest.read_update(update)
    if gq is None:
        return
    if not guest_reply.allow(gq.caller_id):
        log.info("guest query dropped (rate cap) caller=%s", gq.caller_id)
        return
    username = getattr(ctx.bot, "username", "") or ""
    result = await asyncio.to_thread(guest_reply.compose, gq.caller_id, gq.text, gq.reply_text, username,
                                       gq.chat_id)
    await tg_guest.answer(ctx.bot, gq.query_id, result["text"], preview_url=result["preview"])
    if result["state"] == "none" and result["need"]:
        await _note_to_broker(ctx, gq.caller_id, result)


async def _note_to_broker(ctx, uid, result):
    """Private message to the broker: the request that was read + a button to save it as a client."""
    token = secrets.token_hex(4)
    user_data = ctx.application.user_data[uid]       # same slot the "Thêm khách" button reads (BTNBIND)
    posts = user_data.setdefault("renter_posts", {})
    posts[token] = result["need"]
    user_data["renter_posts"] = dict(list(posts.items())[-8:])
    from core.utils import get_pronoun
    lang = result["lang"] if result["lang"] in NOTE_NONE else "vi"
    text = NOTE_NONE[lang].format(pn=get_pronoun(uid), need=result["need"][:500])
    markup = InlineKeyboardMarkup([[InlineKeyboardButton(SAVE_LABEL, callback_data=f"clients:frompost:{token}")]])
    try:
        await ctx.bot.send_message(uid, text, reply_markup=markup)
    except Exception:
        log.exception("guest note to broker failed uid=%s", uid)
