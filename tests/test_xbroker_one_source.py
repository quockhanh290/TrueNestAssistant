import config
import db
import pytest
import asyncio

import feat_match
import db.matching as matching
from db.match import (create_match_request, get_match_request,
                      request_criteria, request_has_matching_listing,
                      request_matching_listings, request_summary_line)
from webapp import api


@pytest.fixture
def xb_db(tmp_path, monkeypatch):
    path = str(tmp_path / "xb1.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    for uid in (1001, 1002, 1003):
        db.get_or_create_broker(uid, f"b{uid}", f"B{uid}")
    return path


def _listing(broker, bedrooms, district, *, pet_friendly=True):
    return db.create_listing(
        broker, status="submitted",
        parsed={"price_vnd": 12_000_000, "bedrooms": bedrooms,
                "district": district, "pet_friendly": pet_friendly,
                "property_type": "apartment"},
        raw_text="x" * 80, photo_file_ids=["p1", "p2", "p3"])


def _request(path, **requirements):
    cid = db.create_client(1001, name="Lan", requirements=requirements, path=path)
    return create_match_request(1001, cid, "old", path=path), cid


@pytest.mark.xfail(strict=True, reason="XB1 sẽ làm get_propose và submit_propose dùng đầy đủ tiêu chí")
def test_one_source_lists_reach_web_propose(xb_db):
    a = _listing(1002, 2, "Hải Châu")
    b = _listing(1002, 3, "Hải Châu")
    _listing(1002, 2, "Sơn Trà")
    rid, _ = _request(xb_db, accepted_bedrooms=[2, 3], accepted_areas=["Hải Châu"], max_price=15_000_000)
    view, code = api.get_propose(1002, rid)
    assert code == 200, "get_propose phải mở được cho broker có inventory phù hợp"
    assert {row["id"] for row in view["listings"]} == {a, b}, "web phải dùng đủ tập căn hợp"
    assert api.hold_xbroker_slot(1002, rid)[1] == 200, "web phải giữ được slot cho cùng tập căn"
    sent, code = api.submit_propose(1002, rid, [b])
    assert code == 200 and sent["submitted_ids"] == [b], "submit phải nhận căn đã hiện trên web"


@pytest.mark.xfail(strict=True, reason="XB1 sẽ làm get_propose lọc phường thật")
def test_ward_only_client_filters_on_web(xb_db):
    good = _listing(1002, 2, "Cẩm Lệ")
    bad = _listing(1002, 2, "Sơn Trà")
    rid, _ = _request(xb_db, ward="An Khê", max_price=15_000_000)
    view, code = api.get_propose(1002, rid)
    assert code == 200 and good in [r["id"] for r in view["listings"]], "căn đúng phường phải hiện"
    assert bad not in [r["id"] for r in view["listings"]], "căn sai phường không được hiện"


@pytest.mark.xfail(strict=True, reason="XB1 sẽ làm hold, get_propose và submit_propose cùng một tập")
def test_bot_hold_lead_and_web_list_are_one_set(xb_db, monkeypatch):
    first = _listing(1002, 2, "Hải Châu")
    second = _listing(1002, 3, "Hải Châu")
    rid, _ = _request(xb_db, accepted_bedrooms=[2, 3], accepted_areas=["Hải Châu"], pets="có")
    view, code = api.get_propose(1002, rid)
    assert code == 200, "get_propose phải mở được trước khi broker giữ slot"
    web_ids = {x["id"] for x in view["listings"]}
    assert web_ids == {first, second}, "web phải hiện đúng hai căn từ tiêu chí một nguồn"
    class Bot:
        def __init__(self): self.sent = []
        async def send_message(self, *args, **kwargs): self.sent.append((args, kwargs))
    fake = type("C", (), {"bot": Bot()})()
    monkeypatch.setattr(feat_match.db.gate, "requires_tier",
                        lambda broker_id, feature: True)
    asyncio.run(feat_match.notify_matching_brokers(fake, rid))
    lead_text = "\n".join(kwargs.get("text", "") for _, kwargs in fake.bot.sent
                       if kwargs.get("chat_id") == 1002)
    expected_lines = {
        f"• {int(row['bedrooms'])}PN {row['district']} — "
        f"{feat_match.fmt_price(row['price_vnd'])} (Match {int(row['match_score'])}%)"
        for row in view["listings"]
    }
    # feat_match.py:657-665 defines the exact public lead line template.
    assert expected_lines.issubset(set(lead_text.splitlines())), \
        "bot lead phải hiển thị đúng bedrooms, district, price và score của tập web"
    held, hold_code = api.hold_xbroker_slot(1002, rid)
    assert hold_code == 200 and held["kind"] == "held", \
        "hold_xbroker_slot phải giữ được slot sau khi lead đã gửi"
    assert db.match.get_match_response(rid, 1002)["request_id"] == rid, \
        "hold qua web phải ghi response cho đúng request"
    sent, submit_code = api.submit_propose(1002, rid, sorted(web_ids))
    assert submit_code == 200 and set(sent["submitted_ids"]) == web_ids, "submit phải chấp nhận đúng tập web"


@pytest.mark.xfail(strict=True, reason="XB1 sẽ truyền pets và pet_note tới get_propose")
def test_pet_rule_survives_on_propose_screen(xb_db):
    allowed = _listing(1002, 2, "Hải Châu", pet_friendly=True)
    banned = _listing(1002, 2, "Hải Châu", pet_friendly=False)
    rid, _ = _request(xb_db, bedrooms=2, district="Hải Châu", pets="có")
    view, code = api.get_propose(1002, rid)
    assert code == 200, "get_propose phải trả màn đề xuất để kiểm luật thú cưng"
    rows = {x["id"]: x for x in view["listings"]}
    assert [x["id"] for x in view["listings"]].index(allowed) < [x["id"] for x in view["listings"]].index(banned), \
        "căn cho phép thú cưng phải xếp trên căn cấm thú cưng"
    assert "pet_note" in rows[banned], "căn cấm thú cưng phải mang pet_note"


@pytest.mark.xfail(strict=True, reason="XB1 sẽ từ chối giữ slot cho client đã đóng bằng no_inventory/403")
def test_closed_client_request_has_no_fit(xb_db):
    _listing(1002, 2, "Hải Châu")
    rid, cid = _request(xb_db, bedrooms=2)
    db.client_rules.cancel_client(1001, cid)
    held = db.match.hold_slot(rid, 1002)
    api_result, api_code = api.hold_xbroker_slot(1002, rid)
    # docs/design/xbroker-v1-spec-2026-10-21.md:149-150: XB1 chỉ trả không có căn hợp.
    assert held["kind"] != "held", "khách đã đóng không được giữ slot"
    assert db.match.get_match_response(rid, 1002) is None, "khách đã đóng không được ghi response"
    assert 400 <= api_code < 500 and api_code != 200, "API phải từ chối khách đã đóng bằng mã 4xx"


@pytest.mark.xfail(strict=True, reason="XB1 sẽ sửa summary mà bot thật đăng trong nhóm")
def test_summary_prints_lists_and_ward(xb_db, monkeypatch):
    cid = db.create_client(1001, name="Lan", requirements={
        "accepted_bedrooms": [2, 3], "accepted_areas": ["Hải Châu", "Thanh Khê"],
        "ward": "An Khê", "max_price": 15_000_000})
    ward_only = db.create_client(1001, name="Ward", requirements={
        "ward": "An Khê", "max_price": 15_000_000})
    plain = db.create_client(1001, name="Plain", requirements={
        "bedrooms": 2, "max_price": 15_000_000})
    for _ in range(10):
        _listing(1001, 2, "Hải Châu")
    monkeypatch.setattr(config, "BROKER_GROUP_ID", 123)
    monkeypatch.setattr(config, "BROADCAST_COOLDOWN_HOURS", 0)
    class Q:
        def __init__(self, client_id):
            self.from_user = type("U", (), {"id": 1001, "username": "owner"})()
            self.data = f"client:broadcast:{client_id}"
        async def answer(self): pass
        async def edit_message_text(self, *args, **kwargs): pass
    class Bot:
        def __init__(self): self.sent = []
        async def send_message(self, **kwargs):
            self.sent.append(kwargs)
            return type("M", (), {"message_id": 1})()
    bot = Bot()
    for client_id in (cid, ward_only, plain):
        asyncio.run(feat_match.match_broadcast_send(
            type("U", (), {"callback_query": Q(client_id)})(),
            type("C", (), {"bot": bot})()))
    # docs/design/xbroker-v1-spec-2026-10-21.md:151-154 defines every summary component.
    assert len(bot.sent) == 3, "bot thật phải đăng đủ tóm tắt cho cả ba khách"
    text, ward_text, plain_text = [item["text"] for item in bot.sent]
    assert "2PN" in text, "tóm tắt phải in số phòng đầu tiên"
    assert "3PN" in text, "tóm tắt phải in số phòng thứ hai"
    assert "Hải Châu" in text and "Thanh Khê" in text and "An Khê" in text, \
        "owner decision 21/10: summary prints areas and ward together; XB1 must update db.match.request_summary_line"
    assert "An Khê" in ward_text, "tóm tắt khách chỉ có phường phải in An Khê"
    assert "2PN" in plain_text, "tóm tắt khách thường phải in tiêu chí phòng"


@pytest.mark.xfail(strict=True, reason="XB1 sẽ từ chối giữ slot cho request mất client bằng no_inventory/403")
def test_missing_client_has_no_fit(xb_db):
    _listing(1002, 2, "Hải Châu")
    rid = create_match_request(1001, "cli:missing", "2PN")
    held = db.match.hold_slot(rid, 1002)
    api_result, api_code = api.hold_xbroker_slot(1002, rid)
    # docs/design/xbroker-v1-spec-2026-10-21.md:176-179: client mất phải là không có căn hợp ở XB1.
    assert held["kind"] != "held", "request mất client không được giữ slot"
    assert db.match.get_match_response(rid, 1002) is None, "request mất client không được ghi response"
    assert 400 <= api_code < 500 and api_code != 200, "API phải từ chối request mất client bằng mã 4xx"


@pytest.mark.xfail(strict=True, reason="XB1 sẽ đưa pets và status vào mọi khoá policy được đọc")
def test_criteria_function_names_every_field_the_policy_reads(xb_db):
    cid = db.create_client(1001, name="Lan", requirements={"bedrooms": 2})
    client = db.get_client(cid)
    client["pets"] = "có"
    client["status"] = "new"
    class Spy(dict):
        def __init__(self, data): super().__init__(data); self.read = set()
        def get(self, key, default=None): self.read.add(key); return super().get(key, default)
    spy = Spy(client)
    _listing(1001, 2, "Hải Châu")
    matching.client_matches(1001, spy)
    criteria = matching.client_criteria(spy)
    assert spy.read.issubset(set(criteria)), "criteria phải đặt tên mọi field mà policy đọc"


def test_request_criteria_includes_pets_and_status(xb_db):
    rid, _ = _request(xb_db, bedrooms=2, pets="có")
    criteria = request_criteria(get_match_request(rid))
    assert criteria["pets"] == "có" and criteria["status"] == "new", \
        "request criteria phải giữ cả pets và trạng thái client"


def test_request_helpers_rank_inventory_and_apply_score_gate(xb_db):
    _listing(1002, 2, "Hải Châu")
    rid, _ = _request(xb_db, bedrooms=2, district="Hải Châu", max_price=15_000_000)
    req = get_match_request(rid)
    result = request_matching_listings(req, responder_broker_id=1002)
    assert result["items"] and result["items"][0]["score"] >= 40, \
        "inventory phù hợp phải có ít nhất một căn đạt cổng điểm 40"
    assert request_has_matching_listing(req, responder_broker_id=1002, path=xb_db), \
        "helper kiểm inventory phải thấy căn phù hợp của broker 1002"


def test_request_has_matching_listing_returns_false_below_gate(xb_db):
    _listing(1002, 2, "Hải Châu")
    rid, _ = _request(xb_db, bedrooms=2, district="Hải Châu", max_price=15_000_000)
    req = get_match_request(rid)
    assert request_has_matching_listing(req, responder_broker_id=1002,
                                        minimum_score=101, path=xb_db) is False, \
        "căn không thể vượt cổng điểm 101"


def test_request_summary_line_is_privacy_safe(xb_db):
    rid, _ = _request(xb_db, bedrooms=2, max_price=15_000_000)
    line = request_summary_line(get_match_request(rid))
    assert "Lan" not in line and "15tr" in line, \
        "summary công khai phải ẩn tên khách nhưng giữ ngân sách 15tr"
