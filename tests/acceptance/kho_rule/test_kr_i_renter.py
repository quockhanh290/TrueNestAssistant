"""Rule I in the client bot (stock + proposals): the same home and the same price as /kho. Spec 2.I.

The gate of the client bot stock is test_kr_one_gate.py (spec 2.K). Here: grouping, labels, card and price.
"""
import pytest

from khorule_renter_harness import (  # noqa: F401
    INCOMPLETE, L, M, OFFERS, RENTER_TG, T, THIRD, app, ask, kho, label, no_ops_send, offered, pair, put,
    responses, rw, sql, stock_ok,
)


def rows(app, rid):
    return stock_ok(app, rid)["items"]


@pytest.mark.parametrize("case", ["both_complete", "cheap_incomplete", "cheap_fails_the_filter"])
def test_i_three_places_one_home_one_price(app, rw, monkeypatch, case):
    over = {"both_complete": None, "cheap_incomplete": INCOMPLETE, "cheap_fails_the_filter": {"pet_policy": "not_allowed"}}[case]
    dear, cheap = pair(rw, low_over=over)
    if case == "cheap_fails_the_filter":                     # 74: not by an empty bedrooms field
        rid = rw.request({"budget_max": 15 * M, "bedrooms": 2, "areas": ["Hải Châu"], "pets": "allowed"})
        from khorule_renter_harness import one_home_that_fails_the_filter
        one_home_that_fails_the_filter(rw, rid, dear, cheap)
    else:
        rid = rw.request()
    from geo import market
    monkeypatch.setattr(market, "MIN_COMPARABLES", 1)
    assert [e["price_vnd"] for e in kho(rw)] == [11 * M]
    assert [i["price_vnd"] for i in rows(app, rid)] == [11 * M]
    assert [(c["n"], c["median"]) for c in market.market_table(rw.path)["cells"]] == [(1, 11 * M)]


def test_i_stock_follows_a_same_label(app, rw):
    a = put(rw, L, 12 * M, ["one"], area_m2=60)
    b = put(rw, T, 11 * M, ["one"], area_m2=100)
    rid = rw.request()
    assert len(rows(app, rid)) == 2, "fixture: only 'maybe'"
    label(rw, a, b)
    assert [i["price_vnd"] for i in rows(app, rid)] == [11 * M]


def test_i_stock_follows_a_different_label(app, rw):
    a, b = pair(rw)
    label(rw, a, b, "different")
    rid = rw.request()
    assert sorted(i["price_vnd"] for i in rows(app, rid)) == [11 * M, 12 * M]


@pytest.mark.parametrize("how", ["rented", "over_budget"])
def test_i_stock_labels_bridge_a_filtered_middle(app, rw, how):
    a = put(rw, L, 14 * M, ["ab"], area_m2=50)
    b = put(rw, T, 15.5 * M if how == "over_budget" else 13.5 * M, ["ab", "bc"], area_m2=80)
    c = put(rw, THIRD, 13 * M, ["bc"], area_m2=120)
    label(rw, a, b)
    label(rw, b, c)
    if how == "rented":
        rw.set_status(b, "rented")
    rid = rw.request()
    assert [i["price_vnd"] for i in rows(app, rid)] == [13 * M]


def test_i_stock_rule_bridges_a_live_middle_over_budget(app, rw):
    put(rw, L, 14 * M, ["ab1", "ab2"])
    put(rw, T, 15.5 * M, ["ab1", "ab2", "bc1", "bc2"])
    put(rw, THIRD, 13 * M, ["bc1", "bc2"])
    assert [i["price_vnd"] for i in rows(app, rw.request())] == [13 * M]


def test_i_stock_card_is_filled_like_the_kho(app, rw):
    pair(rw, low_over={"area_m2": None})
    rid = rw.request()
    assert kho(rw)[0]["area_m2"] == 65, "the kho fills the area"
    [item] = rows(app, rid)
    assert item["price_vnd"] == 11 * M and "65 m²" in item["meta"], item["meta"]


def test_i_stock_carries_the_other_prices_and_no_broker(app, rw):
    pair(rw)
    body = stock_ok(app, rw.request())
    [item] = body["items"]
    assert item.get("other_prices") == [12 * M]
    assert not {"broker_id", "listing_id", "broker", "sources"} & set(item)


def test_i_stock_tie_is_the_kho_tie(app, rw):
    a, b = pair(rw, low=12 * M)
    worse, better = sorted((a, b))
    sql(rw, "UPDATE tg_listings SET parsed=json_remove(parsed, '$.balcony_direction', '$.ward') WHERE id=?", (worse,))
    rid = rw.request()
    from db import listing_rules, renter
    from renter import renter_stock
    assert listing_rules.listing_quality(rw.db.get_listing(better)) > listing_rules.listing_quality(
        rw.db.get_listing(worse)), "fixture"
    [unit] = renter_stock.stock_units(renter.get_active_request(RENTER_TG))
    assert unit["rep"]["id"] == better == kho(rw)[0]["id"], rid


def test_i_offers_follow_a_same_label(app, rw):
    a = put(rw, L, 12 * M, ["one"], area_m2=60)
    b = put(rw, T, 11 * M, ["one"], area_m2=100)
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.offer(L, mr, [a])
    rw.offer(T, mr, [b])
    assert len(offered(app, rid)) == 2, "fixture: only 'maybe'"
    label(rw, a, b)
    assert [h["price_vnd"] for h in offered(app, rid)] == [11 * M]


def test_i_offers_follow_a_different_label(app, rw):
    a, b = pair(rw)
    label(rw, a, b, "different")
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.offer(L, mr, [a])
    rw.offer(T, mr, [b])
    assert sorted(h["price_vnd"] for h in offered(app, rid)) == [11 * M, 12 * M]


def test_i_offers_labels_bridge_a_middle_that_was_not_proposed(app, rw):
    a = put(rw, L, 12 * M, ["ab"], area_m2=50)
    b = put(rw, T, 11.5 * M, ["ab", "bc"], area_m2=80)
    c = put(rw, THIRD, 11 * M, ["bc"], area_m2=120)
    label(rw, a, b)
    label(rw, b, c)
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.offer(L, mr, [a])
    rw.offer(THIRD, mr, [c])
    assert [h["price_vnd"] for h in offered(app, rid)] == [11 * M]


@pytest.mark.parametrize("first,later", [(11.5, 10.5)], ids=["pinned_dearer"])     # a pin that then waits: open
def test_i_offers_keep_the_copy_the_renter_pinned(app, rw, first, later):
    a = put(rw, L, first * M, ["pin-1", "pin-2"])
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.offer(L, mr, [a])
    [seen] = offered(app, rid)
    status, body = app.call("POST", OFFERS + rid + "/shortlist", uid=RENTER_TG, body={"keys": [seen["key"]]})
    assert status == 200, (status, body)
    b = put(rw, T, later * M, ["pin-1", "pin-2"])
    rw.offer(T, mr, [b])
    assert [(h["key"], h["price_vnd"]) for h in offered(app, rid)] == [(seen["key"], first * M)]
