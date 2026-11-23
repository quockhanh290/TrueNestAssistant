"""Decision 54: the edges of the choice, what follows the main copy, and rule 8 (a locked broker bridges only).

Rule tests on made hashes, not photo-recognition tests. The real-data road is test_kr_b54_table.py.
Every comparable home has one price. Expected values are written by hand.
"""
import pytest

from khorule_harness import A, ADMIN, B, C, D, INCOMPLETE, M, app, copy, others, world  # noqa: F401

EVEN = (4, 5, 6, 18, 20, 22)                                 # median 12, the middle two are 6 and 18


def vnd(million):
    return int(round(million * M))


def area(w, *millions):
    for x in millions:
        w.put(D, vnd(x), status="uncertain")


def home(w, *millions):
    return w.home(*[copy(who, vnd(x)) for who, x in zip((A, B, C), millions)])


EDGES = [
    ((3.9, 4), (12,) * 5, 4),               # 3.9 is flagged: never main, though within 20% of 4
    ((1, 3), (9,) * 5, 3),                  # exactly a third is not flagged
    ((2, 27), (9,) * 5, 27),                # exactly three times is not flagged
    ((7.999999, 10), (10,) * 5, 10),        # one dong more than 20% under
    ((5, 17), (10,) * 5, 17),               # nearest by ratio, not by difference
    ((12, 16), (15,) * 5, 16),              # 20% under the price nearest the median, not under the median
    ((19, 25), (15, 20, 20, 20, 60), 19),   # the median, not the mean (27)
    ((5, 12), EVEN, 12),                    # even count: 12, not the lower middle (6)
    ((9, 16), EVEN, 9),                     # even count: 12, not the upper middle (18)
    ((5, 11, 12), (12,) * 5, 11),           # the lowest reasonable one, neither the lowest nor the nearest
    ((40, 50), (12,) * 5, 40),              # every price flagged from above
]


@pytest.mark.parametrize("backwards", [False, True], ids=["as_listed", "backwards"])
@pytest.mark.parametrize("prices,around,main", EDGES)
def test_b_decision_54_edges(world, prices, around, main, backwards):
    area(world, *around)
    home(world, *(prices[::-1] if backwards else prices))
    entry = world.one()
    assert entry["price_vnd"] == vnd(main)
    assert others(entry) == sorted(vnd(p) for p in prices if p != main)


def test_b_decision_54_four_homes_are_too_few_five_are_enough(world):
    area(world, 12, 12, 12, 12)
    home(world, 5, 12)
    entry = world.one()
    assert entry["price_vnd"] == 5 * M and others(entry) == [12 * M] and "suspect_prices" not in entry
    area(world, 12)
    assert world.one()["price_vnd"] == 12 * M


def test_b_decision_54_the_home_is_no_comparable_of_itself(world):
    area(world, 12, 12, 12)
    home(world, 5, 12)                                       # five listings, four homes
    entry = world.one()
    assert entry["price_vnd"] == 5 * M and others(entry) == [12 * M]


@pytest.mark.parametrize("complete", ["main", "other"])
def test_b_decision_54_the_gate_does_not_choose_the_price(world, complete):
    area(world, *(12,) * 5)
    low, main = (INCOMPLETE, {}) if complete == "main" else ({}, INCOMPLETE)
    ids = world.home(copy(A, 5 * M, **low), copy(B, 12 * M, **main))
    entry = world.one()
    assert (entry["id"], entry["price_vnd"], others(entry)) == (ids[1], 12 * M, [5 * M])


@pytest.mark.parametrize("newer", [0, 1])
def test_b_decision_54_a_tie_at_the_main_price_goes_to_the_newer_copy(world, newer):
    area(world, *(12,) * 5)
    days = [9, 9]
    days[newer] = 2
    ids = world.home(copy(A, 12 * M, days=days[0]), copy(B, 5 * M), copy(C, 12 * M, days=days[1]))
    assert world.one()["id"] == (ids[0], ids[2])[newer]


def test_b_decision_54_the_fields_follow_the_main_copy(world):
    area(world, *(12,) * 5)
    world.home(copy(A, 5 * M, electricity_price=4100, amenities=["gym", "pool"]),
               copy(B, 12 * M, electricity_price=3700, amenities=["parking", "elevator"]))
    entry = world.one()
    assert entry["electricity_price"] == 3700
    assert entry["amenities"] == ["parking", "elevator", "gym", "pool"], "main first, then the union"


def test_b_decision_54_an_old_link_of_the_lowest_copy_opens_the_main_card(app):
    w = app.world
    area(w, *(12,) * 5)
    low, main = home(w, 5, 12)
    w.fresh_cache()
    status, detail, _ = app.call("GET", "/api/kho/" + low)
    assert status == 200 and (detail["id"], detail["price_vnd"]) == (main, 12 * M)


def test_b_decision_54_the_admin_pair_shows_the_main_copy(app):
    w = app.world
    area(w, *(12,) * 5)
    low, main = w.maybe(copy(A, 5 * M, district="Hải Châu", area_m2=60),
                        copy(B, 12 * M, district="Hải Châu", area_m2=100))
    from db import kho_review
    kho_review.scan(path=w.path, now=w.now)
    status, pair, _ = app.call("GET", "/api/admin/khoreview/pair?a=%s&b=%s" % (low, main), uid=ADMIN)
    assert status == 200 and pair["shown"] == main, (status, pair.get("shown"))
    status, body, _ = app.call("POST", "/api/admin/khoreview/publish", uid=ADMIN, body={"a": low, "b": main})
    assert status == 200, (status, body)
    entry = w.one()
    assert (entry["id"], entry["price_vnd"]) == (main, 12 * M)


# ---- rule 8 (spec 2.0): a locked broker's listing is a bridge and nothing else

def bridged(w, middle, how, **over):
    if how == "rule_F":
        ids = w.home(copy(A, 12 * M), copy(B, middle, **over), copy(C, 14 * M))
    else:
        ids = [w.put(A, 12 * M), w.put(B, middle, **over), w.put(C, 14 * M)]
        w.label(ids[0], ids[1])
        w.label(ids[1], ids[2])
    w.ban(B)
    return ids


LINKED = pytest.mark.parametrize("how", ["rule_F", "labels"])


@LINKED
@pytest.mark.parametrize("middle", [10, 12, 1.2, 50])
@pytest.mark.parametrize("around", [(), (12,) * 5, (10,) * 5], ids=["too_few", "area12", "area10"])
def test_b_rule_8_a_locked_middle_still_bridges_and_gives_no_price(world, how, middle, around):
    area(world, *around)
    ids = bridged(world, vnd(middle), how)
    entry = world.one()
    assert (entry["id"], entry["price_vnd"], entry["copies"]) == (ids[0], 12 * M, 2)
    assert others(entry) == [14 * M] and "suspect_prices" not in entry
    assert entry["price_counts"] == [{"price_vnd": 12 * M, "count": 1}, {"price_vnd": 14 * M, "count": 1}]


@LINKED
def test_b_rule_8_a_locked_middle_gives_no_photo_and_no_field(world, how):
    area(world, *(12,) * 5)
    ids = bridged(world, 10 * M, how, amenities=["sauna"], highlights=["only the locked one"], floor_number=31)
    entry = world.one()
    assert entry["copies"] == 2
    locked = {p["web_url"] for p in world.listing(ids[1])["photos"]}
    assert locked and not locked & {p["web_url"] for p in entry["photos"]}
    assert "sauna" not in entry["amenities"] and "only the locked one" not in entry["highlights"]
    assert entry["floor_number"] == 5


def test_b_rule_8_a_locked_middle_makes_no_conflict(world):
    ids = bridged(world, 10 * M, "labels")                   # a rented listing bridges by labels only
    world.set_status(ids[1], "rented")                       # reported after the others confirmed
    entry = world.one()
    assert (entry["price_vnd"], entry["copies"]) == (12 * M, 2)
