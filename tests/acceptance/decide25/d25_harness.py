"""Shared harness for the XBFIX and DECIDE25 acceptance tests (gate round 0, 25/10).

Specs: _spec_xbfix.md at the repo root (XBFIX-1: items X5, X8, X4/X6/X3;
DECIDE25: the four owner decisions of 25/10).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Real paths only (rule R7): every tap goes through bot.on_callback, every typed
message through bot.on_text, a pasted listing through feat_intake._process_buffer
(the function bot.py calls when the paste buffer flushes), reminders through
feat_reminders.reminder_tick. Every test gets a fresh temporary SQLite file
(BOT_DB_PATH, never broker_bot.db).
"""
from contextlib import closing
import asyncio
import os
import sqlite3

import bot
from core import config
import db
from core import utils

OWNER = 7501       # posts the cross-broker request / owns the client
HOLDER = 7502      # holds a slot, has proposed nothing
PROPOSER = 7503    # holds a slot and proposed one listing
STRANGER = 7504    # unrelated broker

# XF: strict xfail reason shared by every red test of the lane (rule: strict
# xfail through one constant, so a test that turns green by accident fails).
XF = "XBFIX/DECIDE25 round 0: red on main dce9b81 until the lane lands"

FULL_PARSED = {
    "price_vnd": 12_000_000, "primary_phone": "0905123456",
    "district": "Hải Châu", "bedrooms": 2, "bathrooms": 1, "area_m2": 60.0,
    "property_type": "apartment", "furnishing": "full",
    "available_from": "2026-11-01", "min_lease_months": 6,
    "deposit_months": 1, "pet_policy": "allowed", "pet_friendly": True,
}


class FakeUser:
    def __init__(self, uid):
        self.id = uid
        self.username = f"user{uid}"
        self.full_name = f"User {uid}"
        self.first_name = "Test"


class FakeChat:
    def __init__(self, chat_id):
        self.id = chat_id
        self.title = None
        self.username = None
        self.type = "private"

    async def send_action(self, *_a, **_k):
        return None


class FakeMessage:
    _mid = [41000]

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

    async def reply_text(self, text, reply_markup=None, **_kwargs):
        self._h.outbox.append({"kind": "reply", "chat_id": self.chat.id,
                               "text": text, "markup": reply_markup})
        return FakeMessage(self._h, self.chat, FakeUser(0), text=text)

    async def set_reaction(self, *_a, **_k):
        return None

    async def delete(self):
        return None

    async def edit_text(self, text, reply_markup=None, **_kwargs):
        self._h.outbox.append({"kind": "edit", "chat_id": self.chat.id,
                               "text": text, "markup": reply_markup})


class FakeQuery:
    def __init__(self, h, data, user, message):
        self.id = "q"
        self._h = h
        self.data = data
        self.from_user = user
        self.message = message
        self.answers = []

    async def answer(self, text=None, show_alert=False, **_k):
        self.answers.append({"text": text, "show_alert": show_alert})
        return None

    async def edit_message_text(self, text, reply_markup=None, **_kwargs):
        self._h.outbox.append({"kind": "edit", "chat_id": self.message.chat.id,
                               "text": text, "markup": reply_markup})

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

    async def send_message(self, chat_id=None, text=None, reply_markup=None, **_kw):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id,
                               "text": text, "markup": reply_markup})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0), text=text)

    async def send_chat_action(self, *_a, **_k):
        return None

    async def send_photo(self, chat_id, *_a, **kwargs):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id,
                               "text": kwargs.get("caption") or "",
                               "markup": kwargs.get("reply_markup")})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0))

    async def edit_message_text(self, text=None, chat_id=None, message_id=None,
                                reply_markup=None, **_k):
        self._h.outbox.append({"kind": "gedit", "chat_id": chat_id,
                               "message_id": message_id, "text": text,
                               "markup": reply_markup})

    async def set_message_reaction(self, *_a, **_k):
        return None


class FakeCtx:
    def __init__(self, h):
        self.user_data = {}
        self.bot = FakeBot(h)
        self.args = []
        self.job_queue = None


async def _noop(*_a, **_k):
    return None


class Harness:
    def __init__(self, monkeypatch, tmp_path):
        self.mp = monkeypatch
        self.outbox = []
        self.ctxs = {}
        self.last_query = None
        path = os.path.join(str(tmp_path), "decide25_acceptance.db")
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setenv("BOT_DB_PATH", path)
        self.db_path = path
        db.init_db()
        from broker_clients import feat_clients
        from intake import feat_intake
        from listings import feat_listings
        from broker_clients import feat_match
        for mod in (utils, bot, feat_clients, feat_intake, feat_listings, feat_match):
            for name in ("maybe_send_hint_to_chat", "maybe_send_hint", "natural_delay"):
                if hasattr(mod, name):
                    monkeypatch.setattr(mod, name, _noop)
        utils._buffers.clear()

    def close(self):
        utils._buffers.clear()

    def broker(self, uid, pronoun="anh", tier="pro"):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, pronoun=pronoun, phone=f"09051{uid:05d}"[:10])
        db.set_tier(uid, tier)
        from core import hints as _hints
        for key in _hints.HINTS:
            db.mark_hint_seen(uid, key)
        return uid

    def listing(self, uid, status="submitted", **over):
        parsed = dict(FULL_PARSED)
        parsed.update(over)
        return db.create_listing(uid, status=status, parsed=parsed,
                                 raw_text="Cho thuê căn hộ " + "x" * 60,
                                 photo_file_ids=[f"{uid}-p1", f"{uid}-p2", f"{uid}-p3"],
                                 missing_fields=[])

    def ctx(self, uid):
        if uid not in self.ctxs:
            self.ctxs[uid] = FakeCtx(self)
        return self.ctxs[uid]

    async def _drain(self):
        for _ in range(12):
            await asyncio.sleep(0)

    def tap(self, uid, data):
        cursor = len(self.outbox)
        msg = FakeMessage(self, FakeChat(uid), FakeUser(uid))
        q = FakeQuery(self, data, FakeUser(uid), msg)
        self.last_query = q

        async def go():
            await bot.on_callback(FakeUpdate(callback_query=q), self.ctx(uid))
            await self._drain()
        asyncio.run(go())
        return self.outbox[cursor:]

    def text(self, uid, text):
        cursor = len(self.outbox)
        msg = FakeMessage(self, FakeChat(uid), FakeUser(uid), text=text)

        async def go():
            await bot.on_text(FakeUpdate(message=msg), self.ctx(uid))
            await self._drain()
        asyncio.run(go())
        return self.outbox[cursor:]

    def paste_listing(self, uid, text, photos=("hoian-p1",)):
        """The bot's paste flush: feat_intake._process_buffer (feat_intake.py:457)."""
        from intake import feat_intake
        cursor = len(self.outbox)
        buf = {"chat_id": uid, "texts": [text], "photos": list(photos)}

        async def go():
            await feat_intake._process_buffer(uid, buf, self.ctx(uid))
            await self._drain()
        asyncio.run(go())
        return self.outbox[cursor:]

    def rows(self, sql, args=()):
        with closing(sqlite3.connect(self.db_path)) as conn, conn:
            conn.row_factory = sqlite3.Row
            return [dict(r) for r in conn.execute(sql, args).fetchall()]


def to_user(entries, uid):
    return [e for e in entries if e.get("chat_id") == uid]


def buttons(entry):
    markup = (entry or {}).get("markup")
    rows = getattr(markup, "inline_keyboard", None) or []
    return [b for row in rows for b in row]


def callback_datas(entries):
    return [getattr(b, "callback_data", None) or "" for e in entries for b in buttons(e)]


def all_text(entries):
    return "\n".join(e.get("text") or "" for e in entries)
