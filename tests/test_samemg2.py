"""SAMEMG2 (Khanh 29/11): two listings of ONE broker are never the same home in the kho: analyse gives no verdict,
no merge, nothing in the review queue. Different brokers keep the old rule."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "acceptance", "khoreview"))
from khoreview_harness import A, B, T0, kr, world  # noqa: F401,E402


def _analyse(world, ids):
    from db import same_unit
    return same_unit.analyse(ids, world.path)


def test_same_broker_two_shared_photos_no_verdict_no_merge(world):
    a = world.add("sm1", A, ["S1", "S2", "Ua"], district="Hải Châu")
    b = world.add("sm2", A, ["S1", "S2", "Ub"], district="Hải Châu")
    out = _analyse(world, [a, b])
    assert out["verdicts"] == {}
    assert sorted(map(sorted, out["groups"])) == [[a], [b]]


def test_same_broker_two_shared_photos_not_in_queue(world):
    world.add("sq1", A, ["S1", "S2", "Ua"], district="Hải Châu")
    world.add("sq2", A, ["S1", "S2", "Ub"], district="Sơn Trà")
    kr().scan(path=world.path, now=T0)
    assert kr().open_groups(path=world.path) == []


def test_other_broker_two_shared_photos_still_merge(world):
    a = world.add("so1", A, ["S1", "S2", "Ua"], district="Hải Châu")
    b = world.add("so2", B, ["S1", "S2", "Ub"], district="Hải Châu")
    out = _analyse(world, [a, b])
    assert [sorted(g) for g in out["groups"]] == [sorted([a, b])]
    assert list(out["verdicts"].values()) == ["sure"]
