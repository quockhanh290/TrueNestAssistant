"""KHO PUBLIC K1 (owner decisions 17/11/2026): db.public_stock.public_stock(path) -> [entry].
One entry per real home; contact = the broker with the lowest price; only listings with quality > 65 and all 12
required fields; nothing a visitor could use to bypass the broker (phone, street, building, raw post, internal ids of
brokers). Listings are written straight into a temporary SQLite file (kho_public_harness)."""
import json
import re
import sqlite3
from contextlib import closing

import pytest

from kho_public_harness import A, B, C, D, HASH, NAMES, PHONES, add, db, flip  # noqa: F401

from db import public_stock as ps


def ids(path):
    return [e["id"] for e in ps.public_stock(path)]


def test_a_complete_listing_is_shown(db):
    add(db, "l1", A)
    out = ps.public_stock(db)
    assert [e["id"] for e in out] == ["l1"]
    assert out[0]["price_vnd"] == 12_000_000 and out[0]["district"] == "Hải Châu"


def test_the_stock_is_not_empty_in_the_fixtures(db):
    """Guard against tests that pass on an empty list."""
    add(db, "l1", A)
    add(db, "l2", B, price_vnd=11_000_000)
    assert len(ps.public_stock(db)) == 2


@pytest.mark.parametrize("field", ["price_vnd", "primary_phone", "district", "bedrooms", "bathrooms", "property_type",
                                   "furnishing", "available_from", "min_lease_months", "deposit_months", "pet_policy"])
def test_a_missing_required_field_keeps_the_listing_out(db, field):
    add(db, "ok", A)
    add(db, "bad", B, **{field: None})
    assert ids(db) == ["ok"]


def test_no_photo_keeps_the_listing_out(db):
    add(db, "ok", A)
    add(db, "bad", B, photos=0)
    assert ids(db) == ["ok"]


def test_quality_exactly_at_the_threshold_is_out(db, monkeypatch):
    add(db, "l1", A)
    from db import listing_rules
    for score, shown in ((65.0, []), (65.5, ["l1"]), (66, ["l1"])):
        monkeypatch.setattr(listing_rules, "listing_quality", lambda listing, s=score: s)
        assert ids(db) == shown, score


def test_a_poor_listing_is_out(db):
    add(db, "ok", A)
    add(db, "poor", B, amenities=[], highlights=[], area_m2=None, floor_number=None, management_fee=None,
        balcony_direction=None, electricity_price=None, water_price=None, ward=None)
    from db import listing_rules, listings
    assert listing_rules.listing_quality(listings.get_listing("poor", db)) <= 65, "fixture must really be poor"
    assert ids(db) == ["ok"]


@pytest.mark.parametrize("status", ["draft", "rented", "deleted", "negotiating", "pending_info"])
def test_only_live_listings(db, status):
    add(db, "ok", A)
    add(db, "x", B, status=status)
    assert ids(db) == ["ok"]


def test_a_locked_broker_never_shows(db):
    add(db, "ok", A)
    add(db, "x", B)
    with closing(sqlite3.connect(db)) as conn:
        conn.execute("INSERT INTO spam_strikes(broker_id, banned, created_at, updated_at) VALUES (?,?,?,?)",
                     (B, 1, 1, 1))
        conn.commit()
    assert ids(db) == ["ok"]


def test_two_brokers_same_home_is_one_entry_with_the_lowest_price(db):
    add(db, "dear", A, hashes=[HASH[0], HASH[1]], price_vnd=13_000_000)
    add(db, "cheap", B, hashes=[HASH[0], flip(HASH[1], 4)], price_vnd=11_000_000)
    out = ps.public_stock(db)
    assert [e["id"] for e in out] == ["cheap"]
    assert out[0]["copies"] == 2 and out[0]["price_vnd"] == 11_000_000
    assert out[0]["broker"]["name"] == NAMES[B]


def test_different_homes_stay_separate_and_sort_by_price(db):
    add(db, "x", A, hashes=[HASH[0], HASH[1]], price_vnd=13_000_000)
    add(db, "y", B, hashes=[HASH[2], HASH[3]], price_vnd=9_000_000)
    assert ids(db) == ["y", "x"]


def test_an_ineligible_cheaper_copy_does_not_become_the_contact(db):
    add(db, "full", A, hashes=[HASH[0], HASH[1]], price_vnd=13_000_000)
    add(db, "cheap_but_incomplete", B, hashes=[HASH[0], HASH[1]], price_vnd=9_000_000, furnishing=None)
    out = ps.public_stock(db)
    assert [e["id"] for e in out] == ["full"] and out[0]["broker"]["name"] == NAMES[A]


def test_nothing_that_identifies_a_contact_leaves(db):
    add(db, "l1", A, hashes=[HASH[0]], description="Call 0909999999")
    add(db, "l2", B, hashes=[HASH[0], HASH[1]], price_vnd=11_000_000, highlights=["goi 0912 345 678", "view song"])
    text = json.dumps(ps.public_stock(db), ensure_ascii=False)
    for secret in list(PHONES.values()) + ["0909999999", "Bach Dang", "Secret Tower", "raw post", "9001", "9002",
                                          "f_", "telegram"]:
        if secret == "f_":
            continue
        assert secret not in text, secret
    scrubbed = [{k: v for k, v in e.items() if k not in ("price_vnd", "updated_at")} for e in ps.public_stock(db)]
    assert not re.search(r"\d{8,}", json.dumps(scrubbed, ensure_ascii=False))
    assert "view song" in text, "a harmless highlight stays"


def test_private_keys_are_absent(db):
    add(db, "l1", A)
    entry = ps.public_stock(db)[0]
    for key in ("primary_phone", "street", "building_name", "location", "raw_text", "private_note", "broker_id",
                "photo_hashes", "telegram_file_id"):
        assert key not in entry, key
    assert "primary_phone" not in json.dumps(entry)


def test_a_broker_name_with_a_phone_is_cleaned(db):
    with closing(sqlite3.connect(db)) as conn:
        conn.execute("UPDATE brokers SET display_name=? WHERE user_id=?", ("Linh 0901234567 zalo", A))
        conn.commit()
    add(db, "l1", A)
    name = ps.public_stock(db)[0]["broker"]["name"]
    assert "0901" not in name and "zalo" not in name.lower() and name.startswith("Linh")


def test_photo_refs_are_public_ids_not_telegram_ids(db):
    add(db, "l1", A, photos=3)
    photos = ps.public_stock(db)[0]["photos"]
    assert [p["ref"] for p in photos] == ["pl1_0", "pl1_1", "pl1_2"]
    assert all(set(p) == {"ref", "web_url"} for p in photos)
