"""GUESTMODE 29/11: the ONLY place that knows how Telegram's guest mode looks on the wire.

Bot API 10.0 sends a ``guest_message`` update when someone mentions the bot (or replies to a
message with it) in a chat the bot is not a member of; the bot answers once with
``answerGuestQuery``. python-telegram-bot 21.6 (Bot API 7.10) has neither, so this module reads the
update's ``api_kwargs`` and calls ``Bot.do_api_request``. When the library is upgraded, only
``read_update`` / ``answer`` / ``ALLOWED_UPDATES`` change; nothing else in the repo touches the raw form.
"""
from dataclasses import dataclass

from telegram import Update
from telegram.ext import TypeHandler

GUEST_UPDATE = "guest_message"
ALLOWED_UPDATES = list(Update.ALL_TYPES) + [GUEST_UPDATE]


@dataclass(frozen=True)
class GuestQuery:
    query_id: str
    caller_id: int          # the person who summoned the bot (guest_bot_caller_user.id)
    chat_id: object         # chat the bot was summoned in (for logs only)
    text: str               # the summoning message (the part after @bot)
    reply_text: str         # the message that was replied to, "" when none


def _get(obj, key, default=None):
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _text_of(message):
    return str(_get(message, "text") or _get(message, "caption") or "")


def read_update(update):
    """``GuestQuery`` for a guest-mode update, else ``None``. Never raises on odd shapes."""
    raw = getattr(update, GUEST_UPDATE, None)
    if raw is None:
        raw = (getattr(update, "api_kwargs", None) or {}).get(GUEST_UPDATE)
    if not raw:
        return None
    query_id = _get(raw, "guest_query_id")
    caller = _get(raw, "guest_bot_caller_user") or _get(raw, "from_user") or _get(raw, "from")
    caller_id = _get(caller, "id")
    if not query_id or caller_id is None:
        return None
    chat = _get(raw, "guest_bot_caller_chat") or _get(raw, "chat")
    return GuestQuery(str(query_id), int(caller_id), _get(chat, "id"), _text_of(raw),
                      _text_of(_get(raw, "reply_to_message")))


async def answer(bot, query_id, text, *, preview_url=None):
    """Send the one answer of this guest query (a plain-text article)."""
    content = {"message_text": text}
    if preview_url:
        content["link_preview_options"] = {"url": preview_url, "prefer_large_media": True}
    result = {"type": "article", "id": "g1", "title": "TrueNest", "input_message_content": content}
    return await bot.do_api_request("answerGuestQuery",
                                    api_kwargs={"guest_query_id": query_id, "result": result})


class GuestHandler(TypeHandler):
    """Matches only guest-mode updates (every other update is left to the normal handlers)."""

    def __init__(self, callback):
        super().__init__(Update, callback)

    def check_update(self, update):
        return isinstance(update, Update) and read_update(update) is not None
