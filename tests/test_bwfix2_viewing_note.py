"""BWFIX2 C (broker-walk 28/11, kịch bản 18): sau khi môi giới chốt giờ, lịch xem không còn ghi
"Khách chưa chọn giờ, anh gọi khách để chốt giờ."."""
import datetime as dt

import pytest

from core import config
import db
from db import share as share_db
from db import vntime
from listings import write_core

BROKER = 90861


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "bwfix2_note.db"))
    db.init_db()
    db.get_or_create_broker(BROKER, "bwfix2", "BW Fix")
    yield


def _pending_booking():
    lid = db.create_listing(BROKER, status="submitted", parsed={"district": "Sơn Trà", "bedrooms": 2})
    date = (vntime.today() + dt.timedelta(days=2)).isoformat()
    result = share_db.booking_pending_viewing(
        {"broker_id": BROKER, "client_id": None, "listing_ids": [lid]},
        "sb:abc", "Lan", "0900000001", listing_id=lid,
        preferred_date=date, preferred_band="afternoon")
    assert result["ok"]
    vid = result["viewing_id"]
    assert "Khách chưa chọn giờ" in db.get_viewing(vid)["notes"]   # true while pending
    return vid


def test_confirm_with_hour_drops_no_time_note():
    vid = _pending_booking()
    result = write_core.confirm_viewing(BROKER, vid, source="bot", hour="14:00")
    assert result["ok"], result
    v = db.get_viewing(vid)
    assert v["status"] == "scheduled"
    assert "chưa chọn giờ" not in v["notes"]
    assert "Đặt từ trang chia sẻ" in v["notes"]          # provenance kept


def test_reschedule_drops_no_time_note():
    vid = _pending_booking()
    new_time = vntime.to_ts(dt.datetime.combine(vntime.today() + dt.timedelta(days=3),
                                                dt.time(10), tzinfo=vntime.VN_TZ))
    result = write_core.reschedule_viewing(BROKER, vid, new_time, source="bot")
    assert result["ok"], result
    assert "chưa chọn giờ" not in db.get_viewing(vid)["notes"]


def test_old_confirmed_row_never_shows_the_note():
    """Rows confirmed before the fix still carry the note in the DB: reads drop it."""
    vid = db.create_viewing(BROKER, client_name="Lan",
                            scheduled_at=vntime.to_ts(vntime.now()) + 86400,
                            notes="Đặt từ trang chia sẻ\nKhách chưa chọn giờ, anh gọi khách để chốt giờ.")
    assert db.get_viewing(vid)["notes"] == "Đặt từ trang chia sẻ"
    assert all("chưa chọn giờ" not in (v.get("notes") or "") for v in db.list_viewings(BROKER))
