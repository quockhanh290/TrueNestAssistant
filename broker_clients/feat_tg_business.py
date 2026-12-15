"""SECRETARY 29/11: the ONE module that touches Telegram's Business API.

python-telegram-bot 22.8 (Bot API 10.0) has BusinessConnection, BusinessBotRights and
send_message(business_connection_id).  Everything that depends on the Business API shape lives here, so a
library change touches this file only.

Rules kept here:
- nothing in this module reads message text for any purpose but handing it back to the caller;
- ``send_text`` is the only function in the repository that passes ``business_connection_id`` to a send
  call (a test scans the source for this), and the secretary handler calls it only after the broker's tap.
- SECEMBER 14/12 (Khanh): ``auto_send`` / ``auto_edit`` are the auto-ask flow's own sends (the broker switched
  "tự hỏi khách" on, Premium); only broker_clients.feat_secretary_auto calls them (a test scans for this).
"""
from telegram import Update
from telegram.ext import BaseHandler

BUSINESS_UPDATE_TYPES = ("business_connection", "business_message",
                         "edited_business_message", "deleted_business_messages")
# What the bot received before SECRETARY (Telegram's default set, listed once) plus the four business types.
_USED_BEFORE = ("message", "edited_message", "channel_post", "edited_channel_post", "inline_query",
                "chosen_inline_result", "callback_query", "shipping_query", "pre_checkout_query", "poll",
                "poll_answer", "my_chat_member", "chat_join_request", "chat_boost", "removed_chat_boost")


def allowed_updates():
    return list(_USED_BEFORE + BUSINESS_UPDATE_TYPES)


def is_business_update(update):
    return any(getattr(update, name, None) is not None for name in BUSINESS_UPDATE_TYPES)


def connection_info(conn):
    """BusinessConnection -> plain dict.  Bot API 9.0+: ``rights`` is a BusinessBotRights (python-telegram-bot 22.x)."""
    rights = conn.rights.to_dict() if getattr(conn, "rights", None) is not None else {}
    can_reply = bool(rights.get("can_reply"))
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
            "language_code": getattr(sender, "language_code", None) if sender else None,
            # SECEMBER: a message this bot sent on the broker's behalf comes back with sender_business_bot set
            "sent_by_bot": getattr(msg, "sender_business_bot", None) is not None,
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


async def auto_send(bot, connection_id, chat_id, text, reply_markup=None, silent=False):
    """SECEMBER: one question of the auto-ask flow into the customer's chat as the broker."""
    return await bot.send_message(chat_id=chat_id, text=text, reply_markup=reply_markup,
                                  disable_notification=silent, business_connection_id=connection_id)


async def auto_edit(bot, connection_id, chat_id, message_id, text, reply_markup=None):
    """SECEMBER: redraw a flow message (Bot API 7.5: editing business messages takes business_connection_id)."""
    return await bot.edit_message_text(chat_id=chat_id, message_id=message_id, text=text, reply_markup=reply_markup,
                                       business_connection_id=connection_id)


async def auto_edit_markup(bot, connection_id, chat_id, message_id, reply_markup=None):
    return await bot.edit_message_reply_markup(chat_id=chat_id, message_id=message_id, reply_markup=reply_markup,
                                               business_connection_id=connection_id)


class BusinessHandler(BaseHandler):
    """Matches only business updates, so the other handlers never see a customer as a bot user."""

    def check_update(self, update):
        return isinstance(update, Update) and is_business_update(update)
