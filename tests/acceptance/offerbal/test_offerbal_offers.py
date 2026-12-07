"""OFFERBAL decisions 1 and 2 on the server (spec 2.1, 2.2, edges B2/B3/B5, tests T1-T3, T5; owner section 9).

Entry: the real HTTP routes GET /api/renter/offers/<rid> (renter_offers.offers_page), GET .../home/<key>
(renter_offers.home_page), POST .../shortlist (renter_offers.save_shortlist), GET /api/renter/me (offer_stats).
Proposals go through webapp.api.submit_propose. Same-home copies share REAL RentInDanang photos (offerbal_harness).
"""
from offerbal_harness import (  # noqa: F401
    H, L, M, RENTER_TG, T, app, chain_home, copies_of, detail, good, home_of, live_homes, me, offers, offers_row,
    post_shortlist, real_photos, rw,
)


def three_brokers_one_home(rw, prices=(12_000_000, 10_000_000, 11_000_000)):
    """T2 world: L at prices[0], T at prices[1], M at prices[2], one real home; the dearest broker sends first."""
    pics = real_photos(4)
    a, b, c = chain_home(rw, [(L, prices[0]), (T, prices[1]), (M, prices[2])], pics)
    rid = rw.request()
    mr = rw.mr_of(rid)
    for uid, lid in ((L, a), (M, c), (T, b)):
        rw.offer(uid, mr, [lid])
    return rid, mr, (a, b, c)


# ---- 2.1: ten at a time, mixed brokers, best fit first ----------------------------------------------------------------

def test_t1_page_size_is_ten_and_the_list_is_one_flat_best_fit_order_across_brokers(app, rw):
    """T1. 4 brokers x 3 different homes, same fit, sent in reverse price order: the server keeps every home (the
    page shows 10 at a time, 2.1.1-2) in _home_order (here: price ascending), brokers interleaved, page_size == 10."""
    prices = {L: (9_000_000, 11_000_000, 13_000_000), T: (9_500_000, 11_500_000, 13_500_000),
              M: (10_000_000, 12_000_000, 14_000_000), H: (10_500_000, 12_500_000, 14_500_000)}
    made = {uid: [good(rw, uid, p) for p in ps] for uid, ps in prices.items()}
    rid = rw.request()
    mr = rw.mr_of(rid)
    for uid in (H, M, T, L):
        rw.offer(uid, mr, list(reversed(made[uid])))
    page = offers(app, rid)
    shown = [h["price_vnd"] for h in live_homes(page)]
    assert shown == sorted(p for ps in prices.values() for p in ps), shown
    owners = [h["broker_key"] for h in live_homes(page)]
    assert len(owners) == 12 and owners[:4] != [owners[0]] * 4 and len(set(owners[:4])) == 4, \
        f"decision 1: one list mixing every broker, not one block per broker: {owners}"
    assert page.get("page_size") == 10, f"spec 2.1.1: offers_page returns page_size 10, got {page.get('page_size')}"


# ---- 2.2: one home, several brokers ---------------------------------------------------------------------------------

def test_t2_one_home_three_brokers_is_one_row_at_the_lowest_price_with_the_other_copies(app, rw):
    """T2. L 12tr, T 10tr, M 11tr, one real home: one live row at 10tr (T), copies = [M 11tr, L 12tr] (price
    ascending), each with its own key, broker and price; the home counts once (offer_stats)."""
    rid, _mr, _ids = three_brokers_one_home(rw)
    page = offers(app, rid)
    rows = live_homes(page)
    assert [h["price_vnd"] for h in rows] == [10_000_000], [h["price_vnd"] for h in rows]
    copies = copies_of(rows[0])
    assert [c["price_vnd"] for c in copies] == [11_000_000, 12_000_000], copies
    for c in copies:
        assert set(c) >= {"key", "broker_key", "broker_name", "price_vnd", "price_text"}, c
        assert c["key"] != rows[0]["key"] and c["broker_key"] != rows[0]["broker_key"], c
    assert len({c["key"] for c in copies}) == 2 and len({c["broker_key"] for c in copies}) == 2
    assert offers_row(me(app))["count"] == 1
    assert page["summary"]["homes"] == 1, page["summary"]


def test_t2_the_lowest_price_wins_even_when_the_stock_card_prefers_a_price_near_the_market(app, rw, monkeypatch,
                                                                                            tmp_path):
    """T2 mutation (2.2.1): the stock card's main copy is chosen by decision 54/68 (>= 80% of the price nearest the
    market, unit_pick.price_info). The offers page drops that override: with a 12tr market, T's 9tr copy (75% of the
    anchor, not suspect) is still the shown copy, L's 12tr and M's 11tr are the others."""
    from kho_harness import market
    market(monkeypatch, tmp_path)
    rid, _mr, _ids = three_brokers_one_home(rw, prices=(12_000_000, 9_000_000, 11_000_000))
    rows = live_homes(offers(app, rid))
    assert [h["price_vnd"] for h in rows] == [9_000_000], [h["price_vnd"] for h in rows]
    assert [c["price_vnd"] for c in copies_of(rows[0])] == [11_000_000, 12_000_000]


def test_q3_a_suspect_price_is_never_the_shown_price_but_is_still_listed(app, rw, monkeypatch, tmp_path):
    """Section 9 (Q3): a price under a third of the area price (3.5tr vs 12tr) is not the main price; it stays in the
    list of brokers so the renter can still pick it."""
    from kho_harness import market
    market(monkeypatch, tmp_path)
    rid, _mr, _ids = three_brokers_one_home(rw, prices=(12_000_000, 3_500_000, 11_000_000))
    rows = live_homes(offers(app, rid))
    assert [h["price_vnd"] for h in rows] == [11_000_000], [h["price_vnd"] for h in rows]
    assert sorted(c["price_vnd"] for c in copies_of(rows[0])) == [3_500_000, 12_000_000]


def test_b2_equal_prices_show_one_row_and_list_the_other_broker(app, rw):
    """B2. Two brokers at the same price: one row, the other broker in copies at that price."""
    rid, _mr, _ids = three_brokers_one_home(rw, prices=(10_000_000, 10_000_000, 11_000_000))
    rows = live_homes(offers(app, rid))
    assert [h["price_vnd"] for h in rows] == [10_000_000]
    assert sorted(c["price_vnd"] for c in copies_of(rows[0])) == [10_000_000, 11_000_000]


def test_b5_a_brokers_own_second_post_is_never_listed_as_another_broker(app, rw):
    """B5 (rule 05/11) + OB2 "+N OTHER agents": two posts of the SAME broker are never "another broker" of a home.
    Whatever the page does with them today (measured on main 5bf6a0ac: one row, the stock card joins them), no row
    lists a copy of its own broker, and the brokers in copies are distinct."""
    pics = real_photos(2)
    from offerbal_harness import give
    a = give(rw, good(rw, L, 10_000_000, area_m2=60), pics)
    b = give(rw, good(rw, L, 10_500_000, area_m2=60), pics, copy=True)
    rid = rw.request()
    rw.offer(L, rw.mr_of(rid), [a, b])
    rows = live_homes(offers(app, rid))
    assert rows, "harness: the broker's homes are on the page"
    for h in rows:
        others = [c["broker_key"] for c in copies_of(h)]
        assert h["broker_key"] not in others and len(others) == len(set(others)), (h["broker_key"], others)


def test_t2_detail_lists_every_broker_of_the_home(app, rw):
    """2.2.4: the home page of the shown copy lists the other brokers (same 'copies' shape), lowest first."""
    rid, _mr, _ids = three_brokers_one_home(rw)
    row = live_homes(offers(app, rid))[0]
    home = detail(app, rid, row["key"])
    assert home["price_vnd"] == 10_000_000
    assert [c["price_vnd"] for c in copies_of(home)] == [11_000_000, 12_000_000]
    assert all("phone" not in c and "0911" not in str(c) for c in copies_of(home)), "2.2.6: no broker phone"


# ---- 2.2.5: choosing a broker = ticking that broker's copy -----------------------------------------------------------

def test_t3_ticking_another_brokers_copy_makes_it_the_shown_copy(app, rw):
    """T3. The renter picks L (12tr) for the home: the shortlist holds (L, a) only; the page now shows L's copy at 12tr
    and lists T 10tr and M 11tr as the others; the home still counts once."""
    rid, _mr, (a, _b, _c) = three_brokers_one_home(rw)
    row = live_homes(offers(app, rid))[0]
    pick_l = [c for c in copies_of(row) if c["price_vnd"] == 12_000_000][0]
    status, body = post_shortlist(app, rid, [pick_l["key"]])
    assert status == 200, ("2.2.5: save_shortlist accepts the key of a hidden copy", status, body)
    assert [(r["broker_id"], str(r["listing_id"])) for r in rw.shortlist(rid)] == [(L, str(a))]
    rows = live_homes(offers(app, rid))
    assert [h["price_vnd"] for h in rows] == [12_000_000] and rows[0]["in_shortlist"], rows
    assert [c["price_vnd"] for c in copies_of(rows[0])] == [10_000_000, 11_000_000]
    assert offers_row(me(app))["count"] == 1


def test_t3_ticking_broker_b_removes_broker_a_of_the_same_home(app, rw):
    """T3. One home, one broker: pick L, then pick M (with another home kept ticked): L's row is gone, M's is there,
    the other home stays; never two copies of one home in renter_shortlist."""
    rid, mr, (a, _b, c) = three_brokers_one_home(rw)
    other = good(rw, H, 13_000_000)
    rw.offer(H, mr, [other])
    page = offers(app, rid)
    row = home_of(page, 10_000_000)
    keep = home_of(page, 13_000_000)["key"]
    by_price = {cp["price_vnd"]: cp["key"] for cp in copies_of(row)}
    status, _ = post_shortlist(app, rid, [by_price[12_000_000], keep])
    assert status == 200
    status, _ = post_shortlist(app, rid, [by_price[11_000_000], keep])
    assert status == 200
    got = {(r["broker_id"], str(r["listing_id"])) for r in rw.shortlist(rid)}
    assert got == {(M, str(c)), (H, str(other))}, got
    assert (L, str(a)) not in got


def test_t3_one_save_naming_two_copies_of_one_home_never_keeps_both(app, rw):
    """2.2.5 'a home has ONE broker': a save naming two copies of the same home is refused (4xx, nothing changed) or
    keeps exactly one of them; it never leaves two brokers ticked for one home."""
    rid, _mr, ids = three_brokers_one_home(rw)
    row = live_homes(offers(app, rid))[0]
    mine = {str(i) for i in ids}
    status, _ = post_shortlist(app, rid, [row["key"]])
    assert status == 200
    before = [str(r["listing_id"]) for r in rw.shortlist(rid)]
    keys = [row["key"]] + [c["key"] for c in copies_of(row)][:1]
    status, _ = post_shortlist(app, rid, keys)
    held = [str(r["listing_id"]) for r in rw.shortlist(rid) if str(r["listing_id"]) in mine]
    assert ((400 <= status < 500 and [str(r["listing_id"]) for r in rw.shortlist(rid)] == before)
            or (status == 200 and len(held) == 1)), (status, held)


def test_t3_choosing_a_broker_keeps_the_five_homes_per_broker_cap(app, rw):
    """save_shortlist keeps its cap of 5 homes per broker (renter_offers.py:929) for hidden copies too."""
    pics = real_photos(12)
    rid = rw.request()
    mr = rw.mr_of(rid)
    pairs = [chain_home(rw, [(T, 10_000_000 + i * 100_000), (L, 12_000_000 + i * 100_000)], pics[2 * i:2 * i + 2])
             for i in range(6)]
    rw.offer(T, mr, [p[0] for p in pairs[:5]])
    rw.offer(L, mr, [p[1] for p in pairs[:5]])
    page = offers(app, rid)
    l_keys = [c["key"] for h in live_homes(page) for c in copies_of(h) if c["price_vnd"] >= 12_000_000]
    assert len(l_keys) == 5, l_keys
    status, _ = post_shortlist(app, rid, l_keys)
    assert status == 200 and len(rw.shortlist(rid)) == 5


# ---- B3: a copy leaves the market ------------------------------------------------------------------------------------

def test_t5_the_shown_copy_rented_out_hands_the_row_to_the_next_lowest(app, rw):
    """T5 / B3. T's 10tr copy is rented: the row shows M 11tr, copies = [L 12tr]; all three rented: the home is
    'gone' and counts 0."""
    rid, _mr, (a, b, c) = three_brokers_one_home(rw)
    rw.set_status(b, "rented")
    rows = live_homes(offers(app, rid))
    assert [h["price_vnd"] for h in rows] == [11_000_000], [h["price_vnd"] for h in rows]
    assert [cp["price_vnd"] for cp in copies_of(rows[0])] == [12_000_000]
    for lid in (a, c):
        rw.set_status(lid, "rented")
    assert live_homes(offers(app, rid)) == []
    assert offers_row(me(app))["count"] == 0
