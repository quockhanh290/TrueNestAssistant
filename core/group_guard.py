"""GROUPGUARD (Khanh 29/11): the bots only talk in private chats.

A bot made group admin receives every group message. Without this gate the intake handlers would read a
listing post and answer into the group. The gate is a handler in the earliest group: for a message that is
not from a private chat it logs one INFO line (no content) and stops every other handler. The broker bot
lets a plain reply in a group through (feat_match.on_group_reply); commands in a group stay silent.
The Zalo / WhatsApp bridge fakes updates with chat.type="private", so it is never matched here.
"""
import logging

from telegram.ext import ApplicationHandlerStop, MessageHandler, filters

log = logging.getLogger(__name__)

GATE_GROUP = -5   # before the channel scope (-4), the flood gate (-3) and every other handler


async def _ignore(update, context):
    chat = getattr(update, "effective_chat", None)
    log.info("group message ignored chat_type=%s chat_id=%s",
             getattr(chat, "type", None), getattr(chat, "id", None))
    raise ApplicationHandlerStop


def register(app, allow_group_replies=False):
    """Silence every non-private message (text, photo, album, caption, edit, command)."""
    flt = ~filters.ChatType.PRIVATE
    if allow_group_replies:
        flt = flt & ~(filters.ChatType.GROUPS & filters.REPLY & ~filters.COMMAND)
    app.add_handler(MessageHandler(flt, _ignore), group=GATE_GROUP)
