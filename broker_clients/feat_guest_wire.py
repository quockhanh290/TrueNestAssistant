"""GUESTMODE 29/11: the ONLY place that knows how Telegram's guest mode looks on the wire.

Bot API 10.0 sends a ``guest_message`` update when someone mentions the bot (or replies to a
message with it) in a chat the bot is not a member of; the bot answers once with
``answerGuestQuery``. python-telegram-bot 22.8 (Bot API 10.0) has ``Update.guest_message`` and ``Bot.answer_guest_query``; this module
wraps them, so nothing else in the repo depends on the library's shape. ``read_update`` also accepts the raw
``api_kwargs`` form of an older library.
"""
from dataclasses import dataclass

from telegram import InlineQueryResultArticle, InputTextMessageContent, LinkPreviewOptions, Update
from telegram.constants import UpdateType
from telegram.ext import TypeHandler

GUEST_UPDATE = "guest_message"
# Telegram's own default (what run_polling() asked for before) is every type except these; keep that and add
# guest_message, which is not part of the default. GROUPJOIN 08/12: chat_member is asked for on purpose (the greeting
# when a broker joins the test group, core.group_gate.on_member_update); the two reaction types stay out.
_NOT_DEFAULT = {UpdateType.MESSAGE_REACTION, UpdateType.MESSAGE_REACTION_COUNT}
ALLOWED_UPDATES = [t for t in Update.ALL_TYPES if t not in _NOT_DEFAULT and t != UpdateType.GUEST_MESSAGE] + [GUEST_UPDATE]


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
    preview = LinkPreviewOptions(url=preview_url, prefer_large_media=True) if preview_url else None
    content = InputTextMessageContent(text, link_preview_options=preview)
    result = InlineQueryResultArticle(id="g1", title="TrueNest", input_message_content=content)
    return await bot.answer_guest_query(query_id, result)


class GuestHandler(TypeHandler):
    """Matches only guest-mode updates (every other update is left to the normal handlers)."""

    def __init__(self, callback):
        super().__init__(Update, callback)

    def check_update(self, update):
        return isinstance(update, Update) and read_update(update) is not None
