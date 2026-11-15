"""Shared harness for the READER-EN2 acceptance tests (gate round 0, rules G1/G9).

Spec: _spec_reader_en2.md at the worktree root.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Real paths only (rule R7):
  bot client paste   = clients:new -> clients:addmode:paste -> text ->
                       clients:pasteok (feat_clients.py:771-848); the text is
                       read by parse_client_freetext (feat_clients.py:298-322:
                       parser.parse_query, then locations.guess_area) and saved
                       by db.create_client (db/clients.py:31-50 stores district,
                       ward and move_in_date from the requirements dict);
  bot requirement edit = client:editfield:<id>:requirements -> text
                       (db/client_rules.py:143-158 merge_requirements);
  bot paste fix      = clients:pastefix -> clients:fix:<field> -> text
                       (feat_clients.py:490-553, 921-990);
  bot client card    = client:<id>:0:a:a (feat_clients.py:1073);
  web                = tests/parity_helpers.web_call, a real HTTP server on
                       port 0 with the demo broker: POST /api/clients/parse ->
                       webapp/api_clients_deals.py:23 parse_text_api ->
                       parse_client_freetext; POST /api/clients, GET/PUT
                       /api/client/<id>, GET /api/client/<id>/matches,
                       GET /api/listing/<id>/clients.
Every test gets a fresh temporary SQLite file (never broker_bot.db).
All texts are written for these tests; none is copied from a real post, and
every phone number is a made-up 0905 222 xxx test number.
"""
import asyncio
import os

import bot
from core import config
import db
from parity_helpers import web_call

OWNER = 7501
TR = 1_000_000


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
    _mid = [49000]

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


class FakeQuery:
    def __init__(self, h, data, user, message):
        self.id = "q"
        self._h = h
        self.data = data
        self.from_user = user
        self.message = message

    async def answer(self, *_a, **_k):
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


class FakeCtx:
    def __init__(self, h):
        self.user_data = {}
        self.bot = FakeBot(h)
        self.args = []


async def _noop(*_a, **_k):
    return None


_REAL_SLEEP = asyncio.sleep


class Harness:
    def __init__(self, monkeypatch, tmp_path):
        self.mp = monkeypatch
        self.outbox = []
        self.ctxs = {}
        path = os.path.join(str(tmp_path), "reader_en2_acceptance.db")
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setenv("BOT_DB_PATH", path)
        self.db_path = path
        db.init_db()
        from broker_clients import feat_clients
        from core import utils
        for mod in (utils, bot, feat_clients):
            for name in ("maybe_send_hint_to_chat", "maybe_send_hint", "natural_delay"):
                if hasattr(mod, name):
                    monkeypatch.setattr(mod, name, _noop)
        db.get_or_create_broker(OWNER, f"user{OWNER}", f"User {OWNER}")
        db.update_broker(OWNER, pronoun="anh", phone="0905123456")
        db.set_tier(OWNER, "pro")
        from core import hints as _hints
        for key in _hints.HINTS:
            db.mark_hint_seen(OWNER, key)

    def ctx(self, uid):
        if uid not in self.ctxs:
            self.ctxs[uid] = FakeCtx(self)
        return self.ctxs[uid]

    async def _drain(self):
        for _ in range(12):
            await _REAL_SLEEP(0)

    def tap(self, uid, data):
        cursor = len(self.outbox)
        msg = FakeMessage(self, FakeChat(uid), FakeUser(uid))
        q = FakeQuery(self, data, FakeUser(uid), msg)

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

    @staticmethod
    def texts(sent):
        return "\n".join(m.get("text") or "" for m in sent)

    def _new_clients(self, before):
        new = [c for c in db.list_clients(OWNER, limit=1000) if c["id"] not in before]
        return db.get_client(new[0]["id"]) if new else None

    def paste_client(self, text, uid=OWNER):
        """Bot paste flow: Paste mode -> text -> Đúng rồi. Returns the saved
        client row (db/clients.py columns budget_min / budget_max), or None."""
        before = {c["id"] for c in db.list_clients(uid, limit=1000)}
        self.tap(uid, "clients:new")
        self.tap(uid, "clients:addmode:paste")
        self.text(uid, text)
        self.tap(uid, "clients:pasteok")
        return self._new_clients(before)

    def paste_then_fix_budget(self, text, budget_text, uid=OWNER):
        """Paste a client with no budget, then Sửa -> Ngân sách -> Tự gõ ->
        budget_text (feat_clients.py:519-531), then Đúng rồi. Returns
        (reply text to the typed budget, saved row or None)."""
        before = {c["id"] for c in db.list_clients(uid, limit=1000)}
        self.tap(uid, "clients:new")
        self.tap(uid, "clients:addmode:paste")
        self.text(uid, text)
        self.tap(uid, "clients:pastefix")
        self.tap(uid, "clients:fix:budget")
        self.tap(uid, "clients:fixval:budget:custom")
        reply = self.texts(self.text(uid, budget_text))
        self.tap(uid, "clients:pasteok")
        return reply, self._new_clients(before)

    def paste_confirm(self, text, uid=OWNER):
        """Bot paste up to the confirm screen ("Em bóc được như này ...",
        feat_clients.py:363-374). Returns the confirm text; saves nothing."""
        self.tap(uid, "clients:new")
        self.tap(uid, "clients:addmode:paste")
        return self.texts(self.text(uid, text))

    def paste_fix_text(self, text, field, typed, uid=OWNER):
        """Bot paste -> Có chỗ chưa đúng -> clients:fix:<field> -> typed text
        (feat_clients.py:490-553 text fix step). Returns (reply to the typed
        text, saved row after Đúng rồi or None). field "district" exists at
        0f503be; field "move_in" is the new picker entry (spec 3.4)."""
        before = {c["id"] for c in db.list_clients(uid, limit=1000)}
        self.tap(uid, "clients:new")
        self.tap(uid, "clients:addmode:paste")
        self.text(uid, text)
        self.tap(uid, "clients:pastefix")
        picker = self.tap(uid, f"clients:fix:{field}")
        replies = [self.texts(self.text(uid, t)) for t in (typed if isinstance(typed, (list, tuple)) else [typed])]
        self.tap(uid, "clients:pasteok")
        return picker, replies, self._new_clients(before)

    def fix_picker_labels(self, uid=OWNER):
        """Every button label on all pages of the paste fix picker
        (feat_clients.py:396-414, 4 per page)."""
        labels = []
        for page in range(4):
            sent = self.tap(uid, "clients:pastefix" if page == 0 else f"clients:fixpage:{page}")
            markup = sent[-1].get("markup") if sent else None
            for row in getattr(markup, "inline_keyboard", None) or []:
                labels.extend(b.text for b in row)
        return labels

    def detail_text(self, cid, uid=OWNER):
        """Bot client card (callback client:<id>:0:a:a, feat_clients.py:1073)."""
        return self.texts(self.tap(uid, f"client:{cid}:0:a:a"))

    def add_listing(self, district, ward, uid=OWNER):
        """A sendable listing of the owner in one area (same shape as
        tests/test_area_levels.py:_listing)."""
        return db.create_listing(uid, parsed={"price_vnd": 10 * TR, "bedrooms": 2,
                                              "property_type": "apartment",
                                              "district": district, "ward": ward},
                                 photo_file_ids=["p"], status="submitted")

    def edit_requirements(self, cid, text, uid=OWNER):
        self.tap(uid, f"client:editfield:{cid}:requirements")
        self.text(uid, text)
        return db.get_client(cid)

    def web_requirements(self, text, uid=OWNER):
        """POST /api/clients/parse -> fields.requirements (the dict that
        db.create_client stores: district, ward, move_in_date ...)."""
        status, body = web_call("POST", "/api/clients/parse",
                                {"kind": "client", "text": text}, uid)
        assert status == 200, body
        return (body.get("fields") or {}).get("requirements") or {}

    def web(self, method, path, body=None, uid=OWNER):
        return web_call(method, path, body, uid)

    def freeze_today(self, day):
        """Fix the Vietnam date the readers use (vntime.today, the one clock
        client_request._vn_date reads at client_request.py:71-74, db/vntime)."""
        from db import vntime
        self.mp.setattr(vntime, "today", lambda: day)


def row_area(row):
    """(district, ward) of a saved client row (db/clients.py columns)."""
    row = row or {}
    return (row.get("district") or None, row.get("ward") or None)


def req_area(req):
    req = req or {}
    return (req.get("district") or None, req.get("ward") or None)


def row_areas(row):
    """(district, ward, set of accepted_areas) of a saved row or a
    requirements dict. accepted_areas is the existing list column
    (db/core.py:107, db/clients.py:33), read by the matcher at
    db/matching.py:266-268 and 350-354."""
    row = row or {}
    return (row.get("district") or None, row.get("ward") or None,
            frozenset(a for a in (row.get("accepted_areas") or []) if a))
