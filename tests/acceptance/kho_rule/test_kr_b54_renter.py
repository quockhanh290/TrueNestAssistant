"""Decision 54 at the renter: the price seen (22, 26), who is invited (49, rule 8), order and filter (rule 7).

Rule 7 is SUY RA từ 54 (điều phối suy ra, Khanh chưa được hỏi riêng).
Every comparable home has one price. A broker under the main price (55, 57, 64, 65): test_kr_n64_*, test_kr_n65_*.
"""
import re

import pytest

from khorule_ask_harness import (  # noqa: F401
    L, M, STOCK, T, THIRD, app, homes, named, no_ops_send, post_times, prod, put, rw,
)
from khorule_renter_harness import H, RENTER_TG, aged, ban, kho, label, responses, stock_ok


def area(rw, median, n=5):
    for _ in range(n):
        rw.set_status(put(rw, H, median * M), "uncertain")


def twins(rw, low, high):
    return put(rw, T, low * M, ["tw-1", "tw-2"]), put(rw, L, high * M, ["tw-1", "tw-2"])


def press(app, rid, prices):
    status, body = app.call("POST", STOCK + rid + "/ask", uid=RENTER_TG,
                            body={"keys": list(prices), "seen_prices": prices})
    assert status == 200, (status, body)
    return body


def seen(app, rid):
    return {i["key"]: i["price_vnd"] for i in stock_ok(app, rid)["items"]}


def quoted(rw, rid):
    rw.table("renter_ask_prices")
    return {r["quoted_price_vnd"] for r in rw.q("SELECT * FROM renter_ask_prices WHERE request_id=?", rid)}


def test_n_decision_26_under_54_the_median_moved_before_the_press(app, rw):
    area(rw, 12, 4)
    twins(rw, 5, 12)
    rid = rw.request()
    page = seen(app, rid)
    assert list(page.values()) == [5 * M], "four to compare with"
    area(rw, 12, 1)
    body = press(app, rid, page)
    assert [c["key"] for c in body.get("price_changed") or []] == list(page), body
    assert re.search(r"vừa đổi từ 5 triệu sang 12 triệu", str(body["price_changed"])), body
    assert responses(rw, rw.mr_of(rid)) == {}, "nothing is sent at the old price"


def test_n_decision_26_under_54_the_lowest_is_not_the_price_seen(app, rw):
    area(rw, 12)
    twins(rw, 5, 12)
    rid = rw.request()
    page = seen(app, rid)
    assert list(page.values()) == [12 * M]
    body = press(app, rid, {key: 5 * M for key in page})
    assert [c["key"] for c in body.get("price_changed") or []] == list(page), body
    assert responses(rw, rw.mr_of(rid)) == {}


def test_n_decision_22_under_54_the_median_moved_after_the_press(app, rw):
    named(rw)
    area(rw, 12, 4)
    twins(rw, 5, 12)
    rid = rw.request()
    press(app, rid, seen(app, rid))
    assert quoted(rw, rid) == {5 * M}
    area(rw, 12, 1)
    assert [e["price_vnd"] for e in kho(rw)] == [12 * M], "the card of now"
    assert quoted(rw, rid) == {5 * M}
    assert post_times(app, rid)[0] == 200
    assert homes(app, rid, L)[0].get("agree_price_vnd") == 5 * M


def test_n_decision_49_under_54_who_reported_it_rented_is_not_invited(app, rw):
    area(rw, 12)
    low = put(rw, T, 5 * M, ["ab-1", "ab-2"])
    main = put(rw, L, 12 * M, ["ab-1", "ab-2", "bc-1", "bc-2"])
    gone = put(rw, THIRD, 12 * M, ["bc-1", "bc-2"])
    rw.set_status(gone, "rented")
    aged(rw, gone, 30)                                       # an old report: no conflict (decision 45)
    rid = rw.request()
    page = seen(app, rid)
    assert list(page.values()) == [12 * M]
    press(app, rid, page)
    assert responses(rw, rw.mr_of(rid)) == {T: [low], L: [main]}


@pytest.mark.parametrize("how", ["rule_F", "labels"])
def test_b_rule_8_the_client_bot_bridges_and_never_asks_the_locked_broker(app, rw, how):
    area(rw, 12)
    if how == "rule_F":
        first = put(rw, L, 12 * M, ["ab-1", "ab-2"])
        put(rw, T, 10 * M, ["ab-1", "ab-2", "bc-1", "bc-2"])
        last = put(rw, THIRD, 14 * M, ["bc-1", "bc-2"])
    else:
        first, mid, last = put(rw, L, 12 * M), put(rw, T, 10 * M), put(rw, THIRD, 14 * M)
        label(rw, first, mid)
        label(rw, mid, last)
    ban(rw, T)
    rid = rw.request()
    items = stock_ok(app, rid)["items"]
    assert [(i["price_vnd"], i.get("other_prices")) for i in items] == [(12 * M, [14 * M])]
    press(app, rid, {items[0]["key"]: 12 * M})
    assert responses(rw, rw.mr_of(rid)) == {L: [first], THIRD: [last]}
    assert quoted(rw, rid) == {12 * M}


# ---- rule 7

@pytest.mark.parametrize("query,prices", [("", [8, 10, 12]), ("?sort=price_asc", [8, 10, 12]),
                                          ("?sort=price_desc", [12, 10, 8]), ("?min_price=11000000", [12]),
                                          ("?max_price=6000000", []), ("?max_price=10000000", [8, 10])])
def test_b_rule_7_the_kho_orders_and_filters_by_the_main_price(app, rw, query, prices):
    """SUY RA từ 54 (điều phối suy ra, Khanh chưa được hỏi riêng)."""
    area(rw, 12)
    twins(rw, 5, 12)
    put(rw, H, 8 * M)
    put(rw, THIRD, 10 * M)
    rw.bind()
    import kho_public
    kho_public.reset()
    status, body = app.call("GET", "/api/kho" + query)
    assert status == 200
    assert [i["price_vnd"] for i in body["items"]] == [p * M for p in prices]
    assert (body["facets"]["price_min"], body["facets"]["price_max"]) == (8 * M, 12 * M)


def test_b_rule_7_the_client_bot_orders_by_the_main_price(app, rw):
    """SUY RA từ 54 (điều phối suy ra, Khanh chưa được hỏi riêng)."""
    area(rw, 12)
    twins(rw, 5, 12)
    put(rw, H, 8 * M)
    put(rw, THIRD, 10 * M)
    assert [i["price_vnd"] for i in stock_ok(app, rw.request())["items"]] == [8 * M, 10 * M, 12 * M]


@pytest.mark.parametrize("n,shown", [(5, []), (4, [10])], ids=["main25", "main10"])
def test_b_rule_7_the_budget_is_held_against_the_main_price(app, rw, n, shown):
    """SUY RA từ 54 (điều phối suy ra, Khanh chưa được hỏi riêng). The budget is 15 million."""
    area(rw, 24, n)
    twins(rw, 10, 25)
    rid = rw.request()
    assert [i["price_vnd"] for i in stock_ok(app, rid)["items"]] == [p * M for p in shown]
    rw.bind()
    row = prod("db.renter").get_request(rid)
    assert prod("renter.renter_stock").has_stock(row) is bool(shown), "the two-hour message follows the same filter"
