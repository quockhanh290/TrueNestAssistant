"""Fake Telegram transport; bot handlers remain the real product handlers."""
import asyncio
import sys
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
    def __init__(self):
        self.outbox = []
        self.contexts = {}
        self.taps = []
        self.typed = []

    def ctx(self, uid):
        return self.contexts.setdefault(uid, FakeCtx(self))

    def message(self, uid, text=None, **kwargs):
        return FakeMessage(self, FakeChat(uid), FakeUser(uid), text=text, **kwargs)

    def update(self, uid, text):
        return MessageUpdate(self.message(uid, text=text))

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

    def text(self, uid, value, **kwargs):
        self.typed.append((uid, value))
        return self.run(__import__("bot").on_text(self.update(uid, value), self.ctx(uid)))

    def photo(self, uid, file_id, *, caption=None, media_group_id=None,
              forward_from=None):
        """Send a real PHOTO update through feat_intake.on_photo."""
        msg = self.message(uid, text=None, photo=[type("Photo", (), {
            "file_id": file_id})()], media_group_id=media_group_id,
            caption=caption)
        if forward_from is not None:
            msg.forward_from = forward_from
        return self.run(__import__("feat_intake").on_photo(
            MessageUpdate(msg), self.ctx(uid)))

    def flush_buffers(self, uid):
        """Flush the product's 5-second buffer without real sleeping."""
        import feat_intake
        import utils
        buf = utils._buffers.get(uid)
        if buf:
            buf["deadline"] = 0
        return self.run(feat_intake._flush_after(uid, self.ctx(uid)))

    def run(self, awaitable):
        return asyncio.run(awaitable)

    def texts(self):
        return [m.get("text", "") for m in self.outbox]

    def clear(self):
        self.outbox.clear()

    def max_buttons(self, messages=None):
        messages = self.outbox if messages is None else messages
        return max((sum(len(row) for row in getattr(x.get("markup"), "inline_keyboard", None) or [])
                    for x in messages), default=0)
