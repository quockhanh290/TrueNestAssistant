from core import schema
from listings.listing_labels import amenities, fields


def test_legacy_values_use_the_code_table_labels():
    parsed = {"pet_friendly": True, "amenities": ["pool", "seaview"]}
    shown, old_views = amenities(parsed)
    assert shown[0] == old_views[0]
    assert shown[1] == fields({"amenities": ["pool"]})["amenities"][0]
    assert fields(parsed)["pet_policy"]
    assert old_views == fields(parsed)["view"]


def test_available_without_date_is_complete_and_has_no_missing_row():
    parsed = {"status": "available", "property_type": "apartment"}
    state = fields(parsed)["availability"]
    assert state["state"] == "now" and state["ok"]
    row = next(row for row in schema.quality_rows(parsed) if row["field"] == "available_from")
    assert row["ok"] and row["earned"] == row["max"]
