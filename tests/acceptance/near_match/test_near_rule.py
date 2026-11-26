"""NEARMATCH rule (spec sections 0 decisions 1 and 4, section 4, section 8 deviation()).

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here.
A "close match" deviates on exactly ONE axis: price up to +20% over the ceiling in force, OR a district next to one
the renter chose (geo/cities.district_adjacency, price inside the ceiling). Nothing else is ever relaxed.
"""
from near_harness import BUDGET, FAR, NEXT_TO, w  # noqa: F401

B = 8001


def _mr(w, fields=None):
    _rid, mr, _bot = w.ask(fields, send=False)
    return mr


def test_exact_match_is_not_a_close_match(w):
    lid = w.home(B, price=BUDGET)
    assert w.deviation(lid, _mr(w)) is None, "a listing that matches exactly has no deviation"


def test_price_up_to_twenty_percent_over_is_a_price_close_match(w):
    lid = w.home(B, price=12_000_000)                   # +20.0 %
    dev = w.deviation(lid, _mr(w))
    assert dev and dev.get("axis") == "price", f"+20% exactly is a close match on price: {dev}"
    assert dev.get("over_vnd") == 2_000_000 and dev.get("pct") == 20, f"over 2tr = 20%: {dev}"


def test_price_percent_is_rounded_up(w):
    lid = w.home(B, price=10_550_000)                   # +5.5 %
    dev = w.deviation(lid, _mr(w))
    assert dev and dev.get("axis") == "price" and dev.get("pct") == 6, f"5.5% shows as 6%: {dev}"


def test_price_just_over_twenty_percent_is_not_close(w):
    lid = w.home(B, price=12_010_000)                   # +20.1 %
    assert w.deviation(lid, _mr(w)) is None, "over +20% is too far"


def test_next_district_inside_budget_is_an_area_close_match(w):
    lid = w.home(B, price=9_000_000, district=NEXT_TO)
    dev = w.deviation(lid, _mr(w))
    assert dev and dev.get("axis") == "area", f"next district inside the budget: {dev}"
    assert dev.get("district") == NEXT_TO and dev.get("wanted") == "Sơn Trà", f"which district, next to what: {dev}"


def test_district_not_next_to_the_wanted_one_is_not_close(w):
    lid = w.home(B, price=9_000_000, district=FAR)
    assert w.deviation(lid, _mr(w)) is None, "Lien Chieu is not next to Son Tra"


def test_both_axes_at_once_is_not_close(w):
    lid = w.home(B, price=11_000_000, district=NEXT_TO)
    assert w.deviation(lid, _mr(w)) is None, "decision 1: a close match deviates on one axis only"


def test_bedrooms_are_never_relaxed(w):
    mr = _mr(w)
    same_area = w.home(B, price=9_000_000, bedrooms=3)
    near_area = w.home(B, price=9_000_000, bedrooms=3, district=NEXT_TO)
    over = w.home(B, price=11_000_000, bedrooms=3)
    assert [w.deviation(lid, mr) for lid in (same_area, near_area, over)] == [None, None, None], \
        "a wrong bedroom count is never a close match"


def test_excluded_district_is_never_a_close_match(w):
    lid = w.home(B, price=9_000_000, district=NEXT_TO)
    mr = _mr(w, {"excluded_areas": [NEXT_TO]})
    assert w.deviation(lid, mr) is None, "a district the renter excluded stays excluded"


def test_about_budget_counts_from_the_widened_ceiling(w):
    # "about 10tr" already allows 12tr (+20%); the close-match band is +20% on top of 12tr: up to 14.4tr.
    mr = _mr(w, {"budget_approx": True})
    inside = w.home(B, price=12_000_000)
    top = w.home(B, price=14_400_000)
    beyond = w.home(B, price=14_410_000)
    assert w.deviation(inside, mr) is None, "12tr already matches an 'about 10tr' budget exactly"
    dev = w.deviation(top, mr)
    assert dev and dev.get("axis") == "price" and dev.get("over_vnd") == 2_400_000 and dev.get("pct") == 20, \
        f"14.4tr is 2.4tr = 20% over the 12tr ceiling in force: {dev}"
    assert w.deviation(beyond, mr) is None


def test_hai_chau_counts_lien_chieu_as_next_door(w):
    # Decision 4: the existing table is kept as is, and it lists Lien Chieu next to Hai Chau.
    lid = w.home(B, price=9_000_000, district="Liên Chiểu")
    mr = _mr(w, {"areas": ["Hải Châu"]})
    dev = w.deviation(lid, mr)
    assert dev and dev.get("axis") == "area" and dev.get("wanted") == "Hải Châu", f"table kept: {dev}"
