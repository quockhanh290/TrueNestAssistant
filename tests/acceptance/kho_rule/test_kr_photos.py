"""Decision 10 (22/11): at least 5 photos, counted on the merged card, a repeated photo counts once. Spec 2.L.
The bar of 65 points and the 12 required fields stay.
"""
import pytest

from khorule_harness import A, B, C, INCOMPLETE, LOW, M, app, copy, world  # noqa: F401

CONTROL = ["ctl-%d" % i for i in range(6)]


def alone(w, names, **over):
    """(listing with exactly these photos, a control home that is always on the kho)."""
    lid = w.put(A, 12 * M, **over)
    w.pictures(lid, *names)
    return lid, w.put(C, 9 * M, complete=True)


def merged(w, a_own, b_own, b_over=None):
    """Two brokers' copies sharing two photos, with a_own / b_own photos of their own."""
    a, b = w.home(copy(A, 12 * M), copy(B, 11 * M, **(b_over or {})))
    w.pictures(a, "s1", "s2", *["a%d" % i for i in range(a_own)])
    w.pictures(b, "s1", "s2", *["b%d" % i for i in range(b_own)])
    from db import same_unit
    assert len(same_unit.same_unit_groups([a, b], w.path)) == 1, "fixture: still one home"
    return a, b


@pytest.mark.parametrize("count,shown", [(3, False), (4, False), (5, True), (6, True)])
def test_l_five_photos_is_the_bar(world, count, shown):
    w = world
    lid, control = alone(w, ["p%d" % i for i in range(count)])
    from db import listing_rules
    assert listing_rules.listing_quality(w.listing(lid)) > 65, "fixture: the score alone would let it in"
    assert sorted(w.stock_ids()) == sorted([control, lid] if shown else [control])


@pytest.mark.parametrize("repeat", ["p0", "p0~1", "p0~7"], ids=["same", "one_bit", "three_bits"])
@pytest.mark.parametrize("distinct,shown", [(4, False), (5, True)])
def test_l_a_repeated_photo_inside_one_listing_counts_once(world, repeat, distinct, shown):
    w = world
    lid, control = alone(w, ["p%d" % i for i in range(distinct)] + [repeat])
    assert sorted(w.stock_ids()) == sorted([control, lid] if shown else [control])


@pytest.mark.parametrize("a_own,b_own,shown", [(1, 1, False), (2, 0, False), (2, 1, True), (3, 0, True), (0, 3, True)])
def test_l_the_merged_card_is_counted_and_shared_photos_count_once(world, a_own, b_own, shown):
    """(1,1): 6 files, 4 different photos. (2,1): neither copy has 5, the card has 5."""
    w = world
    _a, b = merged(w, a_own, b_own)
    control = w.put(C, 9 * M)
    assert sorted(w.stock_ids()) == sorted([control, b] if shown else [control])
    if shown:
        card = next(e for e in w.stock() if e["id"] == b)
        assert len([p for p in card["photos"] if p.get("web_url")]) == 5


@pytest.mark.parametrize("bare", [INCOMPLETE, LOW], ids=["incomplete", "low_score"])
def test_l_photos_of_a_bare_copy_count_on_the_card(world, bare):
    w = world
    _a, b = merged(w, 2, 1, b_over=bare)
    assert w.one()["id"] == b


@pytest.mark.parametrize("how", ["rented", "uncertain", "banned", "hidden"])
def test_l_photos_of_a_copy_that_left_do_not_count(world, how):
    w = world
    _a, b = merged(w, 2, 1)
    control = w.put(C, 9 * M)
    assert sorted(w.stock_ids()) == sorted([control, b]), "five on the card"
    w.leave(b, B, how)
    assert w.stock_ids() == [control], "four are left"


@pytest.mark.parametrize("bare", [INCOMPLETE, LOW], ids=["incomplete", "low_score"])
def test_l_five_photos_do_not_replace_the_other_two_bars(world, bare):
    w = world
    _lid, control = alone(w, ["p%d" % i for i in range(5)], **bare)
    assert w.stock_ids() == [control]


def test_l_removing_the_fifth_photo_takes_it_down_at_once(world):
    w = world
    lid, control = alone(w, ["p%d" % i for i in range(5)])
    assert sorted(w.stock_ids()) == sorted([control, lid])
    from db import listings
    listings.update_listing(lid, path=w.path, photos=w.listing(lid)["photos"][:4])
    assert w.stock_ids() == [control]


def test_l_the_age_job_asks_about_a_home_under_five_photos(world):
    """Spec 2.L: five photos is a bar of the kho, not of the question."""
    w = world
    lid, _ = alone(w, ["p%d" % i for i in range(4)], days=15)
    control = w.put(B, 8 * M, days=15)
    from db import kho_age
    kho_age.tick(w.path, w.now)
    assert sorted(r["listing_id"] for r in w.rows("SELECT listing_id FROM kho_age_asks WHERE closed_at IS NULL")) == \
        sorted([lid, control])


@pytest.mark.parametrize("web,shown", [(4, False), (5, True)])
def test_l_only_a_photo_with_a_web_url_counts(world, web, shown):
    """Inferred from decision 10, not itself a decision of the owner: a photo nobody can see is not one of the five."""
    import json
    w = world
    lid, control = alone(w, ["web-%d" % i for i in range(web)])
    kept = w.listing(lid)["photos"] + [{"id": "tg%d" % i, "telegram_file_id": "file%d" % i} for i in range(3)]
    w.sql("UPDATE tg_listings SET photos=? WHERE id=?", (json.dumps(kept), lid))
    assert w.stock_ids() == sorted([control, lid] if shown else [control])
