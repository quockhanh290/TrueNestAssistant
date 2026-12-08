"""H7: how one open is counted (spec 2, 2.1, 4.1). db.funnel.record_open + broker_funnel, Vietnam days."""
from h7_harness import (  # noqa: F401
    DAY, MIN, NOW, P, Q, TODAY0, TODAY_END, bf, listing, need, share, vn, world,
)


def _rec(world, token, broker=P, key="k1", at=NOW, listing_id=None, source="s"):
    return need("db.funnel", "record_open")(token, broker, listing_id=listing_id, source=source, visitor_key=key,
                                           now=at, path=world.path)


def _seed(world):
    listing(world, "L1", P)
    share(world, "tokA", P, ["L1"])
    share(world, "tokB", P, ["L1"])


def test_same_visitor_same_link_inside_30_minutes_is_one_open(world):
    _seed(world)
    assert _rec(world, "tokA", at=NOW) is True
    assert _rec(world, "tokA", at=NOW + 10 * MIN) is False
    assert _rec(world, "tokA", at=NOW + 29 * MIN) is False
    assert bf(world, P, TODAY0, TODAY_END)["opens"] == 1


def test_same_visitor_after_30_minutes_counts_again(world):
    _seed(world)
    assert _rec(world, "tokA", at=NOW) is True
    assert _rec(world, "tokA", at=NOW + 31 * MIN) is True
    assert bf(world, P, TODAY0, TODAY_END)["opens"] == 2


def test_other_visitor_or_other_link_is_a_new_open(world):
    _seed(world)
    assert _rec(world, "tokA", key="k1", at=NOW) is True
    assert _rec(world, "tokA", key="k2", at=NOW + MIN) is True
    assert _rec(world, "tokB", key="k1", at=NOW + 2 * MIN) is True
    assert bf(world, P, TODAY0, TODAY_END)["opens"] == 3


def test_open_lands_on_the_vietnam_day_not_the_utc_or_host_day(world):
    """00:30 VN on 07/12 is 17:30 UTC on 06/12 (and the host runs in Calgary): it belongs to 07/12 VN."""
    _seed(world)
    early = vn(2026, 12, 7, 0, 30)
    assert _rec(world, "tokA", at=early) is True
    assert bf(world, P, TODAY0, TODAY_END)["opens"] == 1
    assert bf(world, P, TODAY0 - DAY, TODAY0)["opens"] == 0
    late = vn(2026, 12, 6, 23, 50)
    assert _rec(world, "tokB", key="k9", at=late) is True
    assert bf(world, P, TODAY0 - DAY, TODAY0)["opens"] == 1
    assert bf(world, P, TODAY0, TODAY_END)["opens"] == 1


def test_opens_outside_the_range_are_not_counted(world):
    _seed(world)
    _rec(world, "tokA", key="old", at=NOW - 10 * DAY)
    _rec(world, "tokA", key="mid", at=NOW - 3 * DAY)
    _rec(world, "tokA", key="new", at=NOW)
    seven = bf(world, P, TODAY_END - 7 * DAY, TODAY_END)
    assert seven["opens"] == 2
    thirty = bf(world, P, TODAY_END - 30 * DAY, TODAY_END)
    assert thirty["opens"] == 3
    prev = bf(world, P, TODAY_END - 14 * DAY, TODAY_END - 7 * DAY)
    assert prev["opens"] == 1


def test_opens_belong_to_the_link_owner_only(world):
    _seed(world)
    listing(world, "LQ", Q)
    share(world, "tokQ", Q, ["LQ"])
    _rec(world, "tokQ", broker=Q, key="q1", at=NOW)
    _rec(world, "tokA", key="p1", at=NOW)
    assert bf(world, P, TODAY0, TODAY_END)["opens"] == 1
    assert bf(world, Q, TODAY0, TODAY_END)["opens"] == 1


def test_stock_page_opens_count_in_the_same_total(world):
    _seed(world)
    _rec(world, "tokA", key="s1", at=NOW, listing_id="L1", source="s")
    _rec(world, "m-page", key="m1", at=NOW, listing_id="L1", source="m")
    assert bf(world, P, TODAY0, TODAY_END)["opens"] == 2
