import asyncio
import time

import config
import db
import pytest

import feat_match
import feat_clients
from webapp import api as web_api
from webapp import api_clients_deals as web_clients
from db.match import create_match_request, get_match_request


class _Bot:
    def __init__(self):
        self.sent = []
    async def send_message(self, *args, **kwargs):
        self.sent.append((args, kwargs))
    async def edit_message_text(self, *args, **kwargs):
        self.sent.append((args, kwargs))


class _Ctx:
    def __init__(self):
        self.bot = _Bot()
        self.user_data = {}


class _ClientMessage:
    async def reply_text(self, *args, **kwargs):
        pass


class _ClientUpdate:
    def __init__(self, uid):
        self.effective_user = type("U", (), {"id": uid})()
        self.message = _ClientMessage()


def _bot_requirement_edit(cid, path, value):
    update = _ClientUpdate(2001)
    ctx = _Ctx()
    asyncio.run(feat_clients._handle_edit_client(
        update, ctx, {"client_id": cid, "field": "requirements"},
        f"{value}PN Hải Châu"))


def _bot_single_field_edit(cid, path, value):
    update = _ClientUpdate(2001)
    ctx = _Ctx()
    asyncio.run(feat_clients._handle_edit_client(
        update, ctx, {"client_id": cid, "field": "pets"}, "có"))


def _bot_add_requirement(cid, path, value):
    update = _ClientUpdate(2001)
    ctx = _Ctx()
    asyncio.run(feat_clients._handle_extra_req(
        update, ctx, {"client_id": cid}, "dưới 15tr"))


def _web_put(cid, path, value):
    return web_clients.update_client_api(2001, cid, {"bedrooms": value})


@pytest.fixture
def change_db(tmp_path, monkeypatch):
    path = str(tmp_path / "xb2.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "BROKER_GROUP_ID", 246810)
    db.init_db()
    for uid in (2001, 2002, 2003):
        db.get_or_create_broker(uid, f"b{uid}", f"B{uid}")
    db.create_listing(2002, status="submitted", parsed={
        "price_vnd": 12_000_000, "bedrooms": 2, "district": "Hải Châu"},
        raw_text="x" * 80, photo_file_ids=["1", "2", "3"])
    db.create_listing(2002, status="submitted", parsed={
        "price_vnd": 12_000_000, "bedrooms": 3, "district": "Hải Châu"},
        raw_text="x" * 80, photo_file_ids=["4", "5", "6"])
    db.create_listing(2003, status="submitted", parsed={
        "price_vnd": 12_000_000, "bedrooms": 3, "district": "Sơn Trà"},
        raw_text="x" * 80, photo_file_ids=["7", "8", "9"])
    cid = db.create_client(2001, name="Lan", requirements={"bedrooms": 2, "district": "Hải Châu"})
    rid = create_match_request(2001, cid, "2PN Hải Châu")
    db.update_match_request(rid, group_message_id=13579, path=path)
    return path, cid, rid


def _run_tick(ctx, monkeypatch):
    now = time.time() + 301
    monkeypatch.setattr(time, "time", lambda: now)
    asyncio.run(feat_match.process_outbox_notifications(ctx))
    return now


@pytest.mark.xfail(strict=True, reason="XB2 sẽ móc mọi đường ghi khách và xử lý trong tick thật")
@pytest.mark.parametrize("label,write", [
    ("bot requirement edit", _bot_requirement_edit),
    ("bot single field edit", _bot_single_field_edit),
    ("bot add requirement", _bot_add_requirement),
    ("web PUT", _web_put),
], ids=lambda item: item if isinstance(item, str) else None)
def test_every_client_write_path_marks_the_request(change_db, label, write, monkeypatch):
    path, cid, rid = change_db
    ctx = _Ctx()
    write(cid, path, 3)
    _run_tick(ctx, monkeypatch)
    assert any(kwargs.get("chat_id") == 2001 and "cập nhật" in kwargs.get("text", "").lower()
               for _, kwargs in ctx.bot.sent), f"đường ghi {label} phải đặt cờ nhu cầu đổi"


@pytest.mark.xfail(strict=True, reason="XB2 sẽ chỉ đánh dấu thay đổi tiêu chí, không đánh dấu tên/số điện thoại/ghi chú")
def test_name_phone_notes_do_not_mark(change_db, monkeypatch):
    path, cid, rid = change_db
    ctx = _Ctx()
    db.update_client(cid, path=path, bedrooms=3)
    _run_tick(ctx, monkeypatch)
    positive = len(ctx.bot.sent)
    ctx.bot.sent.clear()
    db.update_client(cid, path=path, name="Mai", phone="0900000000", notes="note")
    _run_tick(ctx, monkeypatch)
    assert positive > 0 and not ctx.bot.sent, "criteria phải kích hoạt sync nhưng tên/số/ghi chú thì không"


@pytest.mark.xfail(strict=True, reason="XB2 sẽ tính thay đổi pets là một lần và báo người giữ")
def test_pets_only_change_counts_and_notifies(change_db, monkeypatch):
    path, cid, rid = change_db
    db.match.hold_slot(rid, 2002)
    ctx = _Ctx()
    db.update_client(cid, path=path, pets="có")
    _run_tick(ctx, monkeypatch)
    assert any(kwargs.get("chat_id") == 2002 and "khách vừa đổi nhu cầu" in kwargs.get("text", "").lower()
               for _, kwargs in ctx.bot.sent), "N2 phải gửi đúng holder 2002"


@pytest.mark.xfail(strict=True, reason="XB2 sẽ gom 5 sửa thành một đồng bộ trong tick thật")
def test_five_edits_one_sync(change_db, monkeypatch):
    path, cid, _ = change_db
    ctx = _Ctx()
    clock = [time.time()]
    monkeypatch.setattr(time, "time", lambda: clock[0])
    for bedrooms in (3, 2, 3, 2, 3):
        db.update_client(cid, path=path, bedrooms=bedrooms)
        clock[0] += 60
        asyncio.run(feat_match.process_outbox_notifications(ctx))
    assert not any(kwargs.get("chat_id") == 2001 and "cập nhật nhu cầu" in kwargs.get("text", "").lower()
                   for _, kwargs in ctx.bot.sent), "trong cửa sổ 5 phút chưa được gửi N7"
    clock[0] += 241
    asyncio.run(feat_match.process_outbox_notifications(ctx))
    edits = [kwargs for _, kwargs in ctx.bot.sent
             if kwargs.get("chat_id") == 2001
             and "cập nhật nhu cầu" in kwargs.get("text", "").lower()
             and "lần 1/3" in kwargs.get("text", "")]
    assert len(edits) == 1, "N7 phải là đúng một tin đồng bộ gửi cho broker chủ"


@pytest.mark.xfail(strict=True, reason="XB2 sẽ đặt lại hạn 60 phút khi holder còn căn")
def test_holder_with_fit_gets_fresh_60_minutes(change_db, monkeypatch):
    path, _, rid = change_db
    original_hold = time.time()
    held = db.match.hold_slot(rid, 2002, now=original_hold)
    assert held["kind"] == "held", "đối chứng phải giữ được slot trước khi nhu cầu đổi"
    with db.core.connect(path) as conn:
        conn.execute("UPDATE match_responses SET created_at = ? WHERE request_id = ? AND responder_broker_id = ?",
                     (time.time() - 50 * 60, rid, 2002))
        conn.commit()
    ctx = _Ctx()
    db.update_client(change_db[1], path=path, bedrooms=2, pets="có")
    tick_time = _run_tick(ctx, monkeypatch)
    row = db.match.get_match_response(rid, 2002)
    assert any(kwargs.get("chat_id") == 2002 and "60 phút" in kwargs.get("text", "")
               and "Hết 60 phút" not in kwargs.get("text", "")
               and "vừa đổi nhu cầu" in kwargs.get("text", "").lower()
               for _, kwargs in ctx.bot.sent), "N2 phải gửi holder deadline mới"
    before_deadline = db.match.release_expired_slots(now=tick_time + 59 * 60)
    assert 2002 not in [item["broker_id"] for item in before_deadline], \
        "holder không được bị nhả ở tick + 59 phút sau khi được đặt lại hạn"
    released = db.match.release_expired_slots(now=tick_time + 61 * 60)
    assert 2002 in [item["broker_id"] for item in released], \
        "holder phải được nhả ở tick + 61 phút theo hạn 60 phút mới"


@pytest.mark.xfail(strict=True, reason="XB2 sẽ báo N3/N10 và xếp suất mở lại khi holder hết căn")
def test_holder_without_fit_is_told_not_blamed(change_db, monkeypatch):
    path, cid, rid = change_db
    db.match.hold_slot(rid, 2002)
    db.update_client(cid, path=path, bedrooms=4)
    ctx = _Ctx()
    _run_tick(ctx, monkeypatch)
    assert any(kwargs.get("chat_id") == 2002 and "không còn căn hợp" in kwargs.get("text", "").lower()
               for _, kwargs in ctx.bot.sent), "N3 phải gửi đúng holder 2002"


@pytest.mark.xfail(strict=True, reason="XB2 sẽ chấm lại proposal và gạch căn hết hợp")
def test_unfit_proposals_hidden_for_owner_struck_for_proposer(change_db, monkeypatch):
    path, cid, rid = change_db
    listing = db.create_listing(2002, status="submitted", parsed={"price_vnd": 12_000_000, "bedrooms": 2, "district": "Hải Châu"}, raw_text="x" * 80, photo_file_ids=["1", "2", "3"])
    db.match.add_match_response(rid, 2002, listing_ids=[listing])
    db.update_client(cid, path=path, bedrooms=4)
    ctx = _Ctx()
    _run_tick(ctx, monkeypatch)
    assert any(kwargs.get("chat_id") == 2002 and "không còn căn hợp" in kwargs.get("text", "").lower()
               for _, kwargs in ctx.bot.sent), "N3 phải gửi đúng proposer 2002"
    summary, _ = feat_match._responses_text_kb(
        get_match_request(rid), db.match.list_responses(rid))
    brief = feat_match._listing_brief(db.get_listing(listing))
    assert brief not in summary, "summary owner không được giữ brief listing đã hết hợp"


@pytest.mark.xfail(strict=True, reason="XB2 sẽ chỉ báo lead mới khi có căn đạt điểm 40 trở lên")
def test_widening_does_not_notify_new_brokers_while_holder_fits(change_db, monkeypatch):
    path, cid, rid = change_db
    db.create_listing(2003, status="submitted", parsed={
        "price_vnd": 12_000_000, "bedrooms": 2, "district": "Sơn Trà"},
        raw_text="x" * 80, photo_file_ids=["10", "11", "12"])
    ctx = _Ctx()
    monkeypatch.setattr(db.gate, "requires_tier", lambda broker_id, feature: True)
    positive_cid = db.create_client(
        2001, name="Mai", requirements={"bedrooms": 2, "district": "Sơn Trà"})
    positive_rid = create_match_request(2001, positive_cid, "2PN Sơn Trà")
    asyncio.run(feat_match.notify_matching_brokers(ctx, positive_rid))
    assert any(kwargs.get("chat_id") == 2003 for _, kwargs in ctx.bot.sent), \
        "đối chứng: lead mới phù hợp phải thật sự tới broker 2003 khi tier gate mở"
    ctx.bot.sent.clear()
    held = db.match.hold_slot(rid, 2002)
    assert held["kind"] == "held", "đối chứng: broker 2002 phải đang giữ request cần nới"
    db.update_client(cid, path=path, bedrooms=2, accepted_areas=["Hải Châu", "Sơn Trà"])
    _run_tick(ctx, monkeypatch)
    assert any(kwargs.get("chat_id") == 2002 and "khách vừa đổi nhu cầu" in kwargs.get("text", "").lower()
               for _, kwargs in ctx.bot.sent), "N2 phải gửi holder 2002"
    assert not any(kwargs.get("chat_id") == 2003 for _, kwargs in ctx.bot.sent), "broker 2003 không được nhận lead mới"


@pytest.mark.xfail(strict=True, reason="XB2 sẽ từ chối lần 4, giữ snapshot lần 3 và gửi N8")
def test_fourth_change_is_refused_and_request_keeps_third(change_db, monkeypatch):
    path, cid, rid = change_db
    ctx = _Ctx()
    for bedrooms in (3, 2, 3, 4):
        db.update_client(cid, path=path, bedrooms=bedrooms)
        _run_tick(ctx, monkeypatch)
    # docs/design/xbroker-v1-spec-2026-10-21.md:371-372 defines N7/N8 wording and action.
    assert any("đóng yêu cầu" in str(item).lower() and "mở" in str(item).lower() for _, item in ctx.bot.sent), \
        "lần sửa thứ tư phải gửi N8 có hành động đóng và mở mới"
    view, code = web_api.get_propose(2002, rid)
    assert code == 200, "snapshot lần ba phải còn mở được trên màn đề xuất"
    assert any(row.get("bedrooms") == 3 for row in view["listings"]), \
        "get_propose phải còn đưa căn 3PN của snapshot lần ba"


@pytest.mark.xfail(strict=True, reason="XB2 sẽ cập nhật nhãn urgency qua đường bot mà không tính revision")
def test_urgency_only_changes_label(change_db, monkeypatch):
    path, cid, rid = change_db
    ctx = _Ctx()
    class UrgencyQuery:
        data = f"client:seturg:{cid}:low"
        from_user = type("U", (), {"id": 2001})()
        async def answer(self, *args, **kwargs):
            pass
        async def edit_message_text(self, *args, **kwargs):
            pass
    update = type("U", (), {"callback_query": UrgencyQuery()})()
    asyncio.run(feat_clients.client_set_urgency(update, ctx))
    _run_tick(ctx, monkeypatch)
    # feat_clients.py:37-38 defines the low-urgency public label as "Tham khảo".
    assert any(kwargs.get("chat_id") == 246810 and "Tham khảo" in kwargs.get("text", "")
               for _, kwargs in ctx.bot.sent), \
        "N9 phải edit đúng tin nhóm 246810 với nhãn Tham khảo"
    assert not any(kwargs.get("chat_id") in {2001, 2002} for _, kwargs in ctx.bot.sent), \
        "chỉ đổi urgency không được gửi tin riêng cho owner hoặc holder"
    db.update_client(cid, path=path, bedrooms=3)
    _run_tick(ctx, monkeypatch)
    assert any("lần 1/3" in kwargs.get("text", "") for _, kwargs in ctx.bot.sent), "criteria edit phải tạo revision 1/3"


@pytest.mark.xfail(strict=True, reason="XB2/XB3 sẽ chạy sync ngày 6 và đóng qua tick thật ở ngày 7")
def test_expiry_not_extended_by_edits(change_db, monkeypatch):
    path, cid, rid = change_db
    with db.core.connect(path) as conn:
        created_before = conn.execute("SELECT created_at FROM match_requests WHERE id = ?", (rid,)).fetchone()[0]
    clock = [created_before + 6 * 86400]
    monkeypatch.setattr(time, "time", lambda: clock[0])
    db.update_client(cid, path=path, bedrooms=3)
    clock[0] += 301
    sync_ctx = _Ctx()
    asyncio.run(feat_match.process_outbox_notifications(sync_ctx))
    # docs/design/xbroker-v1-spec-2026-10-21.md:371 defines the owner N7 sync message.
    assert any(kwargs.get("chat_id") == 2001 and "cập nhật nhu cầu" in kwargs.get("text", "").lower()
               for _, kwargs in sync_ctx.bot.sent), "đối chứng: sync ngày 6 phải thật sự chạy"
    with db.core.connect(path) as conn:
        created_after = conn.execute("SELECT created_at FROM match_requests WHERE id = ?", (rid,)).fetchone()[0]
    assert created_after == created_before, "sync nhu cầu không được dời mốc hết hạn 7 ngày"
    clock[0] = created_before + 7 * 86400 + 1
    asyncio.run(feat_match.process_outbox_notifications(_Ctx()))
    with db.core.connect(path) as conn:
        status = conn.execute("SELECT status FROM match_requests WHERE id = ?", (rid,)).fetchone()[0]
    assert status == "closed", "tick thật ở ngày 7 phải đóng request theo mốc đăng ban đầu"


@pytest.mark.xfail(strict=True, reason="XB2 sẽ giữ cặp connected và báo N6 cho cả hai")
def test_connected_pair_keeps_connection_and_both_are_told(change_db, monkeypatch):
    path, cid, rid = change_db
    listing_id = db.create_listing(2002, status="submitted", parsed={
        "price_vnd": 12_000_000, "bedrooms": 2, "district": "Hải Châu"},
        raw_text="z" * 80, photo_file_ids=["10", "11", "12"])
    db.match.add_match_response(rid, 2002, listing_ids=[listing_id])
    db.match.set_match_consent(rid, 2002, requester_consent=True, responder_consent=True)
    db.update_client(cid, path=path, bedrooms=3)
    ctx = _Ctx()
    _run_tick(ctx, monkeypatch)
    assert db.match.get_match_response(rid, 2002)["requester_consent"] == 1, \
        "đổi nhu cầu không được xoá requester_consent của cặp đã kết nối"
    owner = [kwargs for _, kwargs in ctx.bot.sent if kwargs.get("chat_id") == 2001]
    holder = [kwargs for _, kwargs in ctx.bot.sent if kwargs.get("chat_id") == 2002]
    assert any("vừa đổi nhu cầu" in kwargs.get("text", "").lower() for kwargs in owner), "N6 phải gửi owner 2001"
    assert any("vừa đổi nhu cầu" in kwargs.get("text", "").lower() for kwargs in holder), "N6 phải gửi holder 2002"
    assert any("cập nhật nhu cầu" in kwargs.get("text", "").lower() and "lần 1/3" in kwargs.get("text", "")
               for kwargs in owner), "N7 cũng phải gửi owner 2001"


@pytest.mark.xfail(strict=True, reason="XB2 sẽ xử lý việc đồng bộ trong dispatcher tick")
def test_sync_kind_is_handled_by_the_bot_dispatcher(change_db, monkeypatch):
    path, cid, _ = change_db
    ctx = _Ctx()
    db.update_client(cid, path=path, bedrooms=3)
    _run_tick(ctx, monkeypatch)
    assert any(kwargs.get("chat_id") == 2001 and "cập nhật nhu cầu" in kwargs.get("text", "").lower()
               and "lần 1/3" in kwargs.get("text", "")
               for _, kwargs in ctx.bot.sent), "dispatcher phải xử lý notification kind đồng bộ N7"


@pytest.mark.xfail(strict=True, reason="XB2 sẽ giữ parity bot/web sau đồng bộ thật")
def test_bot_equals_web_after_change(change_db, monkeypatch):
    path, cid, rid = change_db
    db.match.hold_slot(rid, 2002)
    db.update_client(cid, path=path, bedrooms=3)
    ctx = _Ctx()
    _run_tick(ctx, monkeypatch)
    view, code = web_api.get_propose(2002, rid)
    assert code == 200, "get_propose phải mở được sau khi đồng bộ nhu cầu"
    web_ids = {row["id"] for row in view["listings"]}
    holder_text = "\n".join(kwargs.get("text", "") for _, kwargs in ctx.bot.sent
                              if kwargs.get("chat_id") == 2002)
    expected_briefs = {feat_match._listing_brief(db.get_listing(listing_id))
                       for listing_id in web_ids}
    # docs/design/xbroker-v1-spec-2026-10-21.md:366 defines N2 for the holder.
    assert expected_briefs and all(brief in holder_text for brief in expected_briefs), \
        "N2 phải hiển thị cùng các căn mà get_propose trả về"
    sent, submit_code = web_api.submit_propose(2002, rid, sorted(web_ids))
    assert submit_code == 200 and set(sent["submitted_ids"]) == web_ids, \
        "submit_propose phải chấp nhận đúng tập căn đã hiện ở N2 và web"
    assert any(kwargs.get("chat_id") == 2001 and "cập nhật nhu cầu" in kwargs.get("text", "").lower()
               and "lần 1/3" in kwargs.get("text", "")
               for _, kwargs in ctx.bot.sent), "sau đồng bộ phải gửi N7 cho broker chủ"
