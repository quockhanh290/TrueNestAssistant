"""Decisions 71-72: both listings state bedrooms and differ, then that pair is `different`. Spec 2.0.

Two listings here always have different texts: the text step is not touched by this round.
Not pinned: _strict_fields_match. Cases green before the change are GUARDS and say so.
"""
import pytest

from khorule_harness import A, B, C, M, others, world  # noqa: F401

STUDIO, STUDIO_1 = {"property_type": "studio", "bedrooms": 0}, {"property_type": "studio", "bedrooms": 1}
TWO, THREE, ONE, ZERO = {"bedrooms": 2}, {"bedrooms": 3}, {"bedrooms": 1}, {"bedrooms": 0}
DIFFER = [(TWO, THREE), (THREE, TWO), (STUDIO, ONE), (ONE, STUDIO), (STUDIO_1, ONE)]
OWNERS = pytest.mark.parametrize("owners", [(A, A), (A, B)], ids=["same_broker", "other_broker"])


def retext(w, *ids):
    for lid, text in zip(ids, ("Cho thuê căn hộ hướng biển", "Nhà đẹp gần chợ", "Căn góc nhiều nắng")):
        w.sql("UPDATE tg_listings SET raw_text=? WHERE id=?", (text, lid))


def waiting(w, day=0):
    w.tick(day)
    return {(tuple(sorted((r["a_id"], r["b_id"]))), r["source"])
            for r in w.rows("SELECT a_id, b_id, source FROM kho_review_pairs WHERE state='open'")}


def pairs(w, day=0):
    return {pair for pair, _source in waiting(w, day)}


def cards(w):
    return sorted((e["price_vnd"], e["copies"]) for e in w.stock())


@pytest.mark.parametrize("sides", DIFFER, ids=["2v3", "3v2", "studio0v1", "1vstudio0", "studio1v1"])
@OWNERS
@pytest.mark.parametrize("shared", [1, 2, 3])
@pytest.mark.parametrize("district", ["same", "other"])
def test_a72_rooms_that_differ_make_no_edge_and_no_question(world, sides, owners, shared, district):
    """GUARD where green today (same broker, rule F does not judge it).
    CONTROL in 30 of its 60 cases: green on HEAD 7459bf0c, must stay green after the rule."""
    w = world
    names = ["s-%d" % i for i in range(shared)]
    a = w.put(owners[0], 12 * M, names, complete=True, district="Hải Châu", **sides[0])
    b = w.put(owners[1], 11 * M, names, complete=True,
              district="Hải Châu" if district == "same" else "Sơn Trà", **sides[1])
    retext(w, a, b)
    w.put(C, 9 * M, ["ok-1", "ok-2"], complete=True)
    w.put(B, 8 * M, ["ok-1", "ok-2"], complete=True)
    assert cards(w) == [(8 * M, 2), (11 * M, 1), (12 * M, 1)]
    assert pairs(w) == set()


@pytest.mark.parametrize("sides", [(STUDIO, ZERO), (ZERO, STUDIO), (STUDIO_1, ZERO), (STUDIO, STUDIO_1)],
                         ids=["studio0v0", "0vstudio0", "studio1v0", "studio0vstudio1"])
@OWNERS
def test_a72_studio_is_zero_when_two_listings_are_compared(world, sides, owners):
    """GUARD where green today (other broker, two photos).
    CONTROL in 4 of its 8 cases: green on HEAD 7459bf0c, must stay green after the rule."""
    a = world.put(owners[0], 12 * M, ["s-1", "s-2"], complete=True, **sides[0])
    b = world.put(owners[1], 11 * M, ["s-1", "s-2"], complete=True, **sides[1])
    retext(world, a, b)
    assert cards(world) == [(11 * M, 2)]


@OWNERS
@pytest.mark.parametrize("shared", [0, 2])
def test_a72_the_admins_same_label_wins(world, owners, shared):
    """GUARD where green today: the label of the admin is not judged again."""
    names = ["s-%d" % i for i in range(shared)]
    a = world.put(owners[0], 12 * M, names, complete=True, **TWO)
    b = world.put(owners[1], 11 * M, names, complete=True, **THREE)
    retext(world, a, b)
    world.label(a, b)
    entry = world.one()
    assert (entry["price_vnd"], entry["copies"], others(entry)) == (11 * M, 2, [12 * M])


@pytest.mark.parametrize("brokers", [(A, B, C), (A, B, A)], ids=["three", "a_b_a"])
def test_a72_an_edge_refused_by_a_different_label_waits_as_conflict(world, brokers):
    """GUARD where green today (three brokers).
    CONTROL in 1 of its 2 cases: green on HEAD 7459bf0c, must stay green after the rule.
    The refused edge in a_b_a is always cross-broker (a-b or b-c), so it still reaches the admin."""
    names = (["ab-1", "ab-2"], ["ab-1", "ab-2", "bc-1", "bc-2"], ["bc-1", "bc-2"])
    a, b, c = [world.put(who, (12 - i) * M, names[i], complete=True) for i, who in enumerate(brokers)]
    world.label(a, c, "different")
    found = waiting(world)
    assert len(found) == 1, found
    [(pair, source)] = found
    assert source == "conflict" and pair in {tuple(sorted((a, b))), tuple(sorted((b, c)))}, found


def test_a72_a_same_broker_edge_refused_by_a_different_label_stays_apart_and_does_not_wait(world):
    """SAMEMG2 (Khanh 29/11): a same-broker pair is the broker's call (the "update the old listing"
    button at intake), never the admin queue. Was the case [one] above, which pinned the old rule.
    The refused edge must still not merge: the "different" label keeps three cards from becoming one."""
    names = (["ab-1", "ab-2"], ["ab-1", "ab-2", "bc-1", "bc-2"], ["bc-1", "bc-2"])
    a, b, c = [world.put(A, (12 - i) * M, names[i], complete=True) for i in range(3)]
    assert cards(world) == [(10 * M, 3)], "fixture: three sure copies make one card"
    world.label(a, c, "different")
    assert waiting(world) == set()
    assert cards(world) == [(10 * M, 1), (11 * M, 2)]     # one sure edge merges, the refused one stays apart


@OWNERS
def test_a72_a_pair_the_admin_called_different_does_not_wait(world, owners):
    """GUARD where green today.
    CONTROL: green on HEAD 7459bf0c, must stay green after the rule."""
    a = world.put(owners[0], 12 * M, ["s-1", "s-2"], complete=True)
    b = world.put(owners[1], 11 * M, ["s-1", "s-2"], complete=True)
    world.label(a, b, "different")
    assert cards(world) == [(11 * M, 1), (12 * M, 1)] and pairs(world) == set()


@pytest.mark.parametrize("brokers", [(A, B, C), (A, A, A)], ids=["three", "one"])
def test_a72_a_pair_blocked_by_rooms_is_never_a_conflict(world, brokers):
    names = (["ab-1", "ab-2"], ["ab-1", "ab-2", "bc-1", "bc-2"], ["bc-1", "bc-2"])
    rooms = (TWO, TWO, THREE)
    a, b, c = [world.put(who, (12 - i) * M, names[i], complete=True, **rooms[i]) for i, who in enumerate(brokers)]
    retext(world, a, b, c)
    world.label(a, c, "different")
    assert cards(world) == [(10 * M, 1), (11 * M, 2)]
    assert pairs(world) == set()


def test_a72_a_waiting_pair_leaves_when_the_rooms_come_to_differ(world):
    a, b = world.maybe(dict(broker=A, price_vnd=12 * M), dict(broker=B, price_vnd=11 * M))
    assert pairs(world) == {tuple(sorted((a, b)))}, "fixture: it waits"
    world.sql("UPDATE tg_listings SET parsed=json_set(parsed, '$.bedrooms', 3) WHERE id=?", (b,))
    retext(world, a, b)
    assert pairs(world, 1) == set()
