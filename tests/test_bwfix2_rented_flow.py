"""BWFIX2 A + B + D (broker-walk 28/11, kịch bản 21 + 19).

A: sau "Đánh dấu đã cho thuê" -> Ghi giao dịch: căn vừa thuê + khách đã được gửi / có lịch xem căn đó
   đứng đầu gợi ý; chọn khách thì chính căn vừa thuê có trong danh sách tin.
B: căn vừa thuê còn lịch xem sắp tới -> bot báo + nút hủy từng lịch (không tự hủy, không nhắn khách);
   danh sách khách không ghi "hẹn xem" cho khách đã đóng.
D: /viewings ghi tên căn của mỗi lịch.
"""
import asyncio
import datetime as dt

import pytest

from core import config
import db
from db import vntime
from broker_clients import feat_deals, feat_viewings
from listings import feat_listings, feat_rented_msg
from parity_helpers import bot_call

BROKER = 90862


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "bwfix2_rented.db"))
    db.init_db()
    db.get_or_create_broker(BROKER, "bwfix2", "BW Fix")

    async def no_delay(update):
        return None
    monkeypatch.setattr(feat_listings, "natural_delay", no_delay)
    yield


def _labels(markup):
    return [(b.text, getattr(b, "callback_data", None)) for row in markup.inline_keyboard for b in row]


def _world():
    lid = db.create_listing(BROKER, status="submitted",
                            parsed={"district": "Sơn Trà", "bedrooms": 2, "property_type": "apartment",
                                    "price_vnd": 16_000_000})
    other = db.create_listing(BROKER, status="submitted",
                              parsed={"district": "Hải Châu", "bedrooms": 1, "price_vnd": 9_000_000})
    lan = db.create_client(BROKER, name="Lan", phone="0900000001")
    hung = db.create_client(BROKER, name="Hùng", phone="0900000002")
    db.record_sent_listings(lan, [lid], broker_id=BROKER)
    db.record_sent_listings(hung, [other], broker_id=BROKER)
    at = vntime.to_ts(dt.datetime.combine(vntime.today() + dt.timedelta(days=1), dt.time(14),
                                          tzinfo=vntime.VN_TZ))
    vid = db.create_viewing(BROKER, client_id=lan, client_name="Lan", listing_ids=[lid], scheduled_at=at)
    return lid, other, lan, hung, vid


def _mark_rented(lid):
    data = feat_rented_msg._mark_data({"id": lid}, "rented")
    return asyncio.run(bot_call(feat_listings.mark_rented, BROKER, callback=data))


def test_rented_home_and_its_client_lead_the_deal_suggestions():
    lid, other, lan, hung, vid = _world()
    assert db.suggested_deal_pairs(BROKER) == []          # nothing rented yet, nobody negotiating
    _mark_rented(lid)
    pairs = db.suggested_deal_pairs(BROKER)
    assert [(p["client"]["id"], p["listing"]["id"]) for p in pairs][:1] == [(lan, lid)]
    out = asyncio.run(bot_call(feat_deals.deal_new, BROKER, callback="deal:new"))
    text, markup = out[-1]["text"], out[-1]["markup"]
    assert "Chưa có cặp gợi ý" not in text
    assert "Lan" in text and "căn vừa cho thuê" in text
    assert ("1. Lan", f"deal:pick:{lan}:{lid}") in _labels(markup)


def test_pick_client_lists_the_home_just_rented_first():
    lid, other, lan, hung, vid = _world()
    _mark_rented(lid)
    out = asyncio.run(bot_call(feat_deals.deal_pick_client, BROKER, callback=f"deal:mc:{lan}"))
    datas = [d for _, d in _labels(out[-1]["markup"]) if d and d.startswith("deal:ml:")]
    assert datas[0] == f"deal:ml:{lid}"


def test_viewing_link_alone_is_enough_for_the_suggestion():
    """A client who only booked a viewing (never sent the home) is still paired."""
    lid = db.create_listing(BROKER, status="submitted", parsed={"district": "Sơn Trà", "bedrooms": 2})
    mai = db.create_client(BROKER, name="Mai")
    db.create_viewing(BROKER, client_id=mai, client_name="Mai", listing_ids=[lid],
                      scheduled_at=vntime.to_ts(vntime.now()) + 86400)
    _mark_rented(lid)
    assert [(p["client"]["id"], p["listing"]["id"]) for p in db.suggested_deal_pairs(BROKER)] == [(mai, lid)]


def test_rented_home_with_open_viewing_asks_to_cancel_and_cancels_nothing():
    lid, other, lan, hung, vid = _world()
    out = _mark_rented(lid)
    sends = [m for m in out if m["kind"] == "send"]
    notice = next(m for m in sends if "lịch xem sắp tới" in m["text"])
    assert "Lan" in notice["text"] and "Đã hẹn" in notice["text"]
    assert "chưa hủy" in notice["text"] and "thông báo cho khách" in notice["text"]
    assert any(d == f"vw:del:{vid}" for _, d in _labels(notice["markup"]))
    assert all(m.get("chat_id") == BROKER for m in sends)    # only the broker is told
    assert db.get_viewing(vid)["status"] == "scheduled"     # not cancelled by itself
    # the button opens the usual confirmation, it does not cancel on the first tap
    out = asyncio.run(bot_call(feat_viewings.vw_delete, BROKER, callback=f"vw:del:{vid}"))
    assert out[-1]["text"].startswith("Hủy lịch xem Lan")
    assert db.get_viewing(vid)["status"] == "scheduled"


def test_rented_home_without_viewing_sends_no_notice():
    lid, other, lan, hung, vid = _world()
    out = _mark_rented(other)
    assert not any("lịch xem sắp tới" in (m.get("text") or "") for m in out)


def test_closed_client_shows_no_next_viewing_on_the_list():
    from webapp import api_clients_deals
    lid, other, lan, hung, vid = _world()
    db.update_client(lan, broker_id=BROKER, status="rented")
    body, status = api_clients_deals.list_clients_api(BROKER)
    assert status == 200
    assert {c["id"]: c for c in body["clients"]}[hung]["next_viewing"] is None    # no viewing at all
    rows = {c["id"]: c for c in body["clients"]}
    assert rows[lan]["following"] is False and rows[lan]["next_viewing"] is None


def test_next_viewing_skips_a_past_open_viewing():
    lid, other, lan, hung, vid = _world()
    db.create_viewing(BROKER, client_id=lan, client_name="Lan", listing_ids=[lid],
                      scheduled_at=vntime.to_ts(vntime.now()) - 3 * 86400)
    assert db.client_next_viewings(BROKER)[lan] == db.get_viewing(vid)["scheduled_at"]


def test_viewings_list_names_the_home():
    lid, other, lan, hung, vid = _world()
    text, _ = feat_viewings._viewings_list(BROKER)
    assert "Lan · 2PN" in text and "Sơn Trà" in text
    _mark_rented(lid)
    text, _ = feat_viewings._viewings_list(BROKER)
    assert "(đã thuê)" in text
