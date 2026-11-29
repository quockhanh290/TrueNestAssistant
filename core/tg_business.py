"""SECRETARY 29/11: the ONE module that touches Telegram's Business API.

python-telegram-bot 21.6 (Bot API 7.10) knows BusinessConnection and business_message but not
BusinessBotRights (Bot API 9.0): ``rights`` arrives in ``api_kwargs``.  Everything that depends on
that shape lives here, so a library upgrade (PTBUP) changes this file and nothing else.

Rules kept here:
- nothing in this module reads message text for any purpose but handing it back to the caller;
- ``send_text`` is the only function in the repository that passes ``business_connection_id`` to a send
  call (a test scans the source for this), and the secretary handler calls it only after the broker's tap.
"""
from telegram import Update
from telegram.ext import BaseHandler

BUSINESS_UPDATE_TYPES = ("business_connection", "business_message",
                         "edited_business_message", "deleted_business_messages")
# Telegram's default getUpdates set leaves these three out; keep that, add the business ones.
_NOT_DEFAULT = frozenset(("chat_member", "message_reaction", "message_reaction_count"))


def allowed_updates():
    """Every update type the bot received before, plus the four business types."""
    types = [t for t in Update.ALL_TYPES if t not in _NOT_DEFAULT]
    types.extend(t for t in BUSINESS_UPDATE_TYPES if t not in types)
    return types


def is_business_update(update):
    return any(getattr(update, name, None) is not None for name in BUSINESS_UPDATE_TYPES)


def _kwargs(obj):
    return getattr(obj, "api_kwargs", None) or {}


def connection_info(conn):
    """BusinessConnection -> plain dict.  ``rights`` is the 9.0 object (dict or attribute), ``can_reply`` the 7.x flag."""
    rights = getattr(conn, "rights", None)
    if rights is None:
        rights = _kwargs(conn).get("rights")
    if rights is not None and not isinstance(rights, dict):
        rights = {k: bool(getattr(rights, k)) for k in dir(rights)
                  if k.startswith("can_") and isinstance(getattr(rights, k, None), bool)}
    rights = dict(rights or {})
    if "can_reply" in rights:
        can_reply = bool(rights["can_reply"])
    else:
        can_reply = bool(getattr(conn, "can_reply", False))
        rights["can_reply"] = can_reply
    return {"id": conn.id, "user_id": conn.user.id, "user_chat_id": conn.user_chat_id,
            "is_enabled": bool(conn.is_enabled), "can_reply": can_reply, "rights": rights}


def message_info(msg):
    """Business message -> the few fields the secretary needs (text is returned, never logged here)."""
    sender = getattr(msg, "from_user", None)
    chat = msg.chat
    return {"connection_id": getattr(msg, "business_connection_id", None),
            "chat_id": chat.id, "chat_type": chat.type, "message_id": msg.message_id,
            "from_id": sender.id if sender else None,
            "from_is_bot": bool(sender.is_bot) if sender else False,
            "name": (getattr(sender, "full_name", None) or getattr(sender, "first_name", None) or "") if sender else "",
            "text": getattr(msg, "text", None) or getattr(msg, "caption", None) or "",
            "date_ts": msg.date.timestamp() if getattr(msg, "date", None) else None}


def deleted_info(deleted):
    return {"connection_id": deleted.business_connection_id, "chat_id": deleted.chat.id,
            "message_ids": list(deleted.message_ids)}


def business_message_of(update):
    """The new or edited business message of an update, with ``edited``."""
    if getattr(update, "business_message", None) is not None:
        return update.business_message, False
    if getattr(update, "edited_business_message", None) is not None:
        return update.edited_business_message, True
    return None, False


async def send_text(bot, connection_id, chat_id, text):
    """Send ``text`` into a customer's chat as the broker.  CALL ONLY AFTER THE BROKER TAPPED SEND."""
    return await bot.send_message(chat_id=chat_id, text=text, business_connection_id=connection_id)


class BusinessHandler(BaseHandler):
    """Matches only business updates, so the other handlers never see a customer as a bot user."""

    def check_update(self, update):
        return isinstance(update, Update) and is_business_update(update)
