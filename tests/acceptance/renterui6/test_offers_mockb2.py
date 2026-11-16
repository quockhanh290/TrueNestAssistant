"""Offers cards + heading, MOCKB2 15/11 (owner ok): amenity chips on list cards (server field amenity_chips), the heading
names the broker (1 broker: "<name> chon", >= 2: "<name> + N moi gioi chon"), exact words in vi and en. Real Chromium + server."""
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
for _d in ("renterui2", "c2", "cb3", "compare"):
    _p = str(_HERE.parent / _d)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from rui2_harness import L, app, home_detail, page_of, phone, prod, rw  # noqa: E402,F401  (fixtures)
from cb3_harness import N1  # noqa: E402


def _codes():
    return sorted(prod("listings.listing_codes").codes("amenities"))


def _one(rw, app, amenities, lang="vi"):
    rid, mr, lid = rw.one_home_request(L, lang=lang, building_name="Monarchy", amenities=amenities, area_m2=68,
                                       bedrooms=2, bathrooms=2, floor_number=7)
    return rid, mr, page_of(app, rid)


def test_amenity_chips_are_at_most_three_and_equal_the_detail_labels(app, rw):
    codes = _codes()
    assert len(codes) >= 5, "control: enough amenity codes to exceed the cap"
    rid, _, page = _one(rw, app, codes[:5])
    home = page["homes"][0]
    detail = home_detail(app, rid, home["key"])
    assert len(detail["amenities"]) == 5, "control: the detail page lists all five"
    assert len(home["amenity_chips"]) == 3
    assert home["amenity_chips"] == detail["amenities"][:3], "same labels as the detail page, first three"


def test_amenity_chips_empty_without_amenities_and_card_has_no_chip_row(app, rw, phone):
    rid, _, page = _one(rw, app, [])
    assert page["homes"][0]["amenity_chips"] == []
    p = phone()
    p.open(rid)
    p.wait("[data-view='list'] [data-offer-card]")
    assert p.count("[data-offer-card] [data-offer-chips]") == 0, "no amenity, pet or furnishing: no chip row"


def test_card_shows_the_amenity_chips(app, rw, phone):
    rid, _, page = _one(rw, app, _codes()[:2])
    labels = page["homes"][0]["amenity_chips"]
    assert len(labels) == 2
    p = phone()
    p.open(rid)
    p.wait("[data-view='list'] [data-offer-card] [data-offer-chips]")
    shown = p.text("[data-offer-card] [data-offer-chips]")
    assert all(label in shown for label in labels), (labels, shown)


def _head(p, rid):
    p.open(rid)
    p.wait("[data-view='list'] [data-offer-card]")
    return p.text("[data-offers-head] p").strip()


@pytest.mark.parametrize("lang,tail", [("vi", " chọn · 1/1"), ("en", " · 1 of 1")])
def test_heading_names_the_single_broker_vi_and_en(app, rw, phone, lang, tail):
    rid, _, page = _one(rw, app, [], lang=lang)
    name = page["brokers"][0]["name"]
    sub = _head(phone(lang=lang), rid)   # LANG 16/11: the screen follows the renter's Telegram language
    want = (name + tail) if lang == "vi" else ("Picked by " + name + tail)
    assert sub == want, (lang, sub, want)


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_heading_with_two_brokers_names_the_first_plus_count_vi_and_en(app, rw, phone, lang):
    rid, mr, page = _one(rw, app, [], lang=lang)
    rw.offer(N1, mr, [rw.home(N1, 11_800_000)])
    page = page_of(app, rid)
    assert len(page["brokers"]) == 2, "control: two brokers"
    first = page["brokers"][0]["name"]
    sub = _head(phone(lang=lang), rid)
    want = f"{first} + 1 môi giới chọn · 2/2" if lang == "vi" else f"Picked by {first} + 1 more · 2 of 2"
    assert sub == want, (lang, sub, want)


def test_heading_never_shows_a_phone_number(app, rw, phone):
    rid, mr, page = _one(rw, app, [])
    rw.offer(N1, mr, [rw.home(N1, 11_800_000)])
    sub = _head(phone(), rid)
    assert sum(ch.isdigit() for ch in sub) <= 3, ("only the n/total counters are digits", sub)
