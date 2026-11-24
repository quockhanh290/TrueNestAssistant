"""X6CLOSE acceptance (owner decision 29/10, sim X6): once a request is closed, the
group message no longer invites replies; an open request still does."""
import asyncio

import pytest

from core import config
import db
from broker_clients import feat_match
from db.match import create_match_request

INVITE = "reply tin này"


class Q:
    def __init__(self, data, uid):
        self.data = data
        self.from_user = type("U", (), {"id": uid, "username": f"b{uid}"})()
    async def answer(self, *a, **k): pass
    async def edit_message_text(self, *a, **k): pass


class Ctx:
    def __init__(self):
        self.user_data, self.sent, self.bot = {}, [], self
    async def send_message(self, *a, **k): self.sent.append(("send", k))
    async def edit_message_text(self, *a, **k): self.sent.append(("edit", k))


@pytest.fixture
def req(tmp_path, monkeypatch):
    path = str(tmp_path / "x6.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    monkeypatch.setattr(config, "BROKER_GROUP_ID", 987654)
    db.get_or_create_broker(3001, "b3001", "B3001")
    cid = db.create_client(3001, name="Lan", requirements={"bedrooms": 2})
    rid = create_match_request(3001, cid, "2PN Hải Châu dưới 12tr")
    db.update_match_request(rid, group_message_id=77, path=path)
    return rid


def _group(ctx):
    return [k.get("text", "") for _, k in ctx.sent if k.get("chat_id") == 987654]


def test_owner_close_drops_the_invitation(req):
    ctx = Ctx()
    # UX-BROKER-REST item 22 (24/11): the close runs on the confirm step mreq:closeyes
    asyncio.run(feat_match.match_request_close_confirm(
        type("U", (), {"callback_query": Q(f"mreq:closeyes:{req}", 3001)})(), ctx))
    texts = _group(ctx)
    assert texts, "chủ đóng phải sửa tin nhóm"
    for t in texts:
        assert "ĐÃ ĐÓNG" in t and "2PN" in t and "b3001" in t
        assert INVITE not in t


def test_open_broadcast_keeps_the_invitation():
    assert INVITE in feat_match._broadcast_text("2PN Hải Châu", "normal", "b3001")


def test_closed_text_has_no_hand_built_copy():
    import pathlib
    src = pathlib.Path(feat_match.__file__).read_text(encoding="utf-8")
    assert src.count("Ai có căn phù hợp thì reply tin này") == 1
