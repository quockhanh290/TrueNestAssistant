"""STREETGATE (29/11): the rule reader may take the district of a street from the learned street table, behind the
flag RULE_LEARNED_STREETS (default ON since 29/11 after Khanh approval; =0 turns it off).  Measured numbers: .coord/streetgate-2026-11-29/."""
import pytest

from geo import locations as L
from intake import parser

# 1-bedroom post that writes a street and no district (shape of RID #54 in scripts/e2e/fixtures/rid_texts.json)
POST = ("BRAND NEW 1-BEDROOM APARTMENT - LUU HUU PHUOC, DA NANG\n"
        "Location: Luu Huu Phuoc Street, Da Nang\n1 separate bedroom\nFully furnished\n"
        "Rent: 12,000,000 VND/month\nZalo: 0900000555\n")


def _fields(text=POST):
    return parser._parse_listing_uncached(text, 1)["fields"]    # parse_listing's cache is off in tests; skip it anyway


def _table(monkeypatch, entries):
    monkeypatch.setattr(L, "_learned_table", lambda city=None: entries)


def test_flag_is_on_by_default_and_zero_turns_it_off(monkeypatch):
    monkeypatch.delenv("RULE_LEARNED_STREETS", raising=False)
    assert L.learned_streets_enabled() is True
    assert _fields().get("district") == "Sơn Trà"
    monkeypatch.setenv("RULE_LEARNED_STREETS", "0")
    assert L.learned_streets_enabled() is False
    assert "district" not in _fields()


def test_flag_on_fills_district_of_the_street(monkeypatch):
    monkeypatch.setenv("RULE_LEARNED_STREETS", "1")
    got = _fields()
    assert got.get("street", "").endswith("Lưu Hữu Phước")
    assert got.get("district") == "Sơn Trà"


def test_written_district_is_never_replaced(monkeypatch):
    monkeypatch.setenv("RULE_LEARNED_STREETS", "1")
    got = _fields(POST + "Quận Hải Châu\n")
    assert got.get("district") == "Hải Châu"


def test_cache_key_follows_the_flag(monkeypatch):
    parser.enable_parse_cache(True)
    try:
        monkeypatch.setenv("RULE_LEARNED_STREETS", "0")
        off = parser.parse_listing(POST, 1)["fields"].get("district")
        monkeypatch.delenv("RULE_LEARNED_STREETS", raising=False)
        on = parser.parse_listing(POST, 1)["fields"].get("district")
    finally:
        parser.enable_parse_cache(False)
    assert (off, on) == (None, "Sơn Trà")


def test_street_alone_answers(monkeypatch):
    assert L.learned_street_district("Đường Vũ Đình Liên") == "Cẩm Lệ"     # learned 14/14, one OSM district


def test_unknown_street_answers_none():
    assert L.learned_street_district("Đường Không Có Thật Đâu") is None
    assert L.learned_street_district("") is None


def test_conflicting_street_answers_none(monkeypatch):
    _table(monkeypatch, {"x y z": {"district": "Sơn Trà", "count": 9, "ratio": 1.0}})
    assert L.learned_street_district("x y z") == "Sơn Trà"
    monkeypatch.setattr(L, "_street_evidence", lambda city=None: ({}, {"x y z": 1}, {}))
    assert L.learned_street_district("x y z") is None


def test_thin_or_mixed_evidence_answers_none(monkeypatch):
    _table(monkeypatch, {"x y z": {"district": "Sơn Trà", "count": 2, "ratio": 1.0},
                         "a b c": {"district": "Sơn Trà", "count": 9, "ratio": 0.8}})
    assert L.learned_street_district("x y z") is None
    assert L.learned_street_district("a b c") is None


def test_segment_table_disagreement_or_ambiguity_answers_none(monkeypatch):
    _table(monkeypatch, {"x y z": {"district": "Sơn Trà", "count": 9, "ratio": 1.0}})
    monkeypatch.setattr(L, "street_segment_area", lambda key, text="", city=None:
                        {"district": "Hải Châu", "status": "single", "districts": ["Hải Châu"]})
    assert L.learned_street_district("x y z") is None
    monkeypatch.setattr(L, "street_segment_area", lambda key, text="", city=None:
                        {"district": None, "status": "ambiguous", "districts": ["Hải Châu", "Sơn Trà"]})
    assert L.learned_street_district("x y z") is None


def test_ward_that_cannot_lie_in_the_district_answers_none(monkeypatch):
    _table(monkeypatch, {"x y z": {"district": "Sơn Trà", "count": 9, "ratio": 1.0}})
    monkeypatch.setattr(L, "street_segment_area", lambda key, text="", city=None: None)
    monkeypatch.setattr(L, "old_districts_for_ward", lambda ward: ("Hải Châu",))
    assert L.learned_street_district("x y z", ward="An Hải") is None
    monkeypatch.setattr(L, "old_districts_for_ward", lambda ward: ("Sơn Trà", "Hải Châu"))
    assert L.learned_street_district("x y z", ward="An Hải") == "Sơn Trà"


def test_generic_numbered_name_answers_none(monkeypatch):
    _table(monkeypatch, {"so 5": {"district": "Sơn Trà", "count": 9, "ratio": 1.0}})
    assert L.learned_street_district("Đường số 5") is None


def test_street_on_several_districts_answers_none_even_when_one_dominates(monkeypatch):
    # RID post 1499517709906158: Doan Khue lies in Hai Chau and Ngu Hanh Son (learned says Ngu Hanh Son 80/81)
    _table(monkeypatch, {"x y z": {"district": "Ngũ Hành Sơn", "count": 81, "ratio": 0.9877}})
    monkeypatch.setattr(L, "street_segment_area", lambda key, text="", city=None:
                        {"district": "Ngũ Hành Sơn", "status": "dominant", "districts": ["Hải Châu", "Ngũ Hành Sơn"]})
    assert L.learned_street_district("x y z") is None
