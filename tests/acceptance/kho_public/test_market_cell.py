"""MARKETCELL (owner decision 17-18/11/2026, confirmed after seeing 13/30): ONE function, geo.market.get_market_insight,
gives the median price for the bot detail, the share page /s/ and /kho.
Cell = (district, bedrooms, property type), split hard; a cell needs MIN_COMPARABLES (5) REAL HOMES, never a lookup
into a wider cell. One home posted by several brokers counts once (db.same_unit), and the subject's own home is never
a comparable. A listing without a property type has no cell: "insufficient"."""
import json
import random
import sqlite3
from contextlib import closing

import pytest

from kho_public_harness import A, B, C, D, HASH, add, db, flip  # noqa: F401

from core import config  # noqa: E402
from geo import market  # noqa: E402
import webapp.server  # noqa: E402,F401  (puts webapp/ on sys.path)
import kho_public  # noqa: E402

BASE = dict(district="Hải Châu", bedrooms=2, property_type="apartment")
BROKERS = (A, B, C, D)


@pytest.fixture(autouse=True)
def _point_everything_at_the_temp_db(db, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", db)
    monkeypatch.setattr(kho_public, "DB_PATH", db)
    kho_public.reset()
    yield
    kho_public.reset()


_next = [100]


def home(db, price, index=0, **over):
    """One listing = one home (its own photo hash, so nothing is grouped)."""
    _next[0] += 1
    fields = dict(BASE, price_vnd=price)
    fields.update(over)
    return add(db, f"m{_next[0]}", BROKERS[index % 4], hashes=[random.Random(_next[0]).getrandbits(64)],
               **fields)


def parsed_of(**over):
    fields = dict(BASE, price_vnd=10_000_000)
    fields.update(over)
    return fields


def insight(db, subject_id, price=10_000_000, **over):
    return market.get_market_insight(parsed_of(price_vnd=price, **over), exclude_id=subject_id, path=db)


def test_five_homes_is_enough_and_the_median_is_theirs(db):
    subject = home(db, 10_000_000)
    for price in (8, 9, 10, 11, 12):
        home(db, price * 1_000_000)
    got = insight(db, subject)
    assert not got.get("insufficient_data")
    assert got["count"] == 5 and got["median"] == 10_000_000


def test_a_cell_of_four_homes_is_insufficient_and_does_not_fall_back_to_a_wider_cell(db):
    subject = home(db, 10_000_000)
    for price in (8, 9, 11, 12):
        home(db, price * 1_000_000)
    for price in (8, 9, 10, 11, 12, 13):          # other districts / sizes must never top the cell up
        home(db, price * 1_000_000, district="Sơn Trà")
        home(db, price * 1_000_000, bedrooms=3)
    got = insight(db, subject)
    assert got["insufficient_data"] is True and got["count"] == 4


def test_the_property_type_splits_the_cell(db):
    subject = home(db, 10_000_000)
    for price in (8, 9, 11, 12):
        home(db, price * 1_000_000)                              # 4 apartments
    for price in (8, 9, 10, 11, 12):
        home(db, price * 1_000_000, property_type="house")      # 5 houses: not comparable to an apartment
    got = insight(db, subject)
    assert got["insufficient_data"] is True and got["count"] == 4
    house = market.get_market_insight(parsed_of(property_type="house"), path=db)
    assert house["count"] == 5 and not house.get("insufficient_data")


def test_one_home_posted_by_two_brokers_counts_once(db):
    subject = home(db, 10_000_000)
    for price in (8, 9, 11):
        home(db, price * 1_000_000)                              # 3 distinct homes
    add(db, "dup1", A, hashes=[HASH[0], HASH[1]], price_vnd=12_000_000, **BASE)
    add(db, "dup2", B, hashes=[HASH[0], flip(HASH[1], 3)], price_vnd=12_500_000, **BASE)   # same home as dup1
    got = insight(db, subject)
    assert got["insufficient_data"] is True and got["count"] == 4, "3 homes + 1 home with two copies = 4, not 5"
    home(db, 13_000_000)
    got = insight(db, subject)
    assert not got.get("insufficient_data") and got["count"] == 5


def test_the_subjects_own_home_is_never_a_comparable(db):
    add(db, "own1", A, hashes=[HASH[0], HASH[1]], price_vnd=10_000_000, **BASE)
    add(db, "own2", B, hashes=[HASH[0], flip(HASH[1], 3)], price_vnd=10_500_000, **BASE)
    for price in (8, 9, 11, 12):
        home(db, price * 1_000_000)
    got = insight(db, "own1")
    assert got["insufficient_data"] is True and got["count"] == 4, "own2 is the subject's own home"


def test_no_property_type_means_no_cell(db):
    for price in (8, 9, 10, 11, 12, 13):
        home(db, price * 1_000_000)
    subject_parsed = parsed_of()
    subject_parsed.pop("property_type")
    got = market.get_market_insight(subject_parsed, path=db)
    assert got["insufficient_data"] is True and got["reason"] == "missing_fields" and "?" not in json.dumps(got)
    for blank in (None, ""):                                      # blank-typed listings join no cell either
        for price in (8, 9, 10, 11, 12):
            home(db, price * 1_000_000, property_type=blank)
    got = market.get_market_insight(subject_parsed, path=db)
    assert got["insufficient_data"] is True and got["reason"] == "missing_fields", "5 blank-typed homes are no cell"
    got = insight(db, home(db, 10_000_000))
    assert got["count"] == 6, "only the six typed apartments: the blank ones are in no cell"


def test_bot_share_page_and_kho_give_the_same_number(db):
    from webapp import share
    subject = home(db, 10_000_000)
    for price in (8, 9, 11, 12, 14):
        home(db, price * 1_000_000)
    with closing(sqlite3.connect(db)) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM tg_listings WHERE id=?", (subject,)).fetchone()
    from db.listings import _listing_dict
    lst = _listing_dict(row)
    one = market.get_market_insight(lst["parsed"], exclude_id=subject)
    bot = market.listing_market_summary({"id": subject, "parsed": lst["parsed"]})
    page = share._facts(lst, 1)["insight"]
    kho = kho_public.get_entry(subject, {}, "1.2.3.4")[0]["market"]
    assert one["count"] == 5 and not one.get("insufficient_data")
    assert bot["count"] == page["count"] == kho["count"] == one["count"]
    assert page["median"] == kho["median"] == one["median"]
    assert bot["vs_median_pct"] == page["vs_median_pct"] == kho["vs_median_pct"] == one["vs_median_pct"]


def test_a_four_home_cell_is_insufficient_everywhere(db):
    from webapp import share
    from db.listings import _listing_dict
    subject = home(db, 10_000_000)
    for price in (8, 9, 11, 12):
        home(db, price * 1_000_000)
    with closing(sqlite3.connect(db)) as conn:
        conn.row_factory = sqlite3.Row
        lst = _listing_dict(conn.execute("SELECT * FROM tg_listings WHERE id=?", (subject,)).fetchone())
    assert market.listing_market_summary({"id": subject, "parsed": lst["parsed"]}) is None
    assert share._facts(lst, 1)["insight"]["insufficient_data"] is True
    kho = kho_public.get_entry(subject, {}, "1.2.3.4")[0]["market"]
    assert kho["insufficient_data"] is True and kho["count"] == 4
