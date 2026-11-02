"""Regression tests for MULTICITY1 gate finding F1."""
import os

import pytest

import test_flows  # noqa: F401  (sets BOT_DB_PATH before importing db)

import db
from db import listing_rules


@pytest.fixture(autouse=True)
def fresh_db():
    path = os.environ["BOT_DB_PATH"]
    if os.path.exists(path):
        os.remove(path)
    db.init_db()


def test_create_listing_keeps_non_string_street():
    listing_id = db.create_listing(
        111, raw_text="x", parsed={"street": 12, "price_vnd": 5_000_000}
    )

    assert db.get_listing(listing_id)["parsed"]["street"] == 12


def test_update_listing_keeps_non_string_street():
    listing_id = db.create_listing(111, raw_text="x")

    db.update_listing(
        listing_id, parsed={"street": 12, "price_vnd": 5_000_000}
    )

    assert db.get_listing(listing_id)["parsed"]["street"] == 12


def test_update_listing_field_keeps_non_string_street():
    listing_id = db.create_listing(111, raw_text="x")

    assert db.update_listing_field(listing_id, "street", 12) is True
    assert db.get_listing(listing_id)["parsed"]["street"] == 12


def test_edit_listing_location_keeps_non_string_building_name():
    listing_id = db.create_listing(111, raw_text="x")

    result = listing_rules.edit_listing_field(
        111, listing_id, "location", {"building_name": 7}, source="webapp"
    )

    assert result["ok"] is True
    assert db.get_listing(listing_id)["parsed"]["building_name"] == 7
