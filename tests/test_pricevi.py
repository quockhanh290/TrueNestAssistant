"""PRICEVI: Vietnamese short-rate rejection and monthly range selection."""
import pytest

from ai import listing_ai
from intake import parser


@pytest.mark.parametrize("text", [
    "Cho thuê căn hộ gần biển, giá 500k/ngày.",
    "Studio đầy đủ nội thất, giá 500k/đêm.",
    "Nhà nguyên căn cho thuê 1tr/ngày.",
    "Căn hộ dịch vụ giá 3 triệu/tuần.",
    "Phòng đẹp, gia 400k 1 dem.",
])
def test_vietnamese_daily_only_has_no_monthly_price(text):
    assert parser.parse_price(text) == (None, None)


@pytest.mark.parametrize("text, expected", [
    ("Cho thuê căn hộ, 500k/ngày, giá tháng 9tr/tháng.", 9_000_000),
    ("Căn hộ sát biển: 1 triệu/đêm; thuê tháng 12 triệu/tháng.", 12_000_000),
    ("Nhà đẹp, gia ngay 700k, gia thang 10tr/thang.", 10_000_000),
    ("Studio: 3 triệu/tuần, giá thuê tháng 8 triệu.", 8_000_000),
    ("Phòng mới, 400k 1 đêm; giá tháng 7tr.", 7_000_000),
])
def test_vietnamese_daily_and_monthly_keeps_monthly_price(text, expected):
    assert parser.parse_price(text)[0] == expected


@pytest.mark.parametrize("text", [
    "5-10tr",
    "Căn hộ gần biển, giá thuê 5–10 triệu/tháng.",
    "Nhà nguyên căn cho thuê từ 5 đến 10tr.",
])
def test_vietnamese_monthly_range_uses_lower_bound(text):
    assert parser.parse_price(text)[0] == 5_000_000


@pytest.mark.parametrize("text, expected", [
    ("Cho thuê căn hộ giá 5tr.", 5_000_000),
    ("Căn hộ đẹp, giá 5 triệu/tháng.", 5_000_000),
    ("Studio trung tâm giá 12.5tr.", 12_500_000),
    ("Apartment for rent, price 500 USD.", 13_000_000),
])
def test_normal_monthly_prices_remain_unchanged(text, expected):
    assert parser.parse_price(text)[0] == expected


def test_ai_guard_rejects_vietnamese_daily_only_price(monkeypatch):
    text = "Cho thuê studio Sơn Trà, đầy đủ nội thất, giá 500k/ngày."
    listing_ai._CACHE.clear()
    monkeypatch.setattr(listing_ai, "_call_model", lambda _text: {"price_vnd": 500_000})
    result = listing_ai.read_listing(text)
    # ai/listing_ai.py:832-834 rebuilds fields and missing from REQUIRED_LISTING_FIELDS.
    assert result["fields"].get("price_vnd") is None
    assert "price_vnd" in result["missing"]
