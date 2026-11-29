"""Decision 73: one rule for any number of posts of one broker in the kho. Spec 2.A.

Two shared photos join, the score is the lower of the two directions; exactly one photo is counted with the old guard.
CONTROL and GUARD cases are green before the change and must stay green.
"""
import json

import pytest

from khorule_harness import A, B, C, M, others, world  # noqa: F401

KS = pytest.mark.parametrize("k", [2, 3, 4, 5, 6])
SIZES = pytest.mark.parametrize("size", [{"bedrooms": 1}, {"property_type": "studio", "bedrooms": 0}],
                                ids=["one_room", "studio"])


def cards(w):
    return sorted((e["price_vnd"], e["copies"]) for e in w.stock())


def pairs(w):
    w.tick()
    return {tuple(sorted((r["a_id"], r["b_id"])))
            for r in w.rows("SELECT a_id, b_id FROM kho_review_pairs WHERE state='open'")}


def retext(w, lid, text):
    w.sql("UPDATE tg_listings SET raw_text=? WHERE id=?", (text, lid))


def beside(w):
    w.put(C, 7 * M, ["side-1", "side-2"], complete=True)
    w.put(C, 8 * M, ["side-1", "side-2"], complete=True)
    return (7 * M, 2)


@KS
@SIZES
@pytest.mark.parametrize("backwards", [False, True])
def test_a73_any_number_of_copies_is_one_card(world, k, size, backwards):
    prices = [(10 + i) * M for i in range(k)]
    for price in prices[::-1] if backwards else prices:
        world.put(A, price, ["m-1", "m-2"], complete=True, **size)
    entry = world.one()
    assert (entry["price_vnd"], entry["copies"], others(entry)) == (10 * M, k, prices[1:])


@KS
@SIZES
def test_a73_any_number_of_copies_is_one_price_of_the_area(world, monkeypatch, k, size):
    from geo import market
    monkeypatch.setattr(market, "MIN_COMPARABLES", 1)
    for i in range(k):
        world.put(A, (10 + i) * M, ["m-1", "m-2"], complete=True, **size)
    assert [(c["n"], c["median"]) for c in market.market_table(world.path)["cells"]] == [(1, 10 * M)]


@pytest.mark.parametrize("guard", ["unit_code", "floor", "building", "bedrooms", "one_colour"])
@pytest.mark.parametrize("k", [4, 6])
def test_a73_the_guards_still_keep_cards_apart(world, guard, k):
    joined = beside(world)
    texts = ("hướng biển", "gần chợ", "căn góc", "nhiều nắng", "yên tĩnh", "gần sông")
    for i in range(k):
        over = {"floor": {"floor": i + 3}, "bedrooms": {"bedrooms": i + 1},
                "building": {"building_name": ("Azura Tower", "Monarchy", "Hiyori", "Indochina", "Blooming Tower",
                                               "Muong Thanh")[i]}}.get(guard, {})
        names = ["colour-%d" % i] if guard == "one_colour" else ["g-1", "g-2"]
        lid = world.put(A, (10 + i) * M, names, complete=True, **over)
        if guard == "unit_code":
            retext(world, lid, "Cho thuê căn hộ. Mã căn: A12%02d." % (i + 1))
        elif guard == "floor":
            retext(world, lid, "Cho thuê căn hộ tầng %d." % (i + 3))
        elif guard == "bedrooms":
            retext(world, lid, "Cho thuê căn hộ %s." % texts[i])
        elif guard == "one_colour":
            hashed = list(world.listing(lid)["photo_hashes"].items())
            flat = ["%016x" % 3, "%016x" % (2 ** 64 - 4)]
            hashed[:2] = [(url, value) for (url, _), value in zip(hashed, flat)]
            world.sql("UPDATE tg_listings SET photo_hashes=? WHERE id=?", (json.dumps(dict(hashed)), lid))
    assert cards(world) == [joined] + [((10 + i) * M, 1) for i in range(k)]
    assert pairs(world) == set(), "refused by a guard is not a question"


# SAMEMG2, Khanh 29/11: one-photo pairs of one broker never enter the admin queue (was (2, 1), (3, 3) under decision 67).
@pytest.mark.parametrize("k,expected", [(2, 0), (3, 0), (4, 0), (5, 0), (6, 0)])
def test_a73_one_photo_is_counted_by_the_old_guard(world, k, expected):
    """GUARD where green today (from four): a photo in many posts does not grow the queue. The pair beside proves the queue was built.
    CONTROL in 3 of its 5 cases: green on HEAD 7459bf0c, must stay green after the rule."""
    w = world
    mine = [w.put(A, (10 + i) * M, ["one-photo"], complete=True) for i in range(k)]
    a, b = w.maybe(dict(broker=B, price_vnd=8 * M), dict(broker=C, price_vnd=7 * M))
    found = pairs(w)
    assert tuple(sorted((a, b))) in found, "fixture"
    assert len([p for p in found if set(p) <= set(mine)]) == expected
    assert len(found) == expected + 1
    assert len(w.stock()) == k + 2, "one photo never joins"


@pytest.mark.parametrize("swapped", [False, True])
@pytest.mark.parametrize("copies", [2, 4])
def test_a73_the_score_is_the_lower_of_the_two_directions(world, swapped, copies):
    """a has the photo twice (once re-encoded), the others once: two one way, one the other way."""
    w = world
    joined = beside(w)
    made = [w.put(A, (10 + i) * M, complete=True) for i in range(copies)]
    order = made[::-1] if swapped else made
    w.pictures(order[0], "r1", "r1~1", *["a-%d" % i for i in range(4)])
    for n, lid in enumerate(order[1:]):
        w.pictures(lid, "r1", *["o%d-%d" % (n, i) for i in range(4)])
    assert cards(w) == [joined] + [((10 + i) * M, 1) for i in range(copies)]
    assert pairs(w) == set()          # SAMEMG2, Khanh 29/11: a one-broker MAYBE is his call, never the admin queue


@KS
def test_a73_control_the_bot_counts_as_before(world, k):
    """CONTROL, green before and after: the intake keeps its guard, so nothing is found from four posts."""
    from db import listings
    ids = [world.put(A, (10 + i) * M, ["m-1", "m-2"], complete=True) for i in range(k)]
    for i, lid in enumerate(ids):
        retext(world, lid, "Bài đăng kiểu %s" % "abcdef"[i])
    new = world.listing(ids[-1])
    found = listings.find_duplicate_listing(A, parsed=new["parsed"], raw_text="Một bài viết khác",
                                            photo_hashes=new["photo_hashes"], exclude_id=ids[-1], path=world.path)
    if k <= 3:
        assert found and any(lid in repr(found) for lid in ids[:-1]), found
    else:
        assert not found, found


def test_a73_control_photos_of_three_brokers_still_prove_nothing(world):
    """CONTROL, green before and after: the guard between brokers does not change."""
    for i, who in enumerate((A, B, C)):
        world.put(who, (10 + i) * M, ["c-1", "c-2"], complete=True)
    assert cards(world) == [(10 * M, 1), (11 * M, 1), (12 * M, 1)]


def test_a73_control_four_of_one_and_one_of_another_are_one_card(world):
    """CONTROL, green before and after: the edge to another broker already joins them."""
    for i in range(4):
        world.put(A, (11 + i) * M, ["c-1", "c-2"], complete=True)
    world.put(B, 10 * M, ["c-1", "c-2"], complete=True)
    assert cards(world) == [(10 * M, 5)]
