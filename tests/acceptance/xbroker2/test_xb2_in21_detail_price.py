"""IN-21 follow-up (coordinator 19/11): the mini app listing DETAIL screen printed UI.fmtPrice(d.price_vnd) ("10tr") although the
API already returns `price` ("10–12tr").  Rule: the detail shows the API's `price` text when there is one, falls back to
fmtPrice(price_vnd) when there is not, and the string equals what the bot card prints (one shared formatter).
Meaning only: the page is rendered by the real renderDetail in node, the bot string comes from the real confirm summary."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests"))
from test_xb2_in21 import _card, _make, h  # noqa: E402,F401
from cx_harness import OWNER  # noqa: E402
from test_listing_detail_layout import node_detail  # noqa: E402


def _num(html):
    m = re.search(r'<span class="tn-num">(.*?)</span>', html)
    assert m, "the detail price element is there"
    return m.group(1)


def _api_detail(h, lid):
    status, body = h.web("GET", f"/api/listing/{lid}", uid=OWNER)
    assert status == 200, body
    return body if "price" in body else body["listing"]


def test_detail_shows_the_range_the_api_sends_and_the_bot_prints_it_too(h):
    lid = _make(h, "10~12tr")
    d = _api_detail(h, lid)
    assert d["price"] == "10–12tr", "harness: the API carries the range"
    shown = _num(node_detail(d)["detail"])
    _line, summary = _card(lid)
    assert shown == "10–12tr", ("mini app detail drops the range", shown)
    assert f"Giá: {shown}/tháng" in summary, ("bot and mini app print different prices", shown, summary)


def test_detail_without_a_range_still_matches_the_bot(h):
    lid = _make(h, "10tr")
    d = _api_detail(h, lid)
    shown = _num(node_detail(d)["detail"])
    _line, summary = _card(lid)
    assert shown == "10tr" and f"Giá: {shown}/tháng" in summary, (shown, summary)


@pytest.mark.parametrize("price_vnd,want", [(10_000_000, "10tr"), (12_500_000, "12,5tr"), (None, "Chưa có giá")])
def test_detail_falls_back_to_the_formatter_when_the_api_has_no_price_text(h, price_vnd, want):
    """Older API payloads (or a cached page) carry only price_vnd."""
    d = {"id": "tg:1", "price_vnd": price_vnd, "description": "", "quality_rows": []}
    assert _num(node_detail(d)["detail"]) == want
