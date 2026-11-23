"""Rule C with decision 75: a copy short of a field other than bedrooms, or at 65 points or less, gives its price, photos and
fields; the 12 fields and the score are checked on the merged card (spec 2.0 "DA QUYET 75", 2.C)."""
import pytest

from khorule_harness import A, ADMIN, B, C, DAY, INCOMPLETE, LOW, M, NAMES, PHOTOS_EACH, app, copy, others, world  # noqa: F401

BARE = [dict(INCOMPLETE), dict(LOW), {"available_from": None}, {"district": None}, {"primary_phone": None}]
IDS = ["no_furnishing", "low_score", "no_date", "no_district", "no_phone"]


@pytest.mark.parametrize("bare", BARE, ids=IDS)
def test_c_incomplete_cheaper_copy_is_the_price_and_the_contact(world, bare):
    full, cheap = world.home(copy(A, 12 * M, complete=True), copy(B, 11 * M, complete=False, **bare))
    entry = world.one()
    assert (entry["id"], entry["price_vnd"], entry["copies"]) == (cheap, 11 * M, 2)
    assert entry["broker"]["name"] and NAMES[A] not in entry["broker"]["name"]
    assert others(entry) == [12 * M]
    from db import public_stock
    assert public_stock.entry_from_start_code(public_stock.start_code(cheap), path=world.path)["id"] == cheap


def test_c_quality_exactly_65_still_rides_on_a_complete_copy(world, monkeypatch):
    full, cheap = world.home(copy(A, 12 * M), copy(B, 11 * M))
    from db import listing_rules
    # 75: only the copy itself is at 65 (a copy has PHOTOS_EACH photos); the merged card, with more photos, is at 90
    monkeypatch.setattr(listing_rules, "listing_quality",
                        lambda listing: 65 if listing.get("id") == cheap and len(listing.get("photos") or []) <= PHOTOS_EACH
                        else 90)
    entry = world.one()
    assert (entry["id"], entry["copies"]) == (cheap, 2)


def test_c_the_complete_copy_may_be_in_the_middle_of_a_chain(world):
    ids = world.home(copy(A, 11 * M, **INCOMPLETE), copy(B, 12 * M), copy(C, 11.5 * M, **LOW))
    entry = world.one()
    assert (entry["id"], entry["copies"], others(entry)) == (ids[0], 3, [11.5 * M, 12 * M])


def test_c_two_complete_copies_join_through_an_incomplete_middle(world):
    ids = world.home(copy(A, 12 * M), copy(B, 11 * M, **INCOMPLETE), copy(C, 11.5 * M))
    entry = world.one()
    assert (entry["id"], entry["copies"]) == (ids[1], 3)


def test_c_a_card_still_missing_a_field_after_merging_is_not_on_the_kho(world):
    """75: both copies lack the furnishing, so the merged card lacks it too."""
    control = world.put(C, 9 * M, complete=True)
    world.home(copy(A, 12 * M, complete=False, **INCOMPLETE), copy(B, 11 * M, complete=False, **INCOMPLETE, **LOW))
    assert world.stock_ids() == [control]


@pytest.mark.parametrize("how", ["rented", "deleted", "draft", "banned", "hidden"])
def test_c_when_the_only_complete_copy_leaves_the_home_leaves(world, how):
    full, _cheap = world.home(copy(A, 12 * M, complete=True), copy(B, 11 * M, complete=False, **INCOMPLETE))
    control = world.put(C, 9 * M, complete=True)
    world.leave(full, A, how)
    assert world.stock_ids() == [control]


@pytest.mark.parametrize("how", ["rented", "deleted", "draft", "archived", "uncertain", "banned", "hidden"])
@pytest.mark.parametrize("bare", [{}, INCOMPLETE], ids=["complete", "incomplete"])
def test_c_a_copy_that_left_never_sets_the_price(world, how, bare):
    full, gone = world.home(copy(A, 12 * M, complete=True), copy(B, 11 * M, complete=not bare, **bare))
    world.leave(gone, B, how)
    entry = world.one()
    assert (entry["id"], entry["price_vnd"], entry["copies"], others(entry)) == (full, 12 * M, 1, [])


def test_c_a_copy_without_a_price_is_never_the_price(world):
    full, _ = world.home(copy(A, 12 * M, complete=True), copy(B, 11 * M))
    world.set_parsed(_, price_vnd=None)
    entry = world.one()
    assert (entry["id"], entry["price_vnd"], others(entry)) == (full, 12 * M, [])


def _asks(world):
    return {r["listing_id"]: r for r in world.rows("SELECT * FROM kho_age_asks WHERE closed_at IS NULL")}


def test_c_age_asks_reminds_and_hides_the_incomplete_copy(world):
    w = world
    full, cheap = w.home(copy(A, 12 * M, complete=True), copy(B, 11 * M, complete=False, days=14.01, **INCOMPLETE))
    from db import kho_age
    kho_age.tick(w.path, w.now)
    assert set(_asks(w)) == {cheap}
    assert w.one()["id"] == cheap, "asked is not hidden"
    kho_age.tick(w.path, w.now + 2 * DAY)
    assert _asks(w)[cheap]["reminded_at"] is not None
    kho_age.tick(w.path, w.now + 5 * DAY)
    assert _asks(w)[cheap]["hidden_at"] is not None
    w.later(5)
    entry = w.one()
    assert (entry["id"], entry["price_vnd"], others(entry)) == (full, 12 * M, [])
    w.age(cheap, 0)                                          # the broker confirms
    assert w.one()["id"] == cheap


def test_c_age_dashboard_counts_the_incomplete_copy(app):
    w = app.world
    w.home(copy(A, 12 * M, complete=True, days=3), copy(B, 11 * M, complete=False, days=15.5, **INCOMPLETE))
    from db import kho_age
    kho_age.tick(w.path, w.now)
    status, data, _ = app.call("GET", "/api/admin/khoage", uid=ADMIN)
    assert status == 200, data
    assert data["waiting"] == 1 and data["buckets"]["d15_30"] == 1
    status, data, _ = app.call("GET", "/api/admin/khostock", uid=ADMIN)
    assert status == 200 and (data["copies"], data["homes"], data["merged_copies"]) == (2, 1, 2), data


def test_c_age_asks_an_incomplete_home_that_cannot_be_on_the_kho(world):
    """Spec 2.C: the question does not wait for the 12 fields or the score."""
    w = world
    first, second = w.home(copy(A, 12 * M, days=15, **INCOMPLETE), copy(B, 11 * M, days=15, **INCOMPLETE, **LOW))
    control = w.put(C, 9 * M, days=15, complete=True)
    assert w.stock_ids() == [control], "fixture (75): the merged card still lacks the furnishing"
    from db import kho_age
    kho_age.tick(w.path, w.now)
    assert set(_asks(w)) == {first, second, control}


def test_c_a_hidden_incomplete_copy_is_not_washed_fresh_when_the_home_leaves_and_returns(world):
    w = world
    full, cheap = w.home(copy(A, 12 * M), copy(B, 11 * M, days=14.01, **INCOMPLETE))
    from db import kho_age
    for days in (0, 2, 5):
        kho_age.tick(w.path, w.now + days * DAY)
    assert cheap in _asks(w) and _asks(w)[cheap]["hidden_at"], "the incomplete copy must have been hidden"
    w.set_status(full, "rented")
    w.age(full, 30)                                          # outside the conflict window: no hold
    kho_age.tick(w.path, w.now + 5 * DAY + 3600)
    w.set_status(full, "submitted")
    w.age(full, 1)
    w.later(5 + 1 / 24)
    entry = w.one()
    assert (entry["id"], entry["price_vnd"]) == (full, 12 * M)


# ---- decision 13 (22/11): silent for about 19 days is hidden, sent reminder or not

@pytest.mark.parametrize("failure", ["cannot_queue", "never_delivered", "job_missed_the_day"])
def test_c_age_hides_at_day_19_without_a_reminder(world, monkeypatch, failure):
    w = world
    control = w.put(C, 9 * M)
    lid = w.put(A, 12 * M, days=14.01)
    from db import kho_age, notify
    kho_age.tick(w.path, w.now)
    assert sorted(w.stock_ids()) == sorted([control, lid]), "asked is not hidden"
    if failure == "cannot_queue":
        def broken(*_a, **_k):
            raise RuntimeError("the reminder cannot be sent")
        monkeypatch.setattr(notify, "queue_notification", broken)
    if failure != "job_missed_the_day":
        try:
            kho_age.tick(w.path, w.now + 2 * DAY)
        except RuntimeError as error:
            raise AssertionError("a reminder that fails must not stop the age job: %s" % error)
    if failure == "never_delivered":
        assert w.rows("SELECT id FROM outbox_notifications WHERE ntype='kho_stale_remind' AND sent_at IS NULL")
    kho_age.tick(w.path, w.now + 5 * DAY + 3600)
    assert _asks(w)[lid]["hidden_at"] is not None
    w.later(5 + 1 / 24)
    assert w.stock_ids() == [control]
    w.age(lid, 0)                                            # the broker confirms
    assert sorted(w.stock_ids()) == sorted([control, lid])
