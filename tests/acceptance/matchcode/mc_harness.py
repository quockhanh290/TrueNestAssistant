"""MATCHCODE acceptance harness (round 0, Opus, base main 7328549).

Written by the gate. The coder must not edit this file (R21).

Real paths only (R7):
- ranking: db.matching.client_matches / listing_clients / responder_candidates,
  the one shared rule the bot (feat_clients._match_hits_content,
  feat_clients.py:1753) and the mini app (GET /api/client/{id}/matches,
  webapp/server.py:480) both call;
- bot: bot.on_callback / bot.on_text with the test_flows Telegram mocks;
- web: the real HTTP server through parity_helpers.web_call.

Tie-break facts used to make "red on main" deterministic
(db/matching.py:_compare_rank_items): equal raw_score -> keyword hits ->
age_days -> MORE photos first -> id.  Listing ids are random
(db/listings.py:111 uuid), so every ranking fixture gives the listing that
should win AFTER the change FEWER photos (all >= 3, so the +10 photo points
and the completeness 'photos' check are identical): on main it loses the
tie-break, after the change only the soft points can lift it.
"""
import asyncio
import datetime as dt

import pytest

import bot
from core import config
import db
import db.matching as matching
from parity_helpers import web_call
from test_flows import (MockCallbackQuery, MockChat, MockContext, MockMessage,
                        MockUpdate, MockUser)

UID = 5091101
PHONE = "0905123456"
BASE = {"price_vnd": 10_000_000, "bedrooms": 2, "district": "Sơn Trà",
        "property_type": "apartment"}


@pytest.fixture
def fresh_db(tmp_path, monkeypatch):
    """A new temp database per test; never the real broker_bot.db."""
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "matchcode.db"))
    db.init_db()
    db.get_or_create_broker(UID, "matchcode", "Matchcode Gate")
    db.update_broker(UID, pronoun="chị")
    db.set_tier(UID, "pro")
    return UID


def vn_today():
    from db import vntime
    return vntime.today()


def iso(days):
    return (vn_today() + dt.timedelta(days=days)).isoformat()


def listing(uid=UID, photos=3, status="submitted", **parsed):
    """One sendable listing; ``photos`` only steers the main tie-break."""
    fields = dict(BASE)
    fields.update(parsed)
    return db.create_listing(uid, status=status,
                             photo_file_ids=[f"p{i}" for i in range(photos)],
                             parsed=fields)


def client(uid=UID, **req):
    """A broker client through the shared create path (db.create_client)."""
    r = {"max_price": 15_000_000, "bedrooms": 2, "district": "Sơn Trà"}
    r.update(req)
    return db.create_client(uid, name="Lan", phone="", requirements_raw="",
                            requirements=r, status="new")


def ranked_ids(cid, uid=UID, **kw):
    c = db.get_client(cid, broker_id=uid)
    return [item["listing"]["id"] for item in
            matching.client_matches(uid, c, limit=None, **kw)["items"]]


def ranked_items(cid, uid=UID):
    c = db.get_client(cid, broker_id=uid)
    return matching.client_matches(uid, c, limit=None)["items"]


def web_match_ids(cid, uid=UID):
    status, body = web_call("GET", f"/api/client/{cid}/matches", None, uid)
    assert status == 200, body
    return [item["id"] for item in body["items"]], body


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


def bot_paste(uid, text):
    """Bot paste flow (feat_clients.py paste mode -> clients:pasteok).

    Returns the newest stored client row (decoded by db.get_client)."""
    s = BotSession(uid)
    s.tap("clients:addmode:paste")
    s.text(text)
    s.tap("clients:pasteok")
    rows = db.list_clients(uid, limit=50)
    assert rows, s.outbox[-3:]
    return db.get_client(rows[0]["id"], broker_id=uid)


def web_parse(uid, text):
    """Mini app paste box: POST /api/clients/parse (webapp/server.py:478)."""
    db.get_or_create_broker(uid, "mc%d" % uid, "Matchcode Web")
    status, body = web_call("POST", "/api/clients/parse", {"text": text}, uid)
    assert status == 200, body
    return (body.get("fields") or {}).get("requirements") or {}


WANT_KEYS = ("want_amenities", "want_views", "want_lease_type",
             "needs_foreigner_ok", "needs_ev")


def wants_of(mapping):
    """The five new requirement fields, normalised for comparison."""
    m = mapping or {}
    return {
        "want_amenities": sorted(m.get("want_amenities") or []),
        "want_views": sorted(m.get("want_views") or []),
        "want_lease_type": m.get("want_lease_type") or None,
        "needs_foreigner_ok": bool(m.get("needs_foreigner_ok")),
        "needs_ev": bool(m.get("needs_ev")),
    }


def fold(text):
    import unicodedata
    text = unicodedata.normalize("NFD", str(text or "").lower())
    return "".join(c for c in text if unicodedata.category(c) != "Mn").replace("đ", "d")
