"""Rule G: every value of a card leads back to a listing and a broker; admin only. Spec 2.G, 4.3."""
import pytest

from khorule_harness import A, ADMIN, B, C, INCOMPLETE, M, OTHER, app, copy, need, walk, world  # noqa: F401

ROUTE = "/api/admin/khosources"


def current(world, lid):
    return need("db.kho_sources", "current")(ADMIN, lid, path=world.path, now=world.now)


def history(world, lid):
    return need("db.kho_sources", "history")(ADMIN, lid, path=world.path)


def rows(sources, field):
    return {(r["value"], r["listing_id"], r["broker_id"]) for r in sources["fields"].get(field, [])}


def _home(world):
    return world.home(copy(A, 12 * M, deposit_months=2, balcony_direction="west", highlights=["quiet", "shared"]),
                      copy(B, 11 * M, balcony_direction=None, deposit_months=1, highlights=["river view", "shared"]))


def test_g_every_scalar_field_names_its_source(world):
    dear, cheap = _home(world)
    entry, got = world.one(), current(world, cheap)
    assert got["entry_id"] == cheap
    checked = 0
    for field in ("district", "ward", "property_type", "bedrooms", "bathrooms", "area_m2", "floor_number", "furnishing",
                  "available_from", "min_lease_months", "deposit_months", "pet_policy", "management_fee",
                  "electricity_price", "water_price", "balcony_direction"):
        if entry[field] in (None, ""):
            continue
        found = got["fields"][field]
        assert len(found) == 1 and found[0]["value"] == entry[field], field
        source = (dear, A) if field == "balcony_direction" else (cheap, B)
        assert (found[0]["listing_id"], found[0]["broker_id"]) == source, field
        checked += 1
    assert checked >= 14


def test_g_every_list_item_names_its_source(world):
    dear, cheap = _home(world)
    got = rows(current(world, cheap), "highlights")
    assert {("river view", cheap, B), ("quiet", dear, A)} <= got
    assert ("shared", cheap, B) in got
    assert {value for value, _lid, _uid in got} == set(world.one()["highlights"])


def test_g_every_photo_names_its_source(world):
    dear, cheap = _home(world)
    owner = {p["id"]: (lid, uid) for lid, uid in ((dear, A), (cheap, B)) for p in world.listing(lid)["photos"]}
    entry, got = world.one(), current(world, cheap)
    assert entry["photos"]
    named = {p["ref"]: (p["listing_id"], p["broker_id"]) for p in got["photos"]}
    assert named == {p["ref"]: owner[p["ref"]] for p in entry["photos"]}


def test_g_every_price_names_its_source_and_state(world):
    ids = world.home(copy(A, 12 * M), copy(B, 5 * M), copy(C, 12.5 * M))
    got = {(p["price_vnd"], p["listing_id"], p["broker_id"], p["state"]) for p in current(world, ids[0])["prices"]}
    main = world.one()["id"]                                 # whichever copy the card shows
    assert got == {(price, lid, broker, "main" if lid == main else "other")
                   for price, lid, broker in ((12 * M, ids[0], A), (5 * M, ids[1], B), (12.5 * M, ids[2], C))}


def test_g_an_admin_choice_names_the_chosen_listing(app):
    w = app.world
    from db import kho_review
    a, b = w.maybe(copy(A, 12 * M), copy(B, 11 * M))
    kho_review.scan(path=w.path, now=w.now)
    assert app.call("POST", "/api/admin/khoreview/publish", uid=ADMIN,
                    body={"a": a, "b": b, "choices": {"district": "a"}})[0] == 200
    assert rows(current(w, b), "district") == {("Hải Châu", a, A)}


def test_g_any_copy_id_opens_the_sources_of_the_card(world):
    dear, cheap = _home(world)
    assert current(world, dear)["entry_id"] == cheap


def test_g_the_old_value_is_still_traceable_after_the_source_changes(world):
    w = world
    dear, cheap = _home(w)
    w.tick()
    w.set_parsed(dear, balcony_direction="south")
    w.tick(1)
    seen = [rows(item, "balcony_direction") for item in history(w, cheap)]
    assert seen == [{("west", dear, A)}, {("south", dear, A)}]


def test_g_an_unchanged_card_is_not_stored_twice(world):
    _, cheap = _home(world)
    world.tick()
    world.tick()
    assert len(history(world, cheap)) == 1


def test_g_the_history_outlives_a_deleted_source_and_is_found_from_the_old_id(world):
    w = world
    dear, cheap = _home(w)
    w.tick()
    w.set_status(cheap, "deleted")
    w.tick(1)
    seen = history(w, cheap)
    assert seen, "the card that showed the deleted listing is still on record"
    assert (11 * M, cheap, B, "main") in {
        (p["price_vnd"], p["listing_id"], p["broker_id"], p["state"]) for p in seen[0]["prices"]}


@pytest.mark.parametrize("name", ["current", "history"])
def test_g_only_the_admin_reads_sources(world, name):
    _, cheap = _home(world)
    fn = need("db.kho_sources", name)
    from db.kho_review import KhoReviewError
    with pytest.raises(KhoReviewError):
        fn(OTHER, cheap, path=world.path)


def test_g_admin_route_is_closed_to_others(app):
    _, cheap = _home(app.world)
    status, body, _ = app.call("GET", f"{ROUTE}?id={cheap}", uid=ADMIN)
    assert status == 200 and body["current"]["entry_id"] == cheap and "history" in body, body
    assert app.call("GET", f"{ROUTE}?id={cheap}", uid=OTHER)[0] == 403
    assert app.call("GET", f"{ROUTE}?id={cheap}")[0] == 401


def test_g_public_answers_carry_no_source(app):
    _, cheap = _home(app.world)
    app.world.tick()
    for route in ("/api/kho", f"/api/kho/{cheap}"):
        status, body, _ = app.call("GET", route)
        assert status == 200
        items = list(walk(body))
        assert items
        assert not {key for key, _value in items} & {"broker_id", "listing_id", "provenance", "sources", "recorded_at"}
        assert not any(value in (A, B) for _key, value in items)


def test_schema_the_pair_has_one_source(world):
    w = world
    dear, cheap = w.home(copy(A, 12 * M, water_price=100_000, water_unit="per_person"),
                         copy(B, 11 * M, water_price=None, water_unit=None))
    fields = need("db.kho_sources", "current")(ADMIN, cheap, path=w.path, now=w.now)["fields"]
    found = {f: [(r["value"], r["listing_id"], r["broker_id"]) for r in fields[f]] for f in ("water_price", "water_unit")}
    assert found == {"water_price": [(100_000, dear, A)], "water_unit": [("per_person", dear, A)]}
