"""Bản tin thị trường: khối trong tin bot sáng và bản sáng Thứ Hai (đặc tả mục 6).

Đỏ tới khi có db/market/bulletin.py và tham số market_lines/market_buttons của build_morning_brief (lô L4).
"""
import datetime as dt
import importlib
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import market_bulletin_fixture as F  # noqa: E402

from db import vntime  # noqa: E402

SUN = dt.datetime(2026, 11, 29, 8, 5, tzinfo=vntime.VN_TZ)    # data_day 28/11 = hôm qua
MON = dt.datetime(2026, 11, 30, 8, 5, tzinfo=vntime.VN_TZ)


def _mod(name):
    try:
        return importlib.import_module(name)
    except ImportError as e:
        pytest.fail(f"thiếu module {name} (đặc tả mục 11): {e}")


@pytest.fixture
def market(tmp_path):
    def make(**kw):
        return _mod("db.market.store").load_market(F.build_market_db(str(tmp_path / "m" / "market.db"), **kw))
    return make


def _block(m, listings, now=SUN):
    return _mod("db.market.bulletin").morning_block(7001, now, market=m, listings=listings)


def test_day_block_has_price_line_and_repost_line_like_image_01(market):
    b = _block(market(), F.broker_listings())
    assert b is not None
    assert b["n"] == len(b["lines"]) == 2
    price, repost = b["lines"]
    assert "3 khách mới tìm" in price and "2PN Võ Nguyên Giáp" in price and "71,2%" in price   # 100 − 28,8 = 71,2 (Khanh 11/12: một số lẻ mọi chỗ)
    assert "3 khách mới tìm" in repost and "Studio Nguyễn Văn Thoại" in repost
    assert b["button"] == {"text": "Xem việc nên làm", "web_app": "/market"}


def test_day_block_records_its_compute_time(market):
    b = _block(market(), F.broker_listings())
    assert b["computed_at"].startswith("2026-11-29T08:05")
    assert any("08:05" in line for line in b["lines"] + [b.get("stamp", "")])


def test_no_block_when_there_is_nothing_to_do(market):
    lst = [{"id": "tg:zzzzzzzzzzz1", "title": "Căn xa", "price_m": 15.0, "bed": "2", "district": "Liên Chiểu",
            "fields": {"wifi": True, "quiet": True, "lease_term": True, "deposit": True}}]
    assert _block(market(), lst) is None
    assert _block(market(), []) is None


def test_no_block_when_yesterday_numbers_are_missing_or_thin(market):
    assert _block(None, F.broker_listings()) is None
    assert _block(market(data_day="2026-11-27"), F.broker_listings()) is None
    assert _block(market(status="thieu_cau"), F.broker_listings()) is None


def test_monday_block_lists_week_cards_and_market_line(market):
    mod = _mod("db.market.bulletin")
    assert mod.monday_block(7001, SUN, market=market(), listings=F.broker_listings()) is None
    b = mod.monday_block(7001, MON, market=market(data_day="2026-11-29"), listings=F.broker_listings())
    assert b is not None
    assert b["lines"][0].startswith("📈 Tuần") and "5 việc nên làm" in b["lines"][0]
    assert any(line.startswith("Thị trường: 57,0%") for line in b["lines"])  # Khanh 11/12: một số lẻ mọi chỗ
    assert b["button"] == {"text": "Bản tin thị trường tuần", "web_app": "/market/thitruong"}
    assert b["computed_at"].startswith("2026-11-30T08:05")


def test_morning_brief_accepts_market_block_and_puts_it_last():
    from db import remind_digests
    out = remind_digests.build_morning_brief(
        "anh", ["• Xem căn lúc 14:00"], [],
        demand_lines=["• 5 người đang tìm"],
        market_lines=["• 3 khách mới tìm 2 phòng ngủ Sơn Trà"],
        market_buttons=[{"text": "Xem việc nên làm", "web_app": "/market"}])
    assert out is not None
    text, buttons = out
    assert text.index("3 khách mới tìm") > text.index("5 người đang tìm")
    assert {"text": "Xem việc nên làm", "web_app": "/market"} in buttons


def test_morning_brief_without_market_block_is_unchanged():
    from db import remind_digests
    args = ("anh", ["• Xem căn lúc 14:00"], [])
    try:
        with_empty = remind_digests.build_morning_brief(*args, market_lines=(), market_buttons=())
    except TypeError as e:
        pytest.fail(f"build_morning_brief chưa nhận market_lines/market_buttons: {e}")
    assert with_empty == remind_digests.build_morning_brief(*args)
