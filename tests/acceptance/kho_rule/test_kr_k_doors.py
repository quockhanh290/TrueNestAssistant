"""The two doors, /kho and the client bot stock, agree (spec 2.K, 4.4). Price-neutral.

Control (green before the change): group before filter [never_asked].
"""
import time

import pytest

from khorule_harness import others
from khorule_renter_harness import (  # noqa: F401
    L, M, T, THIRD, age_ask, aged, app, hold, kho, no_ops_send, put, rw, sql, stock_ok,
)


def prices(card):
    return sorted({card["price_vnd"], *others(card)})


def both(app, rw, rid):
    return kho(rw), stock_ok(app, rid)["items"]


def test_d_the_bot_stock_carries_the_flag_of_the_kho(app, rw):
    for _ in range(5):
        put(rw, THIRD, 10 * M)
    names = ["flag-1", "flag-2"]
    ids = [put(rw, L, 12 * M, names), put(rw, T, 1_200_000, names)]
    rid = rw.request()
    web, bot = both(app, rw, rid)
    card = [e for e in web if e["id"] in ids]
    assert len(card) == 1 and prices(card[0]) == [1_200_000, 12 * M]
    assert card[0].get("suspect_prices") == [1_200_000]
    twin = [i for i in bot if 12 * M in prices(i)]
    assert len(twin) == 1 and prices(twin[0]) == prices(card[0])
    assert twin[0].get("suspect_prices") == card[0]["suspect_prices"]


@pytest.mark.parametrize("middle", ["hidden", "never_asked"])
def test_k_both_doors_group_before_they_filter(app, rw, middle):
    put(rw, L, 11 * M, ["ch-1", "ch-2"])
    mid = put(rw, T, 11 * M, ["ch-1", "ch-2", "ch-3", "ch-4"])
    put(rw, THIRD, 11 * M, ["ch-3", "ch-4"])
    if middle == "hidden":
        age_ask(rw, mid)
    else:
        aged(rw, mid, 25)
    rid = rw.request()
    web, bot = both(app, rw, rid)
    assert [e["price_vnd"] for e in web] == [i["price_vnd"] for i in bot] == [11 * M]


def test_k_both_doors_show_a_confirmed_listing_with_an_old_question(app, rw):
    lid = put(rw, T, 11 * M)
    age_ask(rw, lid)
    aged(rw, lid, 14.01)
    rid = rw.request()
    web, bot = both(app, rw, rid)
    assert [e["price_vnd"] for e in web] == [i["price_vnd"] for i in bot] == [11 * M]


def test_o_both_doors_drop_a_home_reported_rented(app, rw, monkeypatch):
    names = ["cf-1", "cf-2"]
    r = put(rw, L, 11 * M, names)
    put(rw, T, 11 * M, names)
    put(rw, THIRD, 9 * M)
    now = time.time()
    sql(rw, "UPDATE tg_listings SET status='rented', confirmed_at=?, updated_at=? WHERE id=?", (now - 40 * 86400, now, r))
    rw.bind()
    from db import kho_age
    monkeypatch.setattr(kho_age, "_now", lambda value=None: time.time() if value is None else value, raising=False)
    kho_age.tick(rw.path, now)
    rid = rw.request()
    web, bot = both(app, rw, rid)
    assert [e["price_vnd"] for e in web] == [i["price_vnd"] for i in bot] == [9 * M]


@pytest.mark.parametrize("read", ["public_stock", "kho_list", "kho_detail", "start_code", "renter_stock", "market"])
def test_k_control_every_read_runs_under_a_clock_without_an_argument(app, rw, read):
    """CONTROL (green before the change): spec 4.4. The Codex draft of 22/11 fails it.

    What each door hides is tested elsewhere: here the overdue listing also has its old hidden question.
    """
    seen = put(rw, THIRD, 9 * M)
    age_ask(rw, put(rw, L, 12 * M), 25)
    held = put(rw, T, 11 * M)
    hold(rw, held)
    rid = rw.request()                                       # the CB3 world has patched every db.*._now by now
    rw.bind()
    import sys

    from db import public_stock
    if read == "public_stock":
        assert [e["id"] for e in public_stock.public_stock(rw.path)] == [seen]
    elif read in ("kho_list", "kho_detail"):
        sys.modules["kho_public"].reset()
        status, body = app.call("GET", "/api/kho" + ("/" + seen if read == "kho_detail" else ""))
        assert status == 200, body
        ids = [body["id"]] if read == "kho_detail" else [i["id"] for i in body["items"]]
        assert ids == [seen]
    elif read == "start_code":
        assert public_stock.entry_from_start_code(public_stock.start_code(seen))["id"] == seen
    elif read == "renter_stock":
        assert 9 * M in [i["price_vnd"] for i in stock_ok(app, rid)["items"]]
    else:
        from geo import market
        assert market.market_table(rw.path)["cells"]
