"""VNTODAY (Khanh 02/12/2026): nhãn trống của căn tính "hôm nay" theo giờ Việt Nam, không theo ngày máy chủ.
Máy chủ Windows ở Calgary chậm 14 giờ: căn trống từ hôm nay (giờ VN) từng hiện chip «Từ 02/12» thay «Trống ngay»."""
import datetime as dt

from db import vntime
from listings import listing_codes


class _HostDate(dt.date):
    """Ngày của máy chủ Calgary lúc 20:00 ngày 01/12 = 10:00 ngày 02/12 ở Việt Nam."""
    @classmethod
    def today(cls):
        return dt.date(2026, 12, 1)


def test_listing_free_from_vn_today_reads_trong_ngay_while_host_is_still_yesterday(monkeypatch):
    monkeypatch.setattr(listing_codes, "date_type", _HostDate)
    monkeypatch.setattr(vntime, "today", lambda: dt.date(2026, 12, 2))
    got = listing_codes.availability({"available_from": "2026-12-02"}, "active")
    assert got["state"] == "now" and got["label"] == "Trống ngay", got
    later = listing_codes.availability({"available_from": "2026-12-03"}, "active")
    assert later["state"] == "dated" and later["label"] == "Từ 03/12", later


def test_explicit_today_still_wins():
    got = listing_codes.availability({"available_from": "2026-12-02"}, "active", today="2026-12-01")
    assert got["label"] == "Từ 02/12", got
