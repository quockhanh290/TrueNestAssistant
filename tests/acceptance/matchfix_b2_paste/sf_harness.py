"""Shared harness for the SMALLFIX acceptance tests (gate round 0, rule G1/G9).

Spec: _spec_smallfix.md at the worktree root.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Real paths only (rule R7):
  bot  = bot.on_callback / bot.on_text with fake Telegram objects,
  web  = tests/parity_helpers.web_call (a real HTTP server on port 0, demo
         broker),
  js   = the real webapp/static/v2/forms.js run in node.
Every test gets a fresh temporary SQLite file (never broker_bot.db).
"""
import asyncio
import json
import os
import subprocess
from pathlib import Path

import bot
from core import config
import db
from parity_helpers import web_call

ROOT = Path(__file__).resolve().parents[3]
FORMS_JS = ROOT / "webapp" / "static" / "v2" / "forms.js"

OWNER = 7301
OTHER = 7302

FULL_PARSED = {
    "price_vnd": 12_000_000, "primary_phone": "0905123456",
    "district": "Sơn Trà", "bedrooms": 2, "bathrooms": 1,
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
    _mid = [19000]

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

    async def send_photo(self, chat_id, *_a, **kwargs):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id,
                               "text": kwargs.get("caption") or "",
                               "markup": kwargs.get("reply_markup")})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0))


class FakeCtx:
    def __init__(self, h):
        self.user_data = {}
        self.bot = FakeBot(h)
        self.args = []


async def _noop(*_a, **_k):
    return None


class Harness:
    def __init__(self, monkeypatch, tmp_path):
        self.mp = monkeypatch
        self.outbox = []
        self.ctxs = {}
        path = os.path.join(str(tmp_path), "smallfix_acceptance.db")
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setenv("BOT_DB_PATH", path)
        self.db_path = path
        db.init_db()
        from broker_clients import feat_clients
        from intake import feat_intake
        from listings import feat_listings
        from core import utils
        for mod in (utils, bot, feat_clients, feat_intake, feat_listings):
            for name in ("maybe_send_hint_to_chat", "maybe_send_hint", "natural_delay"):
                if hasattr(mod, name):
                    monkeypatch.setattr(mod, name, _noop)
        for uid in (OWNER, OTHER):
            self.broker(uid)

    def broker(self, uid, tier="pro"):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, pronoun="anh", phone="0905123456")
        db.set_tier(uid, tier)
        from core import hints as _hints
        for key in _hints.HINTS:
            db.mark_hint_seen(uid, key)
        return uid

    def listing(self, uid=OWNER, status="submitted", drop=(), **over):
        parsed = dict(FULL_PARSED)
        parsed.update(over)
        for key in drop:
            parsed.pop(key, None)
        return db.create_listing(uid, status=status, parsed=parsed,
                                 raw_text="Cho thuê căn hộ " + "x" * 60,
                                 photo_file_ids=["p1", "p2", "p3"],
                                 missing_fields=list(drop))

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
    def texts(entries):
        return "\n".join(e.get("text") or "" for e in entries)

    def paste_client(self, uid, text):
        """Bot paste flow: Paste mode -> text -> Đúng rồi (feat_clients.py:437-848).
        Returns the saved client row, or None if nothing was saved."""
        before = {c["id"] for c in db.list_clients(uid, limit=1000)}
        self.tap(uid, "clients:new")
        self.tap(uid, "clients:addmode:paste")
        self.text(uid, text)
        self.tap(uid, "clients:pasteok")
        new = [c for c in db.list_clients(uid, limit=1000) if c["id"] not in before]
        return db.get_client(new[0]["id"]) if new else None

    @staticmethod
    def web(method, path, body=None, uid=OWNER):
        return web_call(method, path, body, uid)


JS_DRIVER = r'''
const vm = require('vm'), fs = require('fs');
const cases = JSON.parse(process.argv[2]);
const window = {TrueNestUI: {ICON: {}, esc: String}, TrueNestAPI: {}, TrueNestApp: {}, TrueNestPlatform: {}};
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), {window});
const F = window.TrueNestForms;
const out = {};
cases.forEach(function (raw) {
  // What the price box shows after the input event (forms.js:415 calls
  // moneyFormatInput on every input of a money field), then what the page
  // sends (pages-forms.js:47 money(v) = F.moneyParse(v).value).
  const input = {value: raw, selectionStart: raw.length,
                 setSelectionRange(a) { this.selectionStart = a; }};
  F.moneyFormatInput(input);
  const sent = F.moneyParse(input.value).value;
  out[raw] = {shown: input.value, sent: sent, sent_raw_paste: F.moneyParse(raw).value};
});
console.log(JSON.stringify(out));
'''


def js_money(cases):
    """Run the real forms.js money box on each typed or pasted string."""
    res = subprocess.run(["node", "-e", JS_DRIVER, str(FORMS_JS), json.dumps(cases)],
                         capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout.strip().splitlines()[-1])
