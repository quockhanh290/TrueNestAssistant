"""The road from a broker's listing to the kho, and the schema of what is read on it. Spec 3 (coordinator input 22/11).

Pinned: the current road (3.1), legacy pet flag (3.2), price + unit pairs (3.3), the gate recomputed on every read (3.4),
a required field removed from a live listing (3.5). 3.7 and 3.8 are in test_kr_one_gate / test_kr_updated.
Not pinned: which photos are visible (3.6), new fields (3.9).
"""
import pytest

from khorule_harness import A, ADMIN, B, C, INCOMPLETE, M, app, copy, need, others, world  # noqa: F401


def legacy_pet(world, lid, flag, shape):
    """An old stored row: the boolean answer, and no pet_policy (absent key or null)."""
    policy = "json_remove(parsed, '$.pet_policy')" if shape == "absent" else "json_set(parsed, '$.pet_policy', NULL)"
    world.sql("UPDATE tg_listings SET parsed=json_set(%s, '$.pet_friendly', json(?)) WHERE id=?" % policy,
              ("true" if flag else "false", lid))
    from db import public_stock
    assert public_stock.eligible(world.listing(lid)), "fixture: the kho gate accepts the legacy flag"


def test_road_a_submitted_listing_needs_no_consent_and_is_built_on_read(world):
    w = world
    lid = w.put(A, 12 * M, complete=True)
    assert w.stock_ids() == [lid]
    w.set_parsed(lid, price_vnd=13 * M)
    assert w.one()["price_vnd"] == 13 * M, "no job and no copy of the listing in between"


@pytest.mark.parametrize("status", ["draft", "uncertain", "pending_info", "rented", "deleted"])
def test_road_only_submitted_listings_of_real_brokers(world, status):
    w = world
    control = w.put(C, 9 * M, complete=True)
    w.put(A, 12 * M, status=status)
    assert w.stock_ids() == [control]


@pytest.mark.parametrize("shape", ["absent", "null"])
@pytest.mark.parametrize("flag,policy", [(True, "allowed"), (False, "not_allowed")])
def test_schema_legacy_pet_flag_shows_as_a_policy(world, shape, flag, policy):
    lid = world.put(A, 12 * M)
    legacy_pet(world, lid, flag, shape)
    assert world.one()["pet_policy"] == policy


@pytest.mark.parametrize("shape", ["absent", "null"])
def test_schema_legacy_pet_of_the_main_copy_is_a_filled_value(world, shape):
    _, cheap = world.home(copy(A, 12 * M, pet_policy="allowed"), copy(B, 11 * M))
    legacy_pet(world, cheap, False, shape)
    assert world.one()["pet_policy"] == "not_allowed"


def test_schema_legacy_pet_of_another_copy_fills(world):
    dear, _ = world.home(copy(A, 12 * M), copy(B, 11 * M, pet_policy=None))
    legacy_pet(world, dear, True, "absent")
    assert world.one()["pet_policy"] == "allowed"


UTILITIES = [("water_price", "water_unit", 100_000, "per_person", 25_000, "per_m3"),
             ("electricity_price", "electricity_unit", 150_000, "per_person", 4000, "per_kwh")]
UTILITY_IDS = ["water", "electricity"]


@pytest.mark.parametrize("price,unit,value,kind,_v,_k", UTILITIES, ids=UTILITY_IDS)
def test_schema_a_utility_price_carries_its_unit(world, price, unit, value, kind, _v, _k):
    world.put(A, 12 * M, **{price: value, unit: kind})
    entry = world.one()
    assert (entry[price], entry.get(unit)) == (value, kind)


@pytest.mark.parametrize("price,unit,value,kind,value2,kind2", UTILITIES, ids=UTILITY_IDS)
def test_schema_a_pair_is_filled_from_one_copy(world, price, unit, value, kind, value2, kind2):
    world.home(copy(A, 12 * M, **{price: value2, unit: kind2}), copy(B, 11 * M, **{price: None, unit: None}),
               copy(C, 11.5 * M, **{price: value, unit: kind}))
    entry = world.one()
    assert (entry[price], entry.get(unit)) == (value, kind)


@pytest.mark.parametrize("price,unit,value,kind,value2,kind2", UTILITIES, ids=UTILITY_IDS)
def test_schema_a_unit_is_never_lent_to_another_copys_price(world, price, unit, value, kind, value2, kind2):
    world.home(copy(A, 12 * M, **{price: value, unit: kind}), copy(B, 11 * M, **{price: value2, unit: None}))
    entry = world.one()
    assert (entry[price], entry.get(unit)) == (value2, None)


@pytest.mark.parametrize("price,unit,value,kind,_v,_k", UTILITIES, ids=UTILITY_IDS)
def test_schema_a_price_is_never_lent_to_another_copys_unit(world, price, unit, value, kind, _v, _k):
    world.home(copy(A, 12 * M, **{price: value, unit: kind}), copy(B, 11 * M, **{price: None, unit: "included"}))
    entry = world.one()
    assert (entry[price], entry.get(unit)) in ((None, "included"), (value, kind))


def test_schema_an_admin_choice_takes_the_pair(app):
    w = app.world
    from db import kho_review
    a, b = w.maybe(copy(A, 12 * M, water_price=100_000, water_unit="per_person"),
                   copy(B, 11 * M, water_price=25_000, water_unit="per_m3"))
    kho_review.scan(path=w.path, now=w.now)
    status, data, _ = app.call("POST", "/api/admin/khoreview/publish", uid=ADMIN,
                               body={"a": a, "b": b, "choices": {"water_price": "a"}})
    assert status == 200, data
    entry = w.one()
    assert (entry["water_price"], entry.get("water_unit")) == (100_000, "per_person")


def test_schema_public_list_and_detail_carry_the_unit(app):
    lid = app.world.put(A, 12 * M, water_price=100_000, water_unit="per_person")
    status, body, _ = app.call("GET", "/api/kho")
    assert status == 200 and len(body["items"]) == 1
    assert body["items"][0].get("water_unit") == "per_person"
    status, detail, _ = app.call("GET", f"/api/kho/{lid}")
    assert status == 200 and detail.get("water_unit") == "per_person"


def test_gate_does_not_trust_an_empty_missing_fields(world):
    w = world
    control = w.put(C, 9 * M, complete=True)
    bad = w.put(A, 12 * M, complete=False, **INCOMPLETE)
    w.sql("UPDATE tg_listings SET missing_fields='[]' WHERE id=?", (bad,))
    assert w.stock_ids() == [control]


def test_gate_does_not_trust_a_stale_missing_fields(world):
    w = world
    lid = w.put(A, 12 * M, complete=True)
    w.sql("UPDATE tg_listings SET missing_fields='[\"furnishing\"]' WHERE id=?", (lid,))
    assert w.stock_ids() == [lid]


REQUIRED = ["furnishing", "deposit_months", "available_from"]


def remove(world, lid, field):
    from db import listings
    assert listings.update_listing_field(lid, field, None, path=world.path)
    stored = world.listing(lid)
    assert stored["status"] == "submitted" and stored["parsed"].get(field) in (None, "")


@pytest.mark.parametrize("field", REQUIRED)
def test_removed_required_field_alone_leaves_the_kho_at_once(world, field):
    w = world
    control = w.put(C, 9 * M, complete=True)
    lid = w.put(A, 12 * M, complete=True)
    assert lid in w.stock_ids()
    remove(w, lid, field)
    assert w.stock_ids() == [control]


@pytest.mark.parametrize("field", REQUIRED)
def test_removed_required_field_with_a_complete_twin_still_sets_the_price(world, field):
    w = world
    full, cheap = w.home(copy(A, 12 * M, complete=True), copy(B, 11 * M, complete=True))
    assert w.one()["id"] == cheap
    remove(w, cheap, field)
    entry = w.one()
    assert (entry["id"], entry["price_vnd"], entry["copies"], others(entry)) == (cheap, 11 * M, 2, [12 * M])


def test_removed_field_of_the_only_complete_copy_keeps_the_home_when_the_merged_card_is_full(world):
    """Decision 75 (Khanh 23/11): the gate is on the merged card. The cheap copy misses only the furnishing; the
    dear copy loses its deposit, which the card takes from the cheap copy, so the card is still full and stays."""
    w = world
    full, cheap = w.home(copy(A, 12 * M, complete=True), copy(B, 11 * M, complete=False, **INCOMPLETE))
    control = w.put(C, 9 * M, complete=True)
    remove(w, full, "deposit_months")
    assert w.stock_ids() == sorted([cheap, control])


def test_a_field_that_every_copy_misses_takes_the_home_down(world):
    """Decision 75: the merged card misses the furnishing when no copy has it, so the home leaves the kho."""
    w = world
    full, _cheap = w.home(copy(A, 12 * M, complete=True), copy(B, 11 * M, complete=False, **INCOMPLETE))
    control = w.put(C, 9 * M, complete=True)
    remove(w, full, "furnishing")
    assert w.stock_ids() == [control]


def test_road_a_listing_without_a_real_broker_stays_out(world):
    w = world
    control = w.put(C, 9 * M, complete=True)
    ghost = w.put(A, 12 * M, complete=True)
    w.sql("INSERT INTO brokers(user_id, name, created_at, updated_at) VALUES (-5, 'virtual owner', ?, ?)", (w.now, w.now))
    w.sql("UPDATE tg_listings SET broker_id=-5 WHERE id=?", (ghost,))
    assert w.stock_ids() == [control]


def test_gate_a_lone_listing_of_a_banned_broker_is_not_on_the_kho(world):
    """kho_copies keeps it; the grouping step of stock_index drops it (spec 3.1)."""
    w = world
    control = w.put(C, 9 * M, complete=True)
    w.put(A, 12 * M, complete=True)
    w.ban(A)
    assert w.stock_ids() == [control]
