"""SMALLFIX2 item 2: a button of a request posted by another broker answers "not_owner", not "expired".

Run: python -m pytest tests/test_smallfix2_not_owner_refusal.py -q --timeout=120
"""
import asyncio

import pytest

import db
from core import config
from broker_clients import feat_match
from db.match import create_match_request, get_match_request

# db/match.py _REFUSAL_TEMPLATES (not_owner / expired)
NOT_OWNER = "Nút này thuộc yêu cầu của môi giới khác ạ."
EXPIRED = "Yêu cầu này đã hết hạn rồi ạ."


class Q:
    def __init__(self, data, uid):
        self.data, self.from_user = data, type("U", (), {"id": uid, "username": f"b{uid}"})()
        self.edited = []

    async def answer(self, *a, **k):
        pass

    async def edit_message_text(self, text, **k):
        self.edited.append(text)


class Ctx:
    def __init__(self):
        self.user_data = {}
        self.bot = self

    async def send_message(self, *a, **k):
        pass

    async def edit_message_text(self, *a, **k):
        pass


@pytest.fixture
def world(tmp_path, monkeypatch):
    path = str(tmp_path / "sf2.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    for uid in (4001, 4002):
        db.get_or_create_broker(uid, f"b{uid}", f"B{uid}")
    cid = db.create_client(4001, name="Lan", requirements={"bedrooms": 2})
    return create_match_request(4001, cid, "2PN")


def _tap(handler, data, uid):
    q = Q(data, uid)
    asyncio.run(handler(type("U", (), {"callback_query": q})(), Ctx()))
    return q.edited


@pytest.mark.parametrize("handler,prefix", [
    (feat_match.match_request_close, "mreq:close:"),
    (feat_match.match_request_close_confirm, "mreq:closeyes:"),
    (feat_match.match_responses_view, "mresp:view:"),
])
def test_other_broker_gets_not_owner_and_nothing_changes(world, handler, prefix):
    rid = world
    before = get_match_request(rid)
    assert _tap(handler, prefix + rid, 4002) == [NOT_OWNER]
    after = get_match_request(rid)
    assert after["status"] == before["status"] and after["status"] != "closed"


def test_relay_from_a_broker_who_never_answered_gets_not_owner(world):
    rid = world
    assert _tap(feat_match.match_relay_prompt, f"mresp:msg:{rid}:4002", 4001) == [NOT_OWNER]
    assert _tap(feat_match.match_relay_prompt, f"mresp:back:{rid}:4001", 4002) == [NOT_OWNER]


def test_missing_request_keeps_the_expired_text(world):
    assert _tap(feat_match.match_request_close, "mreq:close:mr:nope", 4002) == [EXPIRED]
    assert _tap(feat_match.match_responses_view, "mresp:view:mr:nope", 4002) == [EXPIRED]


def test_owner_still_closes_own_request(world):
    rid = world
    _tap(feat_match.match_request_close_confirm, "mreq:closeyes:" + rid, 4001)
    assert get_match_request(rid)["status"] == "closed"
