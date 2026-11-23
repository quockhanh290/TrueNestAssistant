"""Each gate of public_stock must be the thing that keeps its case out: break it in-process, the matching case shows."""
import pytest

from kho_public_harness import A, B, HASH, add, db  # noqa: F401

from db import listing_rules, public_stock as ps


def test_without_the_quality_gate_a_poor_listing_shows(db, monkeypatch):
    add(db, "poor", A, amenities=[], highlights=[], area_m2=None, floor_number=None, management_fee=None,
        balcony_direction=None, electricity_price=None, water_price=None, ward=None)
    assert ps.public_stock(db) == []
    monkeypatch.setattr(listing_rules, "listing_quality", lambda listing: 99)
    assert [e["id"] for e in ps.public_stock(db)] == ["poor"]


def test_without_the_required_fields_gate_an_incomplete_listing_shows(db, monkeypatch):
    add(db, "bad", A, furnishing=None)
    assert ps.public_stock(db) == []
    monkeypatch.setattr(listing_rules, "critical_missing_fields", lambda *a, **k: [])
    assert [e["id"] for e in ps.public_stock(db)] == ["bad"]


def test_without_the_card_gate_a_four_photo_home_shows(db, monkeypatch):
    """KHO-RULE spec 2.L line 226: the 5-photo bar is checked on the merged card (card_eligible), after grouping."""
    add(db, "four", A, photos=4)
    assert ps.public_stock(db) == []
    monkeypatch.setattr(ps, "card_eligible", lambda entry: True)
    assert [e["id"] for e in ps.public_stock(db)] == ["four"]


def test_without_the_scrub_a_phone_in_a_highlight_leaks(db, monkeypatch):
    add(db, "l1", A, highlights=["goi 0912 345 678"])
    assert "0912" not in str(ps.public_stock(db))
    monkeypatch.setattr(ps, "_clean", lambda value: value)
    assert "0912" in str(ps.public_stock(db))


def test_without_the_dedup_two_brokers_show_twice(db, monkeypatch):
    add(db, "x", A, hashes=[HASH[0], HASH[1]])
    add(db, "y", B, hashes=[HASH[0], HASH[1]], price_vnd=11_000_000)
    assert len(ps.public_stock(db)) == 1
    from db import unit_pick
    monkeypatch.setattr(unit_pick, "same_unit_groups", lambda ids, path=None: [[i] for i in ids])
    assert len(ps.public_stock(db)) == 2
