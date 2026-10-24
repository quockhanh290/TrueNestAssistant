"""READERFIX gaps left for after A+B (gate round 4). Strict xfail: each test
turns into XPASS (and fails) the day the gap is closed, so the mark must be
removed then. Every text is written for these tests; none is copied from a
real post. RentInDanang posts with the shape, read only: item 1 one post,
item 2 none counted, item 3 one post, item 4 none counted.
"""
import pytest

from rf_harness import Harness, bedroom_choices

PHONE = " LH 0905123456"

pytestmark = pytest.mark.xfail(strict=True, reason="READERFIX after A+B")


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def test_price_after_studio_with_an_en_dash_is_a_multi_unit_sign(h):
    # the price sign accepts ":" and "-" only; "–" (en dash) is missed
    text = ("Studio on 8th floor – 13,000,000 VND/month\n"
            "1-bedroom penthouse – 21,000,000 VND/month" + PHONE)
    for got in (h.paste_listing(7401, text), h.web_listing(text)):
        assert got.get("bedrooms") is None, got


def test_client_house_only_no_apartments_no_studios_is_a_house_client(h):
    got = h.web_client("house only (no apartments, no studios), Son Tra")
    assert got.get("property_type") == "house", got


def test_listing_one_bedroom_apartment_naming_a_gym_studio_is_an_apartment(h):
    text = ("1-bedroom apartment Son Tra, 11tr\n"
            "Get a special gym offer at Element Studio" + PHONE)
    for got in (h.paste_listing(7401, text), h.web_listing(text)):
        assert (got.get("property_type"), got.get("bedrooms")) == ("apartment", 1.0), got


def test_client_two_slash_three_br_keeps_both_counts(h):
    got = h.web_client("need 2/3br Son Tra")
    assert {str(x).rstrip("+") for x in bedroom_choices(got)} == {"2", "3"}, got
