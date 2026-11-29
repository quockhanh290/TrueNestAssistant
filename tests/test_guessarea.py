"""GUESSAREA (Khanh 29/11): district read from a NAMED AREA is no guess; "hai phòng tắm" is no road."""
import pytest

from ai import listing_ai
from db import listing_rules
from intake import parser

EURO = "Cho thuê căn hộ khu Euro Village, 2PN, giá 12 triệu/tháng, liên hệ 0905123456"   # ward An Hải != district Sơn Trà
STREET = ("Cho thuê căn hộ 1PN đường Lương Thế Vinh, full nội thất, giá 7tr/tháng, liên hệ 0905123456")


def _read(monkeypatch, text, ai):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(listing_ai, "_call_model", lambda t, **kw: dict(ai))
    listing_ai._CACHE.clear()
    return listing_ai.read_listing(text)


@pytest.mark.parametrize("ai_district", ["Sơn Trà", None])
def test_named_area_with_other_ward_is_not_a_guess(monkeypatch, ai_district):
    res = _read(monkeypatch, EURO, {"district": ai_district, "price_vnd": 12_000_000, "bedrooms": 2,
                                   "property_type": "apartment"})
    assert res["fields"].get("district") == "Sơn Trà"
    assert res["fields"].get("ward") not in (None, "Sơn Trà")
    assert listing_rules.guessed_area_fields(res["confidence"]) == [] or \
        "district" not in listing_rules.guessed_area_fields(res["confidence"])


def test_street_table_district_is_still_a_guess(monkeypatch):
    res = _read(monkeypatch, STREET, {"street": "Lương Thế Vinh", "district": None, "price_vnd": 7_000_000,
                                     "bedrooms": 1, "property_type": "apartment"})
    assert res["fields"].get("district") == "Sơn Trà"
    assert "district" in listing_rules.guessed_area_fields(res["confidence"])


@pytest.mark.parametrize("text", [
    "Cho thuê nhà 2 phòng ngủ hai phòng tắm giá 10 triệu 0905123456",
    "Cho thuê nhà 2PN hai phong tam giá 10 triệu 0905123456",
    "Nhà hai phòng ngủ, hai phòng khách, giá 10 triệu 0905123456",
])
def test_two_rooms_is_not_hai_phong_street(text):
    assert parser.parse_listing(text)["fields"].get("street") is None


@pytest.mark.parametrize("text", [
    "Cho thuê nhà đường Hải Phòng 2PN giá 10 triệu 0905123456",
    "Nha duong Hai Phong 2PN 10tr 0905123456",
])
def test_real_hai_phong_street_still_read(text):
    assert parser.parse_listing(text)["fields"].get("street") == "Đường Hải Phòng"
