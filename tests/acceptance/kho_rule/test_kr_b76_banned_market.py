"""Decision 76 (Khanh 23/11, "Khong tinh"): listings of a banned broker are not counted in the area price table.

Spec 2.I (76 + SUY RA), table 5 row "bi khoa". The table is the median a price is compared with for the label
"gia co the sai" (2.D, 68). A banned listing still joins other listings into one home when grouping (as on /kho), but
gives no price to any cell. The cases called CONTROL are green on HEAD on purpose: a broker who is not banned counts.
ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.
"""
import pytest

from khorule_harness import A, B, C, D, M, OTHER, copy, others, world  # noqa: F401

from geo import market

SUBJECT = 3_300_000           # median 10M: 3 x 3.3M < 10M, so flagged; median 1.5M: not flagged
CHEAP = 1_500_000


def cells(w):
    return sorted((c["district"], c["n"], c["median"]) for c in market.market_table(w.path)["cells"])


def flagged(w, lid):
    found = [e for e in w.stock() if e["id"] == lid]
    assert len(found) == 1, [(e["id"], e["price_vnd"]) for e in w.stock()]
    return found[0].get("suspect_prices", [])


def crowd(w, banned):
    """Five homes at 10M, six cheap homes of OTHER (banned or not), and the listing whose label is read."""
    for _ in range(5):
        w.put(D, 10 * M)
    for _ in range(6):
        w.put(OTHER, CHEAP)
    if banned:
        w.ban(OTHER)
    return w.put(A, SUBJECT)


def test_b76_banned_listings_do_not_move_the_median(world):
    crowd(world, banned=True)
    assert cells(world) == [("Hải Châu", 6, 10 * M)], "five homes at 10M and the subject; the banned six are out"


def test_b76_the_label_of_another_listing_is_as_if_the_banned_were_not_there(world):
    lid = crowd(world, banned=True)
    assert flagged(world, lid) == [SUBJECT]


def test_b76_control_a_broker_who_is_not_banned_still_counts(world):
    """CONTROL: green on HEAD, must stay green."""
    lid = crowd(world, banned=False)
    assert cells(world) == [("Hải Châu", 12, (CHEAP + SUBJECT) / 2)]
    assert flagged(world, lid) == [], "the median of the other eleven is 1.5M"


@pytest.fixture
def one_comparable(monkeypatch):
    monkeypatch.setattr(market, "MIN_COMPARABLES", 1)


def _chain(w, how):
    """A 12M - OTHER 9M - C 11.5M; A and C share nothing, only the banned middle joins them."""
    if how == "photos":
        a, b, c = w.home(copy(A, 12 * M), copy(OTHER, 9 * M), copy(C, 11.5 * M))
    else:
        a, b, c = w.put(A, 12 * M), w.put(OTHER, 9 * M), w.put(C, 11.5 * M)
        w.label(a, b)
        w.label(b, c)
    w.ban(OTHER)
    return a, b, c


@pytest.mark.parametrize("how", ["photos", "labels"])
def test_b76_a_banned_middle_still_joins_but_gives_no_price(world, one_comparable, how):
    a, b, c = _chain(world, how)
    assert cells(world) == [("Hải Châu", 1, 11.5 * M)], "one home, at the lowest price of who is not banned"


@pytest.mark.parametrize("how", ["photos", "labels"])
def test_b76_control_on_the_kho_the_banned_middle_joins_without_a_price(world, one_comparable, how):
    """CONTROL of /kho (2.0): the same grouping as the table."""
    a, b, c = _chain(world, how)
    entry = world.one()
    assert (entry["id"], entry["price_vnd"], entry["copies"]) == (c, 11.5 * M, 2)


def _insight(w, lid):
    return market.get_market_insight(w.listing(lid)["parsed"], exclude_id=lid, path=w.path)


def test_b76_the_market_line_shown_to_viewers_does_not_count_the_banned(world):
    """Coordinator t (23/11): 76 is one rule for every median shown, get_market_insight included
    (share page, /kho detail). Same file and same counting as the table."""
    lid = crowd(world, banned=True)
    got = _insight(world, lid)
    assert (got.get("count"), got.get("median")) == (5, 10 * M), got


def test_b76_control_the_market_line_still_counts_who_is_not_banned(world):
    """CONTROL: green on HEAD, must stay green."""
    lid = crowd(world, banned=False)
    got = _insight(world, lid)
    assert (got.get("count"), got.get("median")) == (11, CHEAP), got


def test_b76_a_banned_listing_alone_makes_no_cell(world, one_comparable):
    world.put(OTHER, 9 * M, district="Sơn Trà")
    world.put(A, 12 * M)
    world.ban(OTHER)
    assert cells(world) == [("Hải Châu", 1, 12 * M)]
