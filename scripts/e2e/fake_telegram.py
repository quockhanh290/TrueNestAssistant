"""Fake Telegram transport; bot handlers remain the real product handlers."""
import asyncio
from contextlib import contextmanager
import datetime
import heapq
import random
import sys
import weakref
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ACCEPTANCE = ROOT / "tests" / "acceptance"
MULTI = ACCEPTANCE / "multi"
UISTATES = ACCEPTANCE / "uistates"
for path in (str(ROOT), str(ACCEPTANCE), str(MULTI), str(UISTATES)):
    if path not in sys.path:
        sys.path.insert(0, path)

# Reuse the acceptance fakes rather than copying their implementation.
from mt_harness import (FakeChat, FakeCtx, FakeMessage, FakeQuery, FakeUpdate,
                        FakeUser)


_ACTIVE_BOT_LAYERS = weakref.WeakSet()


def _origin_date(date=None):
    return date or datetime.datetime.now(datetime.timezone.utc)


def origin_channel(title="Kênh Cho Thuê Đà Nẵng", message_id=7, *,
                   chat_id=-1001234567, date=None):
    """Build the real PTB origin shape used for a forwarded channel post."""
    from telegram import Chat, MessageOriginChannel
    return MessageOriginChannel(
        _origin_date(date), Chat(chat_id, "channel", title=title), message_id)


def origin_user(user_id=880900, first_name="Người gửi", *, date=None):
    """Build the real PTB origin shape used for a forwarded user message."""
    from telegram import MessageOriginUser, User
    return MessageOriginUser(
        _origin_date(date), User(user_id, first_name, is_bot=False))


def origin_hidden(sender_user_name="Người gửi ẩn danh", *, date=None):
    """Build the real PTB origin shape used for a hidden forward author."""
    from telegram import MessageOriginHiddenUser
    return MessageOriginHiddenUser(_origin_date(date), sender_user_name)


def origin_chat(title="Nhóm Cho Thuê Đà Nẵng", *, chat_id=-1007654321,
                chat_type="supergroup", author_signature=None, date=None):
    """Build the real PTB origin shape used for a forwarded chat message."""
    from telegram import Chat, MessageOriginChat
    return MessageOriginChat(
        _origin_date(date), Chat(chat_id, chat_type, title=title),
        author_signature=author_signature)

_BaseMessage = FakeMessage
class FakeMessage(_BaseMessage):
    def __init__(self, *args, photo=None, media_group_id=None, caption=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.photo = photo or []
        self.media_group_id = media_group_id
        self.caption = caption


class MessageUpdate:
    """Message-shaped Update used by real command/text handlers."""
    def __init__(self, message):
        self.message = message
        self.callback_query = None

    @property
    def effective_user(self):
        return self.message.from_user

    @property
    def effective_chat(self):
        return self.message.chat

    @property
    def effective_message(self):
        return self.message


class BotLayer:
    def __init__(self, clock=None):
        self.outbox = []
        self.contexts = {}
        self.taps = []
        self.typed = []
        self.clock = clock
        self._runner = None
        self._session_old_values = None
        _ACTIVE_BOT_LAYERS.add(self)

    def ctx(self, uid):
        return self.contexts.setdefault(uid, FakeCtx(self))

    def message(self, uid, text=None, forward_origin=None, **kwargs):
        message = FakeMessage(self, FakeChat(uid), FakeUser(uid), text=text, **kwargs)
        message.forward_origin = forward_origin
        return message

    def update(self, uid, text, forward_origin=None):
        return MessageUpdate(self.message(
            uid, text=text, forward_origin=forward_origin))

    def callback(self, uid, data, message=None):
        self.taps.append((uid, data))
        message = message or self.message(uid, text="synthetic")
        return FakeUpdate(FakeQuery(self, data, FakeUser(uid), message))

    def tap(self, uid, data, message=None):
        return self.run(__import__("bot").on_callback(self.callback(uid, data, message), self.ctx(uid)))

    def tap_label(self, uid, label, message=None, start=0):
        """Tap only a button emitted at or after ``start``."""
        for item in reversed(self.outbox[start:]):
            markup = item.get("markup")
            for row in getattr(markup, "inline_keyboard", None) or []:
                for button in row:
                    if button.text == label:
                        return self.tap(uid, button.callback_data, message)
        raise AssertionError(f"không có nút {label!r}")

    def text(self, uid, value, forward_origin=None, **kwargs):
        self.typed.append((uid, value))
        return self.run(__import__("bot").on_text(
            self.update(uid, value, forward_origin=forward_origin), self.ctx(uid)))

    def photo(self, uid, file_id, *, caption=None, media_group_id=None,
              forward_from=None, forward_origin=None):
        """Send a real PHOTO update through feat_intake.on_photo."""
        msg = self.message(uid, text=None, photo=[type("Photo", (), {
            "file_id": file_id})()], media_group_id=media_group_id,
            caption=caption, forward_origin=forward_origin)
        if forward_from is not None:
            msg.forward_from = forward_from
        return self.run(__import__("feat_intake").on_photo(
            MessageUpdate(msg), self.ctx(uid)))

    def reply_text_msg(self, uid, value, reply_to_text="(tin của bot)"):
        """A plain text typed as a Telegram reply to an earlier bot message."""
        msg = self.message(uid, text=value)
        bot_msg = FakeMessage(self, FakeChat(uid), FakeUser(0), text=reply_to_text)
        msg.reply_to_message = bot_msg
        self.typed.append((uid, value))
        return self.run(__import__("bot").on_text(
            MessageUpdate(msg), self.ctx(uid)))

    def fwd_text(self, uid, value, origin):
        return self.text(uid, value, forward_origin=origin)

    def fwd_photo(self, uid, file_id, *, caption=None, media_group_id=None,
                  origin):
        return self.photo(uid, file_id, caption=caption,
                          media_group_id=media_group_id,
                          forward_origin=origin)

    def flush_buffers(self, uid):
        """Flush the product's 5-second buffer without real sleeping."""
        import feat_intake
        import utils
        buf = utils._buffers.get(uid)
        if buf:
            buf["deadline"] = 0
        return self.run(feat_intake._flush_after(uid, self.ctx(uid)))

    def run(self, awaitable):
        if self._runner is not None:
            return self._runner.run(awaitable)
        return asyncio.run(awaitable)

    @contextmanager
    def session(self):
        """Keep one event loop alive so product background tasks can finish."""
        if self._runner is not None:
            raise RuntimeError("BotLayer.session() không thể lồng nhau")
        import feat_intake
        import utils
        old_values = (feat_intake.MEDIA_GROUP_WINDOW,
                      utils.MEDIA_GROUP_WINDOW, random.uniform)
        self._session_old_values = old_values
        feat_intake.MEDIA_GROUP_WINDOW = 0.05
        utils.MEDIA_GROUP_WINDOW = 0.05
        random.uniform = lambda _a, _b: 0.0
        runner = asyncio.Runner()
        self._runner = runner
        try:
            yield self
        finally:
            try:
                self.cancel_pending()
            finally:
                self._runner = None
                runner.close()
                (feat_intake.MEDIA_GROUP_WINDOW,
                 utils.MEDIA_GROUP_WINDOW, random.uniform) = old_values
                self._session_old_values = None

    def advance(self, seconds):
        if seconds < 0:
            raise ValueError("seconds phải không âm")
        if self.clock is not None:
            self.clock.advance(seconds=seconds)
            if self._runner is not None:
                scheduled = self._runner.get_loop()._scheduled
                for handle in scheduled:
                    handle._when -= seconds
                heapq.heapify(scheduled)
            return self.run(self._run_due())
        return self.run(asyncio.sleep(seconds))

    async def _run_due(self):
        """Let tasks made runnable by a simulated time jump settle."""
        for _ in range(10):
            await asyncio.sleep(0)

    async def _drain(self):
        current = asyncio.current_task()
        while True:
            await asyncio.sleep(0)
            pending = [task for task in asyncio.all_tasks()
                       if task is not current and not task.done()]
            if not pending:
                return
            await asyncio.gather(*pending)

    def drain(self):
        """Wait until media groups and all tasks in the session are settled."""
        return self.run(self._drain())

    async def _cancel_pending(self):
        current = asyncio.current_task()
        pending = [task for task in asyncio.all_tasks()
                   if task is not current and not task.done()]
        for task in pending:
            task.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)

    def cancel_pending(self):
        if self._runner is not None:
            return self._runner.run(self._cancel_pending())
        return None

    def texts(self):
        return [m.get("text", "") for m in self.outbox]

    def clear(self):
        self.outbox.clear()

    def max_buttons(self, messages=None):
        messages = self.outbox if messages is None else messages
        return max((sum(len(row) for row in getattr(x.get("markup"), "inline_keyboard", None) or [])
                    for x in messages), default=0)


def cancel_background_tasks():
    """Cancel tasks owned by every live BotLayer session."""
    for bot_layer in tuple(_ACTIVE_BOT_LAYERS):
        bot_layer.cancel_pending()
