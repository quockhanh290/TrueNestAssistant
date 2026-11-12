"""OFFERDEDUP K2: the renter's offers page merges one real home proposed by several brokers (owner 12/11, popup via the
broker session): rule F of db/same_unit.py (same_unit_groups), each home once, the copy of the broker with the lowest
price (decision 05/11, same as the stock page). Spec: .coord/_spec_offerdedup.md section K2 (defaults D1-D6).

Entry: the real HTTP routes GET /api/renter/offers/<rid> (renter_offers.offers_page), GET /api/renter/me
(renter_hub.hub_state -> renter_offers.offer_stats), POST /api/renter/offers/<rid>/skip and /shortlist. Proposals go
through webapp.api.submit_propose (compare_harness.CWorld.offer). Photos are real RID photos (offerdedup_harness).

Red on main c942794 because renter_offers._broker_rows (renter_offers.py:386-447) lists every broker's copy; the
"canh" tests (edges) are green on main and must stay green.
"""
import pytest

from offerdedup_harness import (  # noqa: F401
    L, M, OFFERS, RENTER_TG, T, app, assert_same_unit_rule, ban, give, good, live_homes, me, offers, offers_row,
    real_photos, rw, same_home, stock_ok,
)

ODD = pytest.mark.xfail(strict=True, raises=AssertionError,
                        reason="OFFERDEDUP: the offers page does not merge one home proposed by two brokers yet")


def both_propose(rw, pics, price_l=11_000_000, price_t=10_500_000, first=L):
    """L and T both propose the same real home (L at price_l, T at price_t); `first` sends first."""
    a, b = same_home(rw, L, price_l, T, price_t, pics)
    assert_same_unit_rule(a, b, True)
    rid = rw.request()
    mr = rw.mr_of(rid)
    order = [(L, a), (T, b)] if first == L else [(T, b), (L, a)]
    for uid, lid in order:
        rw.offer(uid, mr, [lid])
    return rid, mr, a, b


# ---- D1: one row per real home, the lowest price ------------------------------------------------------------------

@ODD
def test_one_home_two_brokers_shows_once_at_the_lowest_price(app, rw):
    """D1. The dearer broker sends first, so insertion order cannot pass this. Control: a different home of M stays."""
    pics = real_photos(3)
    rid, mr, a, b = both_propose(rw, pics[:2], first=L)
    other = give(rw, good(rw, M, 12_000_000, area_m2=60), pics[2:3])
    rw.offer(M, mr, [other])
    page = offers(app, rid)
    assert sorted(h["price_vnd"] for h in live_homes(page)) == [10_500_000, 12_000_000], \
        [h["price_vnd"] for h in live_homes(page)]
    assert page["summary"]["homes"] == 2, page["summary"]       # renter_offers.py:607 summary.homes = live homes


@ODD
def test_broker_blocks_never_point_at_a_hidden_copy(app, rw):
    """D1. Every key a broker block lists (renter_offers.py:574 home_keys) is a home on the page, and the block counts
    (renter_offers.py:575 count) add up to the merged homes: the dearer copy is in no block."""
    pics = real_photos(2)
    rid, _mr, _a, _b = both_propose(rw, pics)
    page = offers(app, rid)
    shown = {h["key"] for h in page["homes"]}
    listed = [k for broker in page["brokers"] for k in broker["home_keys"]]
    assert set(listed) <= shown and len(listed) == len(set(listed)) == 1, (listed, shown)
    assert sum(broker["count"] for broker in page["brokers"]) == 1, [b["count"] for b in page["brokers"]]


@ODD
def test_the_offers_page_and_the_stock_show_the_same_price_for_the_home(app, rw):
    """Owner 12/11 "GIỐNG kho căn": one shared rule, so the stock row and the offers row of one home carry one price."""
    pics = real_photos(2)
    rid, _mr, _a, _b = both_propose(rw, pics, price_l=10_900_000, price_t=11_300_000)
    stock = [item["price_vnd"] for item in stock_ok(app, rid)["items"]]
    page = [h["price_vnd"] for h in live_homes(offers(app, rid))]
    assert stock == [10_900_000], stock
    assert page == stock, (page, stock)


@ODD
def test_a_gone_cheaper_copy_leaves_the_live_copy_as_the_one_row(app, rw):
    """D1. The cheaper copy was rented out (status 'rented', not live): the home shows once, live, at the other price;
    no second 'gone' row of the same home (renter_offers.py:425 gone rows are otherwise kept)."""
    pics = real_photos(2)
    rid, _mr, _a, b = both_propose(rw, pics)
    rw.set_status(b, "rented")
    page = offers(app, rid)
    assert [(h["price_vnd"], h["gone"]) for h in page["homes"]] == [(11_000_000, False)], \
        [(h["price_vnd"], h["gone"]) for h in page["homes"]]


# ---- D2: counts on the hub (offer_stats) follow the merged homes ---------------------------------------------------

@ODD
def test_hub_count_and_new_count_merged_homes(app, rw):
    """D2. GET /api/renter/me offers row: count and new are homes after merging (renter_offers.py:492 offer_stats)."""
    pics = real_photos(2)
    _rid, _mr, _a, _b = both_propose(rw, pics)
    row = offers_row(me(app))
    assert (row["count"], row["new"]) == (1, 1), row


@ODD
def test_a_seen_home_sent_again_by_a_second_broker_is_not_new(app, rw):
    """D2. The renter opened the offers page (seen mark, webapp/api_renter.py:67), then a second broker proposes the
    SAME home cheaper: still one home, and not new (she has seen this home)."""
    pics = real_photos(2)
    a, b = same_home(rw, L, 11_000_000, T, 10_500_000, pics)
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.offer(L, mr, [a])
    offers(app, rid)
    rw.clock.advance(600)
    rw.offer(T, mr, [b])
    row = offers_row(me(app))
    assert (row["count"], row["new"]) == (1, 0), row
    assert [h["price_vnd"] for h in live_homes(offers(app, rid))] == [10_500_000]


# ---- D3: Skip hides the home, whichever broker's copy was skipped --------------------------------------------------

def _skip(app, rid, key):
    status, body = app.call("POST", OFFERS + rid + "/skip", uid=RENTER_TG, body={"key": key})
    assert status == 200, (status, body)


@ODD
def test_skipping_the_shown_copy_hides_the_home_from_both_brokers(app, rw):
    """D3. Skip the shown (cheaper, T) copy: the dearer L copy does not take its place."""
    pics = real_photos(2)
    rid, _mr, _a, _b = both_propose(rw, pics)
    page = offers(app, rid)
    shown = live_homes(page)
    assert len(shown) == 1, [h["price_vnd"] for h in shown]
    _skip(app, rid, shown[0]["key"])
    assert live_homes(offers(app, rid)) == []
    assert offers_row(me(app))["count"] == 0


@ODD
def test_a_home_skipped_from_one_broker_stays_hidden_when_another_sends_it(app, rw):
    """D3. The renter skipped L's copy; later T proposes the same home, cheaper: it stays hidden (same home)."""
    pics = real_photos(2)
    a, b = same_home(rw, L, 11_000_000, T, 10_500_000, pics)
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.offer(L, mr, [a])
    _skip(app, rid, live_homes(offers(app, rid))[0]["key"])
    rw.offer(T, mr, [b])
    assert live_homes(offers(app, rid)) == [], [h["price_vnd"] for h in live_homes(offers(app, rid))]
    assert offers_row(me(app))["count"] == 0


# ---- D4: picking the shown home reaches the shown broker -----------------------------------------------------------

@ODD
def test_shortlisting_the_home_goes_to_the_lowest_price_broker_only(app, rw):
    """D4 (default, see spec Q2): the tick on the one shown row goes to the broker of the shown copy (T, cheaper);
    the dearer broker gets no shortlist row. Red today only because two rows exist (the first assert)."""
    pics = real_photos(2)
    rid, _mr, _a, b = both_propose(rw, pics)
    shown = live_homes(offers(app, rid))
    assert len(shown) == 1, [h["price_vnd"] for h in shown]
    status, body = app.call("POST", OFFERS + rid + "/shortlist", uid=RENTER_TG, body={"keys": [shown[0]["key"]]})
    assert status == 200, (status, body)
    assert [(r["broker_id"], r["listing_id"]) for r in rw.shortlist(rid)] == [(T, b)]


# ---- edges (green on main, must stay green) ------------------------------------------------------------------------

def test_edge_two_different_homes_of_two_brokers_both_show(app, rw):
    """Same district, area, bedrooms, different real photos: rule F says different (db/same_unit.py:136-141)."""
    pics = real_photos(4)
    a = give(rw, good(rw, L, 11_000_000, area_m2=60), pics[:2])
    b = give(rw, good(rw, T, 10_500_000, area_m2=60), pics[2:4])
    assert_same_unit_rule(a, b, False)
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.offer(L, mr, [a])
    rw.offer(T, mr, [b])
    row = offers_row(me(app))                 # before GET offers: that GET marks the page seen (api_renter.py:67)
    assert (row["count"], row["new"]) == (2, 2), row
    assert sorted(h["price_vnd"] for h in live_homes(offers(app, rid))) == [10_500_000, 11_000_000]


def test_edge_one_broker_two_listings_same_photos_both_show(app, rw):
    """One broker only: nothing changes, even with the same photos twice (db/same_unit.py:135)."""
    pics = real_photos(2)
    a = give(rw, good(rw, L, 11_000_000, area_m2=60), pics)
    b = give(rw, good(rw, L, 10_800_000, area_m2=60), pics)
    rid = rw.request()
    rw.offer(L, rw.mr_of(rid), [a, b])
    page = offers(app, rid)
    assert sorted(h["price_vnd"] for h in live_homes(page)) == [10_800_000, 11_000_000]
    assert offers_row(me(app))["count"] == 2


def test_edge_a_banned_brokers_cheaper_copy_is_never_the_shown_one(app, rw):
    """The cheaper broker's account is locked (spam_strikes.banned, renter_offers.py:567 hides locked brokers): the home
    shows once, at the unlocked broker's price; the hub counts one home; shortlist goes to the unlocked broker."""
    pics = real_photos(2)
    rid, _mr, a, _b = both_propose(rw, pics)
    ban(rw, T)
    shown = live_homes(offers(app, rid))
    assert [h["price_vnd"] for h in shown] == [11_000_000], [h["price_vnd"] for h in shown]
    assert offers_row(me(app))["count"] == 1
    status, body = app.call("POST", OFFERS + rid + "/shortlist", uid=RENTER_TG, body={"keys": [shown[0]["key"]]})
    assert status == 200, (status, body)
    assert [(r["broker_id"], r["listing_id"]) for r in rw.shortlist(rid)] == [(L, a)]


# ---- D5 / Q3 (Khanh 12/11): a copy the renter already ticked stays the shown copy ----------------------------------

@ODD
def test_a_shortlisted_copy_stays_shown_when_a_cheaper_copy_arrives(app, rw):
    """D5/Q3. The renter ticked L's copy (11.0M); then T proposes the same home at 10.5M: the one row stays L's copy,
    still ticked, and the shortlist still points at L (no broker swapped under the renter)."""
    pics = real_photos(2)
    a, b = same_home(rw, L, 11_000_000, T, 10_500_000, pics)
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.offer(L, mr, [a])
    first = live_homes(offers(app, rid))
    assert len(first) == 1
    status, body = app.call("POST", OFFERS + rid + "/shortlist", uid=RENTER_TG, body={"keys": [first[0]["key"]]})
    assert status == 200, (status, body)
    rw.offer(T, mr, [b])
    shown = live_homes(offers(app, rid))
    assert [(h["key"], h["price_vnd"], h["in_shortlist"]) for h in shown] == [(first[0]["key"], 11_000_000, True)], \
        [(h["key"], h["price_vnd"], h["in_shortlist"]) for h in shown]
    assert [(r["broker_id"], r["listing_id"]) for r in rw.shortlist(rid)] == [(L, a)]


# ---- D6 (Khanh 12/11): an old link to a now-hidden copy opens the shown copy ---------------------------------------

@ODD
def test_old_link_to_a_hidden_copy_opens_the_shown_copy(app, rw):
    """D6. The renter got L's key (old bot message / link); T then proposes the same home cheaper, so L's copy is hidden.
    GET /api/renter/offers/<rid>/home/<old key> (webapp/server.py:362 -> renter_offers.home_page) answers 200 with the
    shown copy (T, 10.5M, the key on the list), not L's hidden copy and not 404."""
    pics = real_photos(2)
    a, b = same_home(rw, L, 11_000_000, T, 10_500_000, pics)
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.offer(L, mr, [a])
    old_key = live_homes(offers(app, rid))[0]["key"]
    rw.offer(T, mr, [b])
    shown = live_homes(offers(app, rid))
    assert len(shown) == 1, [h["price_vnd"] for h in shown]
    status, body = app.call("GET", OFFERS + rid + "/home/" + old_key, uid=RENTER_TG)
    assert status == 200, (status, body)
    assert (body["home"]["key"], body["home"]["price_vnd"]) == (shown[0]["key"], 10_500_000), body["home"]["key"]
