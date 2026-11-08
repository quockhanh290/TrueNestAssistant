"""LOCFORM acceptance, server rules (spec .coord/locform/spec.md section 2), through real HTTP.

ACCEPTANCE FILE (rule R21): do not edit, rename, skip or xfail. Make them pass in product code.
Owner decision 08/11 (Khanh): ward = choice filtered by district, street/building = catalog name
when it matches, typed text kept otherwise, alley = Mặt tiền / Hẻm ô tô / Hẻm xe máy; the server
holds the rule.
"""
import pytest

from lf_harness import Harness, fold


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


# ------------------------------------------------------------------ ward (2.4, 2.5)
def test_ward_outside_the_district_is_refused_with_a_vietnamese_error(h):
    lid = h.listing(district="Sơn Trà", ward="An Hải")
    status, body = h.web_put(lid, {"ward": "Hòa Cường"})   # Hòa Cường belongs to Hải Châu
    assert status == 400, (status, body)
    assert body.get("field") == "ward" and body.get("reason") == "ward_not_in_district", body
    assert "khong thuoc quan" in fold(body.get("error_vi")), body
    assert h.parsed(lid).get("ward") == "An Hải", "the listing must not change"


def test_ward_is_checked_against_the_final_pair_whatever_the_key_order(h):
    lid = h.listing(district="Sơn Trà", ward="An Hải")
    status, body = h.web_put(lid, {"ward": "Hòa Cường", "district": "Hải Châu"})
    assert status == 200, (status, body)
    p = h.parsed(lid)
    assert (p.get("district"), p.get("ward")) == ("Hải Châu", "Hòa Cường"), p


def test_ward_without_accents_is_stored_with_the_catalog_name(h):
    lid = h.listing(district="Sơn Trà")
    status, body = h.web_put(lid, {"ward": "an hai"})
    assert status == 200, (status, body)
    assert h.parsed(lid).get("ward") == "An Hải"


def test_changing_district_clears_a_ward_of_the_old_district(h):
    lid = h.listing(district="Sơn Trà", ward="An Hải")
    status, body = h.web_put(lid, {"district": "Hải Châu"})
    assert status == 200, (status, body)
    p = h.parsed(lid)
    assert p.get("district") == "Hải Châu" and not p.get("ward"), p
    assert not p.get("ward_written"), p


def test_changing_district_keeps_a_ward_that_still_belongs(h):
    lid = h.listing(district="Liên Chiểu", ward="Hòa Khánh")   # Hòa Khánh: Liên Chiểu + Hòa Vang
    status, body = h.web_put(lid, {"district": "Hòa Vang"})
    assert status == 200, (status, body)
    p = h.parsed(lid)
    assert (p.get("district"), p.get("ward")) == ("Hòa Vang", "Hòa Khánh"), p


# ------------------------------------------------------------------ street (2.1)
@pytest.mark.parametrize("typed, stored", [
    ("an duong vuong", "Đường An Dương Vương"),
    ("  AN DUONG VUONG ", "Đường An Dương Vương"),
    ("12 an duong vuong", "12 Đường An Dương Vương"),
    ("Kiệt 45 an duong vuong", "Kiệt 45 Đường An Dương Vương"),
    ("k391 nguyen van linh", "K391 Nguyễn Văn Linh"),
])
def test_street_matching_the_catalog_is_stored_with_the_catalog_name(h, typed, stored):
    lid = h.listing(district="Sơn Trà")
    status, body = h.web_put(lid, {"street": typed})
    assert status == 200, (status, body)
    assert h.parsed(lid).get("street") == stored


def test_street_not_in_the_catalog_is_stored_as_typed_and_flagged(h):
    lid = h.listing(district="Sơn Trà")
    status, body = h.web_put(lid, {"street": "  Kiệt Lạ Hoắc 99  "})
    assert status == 200, (status, body)
    assert h.parsed(lid).get("street") == "Kiệt Lạ Hoắc 99"
    d = h.detail(lid)
    assert d.get("location_catalog", {}).get("street") is False, d.get("location_catalog")


def test_street_in_the_catalog_is_flagged_true(h):
    lid = h.listing(district="Sơn Trà")
    h.web_put(lid, {"street": "12 an duong vuong"})
    assert h.detail(lid).get("location_catalog", {}).get("street") is True


# ------------------------------------------------------------------ building (2.2)
@pytest.mark.parametrize("typed, stored", [
    ("the monarchy", "The Monarchy"),
    ("golden bay", "Danang Golden Bay"),            # alias of a catalog entry
    ("Toà Nhà Chưa Ai Biết", "Toà Nhà Chưa Ai Biết"),
])
def test_building_is_stored_with_the_catalog_name_or_as_typed(h, typed, stored):
    lid = h.listing(district="Sơn Trà")
    status, body = h.web_put(lid, {"building_name": "  " + typed + " "})
    assert status == 200, (status, body)
    assert h.parsed(lid).get("building_name") == stored
    in_catalog = stored != typed   # the first two are catalog entries, the third is not
    assert h.detail(lid).get("location_catalog", {}).get("building_name") is in_catalog


# ------------------------------------------------------------------ alley (2.6)
def test_alley_codes_are_served_with_the_listing_codes(h):
    codes = h.listing_codes().get("alley_info") or {}
    assert set(codes) == {"frontage", "car_alley", "moto_alley"}, codes
    assert [codes[c]["vi"] for c in ("frontage", "car_alley", "moto_alley")] == \
        ["Mặt tiền", "Hẻm ô tô", "Hẻm xe máy"]


@pytest.mark.parametrize("sent, stored", [
    ("car_alley", "car_alley"), ("FRONTAGE", "frontage"),
    ("Hẻm ô tô", "car_alley"), ("hem xe may", "moto_alley"), ("Mặt tiền", "frontage"),
])
def test_alley_value_is_stored_as_a_code(h, sent, stored):
    lid = h.listing(property_type="house")
    status, body = h.web_put(lid, {"alley_info": sent})
    assert status == 200, (status, body)
    assert h.parsed(lid).get("alley_info") == stored
    assert h.detail(lid).get("alley_label") == {"car_alley": "Hẻm ô tô", "frontage": "Mặt tiền",
                                                "moto_alley": "Hẻm xe máy"}[stored]


def test_old_free_text_alley_survives_an_unrelated_save_and_still_shows(h):
    lid = h.listing(property_type="house", alley_info="Hẻm 3m")
    status, body = h.web_put(lid, {"price_vnd": 13_000_000, "street": "an duong vuong"})
    assert status == 200, (status, body)
    assert h.parsed(lid).get("alley_info") == "Hẻm 3m"
    d = h.detail(lid)
    assert d.get("alley_info") == "Hẻm 3m" and d.get("alley_label") == "Hẻm 3m", d


def test_free_text_alley_is_still_accepted_and_kept_trimmed(h):
    lid = h.listing(property_type="house")
    status, body = h.web_put(lid, {"alley_info": " Kiệt 2m5 "})
    assert status == 200, (status, body)
    assert h.parsed(lid).get("alley_info") == "Kiệt 2m5"
