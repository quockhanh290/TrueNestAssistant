"""PRICEDAILY: bài ghi CẢ giá ngày/đêm/tuần lẫn giá tháng phải lấy giá THÁNG; bài chỉ có giá
ngày/đêm/tuần vẫn để trống (PRICEFIX 2/11). Dòng giá lấy nguyên văn từ tin RID thật
(grp:28515733538080183, grp:28669291096057759, grp:28628229966830539)."""
import pytest

from ai import listing_ai
from intake import parser

REAL_4M_DAILY = "• Daily: 4 million VND/day\n• Monthly: 25 million VND/month – water included"
REAL_NIGHT_RANGE = ("💰 Daily rental: from 400,000 – 700,000 VND/night\n"
                    "🏡 Monthly rental: from 5,000,000 – 10,000,000 VND/month")
REAL_VI = "💰 Giá thuê theo ngày: 800K – 1,2 triệu/ngày đêm\n💰 Giá thuê theo tháng: 10 – 13 triệu/tháng"


@pytest.mark.parametrize("text, want", [
    ("Cho thuê villa Hòa Tiến\n" + REAL_4M_DAILY, 25_000_000),
    ("Cho thuê villa\nDaily 4tr/ngày, Monthly 25tr", 25_000_000),
    ("Cho thuê căn hộ\ngiá ngày 500k, giá tháng 7tr", 7_000_000),
    ("Cho thuê căn hộ\nGiá thuê: 7tr/tháng, 500k/ngày", 7_000_000),
    ("For rent\n$50/night, $900/month", 900 * 26_000),
    (REAL_VI, 10_000_000),
    ("Rent\n6,000,000 VND/week\n20,000,000 VND/month", 20_000_000),
])
def test_both_rates_take_monthly(text, want):
    assert parser.parse_price(text)[0] == want


@pytest.mark.parametrize("text", [
    "For rent\nNightly rate: 800k per night",
    "Studio for rent, Daily: 4 million VND/day",
    "For rent 6,000,000 VND/night",
    "Cho thuê 5 million per week",
])
def test_only_short_rate_stays_unread(text):
    assert parser.parse_price(text)[0] is None


@pytest.mark.parametrize("text, want", [
    ("Cho thuê căn hộ\nGiá thuê: 12tr/tháng", 12_000_000),
    ("For rent\nPrice: 12M VND/month, weekly cleaning", 12_000_000),
    ("Cho thuê\nMonthly: 25 million VND/month", 25_000_000),
])
def test_monthly_only_unchanged(text, want):
    assert parser.parse_price(text)[0] == want


def test_real_night_range_is_not_the_rent():
    value = parser.parse_price(REAL_NIGHT_RANGE)[0]
    assert value is not None and value >= 5_000_000, value


def test_ai_daily_value_does_not_override_monthly(monkeypatch):
    text = "Cho thuê villa Hòa Tiến\n" + REAL_4M_DAILY
    listing_ai._CACHE.clear()
    monkeypatch.setattr(listing_ai, "_call_model", lambda _t: {"price_vnd": 4_000_000})
    assert listing_ai.read_listing(text)["fields"].get("price_vnd") == 25_000_000
    listing_ai._CACHE.clear()
    monkeypatch.setattr(listing_ai, "_call_model", lambda _t: {"price_vnd": 25_000_000})
    assert listing_ai.read_listing(text)["fields"].get("price_vnd") == 25_000_000
