"""MATCHCODE acceptance: soft ranking on the shared matcher (spec section 3).

Written by the gate (round 0, base 7328549). The coder must not edit this file (R21).
Owner decisions 09/11: (A) coded wants rank only, never exclude; (B) move-in
date and lease length rank only, never exclude.  The rank is
db.matching.client_matches (bot feat_clients.py:1753, web
GET /api/client/{id}/matches).  Every red-on-main fixture gives the listing
that must win FEWER photos (see mc_harness docstring).
"""
import pytest

import db
import db.matching as matching
from mc_harness import (UID, client, fresh_db, iso, listing, ranked_ids,  # noqa: F401
                        ranked_items)

PRE = pytest.mark.xfail(strict=True, reason="MATCHCODE pre-code")


# ---------------------------------------------------------------- A: codes
@PRE
def test_single_amenity_match_ranks_first_missing_equals_other(fresh_db):
    gym = listing(photos=5, amenities=["gym"])
    none = listing(photos=4)
    pool = listing(photos=3, amenities=["pool"])
    cid = client(want_amenities=["pool"])
    # amenity lists only say "has": no data and "has gym" both score 0 -> photo tie-break
    assert ranked_ids(cid) == [pool, gym, none]


@PRE
def test_more_wanted_amenities_rank_higher(fresh_db):
    one = listing(photos=5, amenities=["pool"])
    two = listing(photos=4, amenities=["pool", "gym"])
    three = listing(photos=3, amenities=["pool", "gym", "parking"])
    cid = client(want_amenities=["pool", "gym", "parking"])
    assert ranked_ids(cid) == [three, two, one]


@PRE
def test_view_match_ranks_first(fresh_db):
    city = listing(photos=4, view=["city"])
    sea = listing(photos=3, view=["sea", "city"])
    cid = client(want_views=["sea"])
    assert ranked_ids(cid) == [sea, city]


@PRE
def test_foreigner_yes_then_unknown_then_no(fresh_db):
    no = listing(photos=5, foreigner_ok="no")
    unknown = listing(photos=4)
    yes = listing(photos=3, foreigner_ok="yes")
    cid = client(needs_foreigner_ok=True)
    # spec 3.3: unknown = half credit, a known "no" = none
    assert ranked_ids(cid) == [yes, unknown, no]


@PRE
def test_ev_allowed_then_unknown_then_not_allowed(fresh_db):
    banned = listing(photos=5, ev_policy="not_allowed")
    unknown = listing(photos=4)
    allowed = listing(photos=3, ev_policy="allowed")
    cid = client(needs_ev=True)
    assert ranked_ids(cid) == [allowed, unknown, banned]


@PRE
def test_wanted_lease_type_short(fresh_db):
    long_ = listing(photos=4, lease_type="long_term")
    flexible = listing(photos=3, lease_type="flexible")
    cid = client(want_lease_type="short_term")
    assert ranked_ids(cid) == [flexible, long_]


# ---------------------------------------------------------------- B: dates
@PRE
def test_move_in_available_in_time_ranks_above_late(fresh_db):
    late = listing(photos=5, available_from=iso(40))
    dated_ok = listing(photos=4, available_from=iso(5))
    now = listing(photos=3)                      # submitted, no date = available now
    cid = client(move_in_date=iso(10))
    assert ranked_ids(cid) == [dated_ok, now, late]


@PRE
def test_lease_months_against_minimum_term(fresh_db):
    min12 = listing(photos=5, min_lease_months=12)
    unknown = listing(photos=4)
    min6 = listing(photos=3, min_lease_months=6)
    cid = client(lease_months=6)
    assert ranked_ids(cid) == [min6, unknown, min12]


@PRE
def test_short_stay_client_prefers_short_or_flexible(fresh_db):
    long_ = listing(photos=4, lease_type="long_term")
    flexible = listing(photos=3, lease_type="flexible")
    cid = client(lease_months=2)
    assert ranked_ids(cid) == [flexible, long_]


@PRE
def test_move_in_weighs_more_than_view(fresh_db):
    # spec 3.2 weights: move-in 3 > view 1
    view_late = listing(photos=4, view=["sea"], available_from=iso(40))
    plain_now = listing(photos=3)
    cid = client(move_in_date=iso(10), want_views=["sea"])
    assert ranked_ids(cid) == [plain_now, view_late]


@PRE
def test_fit_points_capped_and_reported(fresh_db):
    full = listing(photos=3, amenities=["pool"], view=["sea"], foreigner_ok="yes",
                   ev_policy="allowed", min_lease_months=6)
    bare = listing(photos=3)
    cid = client(want_amenities=["pool"], want_views=["sea"], needs_foreigner_ok=True,
                 needs_ev=True, lease_months=12, move_in_date=iso(10))
    items = {i["listing"]["id"]: i for i in ranked_items(cid)}
    gap = items[full]["raw_score"] - items[bare]["raw_score"]
    assert gap > 0
    cap = getattr(matching, "SOFT_FIT_MAX", None)   # spec 3.1 constant
    assert cap is not None and cap < 10          # below the smallest hard-score step
    # bare: unknown on 4 tri-state criteria (half credit) -> gap below the cap
    # (x1.2 = the largest completeness multiplier, db/matching.py raw_score)
    assert gap <= cap * 1.2
    assert {"amenity:pool", "view:sea", "foreigner_ok", "ev", "move_in", "lease"} \
        <= set(items[full]["fit_matched"])
    assert "fit_matched" not in items[bare] or not items[bare]["fit_matched"] \
        or "amenity:pool" not in items[bare]["fit_matched"]


# ------------------------------------------------- locks (green on main)
def _mixed_stock():
    """Fixed data set: rank must be identical before and after for a client
    without any new want (raw scores pinned from main 7328549)."""
    return {
        "in_budget_5p": listing(photos=5, price_vnd=12_000_000, amenities=["pool"],
                                view=["sea"], foreigner_ok="yes", ev_policy="allowed",
                                lease_type="long_term", available_from=iso(30)),
        "in_budget_3p": listing(photos=3, price_vnd=13_000_000, min_lease_months=12),
        "under_min_4p": listing(photos=4, price_vnd=8_500_000, foreigner_ok="no"),
        "two_photos": listing(photos=2, price_vnd=11_000_000, ev_policy="not_allowed"),
        "in_budget_4p": listing(photos=4, price_vnd=14_000_000, view=["city"]),
    }


EXPECTED_PLAIN_ORDER = ["in_budget_5p", "in_budget_4p", "in_budget_3p", "under_min_4p",
                        "two_photos"]


def test_client_without_new_wants_keeps_main_order_and_scores(fresh_db):
    stock = _mixed_stock()
    name = {v: k for k, v in stock.items()}
    cid = client(min_price=10_000_000)
    items = ranked_items(cid)
    assert [name[i["listing"]["id"]] for i in items] == EXPECTED_PLAIN_ORDER
    pinned = {"in_budget_5p": 100.0, "in_budget_4p": 100.0, "in_budget_3p": 100.0,
              "under_min_4p": 85.0, "two_photos": 81.0}
    assert {name[i["listing"]["id"]]: round(i["raw_score"], 1) for i in items} == pinned


def test_empty_move_in_and_lease_keep_main_order(fresh_db):
    late = listing(photos=5, available_from=iso(40), min_lease_months=12)
    now = listing(photos=3)
    cid = client()   # no move-in date, no lease length
    assert ranked_ids(cid) == [late, now]


def test_soft_fields_never_exclude_a_listing(fresh_db):
    worst = listing(photos=3, amenities=["gym"], view=["street"], foreigner_ok="no",
                    ev_policy="not_allowed", lease_type="short_term", min_lease_months=1,
                    available_from=iso(90))
    cid = client(want_amenities=["pool"], want_views=["sea"], needs_foreigner_ok=True,
                 needs_ev=True, want_lease_type="long_term", lease_months=12,
                 move_in_date=iso(3))
    assert ranked_ids(cid) == [worst]


def test_hard_filters_still_exclude_even_with_every_want(fresh_db):
    perfect = dict(amenities=["pool"], view=["sea"], foreigner_ok="yes", ev_policy="allowed")
    over = listing(photos=3, price_vnd=16_000_000, **perfect)
    elsewhere = listing(photos=3, district="Hải Châu", **perfect)
    beds = listing(photos=3, bedrooms=3, **perfect)
    ok = listing(photos=3)
    cid = client(want_amenities=["pool"], want_views=["sea"], needs_foreigner_ok=True,
                 needs_ev=True)
    got = ranked_ids(cid)
    assert got == [ok]
    assert not {over, elsewhere, beds} & set(got)


def test_budget_band_beats_every_soft_want(fresh_db):
    in_budget = listing(photos=3, price_vnd=12_000_000)
    under_min = listing(photos=5, price_vnd=9_000_000, amenities=["pool"], view=["sea"],
                        foreigner_ok="yes", ev_policy="allowed", min_lease_months=1)
    cid = client(min_price=10_000_000, want_amenities=["pool"], want_views=["sea"],
                 needs_foreigner_ok=True, needs_ev=True, lease_months=12,
                 move_in_date=iso(10))
    assert ranked_ids(cid) == [in_budget, under_min]


def test_photo_points_beat_every_soft_want(fresh_db):
    three = listing(photos=3)
    two = listing(photos=2, amenities=["pool"], view=["sea"], foreigner_ok="yes",
                  ev_policy="allowed")
    cid = client(want_amenities=["pool"], want_views=["sea"], needs_foreigner_ok=True,
                 needs_ev=True)
    assert ranked_ids(cid) == [three, two]


def test_uncertain_listing_stays_after_confirmed_whatever_the_fit(fresh_db):
    unsure = listing(photos=3, status="uncertain", amenities=["pool"], view=["sea"])
    plain = listing(photos=3)
    cid = client(want_amenities=["pool"], want_views=["sea"])
    assert ranked_ids(cid) == [plain, unsure]
