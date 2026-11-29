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


def _answer_new(world, a, b, status="answered"):
    from db import listing_dupupdate as lu
    hold = lu.create_duplicate_hold(A, str(b), "listing", [a])    # draft_id = the new listing (review_queue.py:1010)
    lu.mark_duplicate_hold(A, hold["token"], status=status)


def test_broker_said_new_sure_pair_stays_two_cards(world):
    a = world.add("sn1", A, ["S1", "S2", "Ua"], district="Hải Châu")
    b = world.add("sn2", A, ["S1", "S2", "Ub"], district="Hải Châu")
    _answer_new(world, a, b)
    out = _analyse(world, [a, b])
    assert sorted(map(sorted, out["groups"])) == [[a], [b]]
    kr().scan(path=world.path, now=T0)
    assert kr().open_groups(path=world.path) == []


def test_open_question_does_not_separate(world):
    from db import listing_dupupdate as lu
    a = world.add("sn3", A, ["S1", "S2", "Ua"], district="Hải Châu")
    b = world.add("sn4", A, ["S1", "S2", "Ub"], district="Hải Châu")
    lu.create_duplicate_hold(A, str(b), "listing", [a])           # still open: nobody answered
    assert [sorted(g) for g in _analyse(world, [a, b])["groups"]] == [sorted([a, b])]


def test_broker_new_beats_admin_same_label(world):
    # Khanh 29/11: the admin said "same", then the broker posted as new -> the broker wins, two cards.
    a = world.add("sl1", A, ["S1", "S2", "Ua"], district="Hải Châu")
    b = world.add("sl2", A, ["S1", "S2", "Ub"], district="Hải Châu")
    from contextlib import closing
    from db import kho_review
    from db.core import connect
    with closing(connect(world.path)) as conn:
        lo, hi = min(a, b), max(a, b)
        found = kho_review._load(conn, (lo, hi))
        la, lb = found[lo], found[hi]
        kho_review._write_label(conn, 1, lo, hi, "same", la, lb, T0)      # kho_review.py:1148 (set_label's own write)
        conn.commit()
    assert [sorted(g) for g in _analyse(world, [a, b])["groups"]] == [sorted([a, b])]    # label applies before the answer
    _answer_new(world, a, b)
    assert sorted(map(sorted, _analyse(world, [a, b])["groups"])) == [[a], [b]]
