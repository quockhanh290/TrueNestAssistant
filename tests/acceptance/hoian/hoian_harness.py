"""HOIAN acceptance harness (gate round 0, 23/10/2026, base f01dfb2).

Written by the gate. Codex must not edit this file (R21).

Real paths only (R7):
- bot: bot.on_callback / bot.on_text with the test_flows Telegram mocks, one
  shared context across the steps so the paste session lives in user_data as
  in production;
- web: the real HTTP server through parity_helpers.web_call.

The only wrapper is a spy around db.create_client that records a FieldError
and re-raises it unchanged; it never replaces the function (R7).
Synthetic client texts only, no corpus text.
"""
import asyncio
import unicodedata

import pytest

import bot
from core import config
import db
from parity_helpers import web_call
from test_flows import (MockCallbackQuery, MockChat, MockContext, MockMessage,
                        MockUpdate, MockUser)

AREA_FIELDS = ("district", "ward")
UID = 5023001
PHONE = "0905123456"


@pytest.fixture
def fresh_db(tmp_path, monkeypatch):
    """A new temp database per test; never the real broker_bot.db."""
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "hoian.db"))
    db.init_db()
    db.get_or_create_broker(UID, "hoian", "Hoi An Gate")
    return UID


def client_text(place):
    return f"Chị Lan {PHONE} cần thuê 2PN ở {place} dưới 10tr"


def fold(text):
    text = unicodedata.normalize("NFD", text or "")
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return text.replace("đ", "d").replace("Đ", "D").lower()


class BotSession:
    """One broker talking to the real bot router with a persistent context."""

    def __init__(self, uid):
        self.uid = uid
        self.outbox = []
        self.ctx = MockContext(self.outbox)
        self.user = MockUser(uid)
        self.chat = MockChat(uid)

    def text(self, text):
        msg = MockMessage(self.outbox, self.chat, self.user, text=text)
        asyncio.run(bot.on_text(MockUpdate(message=msg), self.ctx))
        return self.outbox[-1]["text"] if self.outbox else ""

    def tap(self, data):
        msg = MockMessage(self.outbox, self.chat, self.user, text="(bot message)")
        q = MockCallbackQuery(self.outbox, data, self.user, msg)
        asyncio.run(bot.on_callback(MockUpdate(callback_query=q), self.ctx))
        return self.outbox[-1]["text"] if self.outbox else ""


def spy_create_client(monkeypatch):
    """Record area FieldErrors raised by the shared create path; re-raise them."""
    errors = []
    real = db.create_client

    def spy(*args, **kwargs):
        try:
            return real(*args, **kwargs)
        except db.FieldError as exc:
            errors.append((exc.field, exc.reason, [dict(f) if isinstance(f, dict) else f
                                                   for f in (exc.fields or [])]))
            raise
    monkeypatch.setattr(db, "create_client", spy)
    return errors


def area_errors(errors):
    out = []
    for field, reason, fields in errors:
        names = {field}
        for f in fields:
            if isinstance(f, dict) and f.get("field"):
                names.add(f["field"])
        if names & set(AREA_FIELDS):
            out.append((field, reason))
    return out


def bot_paste(uid, text, monkeypatch):
    """Paste a client on the bot and tap the confirm button.

    Returns (confirm_screen_text, reply_after_confirm, area_errors, rows).
    feat_clients.py:437-453 starts paste mode, :541-549 parses and shows the
    confirm screen (_paste_confirm_text :363-377), :798-847 saves on pasteok.
    """
    errors = spy_create_client(monkeypatch)
    s = BotSession(uid)
    s.tap("clients:addmode:paste")
    confirm = s.text(text)
    reply = s.tap("clients:pasteok")
    rows = db.list_clients(uid, limit=50)
    return confirm, reply, area_errors(errors), rows


def web_parse_then_create(uid, text, name="Lan"):
    """The mini app reading path: parse route, then create with what it read.

    webapp/server.py:349-350 POST /api/clients/parse -> parse_text_api
    (webapp/api_clients_deals.py:34-37) returns fields = parse_client_freetext.
    webapp/server.py:347-348 POST /api/clients -> create_client_api (:210-291),
    which accepts district and ward (:230-256).
    """
    status, body = web_call("POST", "/api/clients/parse", {"text": text}, uid)
    assert status == 200, body
    req = (body.get("fields") or {}).get("requirements") or {}
    payload = {"name": name}
    for key in AREA_FIELDS:
        if req.get(key):
            payload[key] = req[key]
    status, created = web_call("POST", "/api/clients", payload, uid)
    return req, status, created
