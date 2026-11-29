"""SAMEMG2 (Khanh 29/11): kho keeps decisions 63/66 (same broker, SURE -> one card). A same-broker MAYBE never enters the
admin review queue and is not merged (the broker decides via the old-listing update). Different brokers keep the old rule."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "acceptance", "khoreview"))
from khoreview_harness import A, B, T0, kr, world  # noqa: F401,E402


def _analyse(world, ids):
    from db import same_unit
    return same_unit.analyse(ids, world.path)


def test_same_broker_sure_still_merges_one_card(world):
    a = world.add("sm1", A, ["S1", "S2", "Ua"], district="Hải Châu")
    b = world.add("sm2", A, ["S1", "S2", "Ub"], district="Hải Châu")
    out = _analyse(world, [a, b])
    assert [sorted(g) for g in out["groups"]] == [sorted([a, b])]


def test_same_broker_maybe_not_in_queue_not_merged(world):
    a = world.add("sq1", A, ["S1", "Ua"], district="Hải Châu")
    b = world.add("sq2", A, ["S1", "Ub"], district="Sơn Trà")
    out = _analyse(world, [a, b])
    assert sorted(map(sorted, out["groups"])) == [[a], [b]]
    kr().scan(path=world.path, now=T0)
    assert kr().open_groups(path=world.path) == []


def test_other_broker_maybe_still_enters_queue(world):
    a = world.add("so1", A, ["S1", "Ua"], district="Hải Châu")
    b = world.add("so2", B, ["S1", "Ub"], district="Sơn Trà")
    kr().scan(path=world.path, now=T0)
    groups = kr().open_groups(path=world.path)
    assert [g["listing_ids"] for g in groups] == [sorted([a, b])]


def test_other_broker_two_shared_photos_still_merge(world):
    a = world.add("sp1", A, ["S1", "S2", "Ua"], district="Hải Châu")
    b = world.add("sp2", B, ["S1", "S2", "Ub"], district="Hải Châu")
    assert [sorted(g) for g in _analyse(world, [a, b])["groups"]] == [sorted([a, b])]
