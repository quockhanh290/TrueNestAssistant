"""COMMON-SET (Khanh 23/11, "Vì sao ko gộp luôn?" -> SỬA LUÔN): a photo held by >= 3 brokers is still not evidence
when it is only 1-2 photos inside otherwise different sets (building photos), but when two listings share nearly their
whole photo set they are the same home even if those photos are held by >= 3 brokers.

Probe 23/11: A+B same photos -> 1 card; add C with the same photos -> 3 cards (same_home.COMMON_BROKERS). Must be 1.
Spec: .coord/common-set/spec.md. These tests fix the behaviour, not the exact fraction: 4/4, 3/3, 4-of-5 merge;
2 shared photos never merge; 3 shared inside 8-photo sets never merge.
"""
import hashlib

from kho_public_harness import A, B, C, D, add, db, flip  # noqa: F401

from db import public_stock as ps
from db import same_unit


def H(tag, i):
    """A distinct, non-flat 64-bit dHash per (tag, i); any two differ by ~32 bits."""
    return int(hashlib.sha256(f"{tag}-{i}".encode()).hexdigest()[:16], 16)


def home(tag, n, wobble=0):
    """The photo set of one real home, every photo nudged by `wobble` bits (re-upload noise, <= 5)."""
    return [flip(H(tag, i), wobble) for i in range(n)]


def _cards(path):
    return ps.public_stock(path)


def _groups(path, ids):
    return sorted(sorted(g) for g in same_unit.same_unit_groups(ids, path))


# ---- the bug: three brokers, one home ------------------------------------------------------------------------------

def test_three_brokers_same_full_set_is_one_card(db):
    add(db, "a1", A, hashes=home("h1", 4), price_vnd=12_000_000)
    add(db, "b1", B, hashes=home("h1", 4, wobble=2), price_vnd=12_500_000)
    add(db, "c1", C, hashes=home("h1", 4, wobble=3), price_vnd=13_000_000)
    out = _cards(db)
    assert len(out) == 1, [e["id"] for e in out]
    assert out[0]["copies"] == 3
    assert out[0]["price_vnd"] == 12_000_000


def test_four_brokers_same_full_set_is_one_card(db):
    for lid, broker, w in (("a1", A, 0), ("b1", B, 1), ("c1", C, 2), ("d1", D, 3)):
        add(db, lid, broker, hashes=home("h1", 5, wobble=w))
    assert len(_cards(db)) == 1


def test_three_photo_set_shared_whole_is_one_home(db):
    for lid, broker in (("a1", A), ("b1", B), ("c1", C)):
        add(db, lid, broker, hashes=home("h1", 3))
    assert _groups(db, ["a1", "b1", "c1"]) == [["a1", "b1", "c1"]]


def test_nearly_whole_set_one_extra_photo_is_one_home(db):
    """Same 4 photos; one broker added a fifth of their own (4 of 5 shared)."""
    add(db, "a1", A, hashes=home("h1", 4))
    add(db, "b1", B, hashes=home("h1", 4) + [H("b-extra", 0)])
    add(db, "c1", C, hashes=home("h1", 4))
    assert _groups(db, ["a1", "b1", "c1"]) == [["a1", "b1", "c1"]]


def test_two_brokers_still_merge(db):
    """Regression: the A+B case that already worked keeps working."""
    add(db, "a1", A, hashes=home("h1", 4))
    add(db, "b1", B, hashes=home("h1", 4, wobble=2))
    assert len(_cards(db)) == 1


# ---- building photos: common photos inside different sets stay common ----------------------------------------------

def test_two_building_photos_in_different_sets_stay_apart(db):
    """Three brokers, three flats of one building: 2 lobby/pool photos each + 4 photos of their own flat."""
    lobby = home("lobby", 2)
    add(db, "a1", A, hashes=lobby + home("flatA", 4))
    add(db, "b1", B, hashes=lobby + home("flatB", 4))
    add(db, "c1", C, hashes=lobby + home("flatC", 4))
    assert _groups(db, ["a1", "b1", "c1"]) == [["a1"], ["b1"], ["c1"]]
    assert len(_cards(db)) == 3


def test_two_building_photos_only_never_merge(db):
    """Listings that are almost only building photos: 2 shared + 1 own each. Two shared photos are not a whole set."""
    lobby = home("lobby", 2)
    add(db, "a1", A, hashes=lobby + [H("own-a", 0)])
    add(db, "b1", B, hashes=lobby + [H("own-b", 0)])
    add(db, "c1", C, hashes=lobby + [H("own-c", 0)])
    assert _groups(db, ["a1", "b1", "c1"]) == [["a1"], ["b1"], ["c1"]]


def test_three_building_photos_in_large_sets_stay_apart(db):
    """3 shared amenity photos inside 8-photo sets is a minority of each set, not the whole set."""
    amen = home("amen", 3)
    add(db, "a1", A, hashes=amen + home("flatA", 5))
    add(db, "b1", B, hashes=amen + home("flatB", 5))
    add(db, "c1", C, hashes=amen + home("flatC", 5))
    assert _groups(db, ["a1", "b1", "c1"]) == [["a1"], ["b1"], ["c1"]]


# ---- hard fields still veto a whole-set match ---------------------------------------------------------------------

def test_whole_set_with_different_bedrooms_stays_apart(db):
    add(db, "a1", A, hashes=home("h1", 4))
    add(db, "b1", B, hashes=home("h1", 4))
    add(db, "c1", C, hashes=home("h1", 4), bedrooms=3)
    assert _groups(db, ["a1", "b1", "c1"]) == [["a1", "b1"], ["c1"]]


def test_whole_set_with_far_area_stays_apart(db):
    """Same marketing photo set, flats of 65 m2 and 95 m2: not one home."""
    add(db, "a1", A, hashes=home("h1", 4))
    add(db, "b1", B, hashes=home("h1", 4))
    add(db, "c1", C, hashes=home("h1", 4), area_m2=95)
    assert _groups(db, ["a1", "b1", "c1"]) == [["a1", "b1"], ["c1"]]


def test_whole_set_with_different_district_stays_apart(db):
    add(db, "a1", A, hashes=home("h1", 4))
    add(db, "b1", B, hashes=home("h1", 4))
    add(db, "c1", C, hashes=home("h1", 4), district="Sơn Trà")
    assert _groups(db, ["a1", "b1", "c1"]) == [["a1", "b1"], ["c1"]]


# ---- the reason is visible to callers (admin review, logs) ---------------------------------------------------------

def test_whole_set_verdict_is_sure_and_says_why(db):
    from db import same_home
    add(db, "a1", A, hashes=home("h1", 4))
    add(db, "b1", B, hashes=home("h1", 4))
    add(db, "c1", C, hashes=home("h1", 4))
    from contextlib import closing
    with closing(same_unit.connect(db)) as conn:
        snap = same_unit.Snapshot(conn)
        v = same_home.judge_same_home(snap.listing(conn, "a1"), snap.listing(conn, "c1"), ctx=snap)
    assert v.label == same_home.SURE
    assert any(r.startswith("photo-set:") for r in v.reasons), v.reasons
