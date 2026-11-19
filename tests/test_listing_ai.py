import pytest

from ai import listing_ai


@pytest.fixture(autouse=True)
def _learned_street_tables_all_loaded(monkeypatch):
    """TESTCLEAN: listing_ai keeps three lazy module tables (districts, wards, counts) loaded together by
    _load_learned_streets().  Tests here that set only _LEARNED_STREET_DISTRICTS made the loader return early and
    left the other two None, so they were red alone (AttributeError at listing_ai.py:291) and green only after a
    test that had loaded them.  Start every test from a fresh full load; a test's own monkeypatch still wins."""
    for name in ("_LEARNED_STREET_DISTRICTS", "_LEARNED_STREET_WARDS", "_STREET_DISTRICT_COUNTS"):
        monkeypatch.setattr(listing_ai, name, None)
    listing_ai._load_learned_streets()


def test_ai_fields_are_limited_to_round_two_fields(monkeypatch):
    text = "Cho thuê 1PN Sơn Trà, giá 10tr, đường Võ Nguyên Giáp"
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {"area_m2": 42, "furnishing": "full", "district": "Sơn Trà"},
        "missing": [], "confidence": {},
    })
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {
        "area_m2": 99, "furnishing": "none", "district": None,
    })
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    # listing_ai.py:_AI_FIELDS keeps area_m2/furnishing under the rule parser.
    assert result["fields"]["area_m2"] == 42
    assert result["fields"]["furnishing"] == "full"
    # Vòng 4: AI district null is removed unless a verified catalog street supplies it.
    assert "district" not in result["fields"]


def test_invalid_ai_values_are_ignored(monkeypatch):
    text = "Cho thuê phòng Sơn Trà, 5tr/tháng"
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {"price_vnd": 5_000_000}, "missing": [], "confidence": {},
    })
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {
        "price_vnd": -1, "district": "Quận Không Có",
    })
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    # listing_ai.py:_valid requires a positive price and a catalog district.
    assert result["fields"]["price_vnd"] == 5_000_000
    assert "district" not in result["fields"]


def test_verified_ai_street_replaces_rule_street_and_canonicalizes_alias(monkeypatch):
    text = "Cho thuê phòng đường 2/9, Hải Châu"
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {"street": "Đường 2"}, "missing": [], "confidence": {},
    })
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {
        "street": "2/9", "district": "Hải Châu",
    })
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    # locations.py:street_by_norm supplies the canonical public street label.
    assert result["fields"]["street"] == "2 Tháng 9"


def test_unverified_ai_street_is_removed_instead_of_falling_back(monkeypatch):
    text = "Cho thuê phòng đường Lê Phụ Trần, Sơn Trà"
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {"street": "Lê Phụ Trần"}, "missing": [], "confidence": {},
    })
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {
        "street": "Ngô Quyền", "district": "Sơn Trà",
    })
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    # Vòng 3 brief: invalid AI street is dropped, not replaced by rule street.
    assert "street" not in result["fields"]


def test_ai_street_fills_missing_district_from_single_catalog_district(monkeypatch):
    # GEOSEG 15/11: Nguyễn Văn Linh lies in Hải Châu AND Thanh Khê (street segment table), so it no longer
    # fills a district; the test keeps its intent with Lê Đình Dương (one district, Hải Châu).
    text = "Cho thuê phòng đường Lê Đình Dương, 10tr/tháng"
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {}, "missing": [], "confidence": {},
    })
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {
        "street": "Lê Đình Dương",
    })
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    # locations.py:street_districts contains Lê Đình Dương only for Hải Châu.
    assert result["fields"]["district"] == "Hải Châu"
    # listing_ai.py:district fill is deliberately lower confidence than AI fields.
    assert result["confidence"]["district"] == "low"


def test_ai_street_does_not_fill_ambiguous_catalog_district(monkeypatch):
    text = "Cho thuê phòng đường Nguyễn Công Trứ, 10tr/tháng"
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {}, "missing": [], "confidence": {},
    })
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {
        "street": "Nguyễn Công Trứ",
    })
    monkeypatch.setattr(listing_ai, "_LEARNED_STREET_DISTRICTS", {})
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    # locations.py omits streets belonging to multiple legacy districts.
    assert "district" not in result["fields"]


def test_existing_district_is_not_overwritten_by_street_fill(monkeypatch):
    text = "Cho thuê phòng đường Nguyễn Văn Linh, Sơn Trà, 10tr/tháng"
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {"district": "Sơn Trà"}, "missing": [], "confidence": {},
    })
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {
        "street": "Nguyễn Văn Linh",
        "district": "Sơn Trà",
    })
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    # listing_ai.py only fills when fields has no district; existing rule output wins.
    assert result["fields"]["district"] == "Sơn Trà"


def test_no_ai_result_is_identical_to_rule_parser(monkeypatch):
    text = "Cho thuê phòng đường Nguyễn Văn Linh, Sơn Trà, 10tr/tháng"
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: None)
    listing_ai._CACHE.clear()
    expected = listing_ai.parser.parse_listing(text)
    result = listing_ai.read_listing(text)
    # listing_ai.py returns rule_result before any AI merge when the model is unavailable.
    assert result == expected


def test_learned_street_fills_after_old_catalog(monkeypatch):
    text = "Cho thue phong duong Pham Quang Anh, 10tr/thang"
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {}, "missing": [], "confidence": {},
    })
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {
        "street": "Pham Quang Anh",
    })
    monkeypatch.setattr(listing_ai, "_LEARNED_STREET_DISTRICTS", {
        "pham quang anh": {"district": "Sơn Trà", "count": 4, "ratio": 1.0},
    })
    # Other learned tables must be set too, else _load_learned_streets() sees the districts set and returns early,
    # leaving them None when this test runs alone (order-dependent otherwise).
    monkeypatch.setattr(listing_ai, "_LEARNED_STREET_WARDS", {})
    monkeypatch.setattr(listing_ai, "_STREET_DISTRICT_COUNTS", {})
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    # listing_ai.py: learned lookup is the second source after locations.street_districts.
    assert result["fields"]["district"] == "Sơn Trà"
    assert result["confidence"]["district"] == "low"


def test_old_ward_name_fills_district_when_ai_returns_area(monkeypatch):
    text = "Cho thue phong tai khu An Hai, 10tr/thang"
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {}, "missing": [], "confidence": {},
    })
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {
        "street": "An Hai",
    })
    monkeypatch.setattr(listing_ai, "_LEARNED_STREET_DISTRICTS", {})
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    # locations.py:unit_map old_units maps An Hai Bac/Dong/Tay uniquely to Son Tra.
    assert result["fields"]["district"] == "Sơn Trà"


def test_new_ward_fills_legacy_district(monkeypatch):
    text = "Cho thue phong tai phuong An Hai, 10tr/thang"
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {"ward": "An Hải"}, "missing": [], "confidence": {"ward": "high"},
    })
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {})
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    # locations.py:unit_map maps new ward An Hải to one old district, Sơn Trà.
    assert result["fields"]["district"] == "Sơn Trà"
    assert result["confidence"]["district"] == "low"


def test_learned_street_fills_new_ward(monkeypatch):
    text = "Cho thue phong duong Pham Quang Anh, 10tr/thang"
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {}, "missing": [], "confidence": {},
    })
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {"street": "Pham Quang Anh"})
    monkeypatch.setattr(listing_ai, "_LEARNED_STREET_DISTRICTS", {})
    monkeypatch.setattr(listing_ai, "_LEARNED_STREET_WARDS", {
        "pham quang anh": {"ward": "An Hải", "count": 5, "ratio": 1.0},
    })
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    # data/street_ward_learned.json stores the street_geo-derived current ward.
    assert result["fields"]["ward"] == "An Hải"
    assert result["confidence"]["ward"] == "low"


def test_derived_district_is_dropped_when_it_conflicts_with_existing_ward(monkeypatch):
    text = "Cho thue phong duong Pham Quang Anh, 10tr/thang"
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {"ward": "An Hải"}, "missing": [], "confidence": {"ward": "high"},
    })
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {"street": "Pham Quang Anh"})
    monkeypatch.setattr(listing_ai, "_street_district", lambda street: "Ngũ Hành Sơn")
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    # Vòng 3 consistency rule: the conflicting value was filled at low confidence.
    assert "district" not in result["fields"]
    assert result["fields"]["ward"] == "An Hải"


def test_strong_street_table_replaces_ai_inferred_district(monkeypatch):
    # GEOSEG 15/11: Nguyen Van Linh now spans two districts (no district from the street); Le Dinh Duong
    # (one district, Hải Châu) keeps the intent of this test.
    text = "Cho thue phong duong Le Dinh Duong, 10tr/thang"
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {}, "missing": [], "confidence": {},
    })
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {
        "street": "Le Dinh Duong", "district": "Son Tra",
    })
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    # locations.py: street_districts is the coordinator-approved old street table.
    assert result["fields"]["district"] == "Hải Châu"
    assert result["confidence"]["district"] == "low"


def test_explicit_district_is_never_replaced_by_street_table(monkeypatch):
    text = "Cho thue phong duong Nguyen Van Linh, Son Tra, 10tr/thang"
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {}, "missing": [], "confidence": {},
    })
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {
        "street": "Nguyen Van Linh", "district": "Son Tra",
    })
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    # Vòng 4 brief: an explicitly written district is never overwritten.
    assert result["fields"]["district"] == "Sơn Trà"


def test_ai_district_not_in_post_is_dropped_before_weak_street_fill(monkeypatch):
    text = "Cho thue phong duong Pham Quang Anh, 10tr/thang"
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {}, "missing": [], "confidence": {},
    })
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {
        "street": "Pham Quang Anh", "district": "Ngũ Hành Sơn",
    })
    monkeypatch.setattr(listing_ai, "_LEARNED_STREET_DISTRICTS", {
        "pham quang anh": {"district": "Sơn Trà", "count": 4, "ratio": 1.0},
    })
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    # DISTFIX A: the post does not name the AI district; the learned street
    # evidence may then provide the fallback district.
    assert result["fields"]["district"] == "Sơn Trà"


def test_street_table_drops_numeric_only_keys():
    from scripts.build_street_district import _street_key

    # Vòng 4 brief: generated learned data must not contain numeric-only keys.
    assert _street_key("9") is None
