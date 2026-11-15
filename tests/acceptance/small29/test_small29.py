"""SMALL29 acceptance (gaps measured 29/10 on main 22bd1fe).

B3  English listing: "available from 2026-11-01, 600 USD/month" -> available_from 2026-11-01
    (the availability note swallowed ", 600 usd/" so no date was read; sim L9).
B8  English client needs typed or pasted by the broker: pets and lease length are read
    like the Vietnamese text already is ("nuôi 1 con mèo, thuê 6 tháng" -> pets + 6).
B9  Mini app post page: the notice shown after "Tạo lại bài" keeps the same token gap
    from the post card as the outdated banner (it measured 0 px, REGEN commit 82cea2b).
"""
import pathlib
import re

import pytest

from ai import listing_ai
from db import client_rules

ROOT = pathlib.Path(__file__).resolve().parents[3]


@pytest.fixture(autouse=True)
def no_ai(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    listing_ai._CACHE.clear()


# --- B3 ------------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "For rent studio / 1BR / 2BR near beach, fully furnished, deposit 2 months, "
    "min lease 6 months, available from 2026-11-01, 600 USD/month, Son Tra, contact 0901234567",
    "2BR apartment Son Tra, available from 2026-11-01, 15 million VND/month",
    "1BR An Thuong. Available from 2026-11-01 - 9,000,000 VND/month.",
])
def test_available_from_followed_by_price(text):
    fields = listing_ai.read_listing(text)["fields"]
    assert fields.get("available_from") == "2026-11-01"


def test_usd_price_still_read_next_to_the_date():
    fields = listing_ai.read_listing(
        "Studio near My Khe, available from 2026-11-01, 600 USD/month, contact 0901234567")["fields"]
    assert fields.get("available_from") == "2026-11-01"
    assert fields.get("price_vnd") == 600 * 26_000        # READER-EN 23/10: fixed 26,000


def test_vietnamese_move_in_unchanged():
    fields = listing_ai.read_listing(
        "Cho thuê căn hộ 2PN Sơn Trà, trống từ 01/11/2026, giá 12tr/tháng, lh 0905123456")["fields"]
    assert fields.get("available_from") == "2026-11-01"


# --- B8 ------------------------------------------------------------------------

@pytest.mark.parametrize("text, months", [
    ("Looking for 1BR in An Thuong, budget 10 million, I have a small dog, lease 1 year", 12),
    ("Need a 2BR in Son Tra under 15 million, we have a cat, 6 month lease", 6),
    ("Studio near the beach, max 8 million, with my dog, for 3 months", 3),
])
def test_english_client_pets_and_lease(text, months):
    req = client_rules.read_client_requirements(text)
    assert req.get("pets"), req
    assert req.get("lease_months") == months, req


def test_english_client_without_pet_has_no_pet():
    req = client_rules.read_client_requirements(
        "Looking for 1BR in An Thuong, budget 10 million, lease 1 year")
    assert not req.get("pets")
    assert req.get("lease_months") == 12


def test_vietnamese_client_unchanged():
    req = client_rules.read_client_requirements(
        "Mình cần thuê căn 2PN Sơn Trà dưới 12tr, có nuôi 1 con mèo, thuê 6 tháng, dọn vào 15/11")
    assert req.get("pets") and req.get("lease_months") == 6
    assert req.get("max_price") == 12_000_000


# --- B9 ------------------------------------------------------------------------

def test_regen_notice_keeps_the_post_gap():
    js = (ROOT / "webapp" / "static" / "v2" / "pages-more.js").read_text(encoding="utf-8")
    m = re.search(r"regenBanner\s*=\s*([^;]+);", js)
    assert m, "regenBanner markup not found"
    assert "tn-banner--post-gap" in m.group(1)
