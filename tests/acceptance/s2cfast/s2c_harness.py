"""ACCEPTANCE FILE (rule R21): written by the gate (S2CFAST round 0, Opus).
Codex/Sonnet must not edit, rename, skip or xfail anything in this folder;
make the tests pass in product code. Spec: .coord/s2cfast/spec.md.

Real paths only (rule R7):
  * bot: bot.on_callback with fake Telegram objects and one persistent
    ctx.user_data per broker, like a real chat;
  * web: the real webapp/server.py HTTP server on 127.0.0.1, ephemeral port,
    demo auth (server.DEV_MODE patched, as the SENDLINK harness does).
Every test runs on a fresh temporary SQLite file (never broker_bot.db).

The fake callback query behaves like Telegram (spec 1.1): each tap has its
own query id; answering the same id a second time raises
telegram.error.BadRequest ("Query is too old ... or query id is invalid").
`strict=False` keeps counting but never raises: only the guards that must be
green on main use it (they test behaviour, not the answer count).
An exception escaping bot.on_callback is caught and stored in h.errors (in
production it would go to bot.on_error and the broker sees the error reply).
"""
import asyncio
import http.client
import json
import os
import re
import sys
import threading
import time
import uuid
from unittest.mock import patch

from telegram.error import BadRequest

import bot
from core import config
import db
from db import share as share_db

HTTPS_BASE = "https://share.example.test"
OWNER_PHONE = "0911222333"
BROKER_PHONE = "0905123456"
# feat_sendclient.py:486 footer of the composed message ("Tin nhắn đã soạn xong (<label>)")
COMPOSED = "Tin nhắn đã soạn xong"
# feat_sendclient.py:422-423 / :441-442 picker heading
PICKER = "Chọn ngôn ngữ tin nhắn"
TOO_OLD = "Query is too old and response timeout expired or query id is invalid"
_TOKEN_RE = re.compile(re.escape(HTTPS_BASE) + r"/s/([A-Za-z0-9_-]{6,})")
_REAL_TIME = time.time


class FakeUser:
    def __init__(self, uid):
        self.id = uid
        self.username = f"user{uid}"
        self.full_name = f"User {uid}"
        self.first_name = "Test"
        self.language_code = "vi"


class FakeChat:
    def __init__(self, chat_id):
        self.id = chat_id
        self.title = None
        self.username = None
        self.type = "private"

    async def send_action(self, *_a, **_k):
        return None


class FakeMessage:
    _mid = [52000]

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
        self.forward_origin = None
        self.date = None

    @property
    def chat_id(self):
        return self.chat.id

    async def reply_text(self, text, reply_markup=None, **kwargs):
        self._h.outbox.append({"kind": "reply", "chat_id": self.chat.id, "text": text,
                               "markup": reply_markup, "qid": None})
        return FakeMessage(self._h, self.chat, FakeUser(0), text=text)

    async def delete(self):
        return None


class FakeQuery:
    _seq = [0]

    def __init__(self, h, data, user, message):
        FakeQuery._seq[0] += 1
        self.id = f"cbq{FakeQuery._seq[0]}"
        self._h = h
        self.data = data
        self.from_user = user
        self.message = message

    async def answer(self, text=None, show_alert=False, **_k):
        h = self._h
        rec = {"qid": self.id, "data": self.data, "text": text,
               "show_alert": bool(show_alert), "t0": time.perf_counter(), "t1": None}
        h.answers.append(rec)
        n = sum(1 for a in h.answers if a["qid"] == self.id)
        if h.first_answer_error and n == 1:
            rec["t1"] = time.perf_counter()
            raise BadRequest(TOO_OLD)
        if h.strict and n > 1:
            rec["t1"] = time.perf_counter()
            raise BadRequest(TOO_OLD)
        if h.answer_delay:
            await asyncio.sleep(h.answer_delay)
        rec["t1"] = time.perf_counter()
        return True

    async def edit_message_text(self, text, reply_markup=None, **kwargs):
        h = self._h
        h.outbox.append({"kind": "edit", "chat_id": self.message.chat.id, "text": text,
                         "markup": reply_markup, "qid": self.id,
                         "t0": time.perf_counter()})
        if h.edit_delay:
            await asyncio.sleep(h.edit_delay)
        return True

    async def edit_message_reply_markup(self, reply_markup=None, **_k):
        return True


class FakeUpdate:
    def __init__(self, callback_query):
        self.message = None
        self.callback_query = callback_query
        self.update_id = None

    @property
    def effective_user(self):
        return self.callback_query.from_user

    @property
    def effective_chat(self):
        return self.callback_query.message.chat

    @property
    def effective_message(self):
        return self.callback_query.message


class FakeBot:
    def __init__(self, h):
        self._h = h

    async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id, "text": text,
                               "markup": reply_markup, "qid": None})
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


class Harness:
    def __init__(self, monkeypatch, tmp_path, strict=True):
        self.mp = monkeypatch
        self.strict = strict
        self.first_answer_error = False
        self.answer_delay = 0.0
        self.edit_delay = 0.0
        self.outbox, self.answers, self.errors = [], [], []
        self.ctxs = {}
        path = os.path.join(str(tmp_path), "s2cfast_acceptance.db")
        assert os.path.basename(path).lower() != "broker_bot.db"
        monkeypatch.setattr(config, "DB_PATH", path)
        self.db_path = path
        db.init_db()
        from core import utils
        from broker_clients import feat_clients
        from broker_clients import feat_sendclient
        for mod in (utils, bot, feat_clients, feat_sendclient):
            for name in ("maybe_send_hint_to_chat", "maybe_send_hint"):
                if hasattr(mod, name):
                    monkeypatch.setattr(mod, name, _noop)
        monkeypatch.delenv("WEBAPP_DEV", raising=False)
        monkeypatch.setattr(config, "WEBAPP_URL", HTTPS_BASE)
        monkeypatch.setenv("WEBAPP_URL", HTTPS_BASE)

    # -- data ---------------------------------------------------------------
    def broker(self, uid):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, tier="pro", pronoun="chị")
        db.set_broker_phone(uid, BROKER_PHONE)
        from core import hints as _hints
        for key in _hints.HINTS:
            db.mark_hint_seen(uid, key)
        return uid

    def listings(self, uid, n, tag="SC"):
        out = []
        for i in range(n):
            out.append(db.create_listing(
                uid, status="submitted", photo_file_ids=[f"ph-{tag}-{uid}-{i}"],
                raw_text=f"Cho thue can ho toa {tag}TOA{i}, lien he {OWNER_PHONE}",
                parsed={"district": "Sơn Trà", "bedrooms": 2.0,
                        "price_vnd": 9_000_000.0 + i * 500_000,
                        "building_name": f"{tag}TOA{i}", "area_m2": 60.0,
                        "furnishing": "full", "primary_phone": OWNER_PHONE},
                missing_fields=[]))
        return out

    def client(self, uid, language=None, name="Lan"):
        return db.create_client(
            uid, name=name, phone="0901111111", status="new",
            requirements_raw="2PN Sơn Trà dưới 15tr",
            requirements={"bedrooms": 2.0, "district": "Sơn Trà",
                          "max_price": 15_000_000.0},
            language=language)

    def client_row(self, cid):
        return db.get_client(cid) or {}

    def pages(self, uid):
        return db.list_share_pages(uid)

    # -- bot ----------------------------------------------------------------
    def ctx(self, uid):
        if uid not in self.ctxs:
            self.ctxs[uid] = FakeCtx(self)
        return self.ctxs[uid]

    def tap(self, uid, data):
        """One button tap through bot.on_callback. Returns (cursor, qid)."""
        msg = FakeMessage(self, FakeChat(uid), FakeUser(uid))
        q = FakeQuery(self, data, FakeUser(uid), msg)
        cursor = len(self.outbox)
        try:
            asyncio.run(bot.on_callback(FakeUpdate(q), self.ctx(uid)))
        except Exception as exc:  # production: bot.on_error
            self.errors.append((data, q.id, repr(exc)))
        return cursor, q.id

    def answers_of(self, qid):
        return [a for a in self.answers if a["qid"] == qid]

    def edits_of(self, qid):
        return [m for m in self.outbox if m.get("qid") == qid and m["kind"] == "edit"]

    def to(self, uid, since=0):
        return [m for m in self.outbox[since:] if m["chat_id"] == uid]

    @staticmethod
    def buttons(entry):
        rows = getattr(entry.get("markup"), "inline_keyboard", None) or []
        return [b for row in rows for b in row]

    def last_markup_buttons(self, uid, since=0):
        for m in reversed(self.to(uid, since)):
            if m.get("markup") is not None:
                return self.buttons(m)
        return []

    def composed(self, uid, since=0):
        """Text of the newest composed-message screen since cursor, or None."""
        for m in reversed(self.to(uid, since)):
            if COMPOSED in (m.get("text") or ""):
                return m["text"]
        return None

    def picker_shown(self, uid, since=0):
        return any(PICKER in (m.get("text") or "") for m in self.to(uid, since))

    def pick(self, uid, cid, lids):
        """start -> toggle each listing. Returns the cursor before start."""
        cur, _ = self.tap(uid, f"send2client:start:{cid}")
        for lid in lids:
            self.tap(uid, f"send2client:toggle:{lid}")
        return cur

    def compose_any(self, uid, cid, lids, picker_lang="vi"):
        """Flow-agnostic: pick, tap Xong; if a language picker shows (main),
        tap picker_lang. Returns the composed text or None."""
        self.pick(uid, cid, lids)
        cur, _ = self.tap(uid, "send2client:done")
        if self.composed(uid, cur) is None and self.picker_shown(uid, cur):
            cur, _ = self.tap(uid, f"send2client:lang:{picker_lang}")
        return self.composed(uid, cur)

    def token(self, text):
        m = _TOKEN_RE.search(text or "")
        return m.group(1) if m else None

    def page_lang(self, token):
        return (share_db.get_share_page_any(token) or {}).get("lang") if token else None

    # -- web ----------------------------------------------------------------
    def web(self, method, path, body, broker):
        root = os.path.dirname(os.path.dirname(os.path.dirname(
            os.path.dirname(os.path.abspath(__file__)))))
        webapp = os.path.join(root, "webapp")
        if webapp not in sys.path:
            sys.path.insert(0, webapp)
        import server
        with patch.object(server, "DEV_MODE", True):
            srv = server.Server(("127.0.0.1", 0), server.Handler)
            thread = threading.Thread(target=srv.serve_forever, daemon=True)
            thread.start()
            try:
                path += ("&" if "?" in path else "?") + f"demo=1&broker_id={broker}"
                data = None if body is None else json.dumps(body).encode()
                conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1],
                                                  timeout=15)
                try:
                    headers = {"Content-Type": "application/json"}
                    if method == "POST":
                        headers["Idempotency-Key"] = uuid.uuid4().hex
                    conn.request(method, path, body=data, headers=headers)
                    resp = conn.getresponse()
                    raw = resp.read().decode("utf-8", "replace")
                finally:
                    conn.close()
            finally:
                srv.shutdown()
                srv.server_close()
                thread.join(timeout=5)
        try:
            return resp.status, json.loads(raw)
        except ValueError:
            return resp.status, raw

    def web_preview_lang(self, uid, cid, lids):
        """Mini app review screen first load: pages-more.js:130 starts with
        lang = null, :156 POST /api/send/preview -> 'lang' (server default)."""
        status, body = self.web("POST", "/api/send/preview",
                                {"listing_ids": list(lids), "client_id": cid,
                                 "lang": None, "template": "greet"}, uid)
        assert status == 200, body
        return body.get("lang")
