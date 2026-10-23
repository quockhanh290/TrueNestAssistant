import asyncio

import config
import db
import pytest

import bot
import feat_match
from db.match import add_match_response, create_match_request, get_match_response


class Q:
    def __init__(self, data, uid):
        self.data, self.from_user = data, type("U", (), {"id": uid, "username": "u"})()
        self.edited, self.answers = [], 0
    async def answer(self, *args, **kwargs): self.answers += 1
    async def edit_message_text(self, text, **kwargs): self.edited.append(text)


class Ctx:
    def __init__(self): self.sent = []; self.user_data = {}; self.bot = self
    async def send_message(self, *args, **kwargs): self.sent.append((args, kwargs))


@pytest.fixture
def connect_db(tmp_path, monkeypatch):
    path = str(tmp_path / "xb4.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path); monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    for uid in (4001, 4002, 4003, 4004): db.get_or_create_broker(uid, f"b{uid}", f"B{uid}")
    proposer_ids = {}
    for uid, price in ((4003, 12_000_000), (4004, 13_000_000)):
        proposer_ids[uid] = db.create_listing(
            uid, status="submitted",
            parsed={"price_vnd": price, "bedrooms": 2, "district": "Hải Châu"},
            raw_text="x" * 80, photo_file_ids=[f"{uid}-1", f"{uid}-2", f"{uid}-3"])
    cid = db.create_client(4001, name="Lan", requirements={"bedrooms": 2})
    rid = create_match_request(4001, cid, "2PN")
    add_match_response(rid, 4002, listing_ids=[])
    add_match_response(rid, 4003, listing_ids=[proposer_ids[4003]])
    add_match_response(rid, 4004, listing_ids=[proposer_ids[4004]])
    return path, rid


def _run(handler, rid, uid, action="connect", target=4003):
    data = f"mresp:{action}:{rid}:{target}" if action == "connect" else f"mresp:{action}:{rid}"
    q, ctx = Q(data, uid), Ctx()
    asyncio.run(handler(type("U", (), {"callback_query": q})(), ctx))
    return q, ctx


@pytest.mark.xfail(strict=True, reason="XB4 sẽ thêm Connect đúng cho hai proposer, không cho holder")
def test_connect_button_only_for_proposers(connect_db):
    _, rid = connect_db
    text, keyboard = feat_match._responses_text_kb(db.get_match_request(rid), db.match.list_responses(rid))
    callbacks = [button.callback_data for row in keyboard.inline_keyboard for button in row if button.callback_data]
    connect_callbacks = [x for x in callbacks if x.startswith("mresp:connect:")]
    assert len(connect_callbacks) == 2, "chỉ hai proposer phải có nút Connect"
    assert all(not callback.endswith(":4002") for callback in connect_callbacks), \
        "holder 4002 không được có nút Connect"


@pytest.mark.xfail(strict=True, reason="XB4 sẽ parse request id thật và mở consent hai chiều")
def test_connect_accept_reveal_with_real_request_id(connect_db):
    _, rid = connect_db
    q, ctx = _run(feat_match.match_connect_request, rid, 4001)
    assert get_match_response(rid, 4003)["requester_consent"] == 1, \
        "owner bấm Connect phải đặt requester_consent cho proposer 4003"
    q2 = Q(f"mresp:accept:{rid}", 4003)
    asyncio.run(feat_match.match_connect_accept(type("U", (), {"callback_query": q2})(), ctx))
    assert get_match_response(rid, 4003)["responder_consent"] == 1, \
        "proposer đồng ý phải đặt responder_consent"
    assert any(kwargs.get("chat_id") == 4001 and "B4003" in kwargs.get("text", "")
               for _, kwargs in ctx.sent), "owner phải nhận card của responder 4003"
    assert any(kwargs.get("chat_id") == 4003 and "B4001" in kwargs.get("text", "")
               for _, kwargs in ctx.sent), "responder phải nhận card của owner 4001"


@pytest.mark.xfail(strict=True, reason="XB4 sẽ parse request id thật và báo owner khi từ chối")
def test_decline_with_real_request_id_tells_owner(connect_db):
    _, rid = connect_db
    _run(feat_match.match_connect_request, rid, 4001, target=4003)
    q, ctx = _run(feat_match.match_connect_decline, rid, 4003, action="decline")
    # docs/design/xbroker-v1-spec-2026-10-21.md:629 defines K5 for the owner.
    assert any(kwargs.get("chat_id") == 4001 and "từ chối" in kwargs.get("text", "").lower()
               for _, kwargs in ctx.sent), "K5 phải gửi đúng owner 4001"


@pytest.mark.xfail(strict=True, reason="XB4 sẽ kiểm owner sau đối chứng dương")
def test_connect_by_non_owner_is_refused(connect_db):
    _, rid = connect_db
    owner_q, owner_ctx = _run(feat_match.match_connect_request, rid, 4001)
    assert get_match_response(rid, 4003)["requester_consent"] == 1, \
        "đối chứng: owner phải mời được proposer 4003"
    third_q, third_ctx = _run(feat_match.match_connect_request, rid, 4004, target=4004)
    assert get_match_response(rid, 4004)["requester_consent"] == 0, \
        "broker không phải owner không được đổi consent của cặp 4004"
    assert not any(kwargs.get("chat_id") == 4004 for _, kwargs in third_ctx.sent), \
        "broker 4004 không được nhận invite khi owner chưa mời"


@pytest.mark.xfail(strict=True, reason="XB4 sẽ kiểm người nhận đã đề xuất sau đối chứng dương")
def test_connect_on_holder_without_proposal_is_refused(connect_db):
    _, rid = connect_db
    _run(feat_match.match_connect_request, rid, 4001, target=4003)
    assert get_match_response(rid, 4003)["requester_consent"] == 1, \
        "đối chứng: proposer 4003 phải nhận được lời mời"
    q, ctx = _run(feat_match.match_connect_request, rid, 4001, target=4002)
    assert get_match_response(rid, 4002)["requester_consent"] == 0, \
        "holder 4002 không được đổi requester_consent"
    assert not any(kwargs.get("chat_id") == 4002 for _, kwargs in ctx.sent), \
        "holder 4002 không được nhận lời mời Connect"


@pytest.mark.xfail(strict=True, reason="XB4 sẽ cho mời lại đúng một lần sau decline")
def test_reinvite_once_after_decline(connect_db):
    _, rid = connect_db
    _run(feat_match.match_connect_request, rid, 4001)
    _, decline_ctx = _run(feat_match.match_connect_decline, rid, 4003, action="decline")
    assert any(kwargs.get("chat_id") == 4001 and "từ chối" in kwargs.get("text", "").lower()
               for _, kwargs in decline_ctx.sent), "lần từ chối phải báo đúng owner 4001"
    q, ctx = _run(feat_match.match_connect_request, rid, 4001)
    assert any(kwargs.get("chat_id") == 4003 and "kết nối" in kwargs.get("text", "").lower()
               for _, kwargs in ctx.sent), "lần mời lại phải gửi đúng responder 4003"
    _run(feat_match.match_connect_decline, rid, 4003, action="decline")
    q, ctx = _run(feat_match.match_connect_request, rid, 4001)
    assert not any(kwargs.get("chat_id") == 4003 for _, kwargs in ctx.sent), \
        "sau hai lần từ chối responder 4003 không được nhận lời mời lần thứ ba"


@pytest.mark.xfail(strict=True, reason="XB4 sẽ đi qua bot.on_callback với mã request thật")
def test_connect_router_handles_real_request_id(connect_db):
    _, rid = connect_db
    q, ctx = Q(f"mresp:connect:{rid}:4003", 4001), Ctx()
    update = type("U", (), {"callback_query": q, "effective_user": q.from_user})()
    asyncio.run(bot.on_callback(update, ctx))
    assert get_match_response(rid, 4003)["requester_consent"] == 1, \
        "router bot phải chuyển callback mã request thật tới handler Connect"
