"""AI trả tên đường thiếu số ("An Thượng" cho "An Thượng 4") không được đè đường có số
của parser (thử Telegram thật 5/11, kịch bản 4; 224 nhóm đường "<tên> <số>" ở Đà Nẵng)."""

import pytest

from ai import listing_ai


def _read(monkeypatch, text, ai_street):
    listing_ai._CACHE.clear()
    monkeypatch.setattr(listing_ai, "_call_model", lambda _text: {"street": ai_street})
    return listing_ai.read_listing(text)["fields"].get("street")


@pytest.mark.parametrize("text, ai_street, want", [
    ("Cho thuê căn hộ 1 phòng ngủ đường An Thượng 4, giá 9tr/tháng", "An Thượng", "4"),
    ("Cho thuê căn hộ 1 phòng ngủ đường An Thượng 4, giá 9tr/tháng", "Đường An Thượng", "4"),
    ("Cho thuê nhà đường Hòa Phú 7, giá 6tr", "Hòa Phú", "7"),
    ("Cho thuê phòng đường Xuân Thiều 12, giá 3tr", "Xuân Thiều", "12"),
])
def test_ai_street_missing_number_keeps_parser_number(monkeypatch, text, ai_street, want):
    street = _read(monkeypatch, text, ai_street)
    assert street and street.rstrip().endswith(" " + want), street


def test_ai_full_numbered_street_unchanged(monkeypatch):
    street = _read(monkeypatch, "Cho thuê căn hộ đường An Thượng 4, giá 9tr", "An Thượng 4")
    assert street and street.endswith("An Thượng 4"), street


def test_no_number_in_text_does_not_invent_one(monkeypatch):
    street = _read(monkeypatch, "Cho thuê căn hộ khu phố An Thượng, giá 9tr", "An Thượng")
    assert not street or not street[-1].isdigit(), street
