"""Shared harness for the CLIENTBR-WEB acceptance tests (gate round 0, rules G1/G9).

CLIENTBR-WEB = the mini app client form lets the broker pick several bedroom
choices (Studio, 1PN, 2PN, 3PN, 4PN+), the client page and GET /api/client/<id>
show every choice, and a save goes through the same domain write as the bot
(owner 23/10; memory feedback-bot-web-parity).  Spec: _spec_clientbr_web.md
at the worktree root.

ACCEPTANCE FILE (rule R21): written by the gate.  Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Real paths only (rule R7):
  web     = the real webapp/server.py Handler on 127.0.0.1 port 0 (never
            8080), DEV_MODE on, ?demo=1&broker_id=<id>, as the mini app calls it;
  page    = the real v2 scripts run in node (cbw_page.js), talking to that
            same live server, so a tap on Lưu thay đổi writes the database;
  bot     = bot.on_callback / bot.on_text with fake Telegram objects (the real
            router, bot.py:1392 client:<id> -> feat_clients.show_client_detail;
            clients:new -> clients:addmode:paste -> text -> clients:pasteok,
            feat_clients.py:417-848; client:editfield:<id>:requirements -> text,
            feat_clients.py:1396-1400 -> db/client_rules.merge_requirements).
Fixtures only create brokers, listings and client rows through the domain
writers (db.create_client / db.create_listing), never through SQL.
Every test gets a fresh temporary SQLite file (never broker_bot.db).
"""
import asyncio
import http.client
import json
import os
import shutil
import subprocess
import sys
import threading
import uuid
from html.parser import HTMLParser
from pathlib import Path

import bot
from core import config
import db

ROOT = Path(__file__).resolve().parents[3]
V2 = ROOT / "webapp" / "static" / "v2"
NODE_PAGE = Path(__file__).resolve().parent / "cbw_page.js"

OWNER = 7501
OTHER = 7502

# The client form row label and the client page tile label, both on main:
# webapp/static/v2/pages-forms.js:403 ('Số phòng ngủ') and
# webapp/static/v2/pages-lists.js:110 ('Phòng ngủ').
FORM_GROUP = "Số phòng ngủ"
PAGE_TILE = "Phòng ngủ"
# Chip labels of the bedroom options on main (pages-forms.js:18 BEDS).
CHIP_LABELS = ["Studio", "1PN", "2PN", "3PN", "4PN+"]
EDIT_ROUTE = "/clients/:id/edit"
NEW_ROUTE = "/clients/new"
PAGE_ROUTE = "/clients/:id"
SAVE_EDIT = "Lưu thay đổi"      # pages-forms.js:485 mainText
SAVE_NEW = "Lưu khách"          # pages-forms.js:443 mainText

FULL_LISTING = {
    "price_vnd": 7_000_000, "primary_phone": "0905123456",
    "district": "Hải Châu", "bathrooms": 1, "furnishing": "full",
    "available_from": "2026-11-01", "min_lease_months": 6,
    "deposit_months": 1, "pet_policy": "allowed", "pet_friendly": True,
}


# --------------------------------------------------------------------------
# fake Telegram objects (same shapes as tests/acceptance/regen and READERFIX)
# --------------------------------------------------------------------------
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
    _mid = [39000]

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


_REAL_SLEEP = asyncio.sleep


async def _fast_sleep(*_a, **_k):
    await _REAL_SLEEP(0)


# --------------------------------------------------------------------------
# harness
# --------------------------------------------------------------------------
class Harness:
    def __init__(self, monkeypatch, tmp_path):
        self.mp = monkeypatch
        self.tmp_path = tmp_path
        self.outbox = []
        self.ctxs = {}
        path = os.path.join(str(tmp_path), "clientbr_web_acceptance.db")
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
        webapp = str(ROOT / "webapp")
        if webapp not in sys.path:
            sys.path.insert(0, webapp)
        import server
        self.server_mod = server
        monkeypatch.setattr(server, "DEV_MODE", True)
        self._srv = None
        self._thread = None
        for uid in (OWNER, OTHER):
            self.broker(uid)

    def close(self):
        if self._srv is not None:
            self._srv.shutdown()
            self._srv.server_close()
            self._thread.join(timeout=5)
            self._srv = None

    # -- people, clients, listings -------------------------------------
    def broker(self, uid, tier="pro"):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, pronoun="anh", phone="0905123456")
        db.set_tier(uid, tier)
        from core import hints as _hints
        for key in _hints.HINTS:
            db.mark_hint_seen(uid, key)
        return uid

    def client(self, uid=OWNER, name="Chị Lan", **requirements):
        """A client row written by the domain writer the bot paste uses
        (feat_clients.py:826 db.create_client(requirements=...))."""
        return db.create_client(uid, name=name, requirements=requirements)

    def studio_or_1pn_client(self, uid=OWNER, name="Chị Lan"):
        """The row the bot writes for "studio hoặc 1PN" once MATCHFIX B2 is
        merged: parse_query gives {'bedrooms': 0.0, 'accepted_bedrooms':
        ['studio', 1], 'property_type': 'studio'} (measured 23/10 on the B2 WIP
        in D:/TrueNest/TrueNestCodex53), db/clients.py:187-188 then stores
        bedrooms 1 (_bedroom_scalar_from_choices skips studio)."""
        return self.client(uid, name=name, bedrooms=0.0,
                           accepted_bedrooms=["studio", 1], property_type="studio")

    def listing(self, uid=OWNER, **parsed):
        p = dict(FULL_LISTING)
        p.update(parsed)
        return db.create_listing(uid, status="submitted",
                                 photo_file_ids=[f"cbw-photo-{uuid.uuid4().hex[:6]}"],
                                 parsed=p)

    # -- web -----------------------------------------------------------
    def _port(self):
        if self._srv is None:
            server = self.server_mod
            self._srv = server.Server(("127.0.0.1", 0), server.Handler)
            self._thread = threading.Thread(target=self._srv.serve_forever, daemon=True)
            self._thread.start()
        return self._srv.server_address[1]

    def base_url(self):
        return f"http://127.0.0.1:{self._port()}"

    def web(self, method, path, body=None, uid=OWNER):
        port = self._port()
        path += ("&" if "?" in path else "?") + f"demo=1&broker_id={uid}"
        headers = {"Content-Type": "application/json"}
        if method == "POST":
            headers["Idempotency-Key"] = uuid.uuid4().hex
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        try:
            conn.request(method, path,
                         body=None if body is None else json.dumps(body).encode(),
                         headers=headers)
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8", "replace")
        finally:
            conn.close()
        try:
            return resp.status, json.loads(raw)
        except ValueError:
            return resp.status, raw

    def get_client(self, cid, uid=OWNER):
        status, body = self.web("GET", f"/api/client/{cid}", None, uid)
        assert status == 200, (status, body)
        return body

    # -- mini app (real scripts in node) -------------------------------
    def run_page(self, route, params, steps, uid=OWNER, v2dir=None):
        if not shutil.which("node"):
            import pytest
            pytest.skip("node is not installed")
        # CBW_V2_DIR: a mutated copy of webapp/static/v2 for the front-end
        # mutations of MUTATIONS.md (M1, M2a); unset in normal runs.
        cmd = ["node", str(NODE_PAGE), self.base_url(), str(uid), route,
               json.dumps(params), json.dumps({"steps": steps, "confirm": True}),
               str(v2dir or os.environ.get("CBW_V2_DIR") or V2)]
        done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                              timeout=120, cwd=str(ROOT))
        out = (done.stdout or "").strip().splitlines()
        assert out, f"node harness printed nothing; stderr:\n{done.stderr}"
        try:
            res = json.loads(out[-1])
        except ValueError:
            raise AssertionError(f"node harness output is not JSON:\n{done.stdout}\n{done.stderr}")
        assert res.get("ok"), res.get("error")
        assert not res.get("loadErrors"), res["loadErrors"]
        return res

    def edit_form(self, cid, steps, uid=OWNER):
        return self.run_page(EDIT_ROUTE, {"id": cid}, steps, uid=uid)

    def client_page(self, cid, uid=OWNER):
        return self.run_page(PAGE_ROUTE, {"id": cid}, [], uid=uid)

    # -- bot -----------------------------------------------------------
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

    def bot_paste_client(self, uid, text):
        """Bot paste flow (feat_clients.py:437-848). Returns the new row or None."""
        before = {c["id"] for c in db.list_clients(uid, limit=1000)}
        self.tap(uid, "clients:new")
        self.tap(uid, "clients:addmode:paste")
        self.text(uid, text)
        self.tap(uid, "clients:pasteok")
        new = [c for c in db.list_clients(uid, limit=1000) if c["id"] not in before]
        return db.get_client(new[0]["id"]) if new else None

    def bot_edit_requirements(self, uid, cid, text):
        """Bot requirement edit (feat_clients.py:1396-1400)."""
        self.tap(uid, f"client:editfield:{cid}:requirements")
        self.text(uid, text)
        return db.get_client(cid)

    def bot_detail_text(self, uid, cid):
        """Bot client card (bot.py:1392 -> feat_clients.show_client_detail,
        text from feat_clients._client_detail_text)."""
        msgs = self.tap(uid, f"client:{cid}")
        texts = [m["text"] for m in msgs if m.get("text")]
        assert texts, ("bot sent no client card", msgs)
        return texts[-1]


# --------------------------------------------------------------------------
# reading rendered HTML
# --------------------------------------------------------------------------
class _GroupParser(HTMLParser):
    """Collect the buttons under the element whose aria-label is `label`:
    [(text, aria-pressed)] in page order."""

    def __init__(self, label):
        super().__init__(convert_charrefs=True)
        self.label = label
        self.stack = []          # (tag, inside_group)
        self.buttons = []
        self._btn = None
        self.groups = 0

    VOID = {"input", "br", "img", "meta", "hr", "source", "link", "area", "col", "wbr"}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        inside = bool(self.stack and self.stack[-1][1])
        if a.get("aria-label") == self.label and tag != "button":
            inside = True
            self.groups += 1
        if tag == "button" and inside:
            self._btn = {"text": "", "pressed": a.get("aria-pressed"),
                         "value": a.get("data-v")}
        if tag not in self.VOID:
            self.stack.append((tag, inside))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag == "button" and self._btn is not None:
            self._btn["text"] = self._btn["text"].strip()
            self.buttons.append(self._btn)
            self._btn = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self._btn is not None:
            self._btn["text"] += data


def chip_group(html, label=FORM_GROUP):
    """{chip text: pressed bool} for the bedroom chip group of the client form."""
    p = _GroupParser(label)
    p.feed(html)
    assert p.groups == 1, f"expected exactly one {label!r} group, found {p.groups}"
    return {b["text"]: b["pressed"] == "true" for b in p.buttons}


def tile_value(html, label=PAGE_TILE):
    """Value printed under a spec tile (ui2.js:492-495: <span>label</span><b>value</b>)."""
    import re
    found = re.findall(r"<span>" + re.escape(label) + r"</span><b>([^<]*)</b>", html)
    return found


def last_request(res, method, url_part):
    hits = [r for r in res["requests"] if r["method"] == method and url_part in r["url"]]
    return hits[-1] if hits else None


def bedroom_columns(row):
    """The three stored columns a bedroom need lives in (db/core.py:106,
    db/clients.py:37-46): the choice list, the legacy single number and the
    property type."""
    row = row or {}
    return {"accepted_bedrooms": row.get("accepted_bedrooms"),
            "bedrooms": row.get("bedrooms"),
            "property_type": row.get("property_type") or None}
