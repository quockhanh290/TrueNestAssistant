"""PARSEVILLA (Khanh 28/11): a villa post keeps land area and floor area as two fields, and a named
residential area (khu: Euro Village, FPT City, Nam Việt Á...) fills district/ward only when the post wrote
none. Posts are real RID villa posts (rule of 11/11), phone numbers masked."""
import json
from pathlib import Path

import pytest

from ai import listing_ai
from core import schema as master_schema
from db import validate
from db.listings import _check_parsed_value
from intake import parser
from listings.feat_listings import listing_area_text

POSTS = {p["case"]: p["text"] for p in json.loads(
    (Path(__file__).parent / "fixtures" / "parsevilla_rid_villas.json").read_text(encoding="utf-8"))["posts"]}


def _fields(text):
    return parser.parse_listing(text)["fields"]


def test_fixture_holds_every_case():
    assert set(POSTS) == {"both_en", "both_vi_nam_viet_a", "land_only", "euro_village",
                          "euro_village_2_not_in_table", "written_district_two_areas",
                          "euro_village_written_son_tra"}


def test_english_villa_keeps_land_and_usable_area_apart():
    # "Land area: 230m² / Usable area: 200m²"
    f = _fields(POSTS["both_en"])
    assert f["property_type"] == "villa"
    assert (f["land_area_m2"], f["floor_area_m2"]) == (230, 200)
    assert f["area_m2"] == 200          # the area every other screen uses stays as before


def test_vietnamese_villa_keeps_land_and_floor_area_and_fills_district_from_nam_viet_a():
    # "Diện tích đất: 250m² | DT sàn: 388m²", "– NAM VIỆT Á", no district word in the post
    f = _fields(POSTS["both_vi_nam_viet_a"])
    assert (f["land_area_m2"], f["floor_area_m2"]) == (250, 388)
    assert f["area_landmark"] == "nam_viet_a"
    assert (f["district"], f["ward"]) == ("Ngũ Hành Sơn", "Ngũ Hành Sơn")


def test_villa_with_only_one_labelled_area_keeps_one_field_and_card_shows_area_as_before():
    # "Diện tích đất: 800 m² (Diện tích xây dựng: 150 m²)": land only, building footprint is not floor area
    f = _fields(POSTS["land_only"])
    assert f["land_area_m2"] == 800
    assert "floor_area_m2" not in f
    assert listing_area_text(f) == f"{float(f['area_m2']):g}m²"


def test_euro_village_fills_son_tra_an_hai():
    f = _fields(POSTS["euro_village"])
    assert f["area_landmark"] == "euro_village"
    assert (f["district"], f["ward"]) == ("Sơn Trà", "An Hải")


def test_khu_not_in_table_gives_no_district():
    # "gần Euro Village 2": Euro Village 2 lies in Hòa Xuân (Cẩm Lệ), not in the table; must not borrow
    # Euro Village's An Hải
    f = _fields(POSTS["euro_village_2_not_in_table"])
    assert "area_landmark" not in f
    assert "district" not in f and "ward" not in f


def test_written_district_is_kept_and_two_khu_in_two_districts_give_no_guess():
    # "Khu Euro Village – đường Đặng Phúc Thông, Ngũ Hành Sơn", also "gần khu An Thượng"
    f = _fields(POSTS["written_district_two_areas"])
    assert f["district"] == "Ngũ Hành Sơn"
    assert "area_landmark" not in f


def test_written_district_matching_the_khu_stays():
    f = _fields(POSTS["euro_village_written_son_tra"])
    assert f["district"] == "Sơn Trà"
    assert f["area_landmark"] == "euro_village"


@pytest.mark.parametrize("text, expected", [
    ("Cho thuê villa Euro Village 1, 4PN", "euro_village"),
    ("Villa FPT City Đà Nẵng 3PN", "fpt_city"),
    ("Biệt thự gần Euro Village 2, 3PN", None),
    ("Nhà gần sông Hàn", None),                     # spans two districts: never answers
    ("Phú Mỹ An villa 4PN", None),                  # khu not in the table
])
def test_area_landmark_table(text, expected):
    got = parser.area_landmark(text)
    assert (got or {}).get("code") == expected


def test_card_text_shows_both_numbers_only_when_both_exist():
    assert listing_area_text({"area_m2": 200, "land_area_m2": 230, "floor_area_m2": 200}) == "Đất 230 m² · Sàn 200 m²"
    assert listing_area_text({"area_m2": 150, "land_area_m2": 800}) == "150m²"
    assert listing_area_text({}) == ""


def test_new_fields_pass_schema_and_validation():
    parsed = master_schema.normalize_parsed({"land_area_m2": 2500, "floor_area_m2": 388, "area_m2": 388})
    assert (parsed["land_area_m2"], parsed["floor_area_m2"]) == (2500, 388)
    assert _check_parsed_value("land_area_m2", 2500) == 2500     # a villa plot can pass 2,000 m2
    with pytest.raises(validate.FieldError):
        _check_parsed_value("floor_area_m2", 5)


def test_ai_path_fills_district_from_khu_when_ai_gives_none(monkeypatch):
    text = POSTS["euro_village"]
    monkeypatch.setattr(listing_ai, "_call_model", lambda text: {"district": None, "street": None})
    listing_ai._CACHE.clear()
    result = listing_ai.read_listing(text)
    assert (result["fields"].get("district"), result["fields"].get("ward")) == ("Sơn Trà", "An Hải")
