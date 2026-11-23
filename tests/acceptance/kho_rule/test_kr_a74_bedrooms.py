"""Decision 74 at the kho: a listing with an empty bedrooms field is in no home. Spec 2.0.

"Tin nối thì cũng cần so thông tin số phòng, nếu ko có thì coi như tin đã ko đạt chất lượng rồi".
"Has bedrooms" is the required field as it is: a studio that says 0 has it, a studio with the field empty does not.
Pinned at the doors of the kho only. The duplicate question of the bot does not change.
Cases called CONTROL or GUARD are green before the change: today the kho drops every incomplete copy before it joins.
They must stay green when rule 2.C lets incomplete copies in.
Not pinned: the other eleven required fields, how the filter is written.
"""
import itertools

import pytest

from khorule_harness import A, B, C, M, app, others, world  # noqa: F401

STUDIO_BLANK = {"property_type": "studio", "bedrooms": None}
BLANKS = pytest.mark.parametrize("blank", [{"bedrooms": None}, STUDIO_BLANK], ids=["blank", "studio_blank"])
TRIOS = pytest.mark.parametrize("brokers", [(A, A, A), (A, B, C), (A, B, A)], ids=["one", "three", "a_b_a"])
LINKS = pytest.mark.parametrize("link", ["photos", "labels"])
ORDERS = pytest.mark.parametrize("order", list(itertools.permutations(range(3))), ids=lambda o: "".join(map(str, o)))
TEXTS = ("Cho thuê căn hộ hướng biển", "Nhà đẹp gần chợ", "Căn góc nhiều nắng")


def chain(w, middle, brokers=(A, B, C), link="photos", ends=({}, {}), order=(0, 1, 2), extra=()):
    """A-B and B-C are linked; A and C only through `extra`."""
    specs = [(12, ends[0]), (9, middle), (11, ends[1])]
    names = [[], [], []]
    if link == "photos":
        names = [["ab-1", "ab-2"], ["ab-1", "ab-2", "bc-1", "bc-2"], ["bc-1", "bc-2"]]
    for i in (0, 2):
        names[i] = names[i] + list(extra)
    made = {}
    for i in order:
        price, over = specs[i]
        made[i] = w.put(brokers[i], price * M, names[i], complete=None if i == 1 else True, **over)
        w.sql("UPDATE tg_listings SET raw_text=? WHERE id=?", (TEXTS[i], made[i]))
    if link == "labels":
        w.label(made[0], made[1])
        w.label(made[1], made[2])
    return made[0], made[1], made[2]


@BLANKS
@TRIOS
@LINKS
@ORDERS
@pytest.mark.parametrize("end", [2, 3], ids=["same_rooms", "other_rooms"])
def test_a74_a_blank_middle_joins_nothing(world, blank, brokers, link, order, end):
    """GUARD where green today.
    CONTROL: green on HEAD 7459bf0c, must stay green after the rule."""
    a, _b, c = chain(world, blank, brokers, link, ({"bedrooms": 2}, {"bedrooms": end}), order)
    assert world.stock_ids() == sorted([a, c])
    for entry in world.stock():
        assert (entry["copies"], others(entry)) == (1, []), "the blank copy gives no price"
        assert entry["price_vnd"] in (12 * M, 11 * M)


@BLANKS
@TRIOS
def test_a74_a_direct_link_joins_without_the_blank(world, blank, brokers):
    """GUARD where green today."""
    _a, _b, c = chain(world, blank, brokers, extra=["ac-1", "ac-2"])
    entry = world.one()
    assert (entry["id"], entry["copies"], others(entry)) == (c, 2, [12 * M])


@TRIOS
@LINKS
@ORDERS
def test_a74_a_studio_that_says_zero_is_a_bridge(world, brokers, link, order):
    """GUARD where green today: zero is a number of bedrooms.
    CONTROL in 30 of its 36 cases: green on HEAD 7459bf0c, must stay green after the rule."""
    zero = {"property_type": "studio", "bedrooms": 0}
    chain(world, zero, brokers, link, (zero, zero), order)
    entry = world.one()
    assert (entry["price_vnd"], entry["copies"]) == (9 * M, 3)


def reached(app, w, lid):
    from db import public_stock
    w.fresh_cache()
    status, body, _ = app.call("GET", "/api/kho/" + lid)
    assert status in (200, 404, 410), status
    found, _moved = public_stock.find_entry(lid, path=w.path)
    by_code = public_stock.entry_from_start_code(public_stock.start_code(lid), w.path)
    return {"route": body.get("id") if status == 200 else None, "find_entry": (found or {}).get("id"),
            "start code": (by_code or {}).get("id")}


@LINKS
@pytest.mark.parametrize("left", [None, "draft", "deleted"])
def test_a74_an_old_link_does_not_walk_through_the_blank(app, link, left):
    """GUARD where green today.
    CONTROL: green on HEAD 7459bf0c, must stay green after the rule."""
    w = app.world
    a, _b, c = chain(w, {"bedrooms": None}, link=link)
    assert w.stock_ids() == sorted([a, c])
    if left:
        w.set_status(a, left)
    want = None if left else a
    assert reached(app, w, a) == {"route": want, "find_entry": want, "start code": want}


@pytest.mark.parametrize("owner", [A, B], ids=["same_broker", "other_broker"])
@pytest.mark.parametrize("link", ["photos", "label"])
@pytest.mark.parametrize("beds", [None, 2], ids=["blank", "has_rooms"])
def test_a74_a_cheaper_blank_gives_no_price_and_no_highlight(world, owner, link, beds):
    """GUARD where green today. `has_rooms` is the same card with the field filled.
    CONTROL in 4 of its 8 cases: green on HEAD 7459bf0c, must stay green after the rule."""
    names = ["d-1", "d-2"] if link == "photos" else []
    a = world.put(A, 12 * M, names, complete=True, highlights=["river view"])
    b = world.put(owner, 10 * M, names, bedrooms=beds, highlights=["near market"])
    if link == "label":
        world.label(a, b)
    entry = world.one()
    if beds:
        assert (entry["id"], entry["copies"], others(entry)) == (b, 2, [12 * M])
        assert "near market" in entry["highlights"]
        return
    assert (entry["id"], entry["price_vnd"], entry["copies"]) == (a, 12 * M, 1)
    assert others(entry) == [] and not entry.get("price_counts"), entry
    assert entry["highlights"] == ["river view"]


@pytest.mark.parametrize("owner", [A, B], ids=["same_broker", "other_broker"])
@pytest.mark.parametrize("beds", [None, 2], ids=["blank", "has_rooms"])
def test_a74_the_photos_of_a_blank_do_not_make_five(world, owner, beds):
    """GUARD where green today (blank). `has_rooms`: four and four make six (2.C).
    CONTROL in 1 of its 4 cases: green on HEAD 7459bf0c, must stay green after the rule."""
    a = world.put(A, 12 * M)
    b = world.put(owner, 11 * M, bedrooms=beds)
    world.pictures(a, "p1", "p2", "p3", "p4")
    world.pictures(b, "p1", "p2", "x1", "x2")
    if beds:
        assert world.one()["copies"] == 2
    else:
        assert world.stock() == []


@LINKS
def test_a74_the_market_does_not_join_through_the_blank(world, monkeypatch, link):
    """GUARD where green today.
    CONTROL: green on HEAD 7459bf0c, must stay green after the rule."""
    from geo import market
    monkeypatch.setattr(market, "MIN_COMPARABLES", 1)
    a, b, c = chain(world, {"bedrooms": None}, link=link)
    [cell] = market.market_table(world.path)["cells"]
    assert (cell["n"], cell["median"]) == (2, 11.5 * M)


@pytest.mark.parametrize("beds", [None, 2], ids=["blank", "has_rooms"])
def test_a74_a_blank_waits_in_no_queue(world, beds):
    """GUARD where green today: the same filter (m).
    CONTROL: green on HEAD 7459bf0c, must stay green after the rule."""
    a, b = world.maybe(dict(broker=A, price_vnd=12 * M), dict(broker=B, price_vnd=11 * M, bedrooms=beds))
    world.tick()
    found = [tuple(sorted((r["a_id"], r["b_id"])))
             for r in world.rows("SELECT a_id, b_id FROM kho_review_pairs WHERE state='open'")]
    assert found == ([tuple(sorted((a, b)))] if beds else [])


def test_a74_a_blank_copy_reported_rented_still_makes_a_dispute(world):
    """GUARD where green today: 45/46 read the rented copies as before, with or without bedrooms.
    CONTROL: green on HEAD 7459bf0c, must stay green after the rule."""
    r = world.put(B, 12 * M, ["o-1", "o-2"], bedrooms=None)
    live = world.put(A, 12 * M, ["o-1", "o-2"], complete=True)
    world.set_status(r, "rented")
    world.sql("UPDATE tg_listings SET updated_at=? WHERE id=?", (world.now, r))
    world.tick()
    held = world.rows("SELECT listing_ids FROM kho_age_holds WHERE resolved_at IS NULL")
    assert len(held) == 1 and live in held[0]["listing_ids"], held
    assert world.stock() == []


@pytest.mark.parametrize("blank_is", ["old", "new"])
def test_a74_control_the_duplicate_question_of_the_bot_still_finds_the_photos(world, blank_is):
    """CONTROL, green before and after: the bot does not read decision 74."""
    from db import listings
    old = world.put(A, 12 * M, ["q-1", "q-2"], bedrooms=None if blank_is == "old" else 2)
    new = world.put(A, 11 * M, ["q-1", "q-2"], bedrooms=None if blank_is == "new" else 2)
    row = world.listing(new)
    found = listings.find_duplicate_listing(A, parsed=row["parsed"], raw_text="Một bài viết khác",
                                            photo_hashes=row["photo_hashes"], exclude_id=new, path=world.path)
    assert found and old in repr(found), found
