"""Shared harness for the PRONOUN acceptance tests (gate round 0, rules G1 and G9).

Spec: _spec_pronoun.md at the worktree root. Owner decisions: 21/10 (one shared
function for anh/chị, bot and mini app alike) and 23/10 (a broker who never
chose is addressed "bạn" everywhere, bot and mini app; spam warnings, the
waiting-for-photo line and the saved booking note go to this lane together
with merging utils.get_pronoun into the domain function in db/brokers).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Bot tests enter through the real handlers (bot.on_text, bot.cmd_start,
bot.on_callback, feat_intake.on_photo, the handler functions named in each
test) with fake Telegram objects, on a fresh temporary SQLite file per test
(never broker_bot.db). Web tests call the real HTTP server through
tests/parity_helpers.web_call. Mini app tests run the real v2 JS files in node
on a hand-written fake DOM (no jsdom, owner default 23/10).

Every path is checked for the three kinds of broker at once: one who chose
"anh", one who chose "chị" and one who never chose (owner rule: "bạn").
"""
import asyncio
import datetime as _dt
import html as _html
import json
import os
import re
import subprocess
import time
from pathlib import Path

import bot
from core import config
import db
from intake import feat_intake
from core import utils
from db import vntime
from core.utils import _buffers, _media_groups

ROOT = Path(__file__).resolve().parents[3]
V2 = ROOT / "webapp" / "static" / "v2"
_REAL_TIME = time.time
_REAL_SLEEP = asyncio.sleep
_REAL_FLUSH = feat_intake._flush_after

# The three brokers of every test. None = never chose a pronoun.
KINDS = ("anh", "chị", None)
WORDS = ("anh", "chị", "bạn", "anh/chị")   # bạn is no longer any broker's word (Khanh 05/12)


def word_for(pronoun):
    """chị -> chị, anh -> anh, never chosen -> anh/chị (Khanh 05/12, thay luật 23/10 «bạn»)."""
    return pronoun or "anh/chị"


# Phrases that hold one of the three words without addressing the broker.
# Each one is listed in the spec inventory (section 2, class X) with its reason.
NOT_ADDRESS = [
    r"anh em",                       # fellow brokers ("anh em nào reply")
    r"\"?anh\"?\s+hay\s+\"?chị\"?",  # the pronoun question's two options
    r"chị lan", r"anh tuấn",         # example names
    r"🇬🇧\s*anh", r"việt \+ anh",     # Anh = English
    # gate round 2 (G2): /help "- Free: Việt, Anh" keeps Anh = English
    # (round 1 item 26, test_help_keeps_anh_for_english); the list missed it
    r"việt, anh(?!\w)",
    r"tiếng anh",                    # 21/11 /help: "tiếng Việt và tiếng Anh" (Anh = English)
    r"bạn bè", r"người bạn", r"mời bạn", r"bạn mới", r"bạn ấy", r"bạn mời",  # bạn = friend
    r"(?<!\w)(?:2|hai) bạn(?!\w)",   # both brokers of a match (owner 23/10)
]
_NOT_ADDRESS_RE = re.compile("|".join(NOT_ADDRESS), re.I)


def bare(word):
    return re.compile(r"(?<![\w/])" + re.escape(word) + r"(?![\w/])", re.I)


def plain(text):
    """Visible text: HTML tags dropped, entities decoded, spaces folded."""
    t = re.sub(r"<[^>]+>", " ", text or "")
    return " ".join(_html.unescape(t).split())


def address_problems(text, pronoun):
    """Why this broker-facing text does not address the broker the owner's way,
    or [] when it does. The text must use the broker's word at least once and
    never one of the two other words, nor the old "anh/chị" pair."""
    t = _NOT_ADDRESS_RE.sub(" ", plain(text))
    want = word_for(pronoun)
    out = []
    if want != "anh/chị" and re.search(r"anh\s*/\s*chị", t, re.I):
        out.append("still says anh/chị")
    if not bare(want).search(t):
        out.append(f"never says {want}")
    for other in WORDS:
        if other != want and bare(other).search(t):
            out.append(f"says {other}")
    return out


def assert_address(text, pronoun, where=""):
    problems = address_problems(text, pronoun)
    assert not problems, (where, word_for(pronoun), problems, plain(text)[:400])


def assert_no_wrong_address(text, pronoun, where=""):
    """Weaker form for long pages: no other word and no anh/chị (the broker's
    own word need not appear)."""
    t = _NOT_ADDRESS_RE.sub(" ", plain(text))
    want = word_for(pronoun)
    bad = [w for w in WORDS if w != want and bare(w).search(t)]
    if want != "anh/chị" and re.search(r"anh\s*/\s*chị", t, re.I):
        bad.append("anh/chị")
    assert not bad, (where, want, bad, t[:600])


# ---------------------------------------------------------------- fakes
class FakePhoto:
    def __init__(self, file_id):
        self.file_id = file_id


class FakeUser:
    def __init__(self, uid, full_name=None):
        self.id = uid
        self.username = f"user{uid}"
        self.full_name = full_name or f"User {uid}"
        self.first_name = "Test"
        self.is_bot = False


class FakeChat:
    def __init__(self, chat_id, title=None):
        self.id = chat_id
        self.title = title
        self.username = None
        self.type = "private" if title is None else "channel"

    async def send_action(self, *_a, **_k):
        return None


class FakeMessage:
    _mid = [8000]

    def __init__(self, h, chat, user, text=None, photo_ids=None, media_group_id=None):
        FakeMessage._mid[0] += 1
        self.message_id = FakeMessage._mid[0]
        self._h = h
        self.chat = chat
        self.from_user = user
        self.text = text
        self.caption = None
        self.photo = [FakePhoto(f) for f in (photo_ids or [])]
        self.media_group_id = media_group_id
        self.forward_from_chat = None
        self.forward_from = None
        self.forward_sender_name = None
        self.forward_origin = None

    @property
    def chat_id(self):
        return self.chat.id

    async def reply_text(self, text, reply_markup=None, **_kwargs):
        self._h.outbox.append({"kind": "reply", "chat_id": self.chat.id, "text": text,
                               "markup": reply_markup})
        return FakeMessage(self._h, self.chat, FakeUser(0), text=text)

    async def reply_photo(self, *_a, caption=None, reply_markup=None, **_k):
        self._h.outbox.append({"kind": "reply", "chat_id": self.chat.id,
                               "text": caption or "", "markup": reply_markup})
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

    async def answer(self, text=None, *_a, **_k):
        if text:
            self._h.outbox.append({"kind": "answer", "chat_id": self.message.chat.id,
                                   "text": text, "markup": None})
        return None

    async def edit_message_text(self, text, reply_markup=None, **_kwargs):
        self._h.outbox.append({"kind": "edit", "chat_id": self.message.chat.id,
                               "text": text, "markup": reply_markup})
        return None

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
        if self.message:
            return self.message.chat
        return self.callback_query.message.chat

    @property
    def effective_message(self):
        return self.message or self.callback_query.message


class FakeBot:
    def __init__(self, h):
        self._h = h

    async def send_message(self, chat_id, text, reply_markup=None, **_kwargs):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id, "text": text,
                               "markup": reply_markup})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0), text=text)

    async def send_chat_action(self, *_a, **_k):
        return None

    async def send_photo(self, chat_id, *_a, **kwargs):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id,
                               "text": kwargs.get("caption") or "",
                               "markup": kwargs.get("reply_markup")})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0))


class FakeCtx:
    def __init__(self, h, args=None):
        self.user_data = {}
        self.bot = FakeBot(h)
        self.args = list(args or [])


async def _noop(*_a, **_k):
    return None


# ---------------------------------------------------------------- harness
class Harness:
    def __init__(self, monkeypatch, tmp_path, name="pron_acceptance.db"):
        self.mp = monkeypatch
        self.offset = 0.0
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
        monkeypatch.setattr(time, "time", lambda: _REAL_TIME() + self.offset)
        monkeypatch.setattr(vntime, "now",
                            lambda: _dt.datetime.fromtimestamp(time.time(), vntime.VN_TZ))
        monkeypatch.setattr(asyncio, "sleep", _noop)
        for mod in (utils, feat_intake, bot):
            for name in ("maybe_send_hint_to_chat", "maybe_send_hint"):
                if hasattr(mod, name):
                    monkeypatch.setattr(mod, name, _noop)
        monkeypatch.setattr(feat_intake, "_flush_after", _noop)

    def close(self):
        _buffers.clear()
        _media_groups.clear()
        utils._addphoto_pending.clear()

    # -- people -------------------------------------------------------
    def broker(self, uid, pronoun, phone="0905123456", hints_seen=True):
        """pronoun: 'anh', 'chị' or None (never chosen)."""
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        if pronoun is not None:
            db.update_broker(uid, pronoun=pronoun)
        if phone:
            db.set_broker_phone(uid, phone)
        if hints_seen:
            from core import hints as _hints
            for key in _hints.HINTS:
                db.mark_hint_seen(uid, key)
        got = (db.get_broker(uid) or {}).get("pronoun")
        assert (got or None) == pronoun, (uid, got, pronoun)
        return uid

    def three(self, base, **kw):
        """{pronoun: uid} for the three kinds of broker."""
        return {p: self.broker(base + i, p, **kw) for i, p in enumerate(KINDS)}

    def ctx(self, uid, args=None):
        if uid not in self.ctxs:
            self.ctxs[uid] = FakeCtx(self, args)
        elif args is not None:
            self.ctxs[uid].args = list(args)
        return self.ctxs[uid]

    def _msg(self, uid, **kw):
        return FakeMessage(self, FakeChat(uid), FakeUser(uid), **kw)

    # -- actions ------------------------------------------------------
    async def drain(self, n=12):
        for _ in range(n):
            await _REAL_SLEEP(0)

    async def text(self, uid, text):
        msg = self._msg(uid, text=text)
        await bot.on_text(FakeUpdate(message=msg), self.ctx(uid))
        await self.drain()
        return msg

    async def photo(self, uid, file_id):
        msg = self._msg(uid, photo_ids=[file_id])
        await feat_intake.on_photo(FakeUpdate(message=msg), self.ctx(uid))
        await self.drain()
        return msg

    async def tap(self, uid, data):
        q = FakeQuery(self, data, FakeUser(uid), self._msg(uid))
        await bot.on_callback(FakeUpdate(callback_query=q), self.ctx(uid))
        await self.drain()

    async def call(self, handler, uid, text=None, args=None, data=None):
        """Run one real handler with a message (or a callback when data is
        given) from this broker."""
        if data is not None:
            q = FakeQuery(self, data, FakeUser(uid), self._msg(uid))
            upd = FakeUpdate(callback_query=q)
        else:
            upd = FakeUpdate(message=self._msg(uid, text=text))
        await handler(upd, self.ctx(uid, args))
        await self.drain()

    async def settle(self, uid):
        """End the collection window the way real time would."""
        for _ in range(5):
            await self.drain()
            if uid not in _buffers:
                return
            _buffers[uid]["deadline"] = time.time() - 1
            await _REAL_FLUSH(uid, self.ctx(uid))
            await self.drain()

    # -- what a broker saw --------------------------------------------
    def to(self, uid, since=0):
        return [m for m in self.outbox[since:] if m["chat_id"] == uid]

    def texts_to(self, uid, since=0):
        return [m["text"] or "" for m in self.to(uid, since)]

    def last_to(self, uid, since=0):
        seen = self.texts_to(uid, since)
        assert seen, f"broker {uid} got no message"
        return seen[-1]

    def one_with(self, uid, needle, since=0):
        hits = [t for t in self.texts_to(uid, since) if needle.lower() in plain(t).lower()]
        assert hits, (uid, needle, [plain(t)[:120] for t in self.texts_to(uid, since)])
        return hits[-1]


def run(coro):
    asyncio.run(coro)


def fake_post(marker):
    """Invented rental post (never real post text)."""
    return (f"Cho thuê căn 2PN ở Sơn Trà, 12tr/tháng, tòa {marker}, "
            "nội thất đầy đủ, liên hệ 0905123456")


# ---------------------------------------------------------------- node
def run_node(script, arg_path, timeout=60):
    p = subprocess.run(["node", "-e", script, str(arg_path)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=timeout)
    lines = [ln for ln in (p.stdout or "").splitlines() if ln.startswith("{")]
    assert lines, ("node produced no JSON", p.returncode, (p.stderr or "")[-2000:])
    return json.loads(lines[-1])
