"""Swallow Telegram's "query is too old" error on CallbackQuery.answer.

When the bot handles a button press late, answering the callback query makes
Telegram reply BadRequest "Query is too old and response timeout expired or
query id is invalid". That only means the spinner can no longer be stopped;
the real work (saving a rating, editing the message) must still run. Installed
once at startup in both bot processes. Any other error is raised as before.
"""
import logging

from telegram import CallbackQuery
from telegram.error import BadRequest, NetworkError

log = logging.getLogger(__name__)
_MARKERS = ("query is too old", "query id is invalid")
_PATCHED = "_tg_safe_patched"


def _is_stale(exc):
    text = str(exc).lower()
    return any(marker in text for marker in _MARKERS)


def install():
    """Wrap CallbackQuery.answer once; calling again does nothing."""
    original = CallbackQuery.answer
    if getattr(original, _PATCHED, False) is True:
        return False

    async def answer(self, *args, **kwargs):
        try:
            return await original(self, *args, **kwargs)
        except BadRequest as exc:
            if not _is_stale(exc):
                raise
            log.warning("callback query answer skipped (%s); data=%r", exc,
                        getattr(self, "data", None))
            return None
        except NetworkError as exc:
            # Staging 17/11: a ConnectError on the ack aborted the whole button action
            # ("Em gặp trục trặc"). The ack only stops the spinner; swallow it, one WARNING.
            log.warning("callback query answer skipped, network error (%r); data=%r", exc,
                        getattr(self, "data", None))
            return None

    setattr(answer, _PATCHED, True)
    answer.__wrapped__ = original
    CallbackQuery.answer = answer
    return True
