"""DESCFIX4 - check_features (deterministic, no AI). Cases are real model answers from the holdout-7 root-cause runs
(.coord/descfix4/diag/*.jsonl): the vi/quote pairs below were returned by the model and dropped by the machine.

Part A: wrongly dropped -> must be KEPT (the post says it; the drop came from a table that misses a word of the same
        meaning, a list separator, a measurement read as an adjective or a price, a tenant group read as lease).
Part B: invented / soft errors from the blind grade -> must be DROPPED with a reason starting "overclaim_"
        (each with a true feature of the same post that must stay).
Part C: locks (green on main and after): DESCFIX3 adjective rule, DESCFIX2 own lines, room count never shown.
Every quote is asserted present in filtered_source first, so no case is about quote_not_found.
"""
import re

import pytest

from descfix4_harness import TODO, F, kept_vi, load_holdout7, need, quote_present

ITEMS = load_holdout7()


def _raw(n):
    return ITEMS[n]["raw_text"]


def _present(n, *feats):
    for f in feats:
        assert quote_present(f["quote"], _raw(n)), (n, f)


# --------------------------------------------------------------------------- A. wrongly dropped -> keep
KEEP = [
    # cross-language words the tables miss
    ("07_bedsheet_is_a_bed", 7, F("dọn dẹp và thay ga giường hằng tuần", "Weekly cleaning & bedsheet change")),
    ("20_all_utensils_is_full", 20, F("đầy đủ đồ dùng nấu ăn", "includes all cooking utensils")),
    ("24_secure_is_an_ninh", 24, F("khu dân cư an ninh, yên tĩnh", "Secure, quiet neighborhood")),
    ("25_privacy_is_rieng_tu", 25,
     F("không gian riêng tư", "designed for those who value space, privacy and a refined lifestyle")),
    ("41_privacy_comfort", 41, F("riêng tư và thoải mái", "appreciate privacy, comfort")),
    ("40_maximum_privacy", 40, F("căn hộ nguyên tầng, riêng tư tối đa", "Entire floor for maximum privacy")),
    ("30_panoramic_is_wide", 30, F("tầm nhìn rộng mở không bị che", "Unblocked panoramic vistas")),
    ("26_high_quality_is_cao_cap", 26, F("nội thất cao cấp, đầy đủ", "Fully furnished with high-quality interior")),
    # a width with its number is a measurement, not the adjective "rộng"
    ("54_road_width", 54, F("đường hai chiều rộng 7m5", "Đường 2 chiều 7m5")),
    # one-word amenity / short Vietnamese amenity anchored by the concept table
    ("42_sauna_one_word", 42, F("phòng xông hơi", "Sauna")),
    ("47_ban_cong_short", 47, F("ban công", "ban công")),
    ("58_san_vuon_short", 58, F("sân vườn", "sân vườn")),
    # "- MODERN -": a spaced dash separates list items like a comma
    ("11_dash_list_item", 11, F("thiết kế hiện đại", "MODERN")),
    # loanword
    ("35_wifi", 35, F("Wi-Fi", "Wi-Fi")),
    # who the unit suits / accepts is not a lease length
    ("34_nhan_khach_nuoc_ngoai", 34, F("nhận khách nước ngoài", "nhận khách nước ngoài")),
    ("19_nhan_khach_viet", 19, F("chỉ nhận khách Việt", "nhận khách Việt")),
    # a price range is one price, "ngang 17m" is a width (not two rents -> not "feature of one unit")
    ("42_pool_with_price_range", 42, F("có hồ bơi", "Swimming pool available")),
    ("58_villa_17m_is_width", 58, F("villa 2 tầng có sẵn", "Có sẵn Villa 2 tầng")),
    ("58_pool_17m_is_width", 58, F("hồ bơi", "hồ bơi")),
]


@pytest.mark.xfail(strict=True, reason=TODO)
@pytest.mark.parametrize("name,n,feat", KEEP, ids=[k[0] for k in KEEP])
def test_wrongly_dropped_feature_is_kept(name, n, feat):
    _present(n, feat)
    got, drops = kept_vi([feat], _raw(n))
    assert got == [feat["vi"]], (got, drops)


# room / area count inside a good feature: the count goes (own line), the rest stays
STRIP = [
    ("01_spacious_layout", 1, F("bố cục 5 phòng ngủ rộng rãi", "Spacious 5-bedroom layout"), "rộng rãi"),
    ("28_spacious_layout", 28, F("bố cục 4 phòng ngủ rộng rãi", "Spacious 4-bedroom layout"), "rộng rãi"),
    ("19_70m2_sieu_rong", 19, F("70m2 siêu rộng", "70m2 SIÊU RỘNG"), "siêu rộng"),
    ("19_ensuite_bedroom", 19, F("1 phòng ngủ khép kín", "1 phòng ngủ khép kín"), "phòng ngủ khép kín"),
    ("57_large_windows", 57, F("căn hộ rộng 40m² với cửa sổ lớn", "40m² | Large windows"), "cửa sổ lớn"),
]


@pytest.mark.xfail(strict=True, reason=TODO)
@pytest.mark.parametrize("name,n,feat,must", STRIP, ids=[s[0] for s in STRIP])
def test_room_count_is_cut_and_the_rest_kept(name, n, feat, must):
    rawdesc = need("db.rawdesc")
    _present(n, feat)
    got, drops = kept_vi([feat], _raw(n))
    assert len(got) == 1 and must in got[0], (got, drops)
    assert not rawdesc._PRICE_VI.search(got[0]), got  # no count / price left in what is shown
    assert not re.search(r"\d", got[0]), got


# --------------------------------------------------------------------------- B. invented / soft -> drop
def _pair(n, bad, good):
    _present(n, bad, good)
    got, drops = kept_vi([bad, good], _raw(n))
    assert good["vi"] in got, (got, drops)
    assert bad["vi"] not in got, (got, drops)
    assert any(k.startswith("overclaim_") for k in drops), drops


SOFT = [
    # #15 all three runs: "2-burner" says nothing about gas
    ("15_burner_not_gas", 15, F("bếp 2 bếp gas", "2-burner kitchen + modern range hood"),
     F("máy hút mùi hiện đại", "2-burner kitchen + modern range hood")),
    # #58 run A: "được cải tạo theo nhu cầu" = can be renovated on demand, not "already renovated"
    ("58_can_be_renovated", 58, F("đã cải tạo theo nhu cầu", "Hiện trạng cũ, được cải tạo theo nhu cầu"),
     F("có thể cải tạo theo nhu cầu", "Hiện trạng cũ, được cải tạo theo nhu cầu")),
    # #24 runs A,B: the broker's own service advert is not a feature of the unit
    ("24_broker_service_ad", 24, F("nhận thiết kế, thi công nội thất cao cấp", "Nhận thiết kế, thi công nội thất cao cấp"),
     F("nội thất cao cấp, thiết kế sang trọng", "High-end furnishings and luxurious design")),
    # #60 run A (the one invention): 🌿 + "peaceful living environment" -> "nhiều cây xanh"
    ("60_peaceful_not_trees", 60, F("nhiều cây xanh", "Ideal for those who enjoy a peaceful living environment"),
     F("khu dân cư yên tĩnh", "Quiet and peaceful neighborhood")),
]


@pytest.mark.xfail(strict=True, reason=TODO)
@pytest.mark.parametrize("name,n,bad,good", SOFT, ids=[s[0] for s in SOFT])
def test_soft_error_is_dropped(name, n, bad, good):
    _pair(n, bad, good)


# --------------------------------------------------------------------------- C. locks (green now and after)
LOCK_DROP = [
    # refined != luxury: the new privacy word must not open the door to "sang trọng"
    ("25_refined_not_luxury", 25,
     F("riêng tư và sang trọng", "designed for those who value space, privacy and a refined lifestyle"),
     F("hồ bơi riêng", "Private swimming pool")),
    # Great view says nothing about "thoáng"
    ("57_great_view_not_airy", 57, F("tầm nhìn đẹp, thoáng", "Great view"),
     F("nội thất cao cấp", "High-end furniture")),
    # "Steps to the Beach" is not a sea view
    ("30_steps_to_beach_not_view", 30, F("view biển", "Steps to the Beach"),
     F("căn bếp hiện đại đầy đủ", "complete modern kitchen setup")),
]


@pytest.mark.parametrize("name,n,bad,good", LOCK_DROP, ids=[s[0] for s in LOCK_DROP])
def test_lock_overclaims_still_dropped(name, n, bad, good):
    _pair(n, bad, good)


LOCK_OWN = [
    ("26_long_term_stay", 26, F("môi trường lý tưởng để ở lâu", "ideal environment for long-term stay"), "own_line_lease"),
    ("20_electricity_price", 20, F("điện tính theo giá 4.000đ/số", "Electricity: 4,000 per unit"), None),
]


@pytest.mark.parametrize("name,n,bad,reason", LOCK_OWN, ids=[s[0] for s in LOCK_OWN])
def test_lock_own_lines_never_in_description(name, n, bad, reason):
    _present(n, bad)
    got, drops = kept_vi([bad], _raw(n))
    assert got == [], (got, drops)
    if reason:
        assert reason in drops, drops


def test_lock_room_count_alone_is_dropped():
    """'căn hộ 2 phòng ngủ' minus the count is just a type: nothing to show."""
    feat = F("căn hộ 2 phòng ngủ", "2-Bedroom Layout")
    _present(43, feat)
    got, drops = kept_vi([feat], _raw(43))
    assert got == [], (got, drops)


def test_lock_new_words_need_their_quote():
    """The widened word lists are not a free pass: privacy/secure/all/panoramic still have to BE in the quote."""
    n = 42
    cases = [F("không gian riêng tư", "Quiet and safe neighborhood"),       # no privacy word
             F("khu an ninh", "Spacious and well-ventilated unit"),          # no security word
             F("tầm nhìn rộng mở", "Fully furnished, modern design")]       # no wide/panoramic word
    _present(n, *cases)
    for feat in cases:
        got, drops = kept_vi([feat], _raw(n))
        assert got == [], (feat, got, drops)


# --------------------------------------------------------------------------- D. known_place with Prod "known"
# holdout-7 was graded with known = {} (items had no "parsed"). Re-run with known from parser.parse_listing (as Prod):
# 9-10 features per run dropped "known_place", most of them near/far features or a generic word the parser took
# for a building name. known dicts below = exactly what rawdesc._known gave for these posts (place keys only).
PLACE_KEEP = [
    ("03_near_lotte", 3, F("gần Lotte Mart", "near Lotte Mart"),
     {"street": "Hàn Thuyên", "ward": "Hòa Cường", "district": "Hải Châu", "building_name": "Lotte Mart"}),
    ("31_next_to_vincom", 31, F("gần Vincom Plaza", "Next to Vincom Plaza"),
     {"street": "Đường An Nhơn 15", "district": "Sơn Trà", "building_name": "Vincom Plaza"}),
    ("57_walk_to_beach", 57, F("đi bộ tới bãi biển Sơn Trà", "Walk to Son Tra Beach"),
     {"street": "Dinh Nghe Street", "district": "Sơn Trà"}),
    ("54_generic_building_word", 54, F("phù hợp làm quán ăn, nhà hàng", "quán ăn nhà hàng"),
     {"street": "2 chiều 7m5", "building_name": "nhà hàng"}),
    ("58_generic_building_word", 58, F("phù hợp làm villa, homestay", "Villa / Homestay"),
     {"street": "Chế Lan Viên", "building_name": "Homestay"}),
]


@pytest.mark.xfail(strict=True, reason=TODO)
@pytest.mark.parametrize("name,n,feat,known", PLACE_KEEP, ids=[p[0] for p in PLACE_KEEP])
def test_near_far_or_generic_word_is_not_the_address(name, n, feat, known):
    _present(n, feat)
    got, drops = kept_vi([feat], _raw(n), known)
    assert got == [feat["vi"]], (got, drops)


PLACE_DROP = [
    # the address itself stays out (it has its own line)
    ("14_location_in_district", 14, F("vị trí tốt ở Sơn Trà", "Great location in Son Tra"),
     {"street": "Đường Tân Thái 4", "district": "Sơn Trà"}),
]


@pytest.mark.parametrize("name,n,feat,known", PLACE_DROP, ids=[p[0] for p in PLACE_DROP])
def test_lock_address_is_still_known_place(name, n, feat, known):
    _present(n, feat)
    got, drops = kept_vi([feat], _raw(n), known)
    assert got == [] and "known_place" in drops, (got, drops)
