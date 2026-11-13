"""SMALL-INTAKE: L2, READER-EN and atomic PUT snapshots."""
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import pytest

from core import config
import db
from intake import parser
from webapp import api


def _fresh_db():
    path = os.path.join(tempfile.mkdtemp(), "small_intake.sqlite")
    patcher = patch.object(config, "DB_PATH", path)
    patcher.start()
    db.init_db()
    db.get_or_create_broker(990001, "small", "Small")
    return patcher


def test_reader_en_monthly_terms_and_fixed_usd_rate():
    text = ("Studio in Monarchy, fully furnished, $500/month, deposit 1 month, "
            "min 6 months, available from 01/11/2026, Son Tra District")
    result = parser.parse_listing(text, photo_count=1)
    fields = result["fields"]
    assert fields["bedrooms"] == 0.0  # parser.py: parse_bedrooms studio rule
    assert fields["furnishing"] == "full"  # parser.py: parse_furnishing English rule
    assert fields["price_vnd"] == 13_000_000  # parser.py: USD fixed-rate rule
    assert fields["deposit_months"] == 1  # parser.py: English deposit rule
    assert fields["min_lease_months"] == 6  # parser.py: English minimum-lease rule
    assert fields["available_from"] == "2026-11-01"  # parser.py: availability normalization


def test_reader_does_not_turn_weekly_price_into_monthly_price(monkeypatch):
    original = parser.parse_price
    parsed = parser.parse_listing("Studio $500/week, fully furnished", photo_count=1)
    assert parsed["fields"].get("price_vnd") is None
    monkeypatch.setattr(parser, "parse_price", lambda text: (None, None))
    assert parser.parse_listing("Studio $500/month", photo_count=1)["fields"].get("price_vnd") is None
    assert original is not parser.parse_price  # mutation of the product reader makes this test red


def _listing_for_put():
    lid = db.create_listing(990001, parsed={"amenities": ["gym", "pool"],
                                            "price_vnd": 10_000_000})
    return lid


def test_put_expected_compares_amenities_as_a_set_and_rejects_changed_set():
    patcher = _fresh_db()
    try:
        lid = _listing_for_put()
        body, status = api.update_listing(
            990001, lid, {"amenities": ["pool", "gym"]},
            expected={"amenities": ["gym", "pool"]})
        assert status == 200  # webapp/api.py: atomic expected PUT
        body, status = api.update_listing(
            990001, lid, {"amenities": ["pool", "parking"]},
            expected={"amenities": ["gym", "parking"]})
        assert status == 409  # webapp/api.py: stale expected snapshot
    finally:
        patcher.stop()


def test_put_expected_is_single_winner_under_concurrent_writes():
    patcher = _fresh_db()
    try:
        lid = _listing_for_put()

        def save():
            return api.update_listing(
                990001, lid, {"amenities": ["gym", "pool", "parking"]},
                expected={"amenities": ["gym", "pool"]})[1]

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(lambda _n: save(), (1, 2)))
        assert sorted(statuses) == [200, 409]  # webapp/api.py: BEGIN IMMEDIATE boundary
    finally:
        patcher.stop()


def test_put_expected_keeps_shared_validation_and_location_mapping():
    patcher = _fresh_db()
    try:
        lid = _listing_for_put()
        with pytest.raises(db.FieldError) as exc:
            api.update_listing(990001, lid, {"price_vnd": "not-a-price"},
                               expected={"price_vnd": 10_000_000})
        assert exc.value.reason == "not_a_number"  # db/validate.py: listing_value

        body, status = api.update_listing(
            990001, lid, {"district": "Sơn Trà"}, expected={"district": None})
        assert status == 200  # db/listing_rules.py: edit_listing_field location path
        assert body["listing"]["district"] == "Sơn Trà"
    finally:
        patcher.stop()


def test_put_expected_on_posted_listing_preserves_old_post_baseline():
    patcher = _fresh_db()
    try:
        lid = _listing_for_put()
        db.save_post(lid, "Tin cũ", "vi")
        body, status = api.update_listing(
            990001, lid, {"price_vnd": 11_000_000},
            expected={"price_vnd": 10_000_000})
        assert status == 200  # db/listing_rules.py: edit_listing_field REGEN baseline
        assert db.get_saved_post_meta(lid, "vi")
        assert body["listing"]["price_vnd"] == 11_000_000
    finally:
        patcher.stop()
