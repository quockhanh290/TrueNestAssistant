"""LOCFORM acceptance, mini app form (spec section 4).

ACCEPTANCE FILE (rule R21): do not edit, rename, skip or xfail. Make them pass in product code.
The real ui2.js + forms.js + pages-forms.js run in node with a fake DOM (lf_harness.FORM_DRIVER).
Every payload the page reads comes from the real server in the same test. Tests pin names and
data-attributes and status words only, never row heights or CSS classes (UIROW edits the same files).
"""
import re

import pytest

from lf_harness import (V2, Harness, chip_buttons, fold, picks, run_form, select_options,
                        sent_fields, wards_for)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def edit_api(h, lid, **extra):
    api = {"listingCodes": h.listing_codes(), "areaOptions": h.area_options(),
           "listing": h.detail(lid), "updateListing": {"ok": True}}
    api.update(extra)
    return api


def run_edit(h, tmp_path, lid, steps, **extra):
    res = run_form(tmp_path, "/listings/:id/edit", f"/listings/{lid}/edit",
                   edit_api(h, lid, **extra), steps, params={"id": str(lid)})
    assert not res["errors"], res["errors"]
    return res


SUGGEST = {"byQuery": {
    "an duong": {"items": [{"name": "Đường An Dương Vương", "value": "Đường An Dương Vương"},
                           {"name": "An Đồn", "value": "An Đồn"}]},
    "12 an duong": {"items": [{"name": "Đường An Dương Vương", "value": "12 Đường An Dương Vương"}]},
    "golden": {"items": [{"name": "Danang Golden Bay", "value": "Danang Golden Bay"}]},
}, "other": {"items": []}}


# ------------------------------------------------------------------ ward select
def test_edit_form_ward_is_a_choice_filtered_by_the_listing_district(h, tmp_path):
    lid = h.listing(district="Sơn Trà", ward="An Hải")
    res = run_edit(h, tmp_path, lid, [{"snap": "first"}])
    wards, selected = select_options(res["snaps"]["first"]["html"], "ward")
    assert wards is not None, "ward must be a <select name=\"ward\">"
    assert set(wards) == wards_for("Sơn Trà") and selected == "An Hải", (wards, selected)
    assert any(c["name"] == "areaOptions" for c in res["calls"])


def test_changing_district_refilters_and_clears_the_ward(h, tmp_path):
    lid = h.listing(district="Sơn Trà", ward="An Hải")
    res = run_edit(h, tmp_path, lid, [{"change": ["district", "Hải Châu"]}, {"snap": "after"},
                                      {"submit": True, "wait": 80}])
    wards, selected = select_options(res["snaps"]["after"]["html"], "ward")
    assert set(wards) == wards_for("Hải Châu") and selected == "", (wards, selected)
    fields = sent_fields(res)
    assert fields.get("district") == "Hải Châu" and fields.get("ward") in ("", None), fields


def test_a_stored_ward_outside_the_list_still_shows_and_is_not_resent(h, tmp_path):
    lid = h.listing(district="Sơn Trà", ward="An Hải")
    detail = h.detail(lid)
    detail["ward"] = "Phước Mỹ"                     # historical name kept on an old listing
    res = run_edit(h, tmp_path, lid, [{"snap": "first"},
                                      {"input": ["price_vnd", "13000000"]},
                                      {"submit": True, "wait": 80}], listing=detail)
    _, selected = select_options(res["snaps"]["first"]["html"], "ward")
    assert selected == "Phước Mỹ"
    assert "ward" not in sent_fields(res)


# ------------------------------------------------------------------ street / building suggest
def test_typing_a_street_shows_catalog_suggestions_and_a_pick_fills_the_value(h, tmp_path):
    lid = h.listing(district="Sơn Trà")
    res = run_edit(h, tmp_path, lid, [
        {"input": ["street", "12 an duong"], "wait": 700}, {"snap": "typed"},
        {"click": {"data-suggest-pick": "street", "data-value": "12 Đường An Dương Vương"}},
        {"submit": True, "wait": 80}], locationSuggest=SUGGEST)
    calls = [c["args"] for c in res["calls"] if c["name"] == "locationSuggest"]
    assert calls and calls[-1][:2] == ["street", "12 an duong"], calls
    shown = picks(res["snaps"]["typed"]["html"], "street")
    assert shown == [("12 Đường An Dương Vương", "Đường An Dương Vương")], shown
    assert sent_fields(res).get("street") == "12 Đường An Dương Vương"


def test_building_field_uses_the_building_suggestions(h, tmp_path):
    lid = h.listing(district="Sơn Trà")
    res = run_edit(h, tmp_path, lid, [{"input": ["building_name", "golden"], "wait": 700},
                                      {"snap": "typed"}], locationSuggest=SUGGEST)
    calls = [c["args"] for c in res["calls"] if c["name"] == "locationSuggest"]
    assert calls and calls[-1][:2] == ["building", "golden"], calls
    assert picks(res["snaps"]["typed"]["html"], "building_name") == \
        [("Danang Golden Bay", "Danang Golden Bay")]


def test_no_suggestion_says_not_on_the_map_and_typed_text_is_saved(h, tmp_path):
    lid = h.listing(district="Sơn Trà")
    res = run_edit(h, tmp_path, lid, [{"input": ["street", "Kiệt Lạ Hoắc 99"], "wait": 700},
                                      {"snap": "typed"}, {"submit": True, "wait": 80}],
                   locationSuggest=SUGGEST)
    html = res["snaps"]["typed"]["html"]
    assert picks(html, "street") == []
    assert "chua co tren ban do" in fold(html)
    assert sent_fields(res).get("street") == "Kiệt Lạ Hoắc 99"


def test_suggest_loading_and_error_states(h, tmp_path):
    lid = h.listing(district="Sơn Trà")
    loading = run_edit(h, tmp_path, lid, [{"input": ["street", "an duong"], "wait": 700},
                                          {"snap": "s"}], locationSuggest={"pending": True})
    assert "dang tim" in fold(loading["snaps"]["s"]["html"])
    failed = run_edit(h, tmp_path, lid, [{"input": ["street", "an duong"], "wait": 700},
                                         {"snap": "s"}, {"submit": True, "wait": 80}],
                      locationSuggest={"reject": {"status": 0, "message": "network"}})
    assert "khong tai duoc goi y" in fold(failed["snaps"]["s"]["html"])
    assert sent_fields(failed).get("street") == "an duong"


def test_reopening_a_listing_with_an_uncatalogued_street_shows_the_label(h, tmp_path):
    lid = h.listing(district="Sơn Trà", street="Kiệt Lạ Hoắc 99")
    detail = h.detail(lid)
    assert detail.get("location_catalog", {}).get("street") is False
    res = run_edit(h, tmp_path, lid, [{"snap": "first"}])
    html = res["snaps"]["first"]["html"]
    assert "chua co tren ban do" in fold(html)
    assert re.search(r'name="street"', html)


def test_create_form_street_also_suggests(h, tmp_path):
    api = {"listingCodes": h.listing_codes(), "areaOptions": h.area_options(),
           "profile": {"phone": "0905123456"}, "locationSuggest": SUGGEST}
    res = run_form(tmp_path, "/listings/new", "/listings/new", api,
                   [{"input": ["street", "an duong"], "wait": 700}, {"snap": "typed"}])
    assert not res["errors"], res["errors"]
    assert [v for v, _ in picks(res["snaps"]["typed"]["html"], "street")] == \
        ["Đường An Dương Vương", "An Đồn"]


# ------------------------------------------------------------------ alley chips
def test_alley_is_three_buttons_from_the_code_table(h, tmp_path):
    lid = h.listing(property_type="house", alley_info="car_alley")
    res = run_edit(h, tmp_path, lid, [{"snap": "first"}])
    chips = chip_buttons(res["snaps"]["first"]["html"], "alley_info")
    assert chips is not None, "alley_info must be a chips group"
    assert [(v, t) for v, _, t in chips] == [("frontage", "Mặt tiền"), ("car_alley", "Hẻm ô tô"),
                                             ("moto_alley", "Hẻm xe máy")], chips
    assert [v for v, on, _ in chips if on == "true"] == ["car_alley"]


def test_old_free_text_alley_shows_selected_and_is_not_resent(h, tmp_path):
    lid = h.listing(property_type="house", alley_info="Hẻm 3m")
    res = run_edit(h, tmp_path, lid, [{"snap": "first"}, {"input": ["price_vnd", "13000000"]},
                                      {"submit": True, "wait": 80}])
    chips = chip_buttons(res["snaps"]["first"]["html"], "alley_info")
    assert chips and ("Hẻm 3m", "true", "Hẻm 3m") in chips, chips
    assert "alley_info" not in sent_fields(res)


# ------------------------------------------------------------------ static repo rules
UI_FILES = ["pages-forms.js", "forms.js", "pages-listings.js"]


def test_no_hex_colour_and_no_fetch_in_the_form_files():
    for name in UI_FILES:
        src = (V2 / name).read_text(encoding="utf-8")
        assert not re.search(r"#[0-9a-fA-F]{3,6}\b", src), name
        assert "fetch(" not in src, name


def test_api_layer_has_the_suggest_call():
    src = (V2 / "api2.js").read_text(encoding="utf-8")
    assert "locationSuggest" in src and "/api/location-suggest" in src


def test_detail_page_shows_the_alley_label_not_the_raw_code():
    src = (V2 / "pages-listings.js").read_text(encoding="utf-8")
    assert "alley_label" in src
