"""KHOREVIEW: which pairs enter the review queue (spec 0 D1/D2/D11, 2, 3, 5).
Red on main: db/kho_review.py does not exist."""
from khoreview_harness import A, B, C, T0, kr, world  # noqa: F401


def _pair_keys(groups):
    return sorted((p["a"], p["b"]) for g in groups for p in g["pairs"])


def test_fixture_reaches_the_maybe_rule(world):
    # Guard for R9: with today's code the fixture pair IS a cross-broker "maybe" (same_home.py:165-167).
    from contextlib import closing
    import sqlite3
    from db import same_home, same_unit
    a, b = world.maybe_pair(0)
    with closing(sqlite3.connect(world.path)) as conn:
        conn.row_factory = sqlite3.Row
        snap = same_unit.Snapshot(conn)
        verdict = same_home.judge_same_home(snap.listing(conn, a), snap.listing(conn, b), ctx=snap)
    assert verdict.label == same_home.MAYBE
    assert world.stock_ids() == sorted([a, b])     # kho shows both today (no merge)


def test_maybe_cross_broker_pair_enters_queue(world):
    a, b = world.maybe_pair(0)
    kr().scan(path=world.path, now=T0)
    groups = kr().open_groups(path=world.path)
    assert len(groups) == 1
    g = groups[0]
    assert g["listing_ids"] == [a, b]                       # spec 3: sorted listing ids
    assert [(p["a"], p["b"], p["source"], p["diff"]) for p in g["pairs"]] == [(a, b, "rule", ["district"])]
    assert g["first_seen"] == T0 and g["notified"] is False


def test_sure_pair_never_enters(world):
    world.add("ks1", A, ["S1", "S2", "Ua"], district="Hải Châu")
    world.add("ks2", B, ["S1", "S2", "Ub"], district="Sơn Trà")      # 2 shared photos -> sure (same_home.py:161)
    kr().scan(path=world.path, now=T0)
    assert kr().open_groups(path=world.path) == []


def test_same_broker_pair_never_enters(world):
    world.add("km1", A, ["S1", "Ua"], district="Hải Châu")
    world.add("km2", A, ["S1", "Ub"], district="Sơn Trà")            # same broker -> different (same_home.py:154)
    kr().scan(path=world.path, now=T0)
    assert kr().open_groups(path=world.path) == []


def test_no_shared_photo_never_enters(world):
    world.add("kn1", A, ["X1"], district="Hải Châu")
    world.add("kn2", B, ["X2"], district="Sơn Trà")
    kr().scan(path=world.path, now=T0)
    assert kr().open_groups(path=world.path) == []


def test_ineligible_listing_is_not_scanned(world):
    world.add("ki1", A, ["S1", "Ua"], district="Hải Châu")
    world.add("ki2", B, ["S1", "Ub"], district="Sơn Trà", status="draft")    # not live -> not in kho (spec 2)
    kr().scan(path=world.path, now=T0)
    assert kr().open_groups(path=world.path) == []


def test_deleted_listing_pair_leaves_queue(world):
    a, b = world.maybe_pair(0)
    kr().scan(path=world.path, now=T0)
    assert _pair_keys(kr().open_groups(path=world.path)) == [(a, b)]
    world.set_status(b, "deleted")
    out = kr().scan(path=world.path, now=T0 + 3600)
    assert kr().open_groups(path=world.path) == []
    assert out["gone"] == 1
    rows = world.rows("SELECT state FROM kho_review_pairs WHERE a_id=? AND b_id=?", (a, b))   # spec 4
    assert rows == [{"state": "gone"}]


def test_rescan_keeps_first_seen(world):
    a, b = world.maybe_pair(0)
    kr().scan(path=world.path, now=T0)
    kr().scan(path=world.path, now=T0 + 7200)
    rows = world.rows("SELECT first_seen, last_seen FROM kho_review_pairs WHERE a_id=? AND b_id=?", (a, b))
    assert rows == [{"first_seen": T0, "last_seen": T0 + 7200}]


def test_offer_pairs_from_late_fusion_keeps_its_source(world):
    world.add("kl1", A, ["X1"], district="Hải Châu")
    world.add("kl2", B, ["X2"], district="Hải Châu")
    world.add("kl3", A, ["X3"], district="Hải Châu")
    kr().offer_pairs([("kl2", "kl1", 0.71), ("kl1", "kl3", 0.9)], source="lf", path=world.path, now=T0)
    groups = kr().open_groups(path=world.path)
    pairs = [(p["a"], p["b"], p["source"], p["score"]) for g in groups for p in g["pairs"]]
    assert pairs == [("kl1", "kl2", "lf", 0.71)]       # key ordered a<b; same-broker kl1/kl3 dropped (spec 3)
    # a later rule scan does not drop a live LF pair (spec 5: lf -> gone only when a side leaves the candidates)
    kr().scan(path=world.path, now=T0 + 3600)
    assert _pair_keys(kr().open_groups(path=world.path)) == [("kl1", "kl2")]


def test_maybe_pair_already_joined_by_sure_edges_is_not_asked(world):
    # kA-kB sure, kB-kC sure -> one kho home; kA-kC share one photo only (maybe) but are already together (spec 3).
    world.add("kA", A, ["S1", "S2", "S5"], district="Hải Châu")
    world.add("kB", B, ["S1", "S2", "S3", "S4"], district="Sơn Trà")
    world.add("kC", C, ["S3", "S4", "S5"], district="Ngũ Hành Sơn")
    kr().scan(path=world.path, now=T0)
    assert kr().open_groups(path=world.path) == []
