"""XBROKER2 không có giữ suất 60 phút (Khanh quyết 17/11: "bỏ giữ suất 60 phút").

Đo 27/11: phần lõi đã theo đúng quyết định (db.match.propose_refusal bỏ kiểm hết giờ với XBROKER2,
danh sách yêu cầu để has_slot=False, release_expired_slots bỏ qua XBROKER2), nhưng còn hai chỗ sót:
- GET /api/propose (webapp/api.py get_propose) vẫn tính hạn 60 phút từ lúc giữ chỗ: trả
  slot_minutes_left=60, và sau 60 phút trả slot_expired=True / request.expired=True, trong khi
  gửi căn vẫn được (màn hình báo hết giờ nhưng máy chủ vẫn nhận).
- Tin báo người giữ chỗ khi khách đổi nhu cầu (db.match.sync_requirement_change) vẫn nói
  "đặt lại đủ 60 phút".
Yêu cầu cũ (không qua XBROKER2) giữ nguyên luật 60 phút: có test đối chứng.
"""
import time

import pytest

import db
from core import config
from db.match import create_match_request
from webapp import api as web_api

OWNER, HOLDER, OTHER = 2001, 2002, 2003


@pytest.fixture
def xb(tmp_path, monkeypatch):
    path = str(tmp_path / "xb2_timer.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    for uid in (OWNER, HOLDER, OTHER):
        db.get_or_create_broker(uid, f"b{uid}", f"B{uid}")
        db.update_broker(uid, tier="pro")
    for beds, photos in ((2, ["1", "2", "3"]), (3, ["4", "5", "6"])):
        db.create_listing(HOLDER, status="submitted", parsed={
            "price_vnd": 12_000_000, "bedrooms": beds, "district": "Hải Châu"},
            raw_text="x" * 80, photo_file_ids=photos)
    cid = db.create_client(OWNER, name="Lan", urgency="urgent",
                           requirements={"bedrooms": 2, "district": "Hải Châu", "budget_max": 15_000_000})
    posted = db.xbroker.post_xbroker_request(OWNER, cid, "web")
    assert posted["ok"], posted
    return path, cid, posted["request_id"]


def _age_hold(path, rid, broker, minutes):
    with db.core.connect(path) as conn:
        conn.execute("UPDATE match_responses SET created_at=? WHERE request_id=? AND responder_broker_id=?",
                     (time.time() - minutes * 60, rid, broker))
        conn.commit()


def _propose_screen(rid):
    body = web_api.get_propose(HOLDER, rid)
    body = body[0] if isinstance(body, tuple) else body
    assert body.get("x2") is True and body.get("has_slot") is True, body
    return body


def test_propose_screen_shows_no_countdown_for_an_xbroker2_hold(xb):
    _, _, rid = xb
    held = web_api.hold_xbroker_slot(HOLDER, rid)
    held = held[0] if isinstance(held, tuple) else held
    assert held.get("kind") == "held", held
    body = _propose_screen(rid)
    assert body.get("slot_minutes_left") is None, "XBROKER2 không có giữ suất: không được hiện đồng hồ 60 phút"


def test_propose_screen_is_not_expired_after_61_minutes(xb):
    path, _, rid = xb
    web_api.hold_xbroker_slot(HOLDER, rid)
    _age_hold(path, rid, HOLDER, 61)
    body = _propose_screen(rid)
    assert body.get("slot_expired") is False, "màn đề xuất báo hết giờ dù máy chủ vẫn nhận căn"
    assert (body.get("request") or {}).get("expired") is False, body.get("request")
    assert db.match.propose_refusal(HOLDER, db.match.get_match_request(rid), []) is None or \
        db.match.propose_refusal(HOLDER, db.match.get_match_request(rid), [])["kind"] != "slot_expired"


def test_need_change_message_does_not_promise_60_minutes(xb):
    path, cid, rid = xb
    web_api.hold_xbroker_slot(HOLDER, rid)
    db.update_client(cid, path=path, bedrooms=3)
    notices = db.match.sync_requirement_change(rid, now=time.time() + 301, path=path)   # gom 5 phút
    holder = [n for n in notices if n["kind"] == "sync_holder" and n["broker_id"] == HOLDER]
    assert holder, f"người giữ chỗ phải được báo khách đổi nhu cầu: {notices}"
    assert "60 phút" not in holder[0]["text_vi"], holder[0]["text_vi"]


def test_old_style_request_keeps_its_60_minute_slot(xb):
    """Đối chứng: yêu cầu không qua XBROKER2 vẫn có hạn 60 phút trên màn đề xuất."""
    path, _, _ = xb
    cid = db.create_client(OWNER, name="Hoa", requirements={"bedrooms": 2, "district": "Hải Châu"})
    rid = create_match_request(OWNER, cid, "2PN Hải Châu")
    assert db.match.hold_slot(rid, HOLDER)["kind"] == "held"
    body = web_api.get_propose(HOLDER, rid)
    body = body[0] if isinstance(body, tuple) else body
    assert body.get("x2") is not True
    assert isinstance(body.get("slot_minutes_left"), int) and 59 <= body["slot_minutes_left"] <= 60, body
