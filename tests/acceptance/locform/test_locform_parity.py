"""LOCFORM acceptance, bot = web (spec section 2: one shared module `location_fields`).

ACCEPTANCE FILE (rule R21): do not edit, rename, skip or xfail. Make them pass in product code.
Bot path = listing_rules.edit_listing_field(..., source="bot"), the call feat_listings._finish_edit
makes for every bot field edit; web path = PUT /api/listing/<id> over real HTTP.
"""
import inspect

import pytest

from listings import feat_listings
from lf_harness import BOT_BROKER, WEB_BROKER, Harness, location_fields


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


CASES = [
    ("street", "an duong vuong", "Đường An Dương Vương"),
    ("street", "12 an duong vuong", "12 Đường An Dương Vương"),
    ("street", "Kiệt Lạ Hoắc 99", "Kiệt Lạ Hoắc 99"),
    ("building_name", "golden bay", "Danang Golden Bay"),
    ("building_name", "Toà Nhà Chưa Ai Biết", "Toà Nhà Chưa Ai Biết"),
]


@pytest.mark.parametrize("field, typed, stored", CASES)
def test_bot_and_web_store_the_same_location_value(h, field, typed, stored):
    web_id = h.listing(WEB_BROKER, district="Sơn Trà")
    bot_id = h.listing(BOT_BROKER, district="Sơn Trà")
    status, body = h.web_put(web_id, {field: typed})
    assert status == 200, (status, body)
    result = h.bot_edit(bot_id, "location", {field: typed})
    assert result["ok"], result
    assert h.parsed(web_id).get(field) == stored
    assert h.parsed(bot_id).get(field) == stored


def test_bot_and_web_both_clear_the_ward_when_the_district_changes(h):
    web_id = h.listing(WEB_BROKER, district="Sơn Trà", ward="An Hải")
    bot_id = h.listing(BOT_BROKER, district="Sơn Trà", ward="An Hải")
    assert h.web_put(web_id, {"district": "Hải Châu"})[0] == 200
    assert h.bot_edit(bot_id, "location", {"district": "Hải Châu"})["ok"]
    for lid in (web_id, bot_id):
        p = h.parsed(lid)
        assert p.get("district") == "Hải Châu" and not p.get("ward"), (lid, p)


def test_bot_refuses_a_ward_outside_the_district_like_the_web(h):
    import db
    bot_id = h.listing(BOT_BROKER, district="Sơn Trà", ward="An Hải")
    try:
        result = h.bot_edit(bot_id, "ward", "Hòa Cường")
    except db.FieldError as exc:
        assert exc.reason == "ward_not_in_district", exc.reason
    else:
        assert not result["ok"] and result.get("reason") == "ward_not_in_district", result
    assert h.parsed(bot_id).get("ward") == "An Hải"


@pytest.mark.parametrize("name, field, typed", [
    ("canonical_street", "street", "an duong vuong"),
    ("canonical_building", "building_name", "golden bay"),
])
def test_one_function_decides_for_both_paths(h, monkeypatch, name, field, typed):
    mod = location_fields()
    assert callable(getattr(mod, name, None)), name
    monkeypatch.setattr(mod, name, lambda text, *a, **k: "PATCHED " + str(text).strip())
    web_id = h.listing(WEB_BROKER, district="Sơn Trà")
    bot_id = h.listing(BOT_BROKER, district="Sơn Trà")
    assert h.web_put(web_id, {field: typed})[0] == 200
    assert h.bot_edit(bot_id, "location", {field: typed})["ok"]
    assert h.parsed(web_id).get(field) == "PATCHED " + typed
    assert h.parsed(bot_id).get(field) == "PATCHED " + typed


def test_check_area_and_canonical_alley_are_the_shared_helpers(h, monkeypatch):
    mod = location_fields()
    for name in ("check_area", "canonical_alley", "in_catalog"):
        assert callable(getattr(mod, name, None)), name
    monkeypatch.setattr(mod, "canonical_alley", lambda v, *a, **k: "PATCHED")
    web_id = h.listing(WEB_BROKER, property_type="house")
    bot_id = h.listing(BOT_BROKER, property_type="house")
    assert h.web_put(web_id, {"alley_info": "car_alley"})[0] == 200
    assert h.bot_edit(bot_id, "alley_info", "car_alley")["ok"]
    assert h.parsed(web_id).get("alley_info") == h.parsed(bot_id).get("alley_info") == "PATCHED"


def test_bot_edit_still_goes_through_the_shared_edit_function():
    src = inspect.getsource(feat_listings._finish_edit)
    assert "listing_rules.edit_listing_field(" in src
