"""Shared matching coverage for legacy and current excluded area names."""

import locations
import config
import db
import pytest
import importlib.util
from pathlib import Path
from db import matching
from db.validate import FieldError
from parity_helpers import web_call

_HARNESS_PATH = Path(__file__).parent / "acceptance" / "r2web" / "r2w_harness.py"
_HARNESS_SPEC = importlib.util.spec_from_file_location("r2w_harness", _HARNESS_PATH)
_HARNESS = importlib.util.module_from_spec(_HARNESS_SPEC)
_HARNESS_SPEC.loader.exec_module(_HARNESS)
Harness, render_page = _HARNESS.Harness, _HARNESS.render_page


DISTRICT = "S\u01a1n Tr\u00e0"
OLD_WARD = "M\u00e2n Th\u00e1i"
NEW_WARD = "An H\u1ea3i"
OTHER_WARD = "An H\u1ea3i B\u1eafc"


def _listing(ward=OLD_WARD, district=DISTRICT):
    return {"parsed": {"district": district, "ward": ward,
                        "bedrooms": 2, "price_vnd": 10_000_000,
                        "property_type": "apartment"}}


def _client(excluded, district=DISTRICT):
    return {"bedrooms": 2, "property_type": "apartment",
            "budget_max": 15_000_000, "district": district,
            "excluded_areas": excluded}


def _assert_cases():
    # locations.area_levels maps both historical and current ward inputs to
    # the same stored ward; db/matching.py:216-241 compares those levels.
    canonical_listing = _listing("S\u01a1n Tr\u00e0")
    assert not matching._passes_hard(canonical_listing, _client([OLD_WARD]))
    assert not matching._passes_hard(canonical_listing, _client([DISTRICT]))
    new_ward_listing = _listing(OTHER_WARD)
    assert not matching._passes_hard(new_ward_listing, _client([NEW_WARD]))
    assert matching._passes_hard(_listing(OLD_WARD), _client([NEW_WARD]))
    assert matching._passes_hard(_listing(), _client(["H\u00f2a Vang"]))
    assert matching._passes_hard(_listing("M\u1ef9 An", district="M\u1ef9 An"),
                                 _client([{"ward": "Ch\u1ee3 C\u1ed5"}], district=""))


def test_excluded_area_names_are_normalised_like_listing_areas():
    _assert_cases()


def test_closed_client_propose_route_returns_empty_for_both_statuses(tmp_path, monkeypatch):
    for status in ("cancelled", "rented"):
        h = Harness(monkeypatch, tmp_path)
        rid, cid = h.request(bedrooms=2)
        db.update_client(cid, status=status)
        code, body = web_call("GET", f"/api/propose/{rid}", None, 7302)
        assert code == 200, body  # webapp/api.py:822 get_propose returns the route payload.
        assert body["listings"] == [], body  # db/matching.py:393 _empty defines empty items.


def test_propose_page_labels_studio_choice_as_studio(tmp_path):
    payload = {"request": {"requirements": {
        "accepted_bedrooms": ["studio", 1], "budget_max": 15_000_000}},
        "listings": []}
    page = render_page(tmp_path, "/xbroker/:id", {"id": "mr:test"},
                       {"propose": payload})
    assert not page.get("error"), page.get("error")
    html = page["html"]
    assert "Studio" in html and "1PN" in html  # pages-more.js:15 bedLabel is the display mapping.
    assert "studioPN" not in html


def test_dict_exclusion_uses_catalog_validation(tmp_path, monkeypatch):
    path = str(tmp_path / "clients.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    with pytest.raises(FieldError):
        db.create_client(7301, requirements={"excluded_areas": [{"ward": "Ch\u1ee3 C\u1ed5"}]})


def test_summary_uses_readable_dict_exclusion_name(tmp_path, monkeypatch):
    path = str(tmp_path / "summary.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(7301, "u", "User")
    cid = db.create_client(7301, requirements={"excluded_areas": [{"ward": "M\u00e2n Th\u00e1i"}]})
    rid = db.create_match_request(7301, cid, "x")
    from db.match import request_summary_line, get_match_request
    line = request_summary_line(get_match_request(rid))
    assert "M\u00e2n Th\u00e1i" in line  # db/match.py:54 request_summary_line uses the catalog label.
    assert "{'ward'" not in line
