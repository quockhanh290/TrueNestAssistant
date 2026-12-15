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


def _make_ignore(group_message=None):
    async def _ignore(update, context):
        taken = False
        if group_message is not None:
            # GROUPINTAKE 29/11: a listing post goes to its sender's PRIVATE intake (core.group_intake);
            # nothing is ever answered into the group, and the message stops here either way.
            try:
                taken = bool(await group_message(update, context))
            except Exception:
                log.exception("group intake failed")
                taken = True
        if not taken:
            chat = getattr(update, "effective_chat", None)
            log.info("group message ignored chat_type=%s chat_id=%s",
                     getattr(chat, "type", None), getattr(chat, "id", None))
        raise ApplicationHandlerStop
    return _ignore


_ignore = _make_ignore()


async def _ignore_own_inline(update, context):
    """MGFIX 14/12: in a private chat a message sent through this bot's own inline mode is the bot's own share
    card (a listing text) coming back as the user's message; reading it as a new post made the bot answer
    "em da giu bai" about its own card. Other bots' via_bot messages are untouched (the filter names our id)."""
    log.info("private message via own inline ignored")
    raise ApplicationHandlerStop


def _own_bot_id(app):
    try:
        return int(str(app.bot.token).split(":", 1)[0])
    except (AttributeError, ValueError):
        return None


def register(app, allow_group_replies=False, group_message=None):
    """Silence every non-private message (text, photo, album, caption, edit, command).

    group_message(update, context): optional, called first for each stopped message (the broker bot's group
    intake, core.group_intake.relay). It must never answer into the group."""
    flt = ~filters.ChatType.PRIVATE
    if allow_group_replies:
        flt = flt & ~(filters.ChatType.GROUPS & filters.REPLY & ~filters.COMMAND)
    app.add_handler(MessageHandler(flt, _make_ignore(group_message)), group=GATE_GROUP)
    own_id = _own_bot_id(app)
    if own_id:
        app.add_handler(MessageHandler(filters.ChatType.PRIVATE & filters.ViaBot(bot_id=own_id),
                                       _ignore_own_inline), group=GATE_GROUP)
