"""Rule H, owner decision 22/11 (C2): the card date is the newest, over the home, of a confirmation that the home is
free or an edit of something the renter sees. Private edits do not count; the age rules follow confirmations only.
Edits here go through the product write functions, so the test does not care where the moment is stored.
"""
import time

import pytest

from khorule_harness import A, B, C, DAY, INCOMPLETE, M, app, copy, world  # noqa: F401

from db import listings

OLD_DAYS = 8


def edit(world, lid, field, value):
    assert listings.update_listing_field(lid, field, value, path=world.path)


def is_now(stamp):
    return stamp == pytest.approx(time.time(), abs=120)


def is_old(world, stamp, days=OLD_DAYS):
    return stamp == pytest.approx(world.now - days * DAY, abs=2)


PUBLIC = [("price_vnd", 11_900_000), ("furnishing", "empty"), ("floor_number", 3), ("area_m2", 70), ("deposit_months", 3),
          ("management_fee", 700_000), ("water_price", 30_000), ("water_unit", "per_person"),
          ("amenities", ["pool"]), ("highlights", ["river view"])]
PRIVATE = [("private_note", "khach A hoi"), ("street", "Nguyen Van Linh"), ("building_name", "Other Tower")]


@pytest.mark.parametrize("field,value", PUBLIC, ids=[f for f, _ in PUBLIC])
def test_h_an_edit_the_renter_sees_dates_the_card(world, field, value):
    lid = world.put(A, 12 * M, days=OLD_DAYS)
    assert is_old(world, world.one()["updated_at"]), "fixture"
    edit(world, lid, field, value)
    assert is_now(world.one()["updated_at"])


@pytest.mark.parametrize("field,value", PRIVATE, ids=[f for f, _ in PRIVATE])
def test_h_a_private_edit_does_not_date_the_card(world, field, value):
    lid = world.put(A, 12 * M, days=OLD_DAYS)
    edit(world, lid, field, value)
    assert is_old(world, world.one()["updated_at"])


def test_h_a_private_edit_does_not_date_a_row_without_a_confirmation(world):
    w = world
    lid = w.put(A, 12 * M, days=OLD_DAYS)
    w.sql("UPDATE tg_listings SET confirmed_at=NULL WHERE id=?", (lid,))
    edit(w, lid, "private_note", "khach A hoi")
    assert is_old(w, w.one()["updated_at"]), "updated_at of the row moves with private edits"


def test_h_saving_the_same_value_does_not_date_the_card(world):
    lid = world.put(A, 12 * M, days=OLD_DAYS)
    edit(world, lid, "price_vnd", 12 * M)
    assert is_old(world, world.one()["updated_at"])


def test_h_a_write_of_the_whole_parsed_dates_only_on_a_public_change(world):
    w = world
    lid = w.put(A, 12 * M, days=OLD_DAYS, pet_policy="allowed")   # the write gate takes catalogue codes only
    from core.schema import ALLOWED_PARSED_FIELDS
    parsed = {k: v for k, v in w.listing(lid)["parsed"].items() if k in ALLOWED_PARSED_FIELDS}
    w.sql("UPDATE tg_listings SET parsed=? WHERE id=?", (__import__("json").dumps(parsed), lid))
    parsed["street"] = "Nguyen Van Linh"
    listings.update_listing(lid, path=w.path, parsed=parsed)
    assert is_old(w, w.one()["updated_at"])
    parsed["price_vnd"] = 11 * M
    listings.update_listing(lid, path=w.path, parsed=parsed)
    assert is_now(w.one()["updated_at"])


@pytest.mark.parametrize("change", ["added", "removed"])
def test_h_a_photo_change_dates_the_card(world, change):
    w = world
    lid = w.put(A, 12 * M, photos=["ph-1", "ph-2", "ph-3"], days=OLD_DAYS)
    photos = list(w.listing(lid)["photos"])
    if change == "added":
        photos.append({"id": "pnew", "web_url": "https://cdn.truenest.test/p/new.jpg"})
    else:
        photos.pop()
    listings.update_listing(lid, path=w.path, photos=photos)
    assert is_now(w.one()["updated_at"])


@pytest.mark.parametrize("column,value", [("view_count", 4), ("photo_phashes", {})])
def test_h_an_internal_write_does_not_date_the_card(world, column, value):
    lid = world.put(A, 12 * M, days=OLD_DAYS)
    listings.update_listing(lid, path=world.path, **{column: value})
    assert is_old(world, world.one()["updated_at"])


def test_h_a_confirmation_dates_the_card(world):
    lid = world.put(A, 12 * M, days=OLD_DAYS)
    listings.touch_listing(lid, path=world.path)
    assert is_now(world.one()["updated_at"])


@pytest.mark.parametrize("bare", [{}, INCOMPLETE], ids=["complete", "incomplete"])
def test_h_an_edit_of_another_copy_dates_the_home(world, bare):
    main, dear = world.home(copy(A, 11 * M, days=OLD_DAYS), copy(B, 12 * M, days=OLD_DAYS, **bare))
    edit(world, dear, "floor_number", 3)
    entry = world.one()
    assert entry["id"] == main and is_now(entry["updated_at"])


def test_h_an_edit_of_a_copy_that_left_does_not_date_the_home(world):
    _, gone = world.home(copy(A, 11 * M, days=OLD_DAYS), copy(B, 12 * M, days=OLD_DAYS))
    edit(world, gone, "floor_number", 3)
    world.set_status(gone, "rented")
    assert is_old(world, world.one()["updated_at"])


def test_h_sort_new_follows_a_public_edit(app):
    w = app.world
    edited = w.put(A, 12 * M, days=OLD_DAYS)
    newer = w.put(C, 9 * M, days=3)
    edit(w, edited, "floor_number", 3)
    status, body, _ = app.call("GET", "/api/kho?sort=new")
    assert status == 200 and [i["id"] for i in body["items"]] == [edited, newer], body


@pytest.mark.parametrize("field,value", [("price_vnd", 11_900_000), ("private_note", "khach A hoi")])
def test_h_an_edit_never_answers_the_age_question(world, field, value):
    w = world
    lid = w.put(A, 12 * M, days=14.01)
    from db import kho_age
    kho_age.tick(w.path, w.now)
    edit(w, lid, field, value)
    kho_age.tick(w.path, w.now + 2 * DAY)
    kho_age.tick(w.path, w.now + 5 * DAY)
    assert w.rows("SELECT listing_id FROM kho_age_asks WHERE hidden_at IS NOT NULL AND closed_at IS NULL") == \
        [{"listing_id": lid}]
    w.later(5)
    assert w.stock_ids() == []
