"""COMPARE spec section 3: the "Khop x/5" table. A plain function, for the renter only, about the renter's need only."""
import pathlib
import re

import pytest

from compare_harness import ROOT, bot_fields, need, prod

TODAY = "2026-11-01"
HC = "Hải Châu"


def fit(parsed=None, fields=None, status="submitted", **extra):
    fn = need("renter.renter_offers", "fit_score")
    row = {"parsed": parsed if parsed is not None else {}, "status": status}
    row.update(extra)
    return fn(row, fields if fields is not None else bot_fields(), TODAY)


def good(**over):
    p = {"price_vnd": 14_000_000, "bedrooms": 2, "district": HC, "property_type": "apartment"}
    p.update(over)
    return p


# (name, listing changes, request changes, expected x)
TABLE = [
    ("all three stated and met", {}, {}, 5),
    ("price exactly the maximum is met", {"price_vnd": 15_000_000}, {}, 5),
    ("price just over: half", {"price_vnd": 15_500_000}, {}, 4),
    ("price at the 10 percent edge is still half", {"price_vnd": 16_500_000}, {}, 4),
    ("price past the edge is zero", {"price_vnd": 16_600_000}, {}, 3),
    ("no price on the listing: half, never full", {"price_vnd": None}, {}, 4),
    ("wrong rooms", {"bedrooms": 3}, {}, 3),
    ("no rooms on the listing: half", {"bedrooms": None}, {}, 4),
    ("wrong area", {"district": "Sơn Trà"}, {}, 4),
    ("no area on the listing: half", {"district": None}, {}, 4),
    ("two misses", {"price_vnd": 20_000_000, "bedrooms": 3}, {}, 1),
    ("everything missed is zero, not one", {"price_vnd": 20_000_000, "bedrooms": 3, "district": "Sơn Trà"}, {}, 0),
    ("under the renter's minimum: half", {"price_vnd": 9_000_000}, {"min_price": 10_000_000}, 4),
    ("minimum alone is a stated price", {"price_vnd": 12_000_000}, {"min_price": 10_000_000, "max_price": None}, 5),
    ("type asked and met", {}, {"property_type": "apartment"}, 5),
    ("type asked and wrong: one miss never shows five", {"property_type": "house"}, {"property_type": "apartment"}, 4),
    ("type asked, listing silent: half, never five", {"property_type": None}, {"property_type": "apartment"}, 4),
    ("move-in met by date", {"available_from": "2026-11-05"}, {"move_in": "2026-11-10"}, 5),
    ("move-in the same day is met", {"available_from": "2026-11-10"}, {"move_in": "2026-11-10"}, 5),
    ("available after the move-in date", {"available_from": "2026-11-20"}, {"move_in": "2026-11-10"}, 4),
    ("no date on a live listing means free now, as the share page says", {}, {"move_in": "2026-11-10"}, 5),
    ("pet allowed", {"pet_policy": "allowed"}, {"pets": "allowed"}, 5),
    ("pet ask the owner: half, never five", {"pet_policy": "ask"}, {"pets": "allowed"}, 4),
    ("small pets only: half, never five", {"pet_policy": "small_only"}, {"pets": "allowed"}, 4),
    ("listing silent on pets: half, never five", {}, {"pets": "allowed"}, 4),
    ("pet banned", {"pet_policy": "not_allowed"}, {"pets": "allowed"}, 4),
    ("a renter with no pet does not care", {"pet_policy": "not_allowed"}, {}, 5),
    ("excluded area is a miss", {}, {"areas": [], "district": None, "excluded_areas": [HC]}, 4),
    ("outside the excluded area is met", {"district": "Sơn Trà"},
     {"areas": [], "district": None, "excluded_areas": [HC]}, 5),
]


@pytest.mark.parametrize("name,listing,asked,expected", TABLE, ids=[t[0] for t in TABLE])
def test_fit_table(name, listing, asked, expected):
    assert fit(good(**listing), bot_fields(**asked)) == expected, name


def test_half_rounds_up_not_to_even():
    """price only, half met: 5 x 1.5 / 3 = 2.5. round() in Python gives 2; the table says half up, so 3."""
    fields = {"max_price": 15_000_000}
    assert fit({"price_vnd": 15_500_000}, fields) == 3


def test_a_request_that_stated_nothing_gives_no_number():
    assert fit(good(), {"max_brokers": 5}) is None


def test_weights_are_the_published_table():
    fn = need("renter.renter_offers", "fit_criteria")
    rows = fn({"parsed": good(pet_policy="ask"), "status": "submitted"},
              bot_fields(property_type="apartment", move_in="2026-11-10", pets="allowed"), TODAY)
    assert {r["key"]: r["weight"] for r in rows} == {"price": 3, "bedrooms": 3, "area": 2, "property_type": 1,
                                                     "move_in": 1, "pets": 1}
    assert {r["key"]: r["fit"] for r in rows}["pets"] == 0.5
    assert {r["key"]: r["fit"] for r in rows}["price"] == 1


def test_a_criterion_the_renter_did_not_state_is_left_out_not_given_for_free():
    fn = need("renter.renter_offers", "fit_criteria")
    rows = fn({"parsed": good(), "status": "submitted"}, bot_fields(), TODAY)
    assert {r["key"] for r in rows} == {"price", "bedrooms", "area"}


@pytest.mark.parametrize("choices,parsed,expected", [
    (["studio"], {"property_type": "studio", "bedrooms": 0}, 5),
    (["4+"], {"bedrooms": 5}, 5),
    (["4+"], {"bedrooms": 3}, 3),
    ([1, 2], {"bedrooms": 2}, 5),
])
def test_rooms_use_the_same_reading_as_the_matcher(choices, parsed, expected):
    fields = bot_fields(accepted_bedrooms=choices, bedrooms=None)
    assert fit(good(**parsed), fields) == expected


def test_a_type_miss_does_not_also_count_as_a_rooms_miss():
    """matching._accepts_bedroom mixes the type into rooms. The table has them apart: one miss, one point."""
    fields = bot_fields(property_type="apartment")
    assert fit(good(property_type="house"), fields) == 4


def test_quality_of_the_post_changes_nothing():
    """Same need, same answer: photos, completeness, age and a rich post give no bonus."""
    plain = good(bedrooms=3)
    rich = good(bedrooms=3, area_m2=70, bathrooms=2, description="y" * 400, deposit_months=2, furnishing="full",
                amenities=["pool", "gym"], available_from=TODAY, building_name="Monarchy")
    fields = bot_fields(max_price=15_000_000)
    a = fit(plain, fields, photo_file_ids=[], created_at=1.0, updated_at=1.0)
    b = fit(rich, fields, photo_file_ids=["1", "2", "3", "4", "5"], created_at=9e9, updated_at=9e9)
    assert a == b == 3, "one rooms miss gives 3; any bonus point would show here"


def test_the_broker_score_is_never_called(monkeypatch):
    matching = prod("db.matching")

    def boom(*a, **k):
        raise AssertionError("fit must not use the broker score")
    monkeypatch.setattr(matching, "score", boom)
    monkeypatch.setattr(matching, "raw_score", boom)
    assert fit(good()) == 5


def test_the_source_has_no_way_to_reach_the_score():
    need("renter.renter_offers", "fit_score")
    src = (pathlib.Path(ROOT) / "renter/renter_offers.py").read_text(encoding="utf-8")
    assert not re.search(r"\b(raw_score|score_match|match_scores|completeness_score|freshness)\b", src)
    assert not re.search(r"matching\.score\b|import\s+score\b", src)


def test_fit_is_pure_and_imports_no_interface_code():
    need("renter.renter_offers", "fit_score")
    src = (pathlib.Path(ROOT) / "renter/renter_offers.py").read_text(encoding="utf-8")
    assert not re.search(r"^\s*(from|import)\s+(telegram|webapp|api|api_renter|server|share)\b", src, re.M)


def test_a_listing_with_no_date_and_an_uncertain_status_is_half_on_move_in():
    """listing_codes.availability says "unknown" here: not free now, not dated."""
    fn = need("renter.renter_offers", "fit_criteria")
    row = {"parsed": good(), "status": "uncertain"}
    fields = bot_fields(move_in="2026-11-10")
    rows = {r["key"]: r["fit"] for r in fn(row, fields, TODAY)}
    assert rows["move_in"] == 0.5
    assert fit(good(), fields, status="uncertain") == 4, "half on one criterion: never five"


def test_both_ends_of_the_price_are_used():
    fields = bot_fields(min_price=10_000_000, max_price=15_000_000)
    assert fit(good(price_vnd=12_000_000), fields) == 5
    assert fit(good(price_vnd=9_000_000), fields) == 4
    assert fit(good(price_vnd=16_000_000), fields) == 4
