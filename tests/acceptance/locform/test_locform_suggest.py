"""LOCFORM acceptance, suggestion API (spec section 3): GET /api/location-suggest.

ACCEPTANCE FILE (rule R21): do not edit, rename, skip or xfail. Make them pass in product code.
"""
from urllib.parse import quote

import pytest

from lf_harness import Harness, fold


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def suggest(h, kind, q):
    return h.web("GET", f"/api/location-suggest?kind={kind}&q={quote(q)}")


def test_street_suggestions_are_found_without_accents(h):
    status, body = suggest(h, "street", "nguyen van linh")
    assert status == 200, (status, body)
    names = [it["name"] for it in body["items"]]
    assert "Nguyễn Văn Linh" in names, names


def test_at_most_five_items_even_for_a_wide_query(h):
    status, body = suggest(h, "street", "nguyen")
    assert status == 200, (status, body)
    assert 1 <= len(body["items"]) <= 5, body
    assert all(fold(it["name"]).find("nguyen") >= 0 for it in body["items"]), body


def test_house_number_prefix_is_kept_in_the_value(h):
    status, body = suggest(h, "street", "12 an duong vuong")
    assert status == 200, (status, body)
    items = body["items"]
    assert items and items[0]["name"] == "Đường An Dương Vương", items
    assert items[0]["value"] == "12 Đường An Dương Vương", items


def test_value_equals_name_without_a_prefix(h):
    status, body = suggest(h, "street", "an duong vuong")
    assert status == 200, (status, body)
    assert all(it["value"] == it["name"] for it in body["items"]) and body["items"], body


def test_building_suggestions_use_the_building_catalog(h):
    status, body = suggest(h, "building", "monarchy")
    assert status == 200, (status, body)
    assert "The Monarchy" in [it["name"] for it in body["items"]], body
    assert len(body["items"]) <= 5


@pytest.mark.parametrize("kind, q", [("street", "zzqqxx"), ("street", ""), ("street", "a"),
                                     ("building", "zzqqxx"), ("street", "12")])
def test_no_match_or_too_short_returns_an_empty_list(h, kind, q):
    status, body = suggest(h, kind, q)
    assert status == 200, (status, body)
    assert body == {"items": []}, body


def test_unknown_kind_is_a_field_error(h):
    status, body = suggest(h, "ward", "an hai")
    assert status == 400 and body.get("field") == "kind", (status, body)
