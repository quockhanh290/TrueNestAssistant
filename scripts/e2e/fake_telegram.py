"""Fake Telegram transport; bot handlers remain the real product handlers."""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..")))
import asyncio
from contextlib import contextmanager
import datetime
import heapq
import os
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
              forward_from=None, forward_origin=None, photo_sizes=4):
        """Send a real PHOTO update through feat_intake.on_photo."""
        photos = [type("Photo", (), {"file_id": file_id})()
                  for _ in range(photo_sizes)]
        msg = self.message(uid, text=None, photo=photos, media_group_id=media_group_id,
            caption=caption, forward_origin=forward_origin)
        if forward_from is not None:
            msg.forward_from = forward_from
        return self.run(__import__("intake.feat_intake", fromlist=["x"]).on_photo(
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
        from intake import feat_intake
        from core import utils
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
        old_random_uniform = random.uniform
        self._session_old_values = (old_random_uniform,)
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
                random.uniform = old_random_uniform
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

    def to(self, uid, start=0):
        return [m for m in self.outbox[start:] if m.get("chat_id") == uid]

    def buttons(self, uid, start=0):
        """[(nhãn, callback_data, url web_app)] của mọi tin gửi tới uid từ vị trí start."""
        found = []
        for item in self.to(uid, start):
            for row in getattr(item.get("markup"), "inline_keyboard", None) or []:
                for b in row:
                    web = getattr(b, "web_app", None)
                    found.append((b.text, b.callback_data, getattr(web, "url", None)))
        return found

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


# ------------------------------------------------------------------ RENTERE2E: bot khách thuê (feat_renter)
RENTER_TOKEN = "222222:RENTER-SIMULATION"


class RenterUser(FakeUser):
    """FakeUser của khung chung thiếu language_code; on_start và _lang đọc nó."""
    def __init__(self, uid, language_code=None, first_name="Khach"):
        super().__init__(uid)
        self.language_code = language_code
        self.first_name = first_name
        self.full_name = first_name


class RenterBotLayer(BotLayer):
    """Cùng outbox/taps/typed như BotLayer nhưng gọi handler của bot KHÁCH THUÊ (feat_renter), hàng gửi riêng."""

    def __init__(self, clock=None):
        super().__init__(clock)
        self.codes = {}          # uid -> language_code Telegram của người đó

    def user(self, uid):
        return RenterUser(uid, self.codes.get(uid))

    def message(self, uid, text=None, forward_origin=None, **kwargs):
        message = FakeMessage(self, FakeChat(uid), self.user(uid), text=text, **kwargs)
        message.forward_origin = forward_origin
        return message

    def callback(self, uid, data, message=None):
        self.taps.append((uid, data))
        message = message or self.message(uid, text="synthetic")
        return FakeUpdate(FakeQuery(self, data, self.user(uid), message))

    def _feat(self):
        return __import__("renter.feat_renter", fromlist=["x"])

    def start(self, uid, code=None):
        if code is not None:
            self.codes[uid] = code
        return self.run(self._feat().on_start(self.update(uid, "/start"), self.ctx(uid)))

    def my(self, uid):
        return self.run(self._feat().on_my(self.update(uid, "/my"), self.ctx(uid)))

    def cancel(self, uid):
        return self.run(self._feat().on_cancel(self.update(uid, "/cancel"), self.ctx(uid)))

    def tap(self, uid, data, message=None):
        return self.run(self._feat().on_callback(self.callback(uid, data, message), self.ctx(uid)))

    def text(self, uid, value, forward_origin=None, **kwargs):
        self.typed.append((uid, value))
        return self.run(self._feat().on_text(self.update(uid, value), self.ctx(uid)))

    def reply_text_msg(self, uid, value, reply_to_text="(tin của bot)", reply_to_id=None):
        msg = self.message(uid, text=value)
        bot_msg = FakeMessage(self, FakeChat(uid), FakeUser(0), text=reply_to_text)
        if reply_to_id is not None:
            bot_msg.message_id = reply_to_id
        msg.reply_to_message = bot_msg
        self.typed.append((uid, value))
        return self.run(self._feat().on_text(MessageUpdate(msg), self.ctx(uid)))

    def media(self, uid):
        msg = self.message(uid, text=None, photo=[type("Photo", (), {"file_id": "x"})()])
        return self.run(self._feat().on_media(MessageUpdate(msg), self.ctx(uid)))

    def restart(self):
        """Tiến trình mới: mất mọi user_data (ghi chú S9 đang chờ...) nhưng DB giữ nguyên."""
        self.cancel_pending()
        self.contexts.clear()


_RID = {"photos": None, "taken": {}, "by_key": {}}


def _rid_pool():
    """Danh sách ảnh thật RID (manifest) + thư mục ảnh. Thư mục: E2E_RID_PHOTOS, mặc định photos/ repo chính."""
    if _RID["photos"] is None:
        import json
        man = os.path.join(os.path.dirname(__file__), "fixtures", "rid_photo_manifest.json")
        _RID["photos"] = json.load(open(man, encoding="utf-8"))["photos"]
        _RID["dir"] = os.environ.get("E2E_RID_PHOTOS") or r"D:\TrueNest\TrueNestAssistant\photos"
    return _RID["photos"], _RID["dir"]


def rid_photo_bytes(key):
    """Ảnh THẬT của tin RID cho một file_id/file_path: tất định trong một lần chạy (cùng key -> cùng ảnh),
    key khác nhau -> ảnh khác nhau (không hai key chung một ảnh, nên băm ảnh phân biệt được như đời thật)."""
    import hashlib
    pool, folder = _rid_pool()
    key = os.path.splitext(os.path.basename(str(key)))[0] if str(key).startswith("photos/") else str(key)
    if key not in _RID["by_key"]:
        idx = int(hashlib.sha256(key.encode()).hexdigest(), 16) % len(pool)
        while idx in _RID["taken"]:
            idx = (idx + 1) % len(pool)
        _RID["taken"][idx] = key
        _RID["by_key"][key] = idx
    with open(os.path.join(folder, pool[_RID["by_key"][key]]["file"]), "rb") as f:
        return f.read()


def install_photo_boundary():
    """Giả ranh mạng Telegram cho ảnh (getFile + tải tệp): không gọi api.telegram.org.

    Ảnh trả về là ảnh thật của tin RID (xem rid_photo_bytes), không phải ảnh phẳng: ảnh phẳng có dhash
    toàn 0 nên bot coi mọi ảnh là một (db/listing_dupupdate.py:332 hamming<=5) và Q6 Q7 Q35 Q41 F5 hỏng.
    Gọi lại nhiều lần vẫn an toàn (chỉ gán hai hàm)."""
    from media import photos

    def fake_path(file_id, *_a, **_k):
        return f"photos/{file_id}.jpg"

    def fake_get(file_path, *_a, **_k):
        return rid_photo_bytes(file_path)
    photos._get_file_path = fake_path
    photos._download_file = fake_get
