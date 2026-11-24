"""Khối giá so với thị trường (mẫu A, Khanh chọn 23/11/2026): API thêm median/p25/p75/min/max (chỉ THÊM khoá).

Khoá cũ của listing_market_summary giữ nguyên: vs_median_pct, count, label_vi, source, source_label_vi.
"""
from geo import market

KEY = ("Hải Châu", 2, "apartment")
PARSED = dict(district="Hải Châu", bedrooms=2, property_type="apartment", price_vnd=13_000_000)


def _cells(prices):
    return {KEY: list(prices)}


def test_insight_has_min_and_max_of_the_cell():
    got = market.get_market_insight(PARSED, cells=_cells([10_500_000, 11_000_000, 12_000_000, 14_000_000, 15_000_000]))
    assert not got.get("insufficient_data")
    assert got["min"] == 10_500_000 and got["max"] == 15_000_000
    assert got["p25"] == 11_000_000 and got["median"] == 12_000_000 and got["p75"] == 14_000_000


def test_insight_old_keys_unchanged():
    got = market.get_market_insight(PARSED, cells=_cells([10, 11, 12, 14, 15]))
    for key in ("median", "p25", "p75", "count", "vs_median_pct", "label", "level"):
        assert key in got, key


def test_summary_adds_range_keys_and_keeps_old_ones(monkeypatch):
    monkeypatch.setattr(market, "_market_cells", lambda path=None, exclude_id=None: _cells(
        [10_500_000, 11_000_000, 12_000_000, 14_000_000, 15_000_000]))
    got = market.listing_market_summary({"id": 1, "parsed": dict(PARSED)})
    assert got is not None
    for key in ("vs_median_pct", "count", "label_vi", "source", "source_label_vi"):
        assert key in got, key
    assert got["median"] == 12_000_000 and got["p25"] == 11_000_000 and got["p75"] == 14_000_000
    assert got["min"] == 10_500_000 and got["max"] == 15_000_000
    assert got["price"] == 13_000_000, "giá căn đang xem, để vẽ chấm trên thanh"
    assert got["vs_median_pct"] == round((13 - 12) / 12 * 100, 1)


def test_summary_none_when_too_few_comparables(monkeypatch):
    monkeypatch.setattr(market, "_market_cells", lambda path=None, exclude_id=None: _cells([10, 11, 12]))
    assert market.listing_market_summary({"id": 1, "parsed": dict(PARSED)}) is None
