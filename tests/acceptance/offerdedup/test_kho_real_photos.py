"""OFFERDEDUP K1: the stock page (renter_stock.py, GET/POST /api/renter/stock/<rid>) on REAL RID photos.
Spec: .coord/_spec_offerdedup.md section K1. Guards of today's behaviour (green on main c942794) except where marked.

Before this file no test fed the stock path with hashes from photos.compute_dhash on real photos (photofix2 spec, 12/11:
"Chưa có test nào gọi stock_units / same_unit_groups trên đường kho" with real data). Decision 05/11: one real home
listed by several brokers = one row at the lowest price; "Xin xem" reaches every broker who has the home.
"""
import pytest

from offerdedup_harness import (  # noqa: F401
    L, M, RENTER_TG, T, app, ask, assert_same_unit_rule, ban, cooldown, give, good, key_of, prices, real_photos,
    responses, rw, same_home, stock_ok,
)


def test_one_real_home_two_brokers_is_one_row_at_the_lower_price(app, rw):
    """renter_stock.stock_units (renter_stock.py:67-80): same_unit_groups then min price. Control: an unrelated home of a
    third broker stays its own row."""
    pics = real_photos(3)
    a, b = same_home(rw, L, 11_000_000, T, 10_500_000, pics[:2])
    give(rw, good(rw, M, 12_000_000, area_m2=60), pics[2:3])
    assert_same_unit_rule(a, b, True)
    rid = rw.request()
    body = stock_ok(app, rid)
    assert sorted(prices(body)) == [10_500_000, 12_000_000], prices(body)


def test_xin_xem_reaches_both_brokers_with_their_own_listing(app, rw):
    """renter_stock.ask (renter_stock.py:194-232): every broker in the asked row gets their own listing in
    match_responses and renter_shortlist. Today's behaviour; it matches decision 05/11 ("mọi môi giới có căn đó đều
    nhận")."""
    pics = real_photos(2)
    a, b = same_home(rw, L, 11_000_000, T, 10_500_000, pics)
    rid = rw.request()
    mr = rw.mr_of(rid)
    body = stock_ok(app, rid)
    assert prices(body) == [10_500_000], prices(body)
    status, answer = ask(app, rid, [key_of(body, 10_500_000)])
    assert status == 200 and answer.get("count") == 1, (status, answer)
    assert responses(rw, mr) == {L: [a], T: [b]}, responses(rw, mr)
    assert sorted((r["broker_id"], r["listing_id"]) for r in rw.shortlist(rid)) == sorted([(L, a), (T, b)])


def test_two_different_real_homes_are_not_merged(app, rw):
    """Edge: same district, area, bedrooms, two brokers, but different real photos -> two rows (rule F needs a shared
    photo, db/same_unit.py:136-141)."""
    pics = real_photos(4)
    a = give(rw, good(rw, L, 11_000_000, area_m2=60), pics[:2])
    b = give(rw, good(rw, T, 10_500_000, area_m2=60), pics[2:4])
    assert_same_unit_rule(a, b, False)
    rid = rw.request()
    assert sorted(prices(stock_ok(app, rid))) == [10_500_000, 11_000_000]


def test_one_broker_two_listings_same_photos_stay_two_rows(app, rw):
    """Edge: one broker never makes "the same home" across brokers (db/same_unit.py:135): the broker's own duplicate
    question, not the stock's."""
    pics = real_photos(2)
    give(rw, good(rw, L, 11_000_000, area_m2=60), pics)
    give(rw, good(rw, L, 10_800_000, area_m2=60), pics)
    rid = rw.request()
    assert sorted(prices(stock_ok(app, rid))) == [10_800_000, 11_000_000]


def test_cheaper_copy_of_a_cooled_down_broker_is_never_the_row(app, rw):
    """Edge: the cheaper broker is under the 7-day propose penalty (db.match._broker_refusal, renter_stock.py:49): the
    row shows the other broker's price and Xin xem goes only to that broker."""
    pics = real_photos(2)
    a, b = same_home(rw, L, 11_000_000, T, 10_500_000, pics)
    cooldown(rw, T)
    rid = rw.request()
    mr = rw.mr_of(rid)
    body = stock_ok(app, rid)
    assert prices(body) == [11_000_000], prices(body)
    status, _answer = ask(app, rid, [key_of(body, 11_000_000)])
    assert status == 200
    assert responses(rw, mr) == {L: [a]}, responses(rw, mr)


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="OFFERDEDUP NEW (round 0): the stock reads only db.match._broker_refusal (debt, 7-day "
                          "penalty), not spam_strikes.banned, so a locked broker's cheaper copy is the row and gets the ask")
def test_cheaper_copy_of_a_banned_broker_is_never_the_row(app, rw):
    """Edge: the cheaper broker's account is locked (spam_strikes.banned = 1, the lock the offers page hides,
    renter_offers.py:404/567). The stock must not show that broker's price nor send them the renter's ask."""
    pics = real_photos(2)
    a, b = same_home(rw, L, 11_000_000, T, 10_500_000, pics)
    ban(rw, T)
    rid = rw.request()
    mr = rw.mr_of(rid)
    body = stock_ok(app, rid)
    assert prices(body) == [11_000_000], prices(body)
    status, _answer = ask(app, rid, [key_of(body, 11_000_000)])
    assert status == 200
    assert responses(rw, mr) == {L: [a]}, responses(rw, mr)
