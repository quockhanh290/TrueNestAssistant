import json
from pathlib import Path

import pytest

from listings.listing_codes import CODE_TABLE, match_field
from listings.listing_codes import landmark_of


def _codes(field, text):
    return [hit["code"] for hit in match_field(field, text)]


def test_utility_units_require_their_own_trigger_window():
    assert _codes("water_unit", "điện 3.500đ/kWh") == []
    assert _codes("electricity_unit", "nước 100k/người") == []


def test_mixed_utility_line_keeps_each_unit_with_its_trigger():
    text = "Điện 3.500đ/kWh, nước 100k/người"
    assert _codes("electricity_unit", text) == ["per_kwh"]
    assert _codes("water_unit", text) == ["per_person"]


def test_generic_view_object_requires_a_view_trigger_and_hits_are_deduplicated():
    assert _codes("view", "Căn hộ gần biển, nước 100k/người") == []
    assert _codes("electricity_unit", "Điện 3.500đ/kWh, điện 3.500đ/kWh") == ["per_kwh"]


def test_familiar_landmarks_are_catalog_backed_but_unknown_text_stays_free():
    assert landmark_of("Gần Mỹ Khê")["code"] == "my_khe"
    assert landmark_of("An Thượng, Đà Nẵng")["ward"] == ["Ngũ Hành Sơn"]
    assert landmark_of("FPT City")["district"] == "Ngũ Hành Sơn"
    assert landmark_of("gan My Khe")["code"] == "my_khe"
    assert landmark_of("Khu bí mật của tôi") is None


def test_landmark_wards_and_old_wards_come_from_the_location_catalogs():
    root = Path(__file__).resolve().parents[1]
    locations = json.loads((root / "data" / "danang_locations.json").read_text(encoding="utf-8"))
    ward_map = json.loads((root / "data" / "danang_ward_map.json").read_text(encoding="utf-8"))
    admin_units = {unit["name"] for unit in locations["admin_units"]}
    old_units = {unit["name"] for entry in ward_map for unit in entry["old_units"]}

    for entry in CODE_TABLE["area_landmark"].values():
        assert set(entry["wards"]) <= admin_units
        assert set(entry["old_wards"]) <= old_units


def test_my_khe_spans_its_two_current_wards():
    assert CODE_TABLE["area_landmark"]["my_khe"]["wards"] == ["An Hải", "Ngũ Hành Sơn"]


def test_old_district_name_is_not_a_landmark_and_fpt_is_bounded():
    assert landmark_of("Quận Ngũ Hành Sơn") is None
    assert landmark_of("FPT City")["code"] == "fpt_city"
    assert landmark_of("FPTx") is None


@pytest.mark.parametrize(("text", "months"), [
    ("deposit 1 month", 1), ("Deposit: 1 month", 1), ("deposit 1", 1),
    ("cọc 1 tháng", 1), ("đặt cọc 2 tháng", 2),
    ("cọc 1 tháng + tháng đầu", 1), ("1 month deposit", 1),
    ("deposit equal to one month rent", 1), ("deposit 2 months", 2),
    ("đặt cọc ba tháng", 3), ("deposit two months", 2),
])
def test_deposit_months_are_extracted_from_words_and_digits(text, months):
    # Red before NORM2-B-deposit: generic alias hits had no ``months`` field.
    hit = match_field("deposit", text)[0]
    assert hit["code"] == "deposit_months"
    assert hit["months"] == months


@pytest.mark.parametrize(("text", "amount"), [
    ("cọc 5 triệu", 5_000_000), ("deposit 5,000,000", 5_000_000),
])
def test_money_deposits_have_an_amount_but_never_months(text, amount):
    hit = match_field("deposit", text)[0]
    assert hit["code"] == "deposit_months"
    assert hit["amount"] == amount
    assert "months" not in hit


@pytest.mark.parametrize("text", [
    "No pets allowed", "pets not allowed", "không nhận thú cưng",
    "không nuôi thú cưng", "no pets",
])
def test_pet_policy_negations_are_not_allowed(text):
    assert _codes("pet_policy", text) == ["not_allowed"]


@pytest.mark.parametrize("text", [
    "Small pets allowed", "small pets accepted", "chó mèo nhỏ", "thú cưng nhỏ",
])
def test_pet_policy_small_pets_wins_over_allowed(text):
    assert _codes("pet_policy", text) == ["small_only"]


@pytest.mark.parametrize(("text", "code", "metadata"), [
    ("a minimum of at least 3 months", "long_term", {"months": 3}),
    ("below 3 months", "short_term", {"months": 3}),
    ("1-6 months", "flexible", {"range": [1, 6]}),
    ("2–6 months", "flexible", {"range": [2, 6]}),
    ("1-3-6 tháng", "flexible", {"range": [1, 6]}),
    ("short-term 1–6 months", "flexible", {"range": [1, 6]}),
])
def test_lease_type_classifies_explicit_month_terms(text, code, metadata):
    hits = match_field("lease_type", text)
    assert [hit["code"] for hit in hits] == [code]
    assert {key: hits[0][key] for key in metadata} == metadata


@pytest.mark.parametrize("text", [
    "3 Months Rent | 2 Months Deposit", "đóng 3 tháng", "cọc 2 tháng",
    "thanh toán 3 tháng", "Up to 6 months alone",
])
def test_lease_type_ignores_payments_deposits_and_unbounded_maximums(text):
    assert _codes("lease_type", text) == []


@pytest.mark.parametrize("text", [
    "HĐ 1 năm", "hợp đồng 1 năm", "1 year contract", "12-month lease",
    "tối thiểu 1 năm", "6 tháng - 1 năm",
])
def test_lease_type_reads_years_as_twelve_months(text):
    hit = match_field("lease_type", text)[0]
    assert hit["code"] == "long_term"
    assert hit.get("months") == 12 or hit.get("range") == [6, 12]


def test_utility_windows_stop_at_the_next_utility_and_return_prices():
    text = "Điện 4k nc 100k/ng"
    electricity, water = match_field("electricity_unit", text), match_field("water_unit", text)
    assert [(hit["code"], hit["price"]) for hit in electricity] == [("per_kwh", 4000)]
    assert [(hit["code"], hit["price"]) for hit in water] == [("per_person", 100000)]


@pytest.mark.parametrize("text", [
    "Water: 100,000 VND/month/person", "Water: 100 k/month/pax",
    "Nước 100k/người/tháng", "Water: 100k/ng",
])
def test_utility_person_period_wins_over_month(text):
    assert _codes("water_unit", text) == ["per_person"]


def test_utility_windows_stop_at_emoji_and_fee_words():
    hits = match_field("water_unit", "Water: 100K/person/month 🛁 Service: 200K/month")
    assert [(hit["code"], hit["price"]) for hit in hits] == [("per_person", 100000)]


@pytest.mark.parametrize(("field", "text"), [
    ("water_unit", "Water: 100K"),
    ("electricity_unit", "Điện 3500"),
])
def test_bare_utility_price_has_no_unit_code(field, text):
    assert match_field(field, text) == []


@pytest.mark.parametrize("text", [
    "Water: government rates", "Nước giá nhà nước", "Nước giá dân",
    "Nước theo giá nhà nước",
])
def test_utility_government_rates_are_state_price(text):
    assert _codes("water_unit", text) == ["state_price"]


def test_separately_alone_is_not_metered():
    assert _codes("water_unit", "Water: separately") == []


@pytest.mark.parametrize(("text", "code", "metadata"), [
    ("hợp đồng tối thiểu: 3 tháng", "long_term", {"months": 3}),
    ("hợp đồng tối thiểu: 6 tháng", "long_term", {"months": 6}),
    ("hợp đồng tối thiểu: 1 năm", "long_term", {"months": 12}),
    ("minimum lease: 3 months", "long_term", {"months": 3}),
    ("minimum lease: 6 months", "long_term", {"months": 6}),
    ("lease term: 1 year", "long_term", {"months": 12}),
    ("lease term: 6 months", "long_term", {"months": 6}),
    ("lease term: 3–6 months", "long_term", {"range": [3, 6]}),
    ("hợp đồng 3-6 tháng", "long_term", {"range": [3, 6]}),
    ("1-year contract", "long_term", {"months": 12}),
    ("6-month lease", "long_term", {"months": 6}),
    ("12-month lease", "long_term", {"months": 12}),
    ("6-month lease contract", "long_term", {"months": 6}),
    ("hợp đồng 1năm", "long_term", {"months": 12}),
    ("hđ 3 tháng trở lên", "long_term", {"months": 3}),
    ("hợp đồng 12 tháng", "long_term", {"months": 12}),
    ("hđ 6 tháng", "long_term", {"months": 6}),
])
def test_lease_lost_explicit_terms_are_recovered(text, code, metadata):
    hit = match_field("lease_type", text)[0]
    assert hit["code"] == code
    assert {key: hit[key] for key in metadata} == metadata


@pytest.mark.parametrize("text", [
    "long-term rental", "cho thuê dài hạn", "short-term rental",
])
def test_lease_offer_phrases_are_recovered(text):
    assert _codes("lease_type", text)


def test_lease_term_survives_a_bullet_before_its_number_but_payment_cycle_does_not():
    assert _codes("lease_type", "minimum lease • 3 months") == ["long_term"]
    assert _codes("lease_type", "3-month contract cycle (1-month deposit + 3 months' rent)") == []
    assert _codes("lease_type", "thanh toán 3th cọc 2th, hợp đồng 1năm") == ["long_term"]


@pytest.mark.parametrize("text", [
    "Điện nước giá dân", "điện nước theo giá nhà nước", "điện nước tính riêng",
])
def test_shared_electricity_and_water_trigger_applies_to_both_utilities(text):
    expected = "state_price" if "giá" in text else "metered"
    assert _codes("electricity_unit", text) == [expected]
    assert _codes("water_unit", text) == [expected]


def test_lease_matcher_keeps_later_hits_and_normalises_fancy_unicode():
    hits = match_field("lease_type", "minimum stay: 3 months; long-term living")
    assert [hit["code"] for hit in hits] == ["long_term"]
    assert _codes("lease_type", "𝗵𝗼̛̣𝗽 đ𝗼̂̀𝗻𝗴 3 tháng") == ["long_term"]


@pytest.mark.parametrize(("text", "metadata"), [
    ("minimum lease: 3 months", {"months": 3}),
    ("minimum contract: 3 months", {"months": 3}),
    ("minimum lease term: 1 year", {"months": 12}),
    ("minimum 3-month contract", {"months": 3}),
    ("lease term: 12 months", {"months": 12}),
    ("lease term: 6 months", {"months": 6}),
    ("lease: 3 / 6 / 12 months", {"range": [3, 12]}),
    ("2-month deposit, 1-year contract", {"months": 12}),
])
def test_remaining_explicit_lease_terms_are_mapped(text, metadata):
    hit = match_field("lease_type", text)[0]
    assert hit["code"] == "long_term"
    assert {key: hit[key] for key in metadata} == metadata


@pytest.mark.parametrize("text", [
    "water + service fee: 300,000 vnd/person", "nước, phí dịch vụ: 150.000đ/người",
    "nước + phí dịch vụ chung 150k/người/tháng",
])
def test_combined_water_and_service_fee_is_per_person(text):
    hit = match_field("water_unit", text)[0]
    assert hit["code"] == "per_person" and hit["combined_with_service"] is True


def test_availability_uncertain_is_not_vacant_now():
    from listings.listing_codes import availability
    assert availability({}, "uncertain", today="2026-10-19") == {
        "state": "unknown", "label": "Chưa rõ ngày trống", "ok": False}


def test_availability_labels_are_human_dates_and_follow_status_rules():
    from listings.listing_codes import availability
    today = "2026-10-19"
    assert availability({}, "submitted", today=today) == {
        "state": "now", "label": "Trống ngay", "ok": True}
    assert availability({"available_from": "2026-11-15"}, today=today) == {
        "state": "dated", "label": "Từ 15/11", "ok": True, "date": "2026-11-15"}
    assert availability({"available_from": "2099-11-15"}, today=today) == {
        "state": "dated", "label": "Từ 15/11/2099", "ok": True, "date": "2099-11-15"}
    assert availability({"available_from": "2026-10-18"}, today=today) == {
        "state": "now", "label": "Trống ngay", "ok": True}
    for status in ("rented", "deposited", "expired", "deleted"):
        assert availability({}, status, today=today) == {
            "state": "unavailable", "label": "Không còn trống", "ok": False}


@pytest.mark.parametrize("text", [
    "rice", "parking", "sparkling", "căn hộ", "nhân", "chill", "Vương",
    "gần biển", "near the beach", "gần công viên", "Sơn Trà", "Ngũ Hành Sơn",
    "đường Lê Lợi", "Hồ bơi view núi | gym", "view phố", "street view", "view đường phố",
])
def test_view_requires_a_real_view_phrase_and_alias_boundaries(text):
    expected = {"view phố": ["street"], "street view": ["street"], "view đường phố": ["street"],
                "Hồ bơi view núi | gym": ["mountain"]}.get(text, [])
    assert _codes("view", text) == expected


@pytest.mark.parametrize(("text", "expected"), [
    ("Price 18 million, sea view", ["sea"]),
    ("căn hộ Sơn Trà view biển", ["sea"]),
    ("gần biển Mỹ Khê, view thành phố", ["city"]),
    ("parking free | view sông", ["river"]),
    ("view biển", ["sea"]), ("biển view", ["sea"]),
    ("view hướng núi", ["mountain"]), ("nhìn ra sông", ["river"]),
    ("hướng biển", ["sea"]), ("panoramic view city", ["city"]),
    ("view biển | pool", ["sea"]), ("gần biển", []),
    ("Sơn Trà view biển", ["sea"]), ("view parking", []),
])
def test_view_clause_and_directional_forms(text, expected):
    assert _codes("view", text) == expected


@pytest.mark.parametrize(("text", "expected"), [
    ("panoramic views", ["panorama"]), ("panoramic view", ["panorama"]),
    ("view toàn cảnh", ["panorama"]), ("view 360", ["panorama"]),
    ("căn hộ view hồ bơi", ["pool"]), ("beach, park view", ["park_garden"]),
    ("view trực diện sông Hàn", ["river"]), ("view hướng biển", ["sea"]),
    ("ocean-view", ["sea"]), ("view ra núi", ["mountain"]),
    ("view trọn thành phố", ["city"]),
])
def test_view_panorama_and_nearest_object_wins(text, expected):
    assert _codes("view", text) == expected


@pytest.mark.parametrize(("text", "expected"), [
    ("sea and mountain view", ["sea", "mountain"]),
    ("sea & city view", ["sea", "city"]),
    ("river and city views", ["river", "city"]),
    ("biển và núi", ["sea", "mountain"]),
    ("view biển, núi và thành phố", ["sea", "mountain", "city"]),
    ("view sông và cầu Rồng", ["river", "bridge"]),
    ("beach, park view", ["park_garden"]),
    ("pool and gym, city view", ["city"]),
])
def test_view_coordinated_lists_keep_each_explicit_view_object(text, expected):
    assert _codes("view", text) == expected


@pytest.mark.parametrize("text", [
    "phù hợp cho cuộc sống dài hạn", "Suitable for families and long-term living",
    "Suitable for families and long-term living / LEASE TERMS: Payment...",
    "discounts negotiable for long-term tenants", "Suitable for long-term rental",
    "for Couples, Small Families & Long-Term Living",
    "phù hợp gia đình hoặc khách thuê dài hạn", "discount vouchers for long-term tenants",
    "phù hợp ở dài hạn", "phù hợp ở lâu dài", "Suitable for long-term living",
    "Perfect for families and long-term tenants", "Khu vực linh hoạt",
    "thuận tiện ở lâu dài, làm văn phòng, kinh doanh",
])
def test_lease_descriptions_and_discounts_are_not_terms(text):
    assert _codes("lease_type", text) == []


@pytest.mark.parametrize(("text", "expected"), [
    ("Water: 100k/p", ["per_person"]),
    ("Water and services: 150,000₫ per guest", ["per_person"]),
    ("water and other fees are not included", []),
    ("Water: 100K VND/person", ["per_person"]),
])
def test_graded_water_errors(text, expected):
    hits = match_field("water_unit", text)
    assert [hit["code"] for hit in hits] == expected
    assert all(hit["code"] is not None for hit in hits)


def test_graded_electricity_false_positive_is_not_a_utility():
    assert _codes("electricity_unit", "Bảo hành phần cứng toàn diện 03 tháng / Miễn phí cài đặt phần mềm") == []


@pytest.mark.parametrize(("text", "expected"), [
    ("GARDEN STUDIO | SEA-VIEW POOL", ["sea"]),
    ("front view 🐉 2 mins walk to Dragon Bridge", []),
    ("🌊 River view 🏊 Swimming pool on the 3rd floor", ["river"]),
    ("near Han River with great open views", []),
])
def test_graded_view_context_errors(text, expected):
    assert _codes("view", text) == expected


def test_shared_dryer_is_not_laundry_service():
    codes = _codes("amenities", "washer + shared dryer – convenient laundry setup")
    assert "dryer" in codes and "laundry_service" not in codes


@pytest.mark.parametrize("text", [
    "giảm giá cho khách thuê dài hạn", "ưu đãi thuê dài hạn",
    "discount for long-term tenants",
])
def test_lease_customer_and_discount_phrases_are_not_offers(text):
    assert _codes("lease_type", text) == []


@pytest.mark.parametrize(("field", "text", "expected"), [
    ("water_unit", "bao điện nước", ["included"]),
    ("electricity_unit", "bao điện nước", ["included"]),
    ("water_unit", "bao nước", ["included"]),
    ("water_unit", "đã bao gồm điện nước", ["included"]),
    ("electricity_unit", "đã bao gồm điện nước", ["included"]),
    ("water_unit", "utilities included", ["included"]),
    ("water_unit", "water included", ["included"]),
    ("water_unit", "water not included", []),
    ("water_unit", "chưa bao gồm nước", []),
    ("water_unit", "không bao nước", []),
])
def test_utility_inclusion_requires_an_affirmative_phrase(field, text, expected):
    assert _codes(field, text) == expected


def test_utility_evidence_snippet_starts_at_a_word_boundary():
    hit = match_field("electricity_unit", "bao gồm phí quản lý, điện nước tính riêng")[0]
    assert hit["code"] == "metered"
    assert hit["snippet"].startswith("bao gồm")


def test_negated_inclusion_does_not_erase_a_positive_water_rate():
    text = "water: Charged separately at government rates. Utilities are not included in the monthly rent"
    assert _codes("water_unit", text) == ["state_price"]


def test_negated_inclusion_does_not_erase_a_positive_electricity_rate():
    assert _codes("electricity_unit", "electricity not included; điện 3.5k/số") == ["per_kwh"]


def test_negated_water_inclusion_alone_has_no_code():
    assert _codes("water_unit", "nước không bao gồm") == []
