"""H7: «Xem nhiều, chưa ai đặt lịch» (spec 2, 2.3, 3; Khanh 8.2: ≥5 opens / 7 days).

A listing is hot when it is live (status submitted/uncertain/active), belongs to the broker, had >= 5 opens in the
last 7 days, no share_bookings for it and no viewing naming it (listing_id or inside listing_ids) created in those 7 days.
Hint, first that applies: price (market_median gives n >= 5 and price >= 1.10 x median) > photos (< 5) > send.
"""
from h7_harness import (  # noqa: F401
    DAY, NOW, P, Q, booking, hot, listing, market, no_market, opens, share, viewing, world,
)


def _ids(rows):
    return [r["listing_id"] for r in rows]


def _one(rows, lid):
    found = [r for r in rows if r["listing_id"] == lid]
    assert len(found) == 1, f"{lid} phải có đúng một dòng trong {rows}"
    return found[0]


def _live(world, lid, n_opens, broker=P, **kw):
    listing(world, lid, broker, **kw)
    share(world, "t" + lid, broker, [lid])
    if n_opens:
        opens(world, "t" + lid, broker, n_opens, listing_id=lid)
    return lid


def test_five_opens_is_hot_four_is_not(world, monkeypatch):
    no_market(monkeypatch)
    _live(world, "L4", 4)
    _live(world, "L5", 5)
    rows = hot(world, P)
    assert rows, "căn 5 lượt mở / 7 ngày phải nằm trong danh sách"
    assert _ids(rows) == ["L5"]
    assert _one(rows, "L5")["opens"] == 5


def test_opens_older_than_seven_days_do_not_make_a_listing_hot(world, monkeypatch):
    no_market(monkeypatch)
    listing(world, "LOLD", P)
    share(world, "tLOLD", P, ["LOLD"])
    opens(world, "tLOLD", P, 3, listing_id="LOLD", at=NOW - 10 * DAY, prefix="old")
    opens(world, "tLOLD", P, 4, listing_id="LOLD", at=NOW - DAY, prefix="new")
    assert hot(world, P) == []


def test_one_booking_from_the_link_removes_the_listing(world, monkeypatch):
    no_market(monkeypatch)
    _live(world, "LB", 6)
    _live(world, "LK", 6)
    booking(world, "tLB", P, "LB", NOW - 2 * DAY)
    rows = hot(world, P)
    assert rows
    assert _ids(rows) == ["LK"]


def test_one_viewing_naming_the_listing_removes_it(world, monkeypatch):
    no_market(monkeypatch)
    _live(world, "LV1", 6)
    _live(world, "LV2", 6)
    _live(world, "LK", 6)
    viewing(world, "V1", P, NOW - 2 * DAY, listing_id="LV1")
    viewing(world, "V2", P, NOW - 2 * DAY, listing_ids=["LX", "LV2"])
    rows = hot(world, P)
    assert rows
    assert _ids(rows) == ["LK"]


def test_only_live_listings_of_this_broker(world, monkeypatch):
    no_market(monkeypatch)
    _live(world, "LR", 6, status="rented")
    _live(world, "LD", 6, status="draft")
    _live(world, "LQ", 6, broker=Q)
    _live(world, "LK", 6)
    rows = hot(world, P)
    assert rows
    assert _ids(rows) == ["LK"]


def test_most_opened_first_and_at_most_three(world, monkeypatch):
    no_market(monkeypatch)
    for lid, n in (("LA", 5), ("LB", 9), ("LC", 7), ("LD", 6)):
        _live(world, lid, n)
    rows = hot(world, P)
    assert rows
    assert _ids(rows) == ["LB", "LC", "LD"]
    assert [r["opens"] for r in rows] == [9, 7, 6]
    assert _ids(hot(world, P, limit=1)) == ["LB"]


def test_multi_listing_link_opens_do_not_count_for_a_listing(world, monkeypatch):
    """Spec 2.2: a link with several homes counts for the link, not for a home (listing_id None)."""
    no_market(monkeypatch)
    listing(world, "LM1", P)
    listing(world, "LM2", P)
    share(world, "tMulti", P, ["LM1", "LM2"])
    opens(world, "tMulti", P, 8, listing_id=None)
    assert hot(world, P) == []


def test_hint_price_when_ten_percent_over_a_market_of_five(world, monkeypatch):
    market(monkeypatch, 10_000_000, 5)
    _live(world, "LP", 6, price=11_000_000, photos=2)       # price wins over photos
    row = _one(hot(world, P), "LP")
    assert row["hint"]["kind"] == "price"
    assert row["hint"]["pct"] == 10


def test_hint_not_price_below_ten_percent(world, monkeypatch):
    market(monkeypatch, 10_000_000, 9)
    _live(world, "LP", 6, price=10_900_000, photos=6)
    assert _one(hot(world, P), "LP")["hint"]["kind"] == "send"


def test_hint_not_price_with_fewer_than_five_comparables(world, monkeypatch):
    market(monkeypatch, 10_000_000, 4)
    _live(world, "LP", 6, price=15_000_000, photos=3)
    row = _one(hot(world, P), "LP")
    assert row["hint"]["kind"] == "photos"
    assert row["hint"]["count"] == 3


def test_hint_photos_under_five_photos(world, monkeypatch):
    no_market(monkeypatch)
    _live(world, "L4P", 6, photos=4)
    _live(world, "L5P", 6, photos=5)
    rows = hot(world, P)
    assert rows
    four = _one(rows, "L4P")["hint"]
    assert four["kind"] == "photos" and four["count"] == 4
    assert _one(rows, "L5P")["hint"]["kind"] == "send"


def test_hint_send_when_nothing_else_applies(world, monkeypatch):
    market(monkeypatch, 12_000_000, 20)
    _live(world, "LS", 7, price=12_000_000, photos=8)
    assert _one(hot(world, P), "LS")["hint"]["kind"] == "send"
