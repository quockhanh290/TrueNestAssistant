"""MKFIELDS 12/12: the bulletin card «Ghi thêm thông tin» must read the fields real listings store
(core/schema.py: min_lease_months, deposit_months), and its edit link must open those fields."""
import pytest

from db import listings as listings_db
from db.market import cards as market_cards
from db.market.listings import listing_inputs


def _row(lid, **extra):
    parsed = {"price_vnd": 8_000_000, "bedrooms": 1, "district": "Hải Châu", "property_type": "apartment"}
    parsed.update(extra)
    return {"id": lid, "parsed": parsed}


@pytest.fixture
def rows(monkeypatch):
    box = []
    monkeypatch.setattr(listings_db, "list_broker_listings", lambda *a, **k: list(box))
    return box


def _market(*topics):
    week = {("foreign_n", ""): {"n": 40}}
    for topic in topics:
        week[("foreign_topic_pct", topic)] = {"value": 60.0}
    return {"cells": {}, "week": week, "meta": {}}


def test_stored_lease_and_deposit_fields_count_as_filled(rows):
    rows.append(_row("L1", min_lease_months=6, deposit_months=2))
    fields = listing_inputs(1)[0]["fields"]
    assert fields["lease_term"] and fields["deposit"], fields


def test_zero_deposit_is_a_known_value_not_a_missing_one(rows):
    rows.append(_row("L1", min_lease_months=3, deposit_months=0))
    assert listing_inputs(1)[0]["fields"]["deposit"], "0 tháng cọc là đã ghi"


def test_a_listing_with_both_fields_gets_no_fields_card(rows):
    rows.append(_row("L1", min_lease_months=6, deposit_months=2, amenities=["wifi"]))
    out = market_cards.cards(listing_inputs(1), _market("lease_term", "deposit"))
    assert [c for c in out if c["kind"] == "fields"] == [], out


@pytest.mark.parametrize("topic,field", [("lease_term", "min_lease_months"), ("deposit", "deposit_months")])
def test_the_edit_link_opens_the_real_field(rows, topic, field):
    rows.append(_row("L1", amenities=["wifi"]))
    out = [c for c in market_cards.cards(listing_inputs(1), _market(topic)) if c["kind"] == "fields"]
    assert out and out[0]["target"] == f"/listings/L1/edit?field={field}", out
