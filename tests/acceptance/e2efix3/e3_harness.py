"""Shared harness for the E2EFIX3 acceptance tests (gate round 0).

Spec: _spec_e2efix3.md at the repo root.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Real paths only (rule R7): every tap goes through bot.on_callback and every
typed message through bot.on_text, with fake Telegram objects. Every test
gets a fresh temporary SQLite file (BOT_DB_PATH, never broker_bot.db).

The fake CallbackQuery records each answer() call, so a test can tell a
button that was acknowledged from a button that keeps spinning (E2E Z4).
"""
import asyncio
import os
import re

import bot
from core import config
import db
from core import utils

OWNER = 7401

FULL_PARSED = {
    "price_vnd": 12_000_000, "primary_phone": "0905123456",
    "district": "Sơn Trà", "bedrooms": 2, "bathrooms": 1, "area_m2": 60.0,
    "property_type": "apartment", "furnishing": "full",
    "available_from": "2026-11-01", "min_lease_months": 6,
    "deposit_months": 1, "pet_policy": "allowed", "pet_friendly": True,
}

# The post the E2E check Z10 pastes (D:\TrueNest\TrueNestE2E\scripts\e2e\
# scenarios\z.py:483). The phone number is a made-up test number.
LONG_POST = ("Cho thuê căn hộ 2PN Hải Châu full nội thất, giá 15tr/tháng, 60m2, gần cầu Rồng. "
             "Liên hệ chính chủ 0907654321. Hợp đồng 12 tháng, cọc 1 tháng.")

RAW_LEAK = re.compile(r"Traceback|Exception|KeyError|None|\{'|\"error\"")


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
    _mid = [29000]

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

    async def edit_message_text(self, *_a, **_k):
        return None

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
        path = os.path.join(str(tmp_path), "e2efix3_acceptance.db")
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
        self.broker(OWNER)

    def close(self):
        utils._buffers.clear()

    def broker(self, uid, pronoun="anh", tier="pro"):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, pronoun=pronoun, phone="0905123456")
        db.set_tier(uid, tier)
        from core import hints as _hints
        for key in _hints.HINTS:
            db.mark_hint_seen(uid, key)
        return uid

    def listing(self, uid=OWNER, status="submitted", **over):
        parsed = dict(FULL_PARSED)
        parsed.update(over)
        return db.create_listing(uid, status=status, parsed=parsed,
                                 raw_text="Cho thuê căn hộ " + "x" * 60,
                                 photo_file_ids=["p1", "p2", "p3"],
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

    def open_price_edit(self, lid, uid=OWNER):
        """The real bot edit entry: the 'Giá' button of the edit picker."""
        self.tap(uid, f"editfield:{lid}:price_vnd:0:s:a")
        editing = self.ctx(uid).user_data.get("editing") or {}
        assert editing.get("field") == "price_vnd", ("setup: price edit step not open", editing)

    def open_field_edit(self, lid, field, uid=OWNER):
        self.tap(uid, f"editfield:{lid}:{field}:0:s:a")
        editing = self.ctx(uid).user_data.get("editing") or {}
        assert editing.get("field") == field, ("setup: edit step not open", field, editing)


def to_user(entries, uid=OWNER):
    return [e for e in entries if e.get("chat_id") == uid]


def buttons(entry):
    markup = (entry or {}).get("markup")
    rows = getattr(markup, "inline_keyboard", None) or []
    return [b for row in rows for b in row]


def callback_datas(entry):
    return [getattr(b, "callback_data", None) for b in buttons(entry)]


def lines(text):
    return [ln for ln in (text or "").splitlines() if ln.strip()]


def stored(lid):
    return db.get_listing(lid)["parsed"]


def count_listings(uid=OWNER):
    from contextlib import closing
    from db.core import connect
    with closing(connect()) as conn:
        return conn.execute("SELECT COUNT(*) FROM tg_listings WHERE broker_id=?", (uid,)).fetchone()[0]


def paste_reached_new_listing_flow(uid, text, before_count):
    """True when the pasted post went to the new-listing intake: it sits in
    the bot's collection buffer (utils._buffers, bot.py:800-821) or a new
    listing row was already made from it."""
    buf = utils._buffers.get(uid) or {}
    in_buffer = any(text.strip() in (t or "") for t in buf.get("texts", []))
    return in_buffer or count_listings(uid) > before_count
