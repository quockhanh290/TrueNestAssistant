"""PARSER5 acceptance: the listing reader must not fill the card's building / unit boxes from
nearby places, generic words or money amounts.  Spec: .coord/parser5/spec.md.

Real cases come from holdout-7 / holdout-8 / fwdfix sim (phones, handles and links replaced by
fake values; the fields under test parse identically before and after scrubbing, checked when
the data file was built).  Tests check the idea (which box is filled / not filled with what),
not whole sentences.  R21: the coder does not edit this folder.
"""
import json
import pathlib
import unicodedata

import pytest

from intake import parser as P

DATA = json.loads((pathlib.Path(__file__).parent / "data" / "parser5_cases.json")
                  .read_text(encoding="utf-8"))


def _fold(s):
    s = unicodedata.normalize("NFD", str(s or "").replace("đ", "d").replace("Đ", "D"))
    return " ".join("".join(c for c in s if unicodedata.category(c) != "Mn").lower().split())


def _fields(text):
    return P.parse_listing(text, photo_count=4)["fields"]


# ---------------------------------------------------------------- A. building_name
# A1: a place the post says the home is NEAR (gần / cách / sát / near / next to) is not the
# home's building.  Spec 2.1 rule "proximity".  Folded name fragment that must not be the box.
NEAR_CASES = {
    "benh_vien_gan": "benh vien",     # "gần trường Skyline, Bệnh viện Đa khoa và Đại học Duy Tân"
    "bach_hoa_cach": "bach hoa",      # "Cách 5 căn nhà là Winmart và Bách Hoá Xanh"
    "lotte_near": "lotte",            # "quiet street near Lotte Mart & Han river"
    "vincom_next_to": "vincom",       # "near Vincom & beach ... next to Vincom Plaza"
    "fpt_plaza_sat": "fpt plaza",     # "59 Trần Quốc Vượng ... Sát FPT Plaza" (home is not in FPT Plaza)
}


@pytest.mark.parametrize("case", sorted(NEAR_CASES))
def test_a1_nearby_place_is_not_the_building(case):
    f = _fields(DATA["building"][case]["text"])
    assert NEAR_CASES[case] not in _fold(f.get("building_name")), f.get("building_name")


# A2: generic words / amenities / "suitable for" business kinds are not a building name, even
# when OpenStreetMap has a feature literally named that way.  Spec 2.1 rule "generic".
GENERIC_CASES = {
    "karaoke_amenity": "karaoke",     # "🎤 Phòng karaoke riêng" (an amenity of the villa)
    "khu_dan_cu": "khu dan cu",       # "khu dân cư yên tĩnh gần biển"
    "nha_hang_suitable": "nha hang",  # "phù hợp: coffee, spa, shop, quán ăn nhà hàng"
    "homestay_suitable": "homestay",  # "phù hợp làm: cafe – nhà hàng, villa / homestay"
}


@pytest.mark.parametrize("case", sorted(GENERIC_CASES))
def test_a2_generic_word_is_not_the_building(case):
    f = _fields(DATA["building"][case]["text"])
    assert GENERIC_CASES[case] not in _fold(f.get("building_name")), f.get("building_name")


# A3: short synthetic must-stay-empty probes (R17), one per POI family in the OSM catalog.
@pytest.mark.parametrize("text", [
    "Cho thuê nhà 3PN gần Lotte Mart, giá 12 triệu/tháng",
    "Cho thuê phòng trọ cạnh Bách Hóa Xanh, 3tr5/tháng",
    "Studio đối diện Bệnh viện đa khoa, giá 5 triệu",
    "Nhà nguyên căn trong khu dân cư yên tĩnh, 4PN, 15tr",
    "Mặt bằng phù hợp làm karaoke, nhà hàng, 40 triệu/tháng",
    "Apartment 1BR, 5 mins to Vincom Plaza, 9 mil/month",
    # OSM one-word / "Nhà <n>" names hit by ordinary words (RID corpus, spec 1.1 table)
    "Cho thuê căn hộ 2PN, điều kiện: cọc 2 tháng, 10tr",        # "Kiên" <- điều kiện
    "Đầy đủ rèm cửa, tranh treo tường, giá 6tr",                # "Tranh"
    "Cho thuê nhà 2 mặt tiền x 3 tầng, 20tr",                   # "Nhà 2"
    "Beautiful 2BR apartment, rooftop pool tower view, 14 mil/month",  # "Tower"
])
def test_a3_poi_and_generic_probes_stay_empty(text):
    assert "building_name" not in _fields(text)


# A3b: curated-catalog aliases that are a generic phrase or a street name (spec 2.1 rule
# "alias").  "ocean view" is an alias of Son Tra Ocean View (76/79 RID hits are the phrase);
# "an trung" is an alias of An Trung 2 and also the street An Trung Đông.
@pytest.mark.parametrize("text, wrong", [
    ("Penthouse with an ocean view, rare top-floor, 30 million/month", "ocean view"),
    ("Address: An Trung Đông 7 St, Sơn Trà, 2BR 12 mil", "an trung"),
])
def test_a3b_generic_or_street_alias_is_not_the_building(text, wrong):
    assert wrong not in _fold(_fields(text).get("building_name"))


# A4: the home's real building must still win when the post ALSO names a nearby place whose
# catalog key is longer (today the longest key wins, so the nearby place takes the box).
@pytest.mark.parametrize("text, building", [
    ("Cho thuê căn hộ Azura 2PN, cách Vincom Plaza 5 phút, giá 18 triệu", "azura"),
    ("Căn hộ Hiyori 1PN full nội thất, gần Lotte Mart, 11tr/tháng", "hiyori"),
])
def test_a4_home_building_beats_longer_nearby_place(text, building):
    assert building in _fold(_fields(text).get("building_name"))


# A4b: the catalog auto-fill (street/ward/district) must come from the SAME entry that filled
# building_name (parser.py parse_listing calls parse_building_entry separately).  Azura's
# catalog street is Trần Hưng Đạo (data/building_catalog.json).
def test_a4b_autofill_comes_from_the_chosen_building():
    f = _fields("Cho thuê căn hộ Azura 2PN, cách Vincom Plaza 5 phút, giá 18 triệu")
    assert "tran hung dao" in _fold(f.get("street"))


# A5 LOCKS (green on main, must stay green): real buildings stated as the home's building,
# including posts that also say "gần <something else>".
@pytest.mark.parametrize("text, building", [
    ("Cho thuê căn hộ FPT Plaza 2, 2PN, full nội thất, giá 8 triệu", "fpt plaza 2"),
    ("Cho thuê căn hộ cao cấp tại FPT Plaza 1, gần biển, 7tr/tháng", "fpt plaza 1"),
    ("Cho thuê căn hộ Monarchy 2PN view sông Hàn, 15 triệu", "monarchy"),
    ("Căn hộ Hiyori tầng cao, gần cầu Rồng, giá 12tr", "hiyori"),
    ("Apartment for rent in Azura tower, near the Han river, 20 mil/month", "azura"),
    ("Cho thuê căn hộ Mường Thanh Sơn Trà 1PN, 9 triệu", "muong thanh"),
    ("Cho thuê căn hộ Son Tra Ocean View 2PN, 15 triệu", "son tra ocean view"),
    ("Cho thuê căn hộ chung cư An Trung 2, 1PN, 6 triệu", "an trung 2"),
    ("Apartment in Panoma 2, Da Nang, 83m2, 25 mil", "sun cosmo"),
    ("Sun Ponte, Unit: T2-2003, Size: 32m², 15tr", "sun ponte"),
])
def test_a5_lock_real_building_kept(text, building):
    assert building in _fold(_fields(text).get("building_name"))


# ---------------------------------------------------------------- B. unit_number
# B1: every real post where today's unit box is a slice of a money amount
# ("4.800.000 đồng" -> "4.800", "Điện 4.000/kwh" -> "4.000").  Spec 2.2.
@pytest.mark.parametrize("case", sorted(DATA["unit_money"]))
def test_b1_money_is_not_a_unit_number(case):
    item = DATA["unit_money"][case]
    f = _fields(item["text"])
    assert f.get("unit_number") != item["bad_unit"]
    # the price itself is still read (the fix must not eat the price)
    assert f.get("price_vnd") == item["now"]["price_vnd"]


# B2: must-stay-empty probes (R17).
@pytest.mark.parametrize("text", [
    "Cho thuê căn hộ 2PN, giá 12.500.000đ/tháng",
    "Studio 30m2, Price: 9.000.000 VND/month",
    "Phòng trọ 4tr, điện 3.500/kwh, nước 100.000đ/người",
    "Nhà 3PN, cọc 15.000.000, thuê 15.000.000/tháng",
    # other non-unit numbers measured in the RID corpus (spec 1.2 table)
    "Giá thuê : 2.000 USD / Tháng",                       # USD amount
    "Price: 14-15 mil, available now",                    # price range
    "Rent from 13,5-14,5M / month",                       # price range with decimals
    "Lease term: 6-12 months, 10 triệu",                  # lease range
    "📲 +84 32-992-1914 – Zalo, giá 25 triệu/tháng",      # phone split by dashes
    "Diện tích: 50-140 m², giá 10 triệu",                 # area range
    "Cho thuê căn 1PN ban công, 7tr",                     # room count after "căn"
    "PHÒNG 3TR CHO THUÊ Hải Châu",                         # price after "phòng"
])
def test_b2_money_probes_have_no_unit(text):
    assert "unit_number" not in _fields(text)


# B3 LOCKS: real unit codes keep being read, also next to a dotted price.
@pytest.mark.parametrize("text, unit", [
    ("Cho thuê căn hộ Monarchy căn A1-05, 2PN, 15 triệu", "A1-05"),
    ("Căn hộ Hiyori căn B12.04 view sông, giá 14tr", "B12.04"),
    ("Căn 12.05 Azura view biển, giá 20.000.000đ/tháng", "12.05"),
    ("Cho thuê phòng P308 full nội thất, 5 triệu", "P308"),
    ("Căn hộ tầng 15, căn 15-07, giá 9.500.000 VND", "15-07"),
    # real unit codes seen in the RID corpus
    ("Căn 504 Nguyễn Hữu Thọ, 4,9 triệu/tháng", "504"),
    ("Sun Ponte, Unit: T2-2003, Size: 32m², 15tr", "T2-2003"),
    ("Sun Cosmo Residence (Tòa T1, Căn 1108), 20 triệu", "1108"),
    ("PHÒNG 702 - TRƯỜNG THI 5, 6tr", "702"),
    ("Căn 2403 Hiyori cầu Rồng, 13tr", "2403"),
])
def test_b3_lock_real_unit_kept(text, unit):
    assert _fields(text).get("unit_number") == unit


def test_b3_lock_dotted_unit_keeps_price():
    f = _fields("Căn 12.05 Azura view biển, giá 20.000.000đ/tháng")
    assert f.get("price_vnd") == 20_000_000


# ---------------------------------------------------------------- C. ward == district (design)
# C1 LOCK: "Ngũ Hành Sơn" is BOTH the old district and, since Nghị quyết 1659/NQ-UBTVQH15
# (data/danang_ward_map.json new_unit "Ngũ Hành Sơn" = Mỹ An + Khuê Mỹ + Hòa Hải + Hòa Quý),
# the new ward.  A post in Khuê Mỹ correctly gets ward = district = Ngũ Hành Sơn; the address
# formatter collapses the pair (listing_address.format_listing_address).  Not a PARSER5 bug.
@pytest.mark.parametrize("case", sorted(DATA["ward_nhs"]))
def test_c1_lock_khue_my_is_new_ward_ngu_hanh_son(case):
    f = _fields(DATA["ward_nhs"][case]["text"])
    assert (f.get("ward"), f.get("district")) == ("Ngũ Hành Sơn", "Ngũ Hành Sơn")


def test_c1_lock_address_shows_the_name_once():
    from geo import listing_address
    out = listing_address.format_listing_address(
        {"ward": "Ngũ Hành Sơn", "district": "Ngũ Hành Sơn"}, ("ward", "district"))
    assert _fold(out).count("ngu hanh son") == 1


# A6 (owner decision 09/11/2026): "Con Dau 18" is a street (Cồn Dầu 18, Hòa Xuân), not a building.
def test_a6_con_dau_18_is_a_street_not_a_building():
    f = _fields("Cho thuê nhà 3PN Cồn Dầu 18, Hòa Xuân, 10 triệu")
    assert "con dau" not in _fold(f.get("building_name")), f.get("building_name")
