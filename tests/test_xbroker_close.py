import asyncio
import logging
import time

import config
import db
import pytest

import feat_match
import bot
from db.match import create_match_request, get_match_request


class Q:
    def __init__(self, data, uid):
        self.data, self.from_user = data, type("U", (), {"id": uid, "username": f"b{uid}"})()
        self.edited, self.answers = [], []
    async def answer(self, *args, **kwargs): self.answers.append((args, kwargs))
    async def edit_message_text(self, text, **kwargs): self.edited.append((text, kwargs))


class Ctx:
    def __init__(self):
        self.user_data = {}
        self.sent = []
        self.bot = self
    async def send_message(self, *args, **kwargs): self.sent.append((args, kwargs))
    async def edit_message_text(self, *args, **kwargs): self.sent.append((args, kwargs))


class Msg:
    def __init__(self, text): self.text, self.replies = text, []
    async def reply_text(self, text, **kwargs): self.replies.append(text)


@pytest.fixture
def close_db(tmp_path, monkeypatch):
    path = str(tmp_path / "xb3.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    monkeypatch.setattr(config, "BROKER_GROUP_ID", 987654)
    for uid in (3001, 3002, 3003): db.get_or_create_broker(uid, f"b{uid}", f"B{uid}")
    db.create_listing(3002, status="submitted", parsed={"price_vnd": 12_000_000, "bedrooms": 2, "district": "Hải Châu"}, raw_text="x" * 80, photo_file_ids=["1", "2", "3"])
    db.create_listing(3003, status="submitted", parsed={"price_vnd": 13_000_000, "bedrooms": 2, "district": "Hải Châu"}, raw_text="y" * 80, photo_file_ids=["4", "5", "6"])
    cid = db.create_client(3001, name="Lan", requirements={"bedrooms": 2})
    rid = create_match_request(3001, cid, "2PN")
    db.update_match_request(rid, group_message_id=77, path=path)
    return path, cid, rid


def _close(path, rid):
    ctx = Ctx()
    q = Q(f"mreq:close:{rid}", 3001)
    asyncio.run(feat_match.match_request_close(type("U", (), {"callback_query": q})(), ctx))
    return q, ctx


def _listing_id(broker_id):
    return db.list_broker_listings(broker_id, limit=1)[0]["id"]


@pytest.mark.xfail(strict=True, reason="XB3 sẽ báo holder và proposer mỗi bên đúng một lần")
def test_owner_close_tells_holders_and_proposers_once(close_db):
    path, _, rid = close_db
    db.match.hold_slot(rid, 3002)
    db.match.add_match_response(rid, 3003, listing_ids=[_listing_id(3003)])
    q, ctx = _close(path, rid)
    asyncio.run(feat_match.process_outbox_notifications(ctx))
    assert sum(kwargs.get("chat_id") == 3002 for _, kwargs in ctx.sent) == 1, \
        "holder 3002 phải nhận Đ1 đúng một lần khi owner đóng"
    assert sum(kwargs.get("chat_id") == 3003 for _, kwargs in ctx.sent) == 1, \
        "proposer 3003 phải nhận Đ1 đúng một lần khi owner đóng"
    _, close_ctx = _close(path, rid)
    asyncio.run(feat_match.process_outbox_notifications(close_ctx))
    assert sum(kwargs.get("chat_id") == 3002 for _, kwargs in close_ctx.sent) == 0, \
        "đóng lần hai không được gửi lại Đ1 cho holder 3002"


@pytest.mark.xfail(strict=True, reason="XB3 sẽ hết hạn chủ động trong tick và báo chủ cùng holder")
def test_expiry_runs_on_the_tick_and_tells_everyone(close_db):
    path, _, rid = close_db
    db.match.hold_slot(rid, 3002)
    with db.core.connect(path) as conn:
        conn.execute("UPDATE match_requests SET created_at = ? WHERE id = ?", (time.time() - 8 * 86400, rid)); conn.commit()
    ctx = Ctx()
    asyncio.run(feat_match.process_outbox_notifications(ctx))
    assert get_match_request(rid)["status"] == "closed", "tick bot phải đóng request quá hạn 7 ngày"
    assert any(kwargs.get("chat_id") == 3002 and "đã đóng" in kwargs.get("text", "").lower()
               and "hết hạn" in kwargs.get("text", "").lower()
               for _, kwargs in ctx.sent), "D1 phải gửi holder 3002 với lý do hết hạn"
    assert any(kwargs.get("chat_id") == 3001 and "hết hạn" in kwargs.get("text", "").lower()
               for _, kwargs in ctx.sent), "D4 phải gửi owner 3001"
    assert any(kwargs.get("chat_id") == 987654 and "đã đóng" in kwargs.get("text", "").lower()
               for _, kwargs in ctx.sent), "tin nhóm phải được edit khi hết hạn"


@pytest.mark.xfail(strict=True, reason="XB3 sẽ đóng request qua client write khi khách huỷ")
def test_cancelled_client_closes_request(close_db):
    path, cid, rid = close_db
    db.client_rules.cancel_client(3001, cid)
    asyncio.run(feat_match.process_outbox_notifications(Ctx()))
    assert get_match_request(rid)["status"] == "closed", "khách huỷ phải đóng request"
    assert db.match.hold_slot(rid, 3002)["kind"] == "closed", "request đã đóng phải từ chối giữ slot"


@pytest.mark.xfail(strict=True, reason="XB3 sẽ đóng request khi khách đã thuê")
def test_rented_client_closes_request(close_db):
    path, cid, rid = close_db
    db.update_client(cid, path=path, status="rented")
    asyncio.run(feat_match.process_outbox_notifications(Ctx()))
    assert get_match_request(rid)["status"] == "closed", "khách đã thuê phải đóng request"


@pytest.mark.xfail(strict=True, reason="XB3 sẽ đóng request khi khách huỷ và không mở lại khi khách mở lại")
def test_reopen_client_does_not_reopen_request(close_db):
    path, cid, rid = close_db
    db.client_rules.cancel_client(3001, cid)
    asyncio.run(feat_match.process_outbox_notifications(Ctx()))
    assert get_match_request(rid)["status"] == "closed", "khách huỷ phải đóng request trước khi reopen"
    db.client_rules.reopen_client(3001, cid, source="test")
    assert get_match_request(rid)["status"] == "closed", "reopen client không được mở lại request cũ"


@pytest.mark.xfail(strict=True, reason="XB3 sẽ gửi Đ1 khi đóng và không gửi thông báo hết slot lần nữa")
def test_closed_request_after_close_no_expiry_notice(close_db):
    path, _, rid = close_db
    db.match.hold_slot(rid, 3002)
    _, close_ctx = _close(path, rid)
    asyncio.run(feat_match.process_outbox_notifications(close_ctx))
    assert sum(kwargs.get("chat_id") == 3002 and "đã đóng" in kwargs.get("text", "").lower()
               for _, kwargs in close_ctx.sent) == 1, \
        "D1 phải được gửi đúng một lần tới 3002 sau khi xử lý outbox"
    with db.core.connect(path) as conn:
        conn.execute("UPDATE match_responses SET created_at = ? WHERE request_id = ?", (time.time() - 61 * 60, rid)); conn.commit()
    ctx = Ctx(); asyncio.run(feat_match.release_expired_slots_tick(ctx))
    asyncio.run(feat_match.process_outbox_notifications(ctx))
    assert len(ctx.sent) == 0, "tick hết slot sau khi đóng không được gửi thêm thông báo"


@pytest.mark.xfail(strict=True, reason="XB3 H12 sẽ dừng relay và báo hai bên sau khi đóng")
def test_relay_stops_after_close_and_both_told(close_db):
    path, _, rid = close_db
    db.match.add_match_response(rid, 3002, listing_ids=[_listing_id(3002)])
    db.match.add_match_response(rid, 3003, listing_ids=[_listing_id(3003)])
    relay_ctx = Ctx()
    relay_q = Q(f"mresp:msg:{rid}:3002", 3001)
    asyncio.run(feat_match.match_relay_prompt(
        type("U", (), {"callback_query": relay_q})(), relay_ctx))
    asyncio.run(feat_match._handle_relay_message(
        type("U", (), {"effective_user": type("E", (), {"id": 3001})(),
                         "message": Msg("hello")})(),
        relay_ctx, relay_ctx.user_data["relaying"], "hello"))
    _, close_ctx = _close(path, rid)
    asyncio.run(feat_match.process_outbox_notifications(close_ctx))
    # docs/design/xbroker-v1-spec-2026-10-21.md:520 defines Đ6 for both relay parties.
    for recipient in (3001, 3002):
        assert any(kwargs.get("chat_id") == recipient
                   and "thôi chuyển tin" in kwargs.get("text", "").lower()
                   for _, kwargs in close_ctx.sent), \
            f"Đ6 phải gửi đúng bên {recipient} ngay lúc đóng"
    assert not any(kwargs.get("chat_id") == 3003
                   and "thôi chuyển tin" in kwargs.get("text", "").lower()
                   for _, kwargs in close_ctx.sent), \
        "Đ6 chỉ gửi cho hai bên có relay, không gửi cho proposer 3003 không có relay"
    ctx = Ctx(); ctx.user_data["relaying"] = {"request_id": rid, "to_id": 3002, "responder_id": 3002}
    msg = Msg("hello")
    update = type("U", (), {"effective_user": type("E", (), {"id": 3001})(), "message": msg})()
    asyncio.run(feat_match._handle_relay_message(update, ctx, ctx.user_data["relaying"], "hello"))
    assert msg.replies and "đóng" in msg.replies[-1].lower(), \
        "relay sau khi đóng phải bị chặn bằng câu yêu cầu đã đóng"


@pytest.mark.xfail(strict=True, reason="XB3 H12 sẽ từ chối Connect với request đóng")
def test_connect_after_close_is_refused(close_db):
    path, _, rid = close_db
    db.match.add_match_response(rid, 3002, listing_ids=[_listing_id(3002)])
    _close(path, rid)
    q = Q(f"mresp:connect:{rid}:3002", 3001); ctx = Ctx()
    asyncio.run(feat_match.match_connect_request(type("U", (), {"callback_query": q})(), ctx))
    assert db.match.get_match_response(rid, 3002)["requester_consent"] == 0, \
        "Connect sau đóng không được đổi requester_consent"
    args, kwargs = q.answers[-1] if q.answers else ((), {})
    popup = args[0] if args else kwargs.get("text", "")
    # docs/design/xbroker-v1-spec-2026-10-21.md:631 defines the K7 popup.
    assert q.answers and "đóng" in popup.lower(), "K7 phải là callback popup báo yêu cầu đã đóng"


@pytest.mark.xfail(strict=True, reason="XB3 sẽ cho N8 đóng qua hàm chung và mở yêu cầu mới")
def test_fourth_change_close_and_reopen_button_closes_through_shared_function(close_db, monkeypatch):
    path, cid, rid = close_db
    ctx = Ctx()
    clock = [time.time()]
    monkeypatch.setattr(time, "time", lambda: clock[0])
    for bedroom in (3, 2, 3, 4):
        db.update_client(cid, path=path, bedrooms=bedroom)
        clock[0] += 301
        asyncio.run(feat_match.process_outbox_notifications(ctx))
    buttons = [button.callback_data for _, item in ctx.sent
               for row in getattr(item.get("reply_markup"), "inline_keyboard", [])
               for button in row
               if button.callback_data]
    n8 = next((data for data in buttons if data.startswith("mreq:close:")), None)
    assert n8, "N8 phải chờ chủ bấm nút, không được tự đóng"
    q = Q(n8, 3001)
    asyncio.run(feat_match.match_request_close(type("U", (), {"callback_query": q})(), ctx))
    assert get_match_request(rid)["status"] == "closed", "bấm N8 phải đóng request qua handler thật"


@pytest.mark.xfail(strict=True, reason="XB3 sẽ giữ tên Telegram owner trong tin nhóm đóng")
def test_close_edit_keeps_owner_label(close_db):
    path, _, rid = close_db
    q, ctx = _close(path, rid)
    assert any("b3001" in kwargs.get("text", "") for _, kwargs in ctx.sent), "tin nhóm phải giữ tên Telegram b3001"


@pytest.mark.xfail(strict=True, reason="XB3 sẽ dùng hàm đóng chung ở mọi đường")
def test_one_close_function_for_every_path(close_db):
    path, cid, rid = close_db
    calls = []
    expected_request_ids = {rid}
    original = db.match.close_match_request
    original_export = db.close_match_request
    wrapper = lambda *a, **kw: (calls.append(a[0] if a else kw.get("request_id")), original(*a, **kw))[1]
    db.match.close_match_request = wrapper
    db.close_match_request = wrapper
    try:
        _close(path, rid)
        for status in ("cancelled", "rented"):
            other_cid = db.create_client(3001, name="Other", requirements={"bedrooms": 2})
            other_rid = create_match_request(3001, other_cid, "2PN")
            expected_request_ids.add(other_rid)
            db.update_client(other_cid, path=path, status=status)
            asyncio.run(feat_match.process_outbox_notifications(Ctx()))
        old_cid = db.create_client(3001, name="Old", requirements={"bedrooms": 2})
        old_rid = create_match_request(3001, old_cid, "2PN")
        expected_request_ids.add(old_rid)
        with db.core.connect(path) as conn:
            conn.execute("UPDATE match_requests SET created_at = ? WHERE id = ?", (time.time() - 8 * 86400, old_rid)); conn.commit()
        asyncio.run(feat_match.process_outbox_notifications(Ctx()))
        assert set(calls) == expected_request_ids, \
            "bốn đường đóng phải đi qua hàm chung cho đúng tập request owner/cancelled/rented/expired"
    finally:
        db.match.close_match_request = original
        db.close_match_request = original_export


@pytest.mark.xfail(strict=True, reason="dispatcher phải đóng request và xử lý outbox close, không rơi vào unknown kind")
def test_close_kind_is_handled_by_the_bot_dispatcher(close_db, caplog):
    path, _, rid = close_db
    db.match.hold_slot(rid, 3002)
    with caplog.at_level(logging.INFO):
        q, ctx = _close(path, rid)
        asyncio.run(feat_match.process_outbox_notifications(ctx))
    assert get_match_request(rid)["status"] == "closed", "dispatcher phải giữ trạng thái request đã đóng"
    assert any(kwargs.get("chat_id") == 3002 and "đã đóng" in kwargs.get("text", "").lower()
               for _, kwargs in ctx.sent), "tick phải gửi D1 cho holder 3002"
    assert not any("unknown kind" in record.getMessage().lower()
                   or "dropped" in record.getMessage().lower()
                   for record in caplog.records), "outbox close không được rơi vào unknown/dropped"
