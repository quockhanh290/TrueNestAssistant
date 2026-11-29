"""Shared harness for the DEMANDHOOK acceptance tests (spec .coord/demandhook-2026-11-29/spec.md).

ACCEPTANCE FILE (rule R21): written by the gate (Opus). The coder must not edit, rename, skip or
xfail anything in this folder; make the tests pass in product code.

Counts come from fixtures/demand_counts_sample.json (invented numbers, never Radar). Each test
writes its own copy with ``generated_at`` set relative to the test clock and points
DEMAND_COUNTS_PATH at it. Hand totals of the fixture are in EXPECTED below.
"""
import asyncio
import copy
import datetime as _dt
import importlib
import json
import os
import re
import time
from pathlib import Path

import pytest

import bot
from core import config
import db
from db import vntime
from intake import feat_intake
from core import utils
from core.utils import _buffers, _media_groups

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FIXTURE = HERE / "fixtures" / "demand_counts_sample.json"

NHS, ST, HC, CL = "Ngũ Hành Sơn", "Sơn Trà", "Hải Châu", "Cẩm Lệ"

# Hand totals of the fixture (spec rules L2, L3, L5). Worked out in the comments of each test.
EXPECTED = {
    "24h": {"city": 46, NHS: 12, ST: 9, HC: 5, (NHS, ST): 19},
    "7d": {"city": 230, NHS: 117, ST: 70, HC: 42},
}

_REAL_TIME = time.time
_REAL_SLEEP = asyncio.sleep
ZERO_RE = re.compile(r"(?<![\d.,:/])0(?![\d.,:/])")
SOURCE_WORDS = ("facebook", "radar", "fb ", "nhóm fb")


# ---------------------------------------------------------------- contract helpers
def need_module(name, what):
    """Import a module the spec says must exist; a clear failure when it does not."""
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        if exc.name and (exc.name == name or name.startswith(exc.name + ".")):
            pytest.fail(f"THIẾU module {name} ({what}) — DEMANDHOOK chưa code", pytrace=False)
        raise


def need(mod, func):
    fn = getattr(mod, func, None)
    if not callable(fn):
        pytest.fail(f"THIẾU hàm {mod.__name__}.{func} (hợp đồng DEMANDHOOK)", pytrace=False)
    return fn


def demand_counts():
    return need_module("db.demand_counts", "luật L1–L8, tệp mới db/demand_counts.py")


# ---------------------------------------------------------------- counts file
def sample():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def write_counts(tmp_path, monkeypatch, *, age=_dt.timedelta(hours=1), now=None, data=None,
                 name="demand_counts.json"):
    """Write a counts file aged ``age`` before ``now`` and point DEMAND_COUNTS_PATH at it."""
    now = now or _dt.datetime.now(vntime.VN_TZ)
    data = copy.deepcopy(data if data is not None else sample())
    data["generated_at"] = (now - age).astimezone(vntime.VN_TZ).isoformat()
    path = Path(tmp_path) / name
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setenv("DEMAND_COUNTS_PATH", str(path))
    return path


def no_counts(tmp_path, monkeypatch):
    monkeypatch.setenv("DEMAND_COUNTS_PATH", str(Path(tmp_path) / "does_not_exist.json"))


def plain(text):
    t = re.sub(r"<[^>]+>", " ", text or "")
    import html as _html
    return " ".join(_html.unescape(t).split())


def assert_no_zero_no_source(text, where=""):
    p = plain(text)
    assert not ZERO_RE.search(p), (where, "a bare 0 is printed (rule L7)", p)
    low = p.lower()
    for w in SOURCE_WORDS:
        assert w not in low, (where, f"names a source ({w!r}, rule L8)", p)


def buttons(markup):
    if markup is None:
        return []
    return [b for row in markup.inline_keyboard for b in row]


def kb_spec(markup):
    """Keyboard as nested (text, callback_data, url) tuples for byte comparison."""
    if markup is None:
        return None
    return [[(b.text, b.callback_data, b.url, getattr(getattr(b, "web_app", None), "url", None))
             for b in row] for row in markup.inline_keyboard]


# ---------------------------------------------------------------- fake Telegram (bot handlers)
class FakeUser:
    def __init__(self, uid, full_name=None):
        self.id = uid
        self.username = f"user{uid}"
        self.full_name = full_name or f"User {uid}"
        self.first_name = "Test"
        self.is_bot = False


class FakeChat:
    def __init__(self, chat_id):
        self.id = chat_id
        self.title = None
        self.username = None
        self.type = "private"

    async def send_action(self, *_a, **_k):
        return None


class FakeMessage:
    _mid = [91000]

    def __init__(self, h, chat, user, text=None):
        FakeMessage._mid[0] += 1
        self.message_id = FakeMessage._mid[0]
        self._h = h
        self.chat = chat
        self.from_user = user
        self.text = text
        self.caption = None
        self.photo = []
        self.media_group_id = None
        self.forward_from_chat = None
        self.forward_from = None
        self.forward_sender_name = None
        self.forward_origin = None
        self.reply_to_message = None

    @property
    def chat_id(self):
        return self.chat.id

    async def reply_text(self, text, reply_markup=None, **kw):
        self._h.outbox.append({"kind": "reply", "chat_id": self.chat.id, "text": text,
                               "markup": reply_markup, "parse_mode": kw.get("parse_mode")})
        return FakeMessage(self._h, self.chat, FakeUser(0), text=text)

    async def reply_photo(self, *_a, caption=None, reply_markup=None, **_k):
        self._h.outbox.append({"kind": "reply", "chat_id": self.chat.id, "text": caption or "",
                               "markup": reply_markup, "parse_mode": None})
        return FakeMessage(self._h, self.chat, FakeUser(0))

    async def set_reaction(self, *_a, **_k):
        return None

    async def delete(self):
        return None


class FakeQuery:
    def __init__(self, h, data, user, message):
        self.id = "q"
        self._h = h
        self.data = data
        self.from_user = user
        self.message = message

    async def answer(self, *_a, **_k):
        return None

    async def edit_message_text(self, text, reply_markup=None, **kw):
        self._h.outbox.append({"kind": "edit", "chat_id": self.message.chat.id, "text": text,
                               "markup": reply_markup, "parse_mode": kw.get("parse_mode")})

    async def edit_message_reply_markup(self, reply_markup=None, **_kwargs):
        return None


class FakeUpdate:
    def __init__(self, message=None, callback_query=None):
        self.message = message
        self.callback_query = callback_query

    @property
    def effective_user(self):
        return (self.message or self.callback_query).from_user

    @property
    def effective_chat(self):
        return self.message.chat if self.message else self.callback_query.message.chat

    @property
    def effective_message(self):
        return self.message or self.callback_query.message


class FakeBot:
    def __init__(self, h):
        self._h = h
        self.username = "truenest_test_bot"

    async def send_message(self, chat_id, text, reply_markup=None, **kw):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id, "text": text,
                               "markup": reply_markup, "parse_mode": kw.get("parse_mode")})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0), text=text)

    async def send_chat_action(self, *_a, **_k):
        return None

    async def send_photo(self, chat_id, *_a, **kw):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id, "text": kw.get("caption") or "",
                               "markup": kw.get("reply_markup"), "parse_mode": None})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0))


class FakeCtx:
    def __init__(self, h, args=None):
        self.user_data = {}
        self.bot = FakeBot(h)
        self.args = list(args or [])


async def _noop(*_a, **_k):
    return None


class BotHarness:
    """Real bot handlers (bot.cmd_start, bot.on_callback, bot.on_text) on a fresh SQLite file."""

    def __init__(self, monkeypatch, tmp_path, name="demandhook.db"):
        self.outbox = []
        self.ctxs = {}
        path = os.path.join(str(tmp_path), name)
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setenv("BOT_DB_PATH", path)
        self.db_path = path
        db.init_db()
        _buffers.clear()
        _media_groups.clear()
        utils._addphoto_pending.clear()
        monkeypatch.setattr(asyncio, "sleep", _noop)
        for mod in (utils, feat_intake, bot):
            for fname in ("maybe_send_hint_to_chat", "maybe_send_hint"):
                if hasattr(mod, fname):
                    monkeypatch.setattr(mod, fname, _noop)
        monkeypatch.setattr(feat_intake, "_flush_after", _noop)

    def ctx(self, uid, args=None):
        if uid not in self.ctxs:
            self.ctxs[uid] = FakeCtx(self, args)
        elif args is not None:
            self.ctxs[uid].args = list(args)
        return self.ctxs[uid]

    def _msg(self, uid, text=None):
        return FakeMessage(self, FakeChat(uid), FakeUser(uid), text=text)

    async def drain(self, n=12):
        for _ in range(n):
            await _REAL_SLEEP(0)

    async def start(self, uid, args):
        await bot.cmd_start(FakeUpdate(message=self._msg(uid, text="/start")), self.ctx(uid, args))
        await self.drain()

    async def tap(self, uid, data):
        q = FakeQuery(self, data, FakeUser(uid), self._msg(uid))
        await bot.on_callback(FakeUpdate(callback_query=q), self.ctx(uid))
        await self.drain()

    async def text(self, uid, text):
        await bot.on_text(FakeUpdate(message=self._msg(uid, text=text)), self.ctx(uid))
        await self.drain()

    async def onboard(self, uid, args, pronoun="anh", phone=None):
        """New broker: /start <args> -> Anh/Chị -> skip phone (or type it). Returns the finish msg."""
        await self.start(uid, args)
        await self.tap(uid, "onboard2:pronoun:" + ("chi" if pronoun == "chị" else "anh"))
        since = len(self.outbox)
        if phone:
            await self.text(uid, phone)
        else:
            await self.tap(uid, "onboard2:skip_phone")
        mine = [m for m in self.outbox[since:] if m["chat_id"] == uid]
        assert mine, f"broker {uid}: no message after the last onboarding step"
        return mine[-1]

    def texts_to(self, uid, since=0):
        return [m["text"] or "" for m in self.outbox[since:] if m["chat_id"] == uid]


def run(coro):
    asyncio.run(coro)
