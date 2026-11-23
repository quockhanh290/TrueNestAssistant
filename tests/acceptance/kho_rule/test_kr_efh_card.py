"""Rules E (other prices), F (merged fields), H (date of the card). Spec 2.E, 2.F, 2.H."""
import pytest

from khorule_harness import (  # noqa: F401
    A, ADMIN, B, C, D, DAY, INCOMPLETE, M, NAMES, PHONES, POST_PHONE, app, copy, others, walk, world,
)


def test_e_other_levels_are_sorted_distinct_and_without_the_main_one(world):
    world.home(copy(A, 12 * M), copy(B, 11 * M), copy(C, 11.5 * M), copy(D, 12 * M))
    entry = world.one()
    assert (entry["price_vnd"], others(entry), entry["copies"]) == (11 * M, [11.5 * M, 12 * M], 4)
    assert all(type(v) is int for v in others(entry))


def test_e_incomplete_copies_prices_are_kept(world):
    world.home(copy(A, 11 * M, complete=True), copy(B, 12 * M, complete=False, **INCOMPLETE))
    assert others(world.one()) == [12 * M]


def test_e_equal_prices_and_single_copies_have_no_other_level(world):
    world.home(copy(A, 12 * M), copy(B, 12 * M))
    world.put(C, 9 * M)
    cards = world.stock()
    assert len(cards) == 2 and all(others(e) == [] for e in cards)


def test_e_list_and_detail_carry_the_other_prices(app):
    _, low, _ = app.world.home(copy(A, 12 * M), copy(B, 11 * M), copy(C, 11.5 * M))
    status, body, _ = app.call("GET", "/api/kho")
    assert status == 200 and len(body["items"]) == 1
    assert others(body["items"][0]) == [11.5 * M, 12 * M]
    status, detail, _ = app.call("GET", f"/api/kho/{low}")
    assert status == 200 and others(detail) == [11.5 * M, 12 * M]


def test_e_public_api_never_tells_who_asks_the_other_prices(app):
    w = app.world
    _, low, _ = w.home(copy(A, 12 * M), copy(B, 11 * M, **INCOMPLETE), copy(C, 11.5 * M))
    for route in ("/api/kho", f"/api/kho/{low}"):
        status, body, raw = app.call("GET", route)
        assert status == 200
        cards = body["items"] if "items" in body else [body]
        assert len(cards) == 1
        assert others(cards[0]) == [11.5 * M, 12 * M], route
        for secret in (NAMES[A], NAMES[C], POST_PHONE, *PHONES.values()):
            assert secret not in raw, (route, secret)
        for key, value in walk(body):
            assert key not in ("broker_id", "listing_id", "provenance", "sources"), (route, key)
            assert value not in (A, B, C) and str(value) not in (str(A), str(B), str(C)), (route, key)


def test_f_lists_are_a_union_main_copy_first(world):
    world.home(copy(A, 12 * M, amenities=["gym", "pool", "parking"], highlights=["near market", "quiet"]),
               copy(B, 11 * M, complete=None, amenities=["pool", "elevator"], highlights=["river view"]))
    entry = world.one()
    assert entry["amenities"] == ["pool", "elevator", "gym", "parking"]
    assert entry["highlights"] == ["river view", "near market", "quiet"]


def test_f_union_drops_case_and_space_repeats_and_keeps_the_main_spelling(world):
    world.home(copy(A, 12 * M, highlights=["RIVER VIEW", " near market ", "quiet"]),
               copy(B, 11 * M, highlights=["River view", "near market"]))
    assert world.one()["highlights"] == ["River view", "near market", "quiet"]


def test_f_union_takes_every_copy_of_the_home(world):
    world.home(copy(A, 12 * M, highlights=["one", "shared"]), copy(B, 11 * M, highlights=["two", "shared"]),
               copy(C, 11.5 * M, highlights=["three", "shared"]))
    assert world.one()["highlights"] == ["two", "shared", "three", "one"]


def test_f_union_never_leaks_a_phone_from_another_copy(world):
    world.home(copy(A, 12 * M, highlights=["goi 0900000000", "quiet"]), copy(B, 11 * M, highlights=["river view"]))
    assert world.one()["highlights"] == ["river view", "quiet"]


def test_f_union_leaves_out_a_copy_that_left(world):
    _, gone = world.home(copy(A, 11 * M, highlights=["kept"]), copy(B, 12 * M, highlights=["gone"]))
    world.set_status(gone, "rented")
    assert world.one()["highlights"] == ["kept"]


@pytest.mark.parametrize("field,value", [("deposit_months", 2), ("management_fee", 500_000), ("electricity_price", 4000),
                                         ("water_price", 25_000), ("balcony_direction", "west"), ("furnishing", "full")])
def test_f_empty_fields_including_money_terms_are_filled(world, field, value):
    world.home(copy(A, 12 * M, **{field: value}), copy(B, 11 * M, **{field: None}))
    entry = world.one()
    assert (entry["price_vnd"], entry[field]) == (11 * M, value)


def test_f_a_filled_field_of_the_main_copy_is_not_overwritten(world):
    world.home(copy(A, 12 * M, deposit_months=2, floor_number=9), copy(B, 11 * M, deposit_months=1, floor_number=5))
    entry = world.one()
    assert (entry["deposit_months"], entry["floor_number"]) == (1, 5)


def test_f_an_empty_date_of_the_main_copy_is_taken_from_another_copy(world):
    """Coordinator s (23/11, from decision 2 "bổ sung trường trống" + 75): the date is filled only when empty,
    marked with its source like any filled field (the mark is not pinned here: the public entry carries no marks). The phone is never taken across and is not a field of the card."""
    dear, _ = world.home(copy(A, 12 * M, complete=True), copy(B, 11 * M, complete=False, available_from=None))
    entry = world.one()
    date = world.listing(dear)["parsed"]["available_from"]
    assert date and entry["price_vnd"] == 11 * M and entry["available_from"] == date
    assert "primary_phone" not in entry and "username" not in entry


def test_f_photos_are_merged_once_main_copy_first(world):
    dear, cheap = world.home(copy(A, 12 * M, complete=True), copy(B, 11 * M, complete=False, **INCOMPLETE))
    mine = [p["web_url"] for p in world.listing(cheap)["photos"]]
    own_of_dear = [p["web_url"] for p in world.listing(dear)["photos"]][2:]          # the first two are the shared ones
    assert own_of_dear
    assert [p["web_url"] for p in world.one()["photos"]] == mine + own_of_dear


def test_f_confirmed_description_of_another_copy_fills(world):
    dear, _ = world.home(copy(A, 12 * M, complete=True), copy(B, 11 * M, complete=False, **INCOMPLETE))
    world.set_description(dear, "Căn góc sáng, gần biển.")
    entry = world.one()
    assert entry["price_vnd"] == 11 * M and "Căn góc sáng" in entry["description"]


def test_f_admin_choice_survives_a_new_cheaper_copy(app):
    w = app.world
    from db import kho_review
    a, b = w.maybe(copy(A, 12 * M), copy(B, 11.5 * M))
    kho_review.scan(path=w.path, now=w.now)
    status, data, _ = app.call("POST", "/api/admin/khoreview/publish", uid=ADMIN,
                               body={"a": a, "b": b, "choices": {"district": "a"}})
    assert status == 200, data
    c = w.put(C, 11 * M, ["later-1", "later-2"], district="Thanh Khê")
    w.label(b, c)
    entry = w.one()
    assert (entry["id"], entry["district"]) == (c, "Hải Châu")


def test_f_preview_is_the_published_card(app):
    w = app.world
    from db import kho_review
    a, b = w.maybe(copy(A, 12 * M, highlights=["a only"]), copy(B, 11 * M, highlights=["b only"]))
    kho_review.scan(path=w.path, now=w.now)
    body = {"a": a, "b": b}
    status, preview, _ = app.call("POST", "/api/admin/khoreview/preview", uid=ADMIN, body=body)
    assert status == 200 and preview["entry"]["highlights"] == ["b only", "a only"], preview
    assert app.call("POST", "/api/admin/khoreview/publish", uid=ADMIN, body=body)[0] == 200
    published = w.one()
    assert {k: v for k, v in preview["entry"].items() if k not in ("marks", "map")} == published


def test_f_merging_never_edits_the_brokers_listings(world):
    ids = world.home(copy(A, 12 * M, highlights=["a"]), copy(B, 11 * M, ward=None, highlights=["b"]))
    before = world.snapshot(*ids)
    assert len(before) == 2 and world.stock()
    world.tick()
    assert world.snapshot(*ids) == before


@pytest.mark.parametrize("bare", [{}, INCOMPLETE], ids=["complete", "incomplete"])
def test_h_card_date_is_the_newest_effective_copy(world, bare):
    _, cheap = world.home(copy(A, 12 * M, days=1), copy(B, 11 * M, days=8, **bare))
    entry = world.one()
    assert entry["id"] == cheap
    assert entry["updated_at"] == pytest.approx(world.now - DAY)


def test_h_a_newer_incomplete_copy_dates_the_card(world):
    world.home(copy(A, 11 * M, days=8), copy(B, 12 * M, days=1, **INCOMPLETE))
    assert world.one()["updated_at"] == pytest.approx(world.now - DAY)


@pytest.mark.parametrize("how", ["rented", "deleted", "banned"])
def test_h_a_copy_that_left_does_not_date_the_card(world, how):
    _, newer = world.home(copy(A, 11 * M, days=8), copy(B, 12 * M, days=1))
    world.leave(newer, B, how)
    assert world.one()["updated_at"] == pytest.approx(world.now - 8 * DAY)


def test_h_sort_new_uses_the_card_date(app):
    w = app.world
    _, merged = w.home(copy(A, 12 * M, days=1), copy(B, 11 * M, days=9))
    single = w.put(C, 9 * M, days=3)
    status, body, _ = app.call("GET", "/api/kho?sort=new")
    assert status == 200 and [i["id"] for i in body["items"]] == [merged, single], body


def test_h_a_fresh_neighbour_does_not_refresh_an_old_copy(world):
    w = world
    fresh, stale = w.home(copy(A, 12 * M, days=1), copy(B, 11 * M, days=14.01))
    from db import kho_age
    for days in (0, 2, 5):
        w.stock()                                            # reading the kho writes no freshness
        kho_age.tick(w.path, w.now + days * DAY)
    hidden = w.rows("SELECT listing_id FROM kho_age_asks WHERE hidden_at IS NOT NULL AND closed_at IS NULL")
    assert hidden == [{"listing_id": stale}]
    w.later(5)
    assert w.one()["id"] == fresh
    assert w.listing(stale)["confirmed_at"] == pytest.approx(w.now - 14.01 * DAY)
