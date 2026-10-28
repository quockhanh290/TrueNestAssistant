import listing_ai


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
