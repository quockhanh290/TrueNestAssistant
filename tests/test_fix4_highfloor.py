"""FIX4-2 (Khanh 30/11): "tầng cao" / "high floor" in a client's need.
Reader and ranking already exist (db/request_fields.py, REQFIELDS 29/11, tests/test_reqfields_29_11.py); this file pins
what 30/11 adds: a house / villa ignores the floor wants, and the request summary shows them."""
import time

import pytest

import db.matching as matching
from broker_clients.client_request import parse_client_request
from db import client_rules

BROKER = 9931


def listing(i, **parsed_extra):
    parsed = {"price_vnd": 12_000_000, "bedrooms": 2, "district": "Sơn Trà", "property_type": "apartment"}
    parsed.update(parsed_extra)
    return {"id": f"l{i}", "broker_id": BROKER, "status": "submitted", "created_at": time.time(),
            "confirmed_at": time.time(), "photo_file_ids": ["p1"], "parsed": parsed}


def client(text):
    return {"id": "c1", "broker_id": BROKER, "status": "new", "budget_min": None, "budget_max": 20_000_000,
            "bedrooms": 2, "district": "Sơn Trà", "ward": None, "property_type": None,
            "accepted_bedrooms": [], "accepted_areas": [], "excluded_areas": [], "pets": None,
            "requirements_raw": text}


def ranked(rows, text, monkeypatch):
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    result = matching._rank(rows, client(text), 30, False)
    return [item["listing"]["id"] for item in result["items"]]


@pytest.mark.parametrize("text", ["2PN Sơn Trà tầng cao", "2 bedroom Son Tra high floor", "2BR Son Tra on a high floor"])
def test_parser_reads_high_floor_in_vi_and_en(text):
    assert parse_client_request(text)["high_floor"] is True


@pytest.mark.parametrize("text", ["2PN Sơn Trà không cần tầng cao", "2BR Son Tra no need for a high floor"])
def test_parser_stays_empty_when_negated(text):
    assert "high_floor" not in parse_client_request(text)


def test_high_floor_ranks_first_and_keeps_a_listing_without_floor_data(monkeypatch):
    rows = [listing(1), listing(2, floor_number=15), listing(3, floor_number=5)]
    order = ranked(rows, "2PN Sơn Trà tầng cao", monkeypatch)
    assert order[0] == "l2" and set(order) == {"l1", "l2", "l3"}       # l1 has no floor: kept, not first


def test_a_house_ignores_the_high_floor_want(monkeypatch):
    # a house row may carry floor_number 1 (ground floor) or a storey count; it is neither dropped nor ranked by it
    rows = [listing(1, property_type="house", floor_number=1), listing(2, property_type="villa", floor_number=1),
            listing(3, floor_number=15)]
    order = ranked(rows, "2PN Sơn Trà tầng cao", monkeypatch)
    assert set(order) == {"l1", "l2", "l3"}


def test_a_house_ignores_min_floor_too(monkeypatch):
    rows = [listing(1, property_type="house", floor_number=1), listing(2, floor_number=1), listing(3, floor_number=9)]
    order = ranked(rows, "2PN Sơn Trà từ tầng 5 trở lên", monkeypatch)
    assert set(order) == {"l1", "l3"}              # the apartment on floor 1 is dropped, the house stays


def test_request_summary_shows_the_floor_wants_in_both_languages():
    # db/client_rules.py client_wants_labels: the one function the bot message and the web client page read
    row = client("2PN Sơn Trà tầng cao")
    assert "Tầng cao" in client_rules.client_wants_labels(row)
    assert "High floor" in client_rules.client_wants_labels(row, "en")
    row = client("2PN Sơn Trà từ tầng 5 trở lên")
    assert "Từ tầng 5 trở lên" in client_rules.client_wants_labels(row)
    assert "Floor 5 or higher" in client_rules.client_wants_labels(row, "en")


def test_request_summary_has_no_floor_label_without_the_want():
    labels = client_rules.client_wants_labels(client("2PN Sơn Trà không cần tầng cao"))
    assert not [x for x in labels if "ầng" in x or "loor" in x]
    assert client_rules.client_wants_labels(client("2PN Sơn Trà")) == []
