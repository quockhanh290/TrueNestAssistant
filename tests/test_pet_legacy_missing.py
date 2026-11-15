"""Legacy pet_friendly rows stay complete on read surfaces, not save paths."""
import os

import pytest

from core import config
import db
import db.listing_rules as rules
import db.today as today
from listings import feat_listings
from parity_helpers import web_call
from listings import write_core


BROKER = 991701


def _parsed(**extra):
    value = {
        "price_vnd": 12_000_000, "primary_phone": "0905123456",
        "district": "Sơn Trà", "bedrooms": 2, "bathrooms": 1,
        "property_type": "apartment", "furnishing": "full",
        "available_from": "2026-11-01", "min_lease_months": 6,
        "deposit_months": 1,
    }
    value.update(extra)
    return value


@pytest.fixture
def listing_db(monkeypatch, tmp_path):
    path = os.fspath(tmp_path / "pet-legacy.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(BROKER, "legacy", "Legacy")
    return path


def _stored(pet_friendly):
    parsed = _parsed()
    if pet_friendly is not ...:
        parsed["pet_friendly"] = pet_friendly
    return db.create_listing(BROKER, status="submitted", parsed=parsed,
                             photo_file_ids=["photo"])


def _surfaces(lid):
    row = db.get_listing(lid)
    bot_text, _ = feat_listings._detail_content(row, 0, "s:a")
    status, detail = web_call("GET", f"/api/listing/{lid}", None, BROKER)
    assert status == 200, detail  # webapp/api.py:168-204 is the real detail route.
    today_items = today.today_items(BROKER)
    return row, bot_text, detail, today_items


def test_legacy_true_agrees_bot_web_today_and_mutation_turns_red(listing_db, monkeypatch):
    lid = _stored(True)
    row, bot_text, detail, items = _surfaces(lid)
    assert "Chính sách thú cưng" not in [m["label"] for m in rules.missing_required_fields(
        row, allow_legacy_pet_friendly=True)]  # db/listing_rules.py:48-75.
    assert "Chính sách thú cưng" not in bot_text  # feat_listings.py:399-401.
    assert "pet_policy" not in [m["field"] for m in detail["missing_required"]]  # webapp/api.py:168-204.
    assert not any(item.get("kind") == "missing_info" for item in items)  # db/today.py:105-121.

    monkeypatch.setattr(rules, "_legacy_pet_policy_present", lambda _parsed: False)
    _, mutated_bot, mutated_detail, mutated_items = _surfaces(lid)
    assert "Chính sách thú cưng" in mutated_bot
    assert "pet_policy" in [m["field"] for m in mutated_detail["missing_required"]]
    assert any(item.get("kind") == "missing_info" for item in mutated_items)


def test_legacy_false_agrees_bot_web_today_and_mutation_turns_red(listing_db, monkeypatch):
    lid = _stored(False)
    _, bot_text, detail, items = _surfaces(lid)
    assert "Chính sách thú cưng" not in bot_text
    assert "pet_policy" not in [m["field"] for m in detail["missing_required"]]
    assert not any(item.get("kind") == "missing_info" for item in items)

    monkeypatch.setattr(rules, "_legacy_pet_policy_present", lambda _parsed: False)
    _, mutated_bot, mutated_detail, mutated_items = _surfaces(lid)
    assert "Chính sách thú cưng" in mutated_bot
    assert "pet_policy" in [m["field"] for m in mutated_detail["missing_required"]]
    assert any(item.get("kind") == "missing_info" for item in mutated_items)


@pytest.mark.parametrize("pet_friendly", [None, ...])
def test_non_boolean_legacy_pet_values_remain_missing(listing_db, pet_friendly):
    lid = _stored(pet_friendly)
    row, bot_text, detail, items = _surfaces(lid)
    assert "pet_policy" in rules.critical_missing_fields(
        row, allow_legacy_pet_friendly=True)  # db/listing_rules.py:55-75.
    assert "Chính sách thú cưng" in bot_text
    assert "pet_policy" in [m["field"] for m in detail["missing_required"]]
    assert any(item.get("kind") == "missing_info" for item in items)


def test_string_pet_friendly_does_not_count_as_legacy_boolean():
    row = {"parsed": _parsed(pet_friendly="true"), "photo_file_ids": ["photo"]}
    assert "pet_policy" in rules.critical_missing_fields(
        row, allow_legacy_pet_friendly=True)


def test_set_pet_policy_is_still_complete(listing_db):
    parsed = _parsed(pet_policy="ask", pet_friendly=None)
    lid = db.create_listing(BROKER, status="submitted", parsed=parsed,
                            photo_file_ids=["photo"])
    row, bot_text, detail, items = _surfaces(lid)
    assert "pet_policy" not in rules.critical_missing_fields(
        row, allow_legacy_pet_friendly=True)
    assert "Chính sách thú cưng" not in bot_text
    assert "pet_policy" not in [m["field"] for m in detail["missing_required"]]
    assert not any(item.get("kind") == "missing_info" for item in items)


def test_new_web_and_bot_listing_still_need_pet_answer(listing_db):
    fields = _parsed(pet_friendly=True)
    fields["photo_urls"] = ["/media/" + "a" * 32 + ".jpg"]
    status, body = web_call("POST", "/api/listings", {"fields": fields}, BROKER)
    assert status == 400, body
    assert body["field"] == "pet_policy"  # webapp/api.py:524-558 required-field gate.

    result = write_core.submit_listing(
        BROKER, parsed=_parsed(pet_friendly=True), photos=["photo"],
        source="bot", duplicate_action="new")
    assert result["kind"] == "pending_info"
    assert "pet_policy" in result["missing_fields"]  # write_core.py:63-75 save gate.
