"""GEOLITE item 1 (Khanh 10/11): the AI reader must not turn the street "Hóa Sơn N" into the old commune
Hòa Sơn (Hòa Vang) when the AI gives no district. Spec: .coord/geolite/spec.md section 1.

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here.
Real path (R7): listing_ai.read_listing, the reader the bot and the mini app both call; only the network
call listing_ai._call_model is stubbed (same seam as tests/acceptance/aifields/test_aifields.py:42).
Measured on main 33184bf (10/11): with the AI district empty, Hóa Sơn 1, 2, 4, 5 are stored as Hòa Vang;
the rule parser alone reads Hải Châu for all of them (street table, locations.street_table_area).
"""
import pytest

from ai import listing_ai

PHONE = "0905000301"
HOA_VANG = "Hòa Vang"


@pytest.fixture(autouse=True)
def clean_cache():
    listing_ai._CACHE.clear()
    yield
    listing_ai._CACHE.clear()


def read(monkeypatch, text, ai):
    monkeypatch.setattr(listing_ai, "_call_model", lambda _t, **_k: None if ai is None else dict(ai))
    return listing_ai.read_listing(text, 0)["fields"]


@pytest.mark.parametrize("n", [1, 2, 4, 5])
@pytest.mark.parametrize("empty", [None, ""])
def test_gl1_numbered_hoa_son_street_is_not_hoa_vang(monkeypatch, n, empty):
    # blocks: listing_ai._legacy_unit_district reading the street name "hoa son N" as the unit Hòa Sơn
    # (listing_ai.py:269-302, fill step listing_ai.py:526-527) when the AI district is empty.
    f = read(monkeypatch, f"Cho thuê nhà 12 Hóa Sơn {n}, 2PN, 7 triệu/tháng. LH {PHONE}",
             {"street": f"Hóa Sơn {n}", "district": empty})
    assert f.get("district") != HOA_VANG, f
    # the street stays; the district is either empty (asked again, item 2) or the street-table district
    assert f.get("district") in (None, "Hải Châu"), f
    assert "Hóa Sơn" in (f.get("street") or ""), f


def test_gl1_ai_path_agrees_with_rule_parser_for_hoa_son_5(monkeypatch):
    # blocks: a fix that only empties one path; AI-on and AI-off must not disagree on Hòa Vang.
    text = f"Cho thuê nhà 12 Hóa Sơn 5, 2PN, 7 triệu/tháng. LH {PHONE}"
    off = read(monkeypatch, text, None)
    listing_ai._CACHE.clear()
    on = read(monkeypatch, text, {"street": "Hóa Sơn 5", "district": None})
    assert off.get("district") == "Hải Châu", off          # must-stay (green on main)
    assert on.get("district") in (None, off.get("district")), (on, off)


def test_gl1_written_commune_hoa_son_stays_hoa_vang(monkeypatch):
    # must-stay probe (R17), green on main: a post that WRITES the commune keeps Hòa Vang.
    # blocks: a fix that drops every "hoa son" unit reading instead of only the numbered street.
    f = read(monkeypatch, f"Cho thuê nhà xã Hòa Sơn, Hòa Vang, 2PN 5 triệu. LH {PHONE}",
             {"street": None, "district": None})
    assert f.get("district") == HOA_VANG, f


def test_gl1_commune_named_without_number_still_read(monkeypatch):
    # must-stay probe (R17), green on main: "thôn ..., Hòa Sơn" (no street number) is still the commune.
    # blocks: a fix keyed on the words "hoa son" instead of "hoa son <number>".
    f = read(monkeypatch, f"Cho thuê nhà cấp 4 thôn Phú Thượng, Hòa Sơn, 2PN 4 triệu. LH {PHONE}",
             {"street": None, "district": None})
    assert f.get("district") == HOA_VANG, f


def test_gl1_written_district_beats_street(monkeypatch):
    # must-stay probe, green on main: a district written in the post wins over the street reading.
    f = read(monkeypatch, f"Cho thuê nhà kiệt 12 Hóa Sơn 5 Ngũ Hành Sơn 2PN 7tr. LH {PHONE}",
             {"street": "Hóa Sơn 5", "district": None})
    assert f.get("district") == "Ngũ Hành Sơn", f
