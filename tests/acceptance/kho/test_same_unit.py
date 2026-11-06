"""Rule F ("the same real home", owner decision 05/11, .coord/photohash/same-unit-measure.md sections 5-6).
Shared function under test: db.same_unit.same_unit(listing_id_a, listing_id_b) -> bool. It reads the database (photo
dHashes in tg_listings.photo_hashes, and how many different brokers hold each photo), so it can drop building photos.
Every place that needs "same home" calls it. Hamming distance <= 5 = same photo."""
import pytest

from kho_harness import H, L, M, PHOTO, T, flip, good, need, photos, rw  # noqa: F401


def same(a, b):
    fn = need("db.same_unit", "same_unit")
    return fn(a, b), fn(b, a)


def pair(rw, shared_a, shared_b, area_a=60, area_b=60, bed_a=2, bed_b=2, dist_a="Hải Châu", dist_b="Hải Châu"):
    a = photos(rw, good(rw, L, 11_000_000, dist_a, bed_a, area_m2=area_a), *shared_a)
    b = photos(rw, good(rw, T, 10_500_000, dist_b, bed_b, area_m2=area_b), *shared_b)
    return a, b


def test_two_shared_photos_is_enough_alone(rw):
    a, b = pair(rw, [PHOTO[0], PHOTO[1]], [PHOTO[0], flip(PHOTO[1], 5)], area_b=90, bed_b=3, dist_b="Sơn Trà")
    assert same(a, b) == (True, True)


def test_distance_six_is_a_different_photo(rw):
    a, b = pair(rw, [PHOTO[0], PHOTO[1]], [flip(PHOTO[0], 6), flip(PHOTO[1], 6)])
    assert same(a, b) == (False, False)


def test_one_shared_photo_needs_district_area_and_bedrooms(rw):
    a, b = pair(rw, [PHOTO[0]], [flip(PHOTO[0], 3)], area_a=60, area_b=64)
    assert same(a, b) == (True, True), "same district, area 6.7% apart, same bedrooms"


def test_one_shared_photo_area_20_percent_apart_is_different(rw):
    a, b = pair(rw, [PHOTO[0]], [PHOTO[0]], area_a=60, area_b=72)
    assert same(a, b) == (False, False)


@pytest.mark.parametrize("change", [{"bed_b": 3}, {"dist_b": "Sơn Trà"}])
def test_one_shared_photo_other_condition_fails(rw, change):
    a, b = pair(rw, [PHOTO[0]], [PHOTO[0]], **change)
    assert same(a, b) == (False, False)


def test_a_photo_held_by_three_brokers_does_not_count(rw):
    """Two shared photos, but one is also on listings of two other brokers (a building photo): only one counts, and the
    areas are 20% apart, so no longer the same home. Control: before the others appear, the pair is the same."""
    a, b = pair(rw, [PHOTO[0], PHOTO[1]], [PHOTO[0], PHOTO[1]], area_a=60, area_b=72)
    assert same(a, b) == (True, True), "control: 2 shared photos, nothing common"
    photos(rw, good(rw, M, 13_000_000, area_m2=80), PHOTO[1])
    photos(rw, good(rw, H, 13_500_000, area_m2=85), PHOTO[1])
    assert same(a, b) == (False, False)


def test_same_broker_is_never_the_same_home_here(rw):
    a = photos(rw, good(rw, L, 11_000_000), PHOTO[0], PHOTO[1])
    b = photos(rw, good(rw, L, 11_100_000), PHOTO[0], PHOTO[1])
    assert same(a, b) == (False, False), "two listings of one broker are the broker's own duplicate question"


def test_no_photos_is_never_the_same(rw):
    a, b = pair(rw, [], [])
    assert same(a, b) == (False, False)
