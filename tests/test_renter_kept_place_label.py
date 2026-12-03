"""Màn "Căn bạn đã ưng" (renter_kept.homes): tên phường/quận theo ngôn ngữ màn như màn đề xuất (renter_offers dùng
renter_rules.place_label). Lỗi 02/12: bản tiếng Anh vẫn ghi "Sơn Trà" trong khi các màn en khác ghi "Son Tra"."""
import json

from renter import renter_kept


class _Rows:
    def __init__(self, rows):
        self._rows = rows

    def fetchall(self):
        return self._rows

    def fetchone(self):
        return self._rows[0] if self._rows else None


class _Conn:
    def __init__(self, listing):
        self.listing = listing

    def execute(self, sql, args=()):
        if "FROM renter_shortlist" in sql:
            return _Rows([self.listing])
        return _Rows([])          # renter_debrief: no verdict


def _listing():
    return {"listing_id": 7, "id": 7, "status": "active", "photos": None,
            "parsed": json.dumps({"title": "The Monarchy", "district": "Sơn Trà", "ward": "An Hải Bắc",
                                  "price_vnd": 11_000_000})}


def _area(lang):
    homes = renter_kept.homes(_Conn(_listing()), {"id": "rr:x"}, lang)
    assert len(homes) == 1
    return homes[0]["area_label"]


def test_english_screen_folds_marks_like_other_english_screens():
    assert _area("en") == "An Hai Bac · Son Tra"


def test_vietnamese_screen_keeps_marks():
    assert _area("vi") == "An Hải Bắc · Sơn Trà"
