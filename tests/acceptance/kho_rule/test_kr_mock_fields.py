"""Decision 20: what the approved kho-1 / kho-2 screenshots need from the data. Spec 4.1.

Only keys and values are pinned here. The words on the screen are not.
"""
import pytest

from khorule_harness import A, B, C, INCOMPLETE, M, app, copy, others, walk, world  # noqa: F401

SEVEN = [("view", ["river"]), ("lease_type", "long_term"), ("pay_months", 3), ("foreigner_ok", "yes"),
         ("ev_policy", "allowed"), ("property_subtype", "mini_apt"), ("house_floors", 4)]
KEYS = [field for field, _ in SEVEN]


def kind(field):
    return "house" if field == "house_floors" else "apartment"


@pytest.mark.parametrize("field,value", SEVEN, ids=KEYS)
def test_mock_the_seven_approved_fields_reach_list_and_detail(app, field, value):
    lid = app.world.put(A, 12 * M, property_type=kind(field), complete=True, **{field: value})
    status, body, _ = app.call("GET", "/api/kho")
    assert status == 200 and len(body["items"]) == 1
    status, detail, _ = app.call("GET", f"/api/kho/{lid}")
    assert status == 200
    assert (body["items"][0].get(field), detail.get(field)) == (value, value)


@pytest.mark.parametrize("field,value", SEVEN, ids=KEYS)
def test_mock_an_approved_field_is_filled_from_another_copy(world, field, value):
    ptype = kind(field)
    world.home(copy(A, 11 * M, property_type=ptype), copy(B, 12 * M, property_type=ptype, **{field: value}))
    assert world.one().get(field) == value


def test_mock_house_floors_are_never_shown_for_an_apartment(world):
    world.put(A, 12 * M, house_floors=4, complete=True)
    assert world.one().get("house_floors") is None


def test_mock_each_price_level_says_how_many_posts(app):
    _, low, _ = app.world.home(copy(A, 13.5 * M), copy(B, 12.5 * M), copy(C, 13.5 * M, **INCOMPLETE))
    status, detail, _ = app.call("GET", f"/api/kho/{low}")
    assert status == 200 and others(detail) == [13.5 * M]
    levels = detail.get("price_counts")
    assert levels == [{"price_vnd": 12.5 * M, "count": 1}, {"price_vnd": 13.5 * M, "count": 2}]
    assert sum(level["count"] for level in levels) == detail["copies"]
