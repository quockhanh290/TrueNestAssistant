"""Synthetic regressions for the client-request reader (never use raw FB posts)."""
import datetime as dt
import pytest
from zoneinfo import ZoneInfo

from broker_clients import client_request
from broker_clients.client_request import is_renter_request, parse_client_request
from intake.parser import parse_query


@pytest.mark.parametrize(("query", "expected"), [
    ("cho xem tin 2PN dưới 15tr", {"bedrooms": 2.0, "max_price": 15_000_000.0}),
    ("tìm tin ở Sơn Trà", {"district": "Sơn Trà"}),
    ("tin có pet", {"pet_friendly": True}),
    ("tin không pet", {"pet_friendly": False}),
    ("tin còn trống", {"status": "active"}),
    ("tin đã cho thuê", {"status": "rented"}),
    ("lọc tin từ 10tr đến 15tr", {"min_price": 10_000_000.0, "max_price": 15_000_000.0}),  # coordinator ruling 24/10 (SMALLFIX gate round 2): both ends of every "từ X đến Y"
    ("tìm căn 1PN", {"bedrooms": 1.0}),
    ("xem studio", {"bedrooms": 0.0, "property_type": "studio"}),
    ("xem 1PN, không phải studio", {"bedrooms": 1.0}),
    ("tin ở Hải Châu", {"district": "Hải Châu"}),
    ("xem căn villa", {"property_type": "villa"}),
    ("cho xem phòng", {"property_type": "room"}),
    ("căn hộ có pet ở Sơn Trà", {"district": "Sơn Trà", "pet_friendly": True, "property_type": "apartment"}),
    ("tin chung cư", {"property_type": "apartment"}),
    ("tìm nhà dưới 8tr", {"max_price": 8_000_000.0, "property_type": "house"}),
    ("lọc 3PN", {"bedrooms": 3.0}),
    ("tin penthouse", {}),
    ("xem tin còn trống ở Cẩm Lệ", {"district": "Cẩm Lệ", "status": "active"}),
    ("tin đã thuê 2PN", {"bedrooms": 2.0, "status": "rented"}),
    ("tìm 1PN trên 10tr", {"bedrooms": 1.0, "min_price": 10_000_000.0}),
    ("lọc tin 8-12tr", {"min_price": 8_000_000.0, "max_price": 12_000_000.0}),
    ("xem căn hộ", {"property_type": "apartment"}),
    ("tin có nuôi pet", {"pet_friendly": True}),
    ("tin cấm pet", {"pet_friendly": False}),
    ("tìm tin ở Ngũ Hành Sơn", {"district": "Ngũ Hành Sơn"}),
])
def test_parse_query_broker_contract_is_pinned(query, expected):
    assert parse_query(query) == expected


@pytest.mark.parametrize("text", [
    "Cần căn 2PN, không phải studio, ngân sách 12 triệu/tháng.",
    "Looking for a 1 bedroom apartment, NOT studio, max $500/month.",
    "Need 2-bedroom; no studios please; budget 15 mil monthly.",
    "Cần thuê 3PN, khong thue studio, tối đa 20tr/tháng.",
    "Tìm căn 1PN, khong phai studio, budget 10 mln.",
])
def test_negated_studio_never_becomes_studio(text):
    got = parse_client_request(text)
    assert got.get("bedrooms") != 0
    assert got.get("property_type") != "studio"


def test_plain_studio_is_still_a_studio():
    got = parse_client_request("Đang tìm studio gần biển, budget 7tr/tháng")
    assert got["bedrooms"] == 0
    assert got["property_type"] == "studio"


@pytest.mark.parametrize(("text", "bedrooms", "options"), [
    ("Looking for studio or 1 bedroom.", 0, [0, 1]),
    ("Cần căn 1-2 phòng ngủ.", 1, [1, 2]),
    ("Need 2 to 3 phong ngu.", 2, [2, 3]),
    ("Need one bedroom with balcony.", 1, [1]),
    ("Looking for 2br or 2 bed.", 2, [2]),
])
def test_bedroom_options_preserve_ranges_and_english(text, bedrooms, options):
    got = parse_client_request(text)
    assert got["bedrooms"] == bedrooms
    assert got["bedroom_options"] == options


@pytest.mark.parametrize(("text", "minimum", "maximum"), [
    ("Budget up to 20,000,000 VND per month", None, 20_000_000),
    ("Tối đa 10.000.000 mỗi tháng", None, 10_000_000),
    ("Khoảng 8-12 tr/tháng", 8_000_000, 12_000_000),
    ("Around 9 mil monthly, tops 11 mln", None, 11_000_000),
    ("Budget 6 tr, can stretch to 9 triệu", None, 9_000_000),
    ("Max $500/month", None, 13_000_000),
    ("Budget 350 usd, ceiling $450 monthly", None, 11_700_000),
])
def test_budget_variants_and_widest_cap(text, minimum, maximum):
    got = parse_client_request(text)
    assert got.get("min_price") == minimum
    assert got.get("max_price") == maximum


@pytest.mark.parametrize("text", [
    "A weekly rate is 4 tr/week; I have no monthly budget yet.",
    "Giá 900k mỗi đêm, chưa có ngân sách tháng.",
    "Tôi cần căn yên tĩnh gần trường, chưa chốt tài chính.",
])
def test_daily_weekly_and_tr_prefixes_do_not_create_monthly_budget(text):
    assert "max_price" not in parse_client_request(text)


@pytest.mark.parametrize(("text", "want"), [
    ("Tìm căn hộ 1PN, cho thuê tháng.", True),
    ("Does anyone have a house for rent? Need pet friendly.", True),
    ("Cần tìm villa 3PN cho thuê 6 tháng.", True),
    ("Looking for a room; please DM options.", True),
    ("Owner: apartment available now, 12tr, contact Zalo 0905000000.", False),
    ("For rent: furnished studio, 7tr/month. Inbox me.", False),
    ("Agent has many listings, message me for viewing, 10tr.", False),
    ("Visa service available this week; contact us.", False),
    ("Cần thuê cả toà nhà nhiều phòng để vận hành cho thuê lại.", False),
])
def test_renter_request_detection(text, want):
    assert is_renter_request(text) is want


def test_area_landmark_and_negation():
    assert parse_client_request("Tìm căn gần Dragon Bridge") ["district"] == "Hải Châu"
    # FILTER13: Furama is a sourced landmark (data/buildings.json).
    assert parse_client_request("Cần căn gần Furama")["district"] == "Ngũ Hành Sơn"
    got = parse_client_request("Looking for 1BR, not My An, near the beach")
    assert got.get("ward") != "Mỹ An"
    assert got.get("district") != "Ngũ Hành Sơn"


def test_phone_and_measurements_are_never_monthly_budget():
    got = parse_client_request("Need a flat, budget 7 to 8 million monthly; call +84 905 123 456; 200m from the beach; size 45 m2.")
    assert got["min_price"] == 7_000_000
    assert got["max_price"] == 8_000_000


@pytest.mark.parametrize(("text", "maximum"), [
    ("Budget 4.500-5.000 trieu per month", 5_000_000),
    ("Rent is 5m monthly", 5_000_000),
])
def test_money_suffix_and_thousand_million_notation(text, maximum):
    assert parse_client_request(text)["max_price"] == maximum


@pytest.mark.parametrize("text", [
    "Weekly price is 4 million for the whole week.",
    "Rate 3tr a week, still deciding monthly budget.",
    "Gia 2 tr moi tuan.",
    "5 million per person, for two people.",
])
def test_non_monthly_and_per_person_price_do_not_become_monthly_budget(text):
    got = parse_client_request(text)
    assert "max_price" not in got


def test_per_person_price_is_exposed_without_monthly_budget():
    got = parse_client_request("Budget 5 million per person for 2 people")
    assert got["price_per_person"] == 5_000_000
    assert got["price_for_people"] == 10_000_000
    assert "max_price" not in got


def test_all_areas_and_generic_area_negations_are_preserved():
    got = parse_client_request("Looking in Hai Chau, Son Tra or My An; avoid Son Tra, except My An.")
    assert got["areas"] == [
        {"name": "Hải Châu", "district": "Hải Châu", "ward": "Hải Châu"},
    ]
    assert got["excluded_areas"]
    assert got["district"] == "Hải Châu"


@pytest.mark.parametrize(("text", "minimum", "options"), [
    ("Need 2-4 bedrooms", 2, [2, 3, 4]),
    ("Looking for 2BHK", 2, [2]),
    ("Need a two-room apartment", 2, [2]),
])
def test_bedroom_range_bhk_and_room_words(text, minimum, options):
    got = parse_client_request(text)
    assert got["bedrooms"] == minimum
    assert got["bedroom_options"] == options


def test_property_options_and_type_negation():
    got = parse_client_request("Studio or apartment is fine, but no house.")
    assert got["property_type_options"] == ["studio", "apartment"]
    # The primary type is the first acceptable type stated by the renter.
    assert got["property_type"] == "studio"
    assert "house" in got["excluded_property_types"]
    assert parse_client_request("No apartments; whole house only.")["property_type"] == "house"


@pytest.mark.parametrize(("text", "want"), [
    ("Can thue a 1BR near the beach", True),
    ("Dang tim a room for next month", True),
    ("Available now: apartment 10tr at Hai Chau, call 0905123456", False),
])
def test_renter_signals_cover_vietnamese_and_supply(text, want):
    assert is_renter_request(text) is want


def test_move_in_requires_a_date_phrase_and_pet_variants_are_recognised(monkeypatch):
    calgary = dt.datetime(2026, 10, 19, 11, 30, tzinfo=ZoneInfo("America/Edmonton"))
    monkeypatch.setattr(client_request.vntime, "now", lambda: calgary.astimezone(client_request.vntime.VN_TZ))
    got = parse_client_request("Looking near the beach from the beach road, move in from 15 November, with my dog.")
    assert got["move_in"] == "2026-11-15"
    assert got["pets"] == "allowed"
    assert parse_client_request("Need a room, no pets.")["pets"] == "none"


def test_studio_is_not_dropped_or_allowed_to_lower_an_explicit_bedroom():
    assert parse_client_request("Need a studio apartment") ["property_type"] == "studio"
    got = parse_client_request("Need a 1 bedroom apartment; studio photos are okay.")
    assert got["bedrooms"] == 1
    assert got["bedroom_options"] == [1]


@pytest.mark.parametrize(("text", "bedrooms", "kind"), [
    ("Need a two-room apartment with one living room and one bedroom.", 1, "apartment"),
    ("Need a one-room apartment.", 0, "apartment"),
    ("Need an apartment with a living room and bathroom.", None, "apartment"),
])
def test_room_words_do_not_turn_a_home_into_a_rented_room(text, bedrooms, kind):
    got = parse_client_request(text)
    assert got["property_type"] == kind
    assert got.get("bedrooms") == bedrooms


def test_full_per_person_ranges_keep_both_ends_and_party_total():
    got = parse_client_request("Budget is 4,500,000 - 5,000,000 VND per person for 2 people.")
    assert got["price_per_person"] == 5_000_000
    assert got["price_per_person_range"] == [4_500_000, 5_000_000]
    assert got["price_for_people"] == 10_000_000
    assert got["price_for_people_range"] == [9_000_000, 10_000_000]
    assert "max_price" not in got


@pytest.mark.parametrize(("text", "low", "high"), [
    ("Budget 250-350 dollars per month", 6_500_000, 9_100_000),
    ("Budget 4,500,000 - 5,000,000 VND monthly", 4_500_000, 5_000_000),
])
def test_currency_ranges_keep_the_upper_end(text, low, high):
    got = parse_client_request(text)
    assert got["min_price"] == low
    assert got["max_price"] == high


def test_vnd_amount_beats_a_parenthesized_usd_conversion():
    got = parse_client_request("Budget 7.8 million VND monthly (about $300).")
    assert got["max_price"] == 7_800_000


def test_non_monthly_total_is_kept_with_its_period_not_as_monthly_budget():
    got = parse_client_request("Total 6 million for 2 weeks.")
    assert "max_price" not in got
    assert got["period_price"] == {"amount": 6_000_000, "period": "2_weeks"}


def test_area_negation_window_and_landmark_granularity():
    got = parse_client_request("Looking near FPT, but khong can o Son Tra and tranh khu An Thuong.")
    assert got.get("district") != "Sơn Trà"
    assert all(area.get("district") != "Sơn Trà" for area in got.get("areas", []))
    assert {area["name"] for area in got["excluded_areas"]} == {"Sơn Trà", "An Thuong"}
    assert parse_client_request("Ngoai Son Tra thi Hai Chau cung duoc.")["district"] == "Sơn Trà"


def test_landmark_typo_and_canonical_ward_are_resolved_safely():
    assert parse_client_request("Need an apartment near FTP.")["district"] == "Ngũ Hành Sơn"
    got = parse_client_request("Looking in phuoc my.")
    assert got["ward"] == "An Hải"
    assert got["district"] == "Sơn Trà"


@pytest.mark.parametrize(("text", "want"), [
    ("Looking to rent a 1BR in Hai Chau under 9 million.", True),
    ("1BR, Hai Chau, budget 9 million.", True),
    ("For rent by owner: 1BR, Hai Chau, 9 million, address 12 Example Street.", False),
])
def test_renter_request_uses_seeking_signal_and_short_request_shape(text, want):
    assert is_renter_request(text) is want


def test_bare_foreign_phone_like_digits_never_become_a_budget():
    got = parse_client_request("Need a home near Hai Chau. Call 12345678; address 42 Example Road.")
    assert "max_price" not in got


# FILTER4 synthetic regressions.  These sentences are authored for the test;
# no lead text is copied into the repository.
@pytest.mark.parametrize("text", [
    "Need 2–3 bedrooms, budget 8–10 million monthly.",
    "Need 2—3 bedrooms, budget 8—10 million monthly.",
    "Budget 8~10 million monthly, need 2 to 3 bedrooms.",
])
def test_filter4_range_separators(text):
    got = parse_client_request(text)
    assert got["bedrooms"] == 2
    assert got["min_price"] == 8_000_000
    assert got["max_price"] == 10_000_000


@pytest.mark.parametrize("text", [
    "Need studio / a one bedroom apartment.",
    "Need an apartment, one bedroom, studio is also fine.",
    "A 1 bedroom or studio is fine.",
])
def test_filter4_studio_options_every_order_and_separator(text):
    got = parse_client_request(text)
    assert got["bedrooms"] == 0
    assert got["bedroom_options"] == [0, 1]


def test_filter4_bedroom_plus_room_total_and_negation():
    got = parse_client_request("Need 2+1 bedrooms, no 4 bedrooms, khong can 5 phong ngu.")
    assert got["bedrooms"] == 2
    assert got["bedroom_options"] == [2, 3]
    assert parse_client_request("Need apartment with two bedrooms and one study.")["bedrooms"] == 3


def test_filter4_thousand_range_survives_phone_stripping():
    got = parse_client_request("Budget 4.500.000-5.000.000 VND monthly; phone 0905123456.")
    assert got["min_price"] == 4_500_000
    assert got["max_price"] == 5_000_000


def test_filter4_greeting_is_not_a_per_person_price():
    got = parse_client_request("Moi nguoi, I need an apartment with budget 8 million monthly.")
    assert got["max_price"] == 8_000_000
    assert "price_per_person" not in got


def test_filter4_property_compounds_and_shared_villa_room_precedence():
    assert parse_client_request("Need apartments near the beach.")["property_type"] == "apartment"
    assert "house" not in parse_client_request("Need apartment with bathroom and living room.").get("property_type_options", [])
    assert parse_client_request("Need a room in a shared villa.")["property_type_options"] == ["room"]


def test_filter4_excluded_landmark_keeps_levels_and_ward_gets_district():
    excluded = parse_client_request("Need apartment, avoid FPT.")["excluded_areas"][0]
    assert {"name", "ward", "district"} <= set(excluded)
    got = parse_client_request("Need an apartment in Hoa Khanh.")
    assert got["ward"]
    assert got["district"] == "Liên Chiểu"


@pytest.mark.parametrize(("text", "wanted"), [
    ("Chinh chu cho thue apartment 9 million.", False),
    ("Looking to rent a realtor for paperwork.", False),
    ("Looking apartments near beach.", True),
    ("Any 2 bedroom available here?", True),
    ("A couple, dates of stay next month, near beach apartment.", True),
])
def test_filter4_renter_request_signals(text, wanted):
    assert is_renter_request(text) is wanted


def test_filter4_pet_possession_is_not_building_restriction():
    assert parse_client_request("Need a room; pets none.")["pets"] == "none"
    assert parse_client_request("Need apartment; no pets building.")["pets"] == "not_allowed"
    assert parse_client_request("Need a room with a small dog and a cat.")["pets"] == "allowed"


# FILTER5 synthetic regressions.  These examples are authored, not corpus text.
@pytest.mark.parametrize("text", [
    "Looking for somewhere from January; my work is nearby.",
    "Can tim a place after my current lease ends.",
    "Need a shared place with a quiet roommate.",
])
def test_filter5_renter_keeps_filter3_seeking_behaviour_without_nearby_dwelling(text):
    assert is_renter_request(text) is True


@pytest.mark.parametrize("text", [
    "Looking for a cleaner for my flat.",
    "Can tim nguoi cham soc cho meo cua toi.",
])
def test_filter5_renter_rejects_only_service_or_animal_objects(text):
    assert is_renter_request(text) is False


@pytest.mark.parametrize(("text", "options"), [
    ("Need 1 or 2 bedrooms.", [1, 2]),
    ("Can tim 1 hoac 2 phong ngu.", [1, 2]),
    ("Need 1/2 bedrooms.", [1, 2]),
    ("Need studio - 1 bedroom.", [0, 1]),
    ("Need studio / 1 bedroom.", [0, 1]),
    ("Need can ho2 phong ngu.", [2]),
    ("Can tim 2 ngu.", [2]),
])
def test_filter5_bedroom_alternatives_glued_and_short_vietnamese(text, options):
    got = parse_client_request(text)
    assert got["bedroom_options"] == options
    assert got["bedrooms"] == options[0]


def test_filter5_room_does_not_override_whole_house_and_boundaries_are_safe():
    assert parse_client_request("Need a whole house with a room for an office.")["property_type"] == "house"
    assert "room" not in parse_client_request("Need apartment with bathroom.").get("property_type_options", [])
    assert "house" not in parse_client_request("Need kitchen and toilet.").get("property_type_options", [])
    got = parse_client_request("Need apartment, do not take a house; do not send rooms.")
    assert {"house", "room"} <= set(got["excluded_property_types"])


def test_filter5_periods_are_not_monthly_and_monthly_wins():
    for text in ("Gia 700k cho 1 tuan.", "Rate is 700k for a week.", "700k/week, need a flat.", "700k per night, need a flat."):
        got = parse_client_request(text)
        assert "max_price" not in got
        assert "period_price" in got
    got = parse_client_request("700k per night; monthly budget is 8 million.")
    assert got["max_price"] == 8_000_000


def test_filter5_pet_and_excluded_area_granularity():
    assert parse_client_request("No pets please; need a room.")["pets"] == "not_allowed"
    assert parse_client_request("I keep no pets; need a room.")["pets"] == "none"
    assert parse_client_request("Need a pet-friendly apartment; I have a cat.")["pets"] == "allowed"
    got = parse_client_request("Need an apartment in Son Tra, except My Khe.")
    assert got["district"] == "Sơn Trà"
    excluded = got["excluded_areas"][0]
    assert excluded["district"] == "Sơn Trà"
    assert excluded["level"] == "landmark"


# FILTER6 synthetic regressions.  These examples are authored, not corpus text.
def test_filter6_seeking_for_a_friend_or_broker_with_a_home_goal_is_a_renter():
    assert is_renter_request("Looking for an apartment for my friend.") is True
    assert is_renter_request("Can tim cho ban toi can ho 1 phong ngu.") is True
    assert is_renter_request("Looking for a broker to find me an apartment.") is True
    assert is_renter_request("Looking for a broker for paperwork.") is False


def test_filter6_vietnamese_apartment_glued_to_a_number_is_a_type():
    assert parse_client_request("Can tim can ho2 phong ngu.")["property_type"] == "apartment"


def test_filter6_period_labels_stay_with_their_own_amount():
    got = parse_client_request("Rate 700k/night or 8 million monthly.")
    assert got["period_price"] == {"amount": 700_000, "period": "night"}
    assert got["max_price"] == 8_000_000


def test_filter6_pet_possession_and_building_demands_are_distinct():
    assert parse_client_request("Need a room; no pets, moving next month.")["pets"] == "none"
    assert parse_client_request("We have no pets; need a room.")["pets"] == "none"
    assert parse_client_request("Can tim phong, khong co thu cung.")["pets"] == "none"
    assert parse_client_request("Can tim phong, khong nuoi thu cung.")["pets"] == "none"
    assert parse_client_request("Can tim phong, có con mèo.")["pets"] == "allowed"
    assert parse_client_request("Can tim phong, có chó.")["pets"] == "allowed"
    assert parse_client_request("Can tim phong, nuôi mèo.")["pets"] == "allowed"
    assert parse_client_request("Need a no pets building.")["pets"] == "not_allowed"


@pytest.mark.parametrize("text", [
    "Can tim can ho, khong lay nha.",
    "Can tim can ho, khong tim phong.",
    "Can tim can ho, dung gui nha.",
    "Can tim can ho, khong can phong.",
])
def test_filter6_vietnamese_type_negation_excludes_the_type(text):
    got = parse_client_request(text)
    assert got["property_type"] == "apartment"
    assert {"house", "room"} & set(got["excluded_property_types"])


@pytest.mark.parametrize("text", [
    "Need an apartment with nha bep and nha ve sinh.",
    "Need an apartment near a toa nha; chu nha will show it.",
    "Can tim can ho, khong phai ca nha.",
    "Need an apartment with phong tam, phong khach and phong ve sinh.",
])
def test_filter6_vietnamese_building_and_room_compounds_are_not_types(text):
    got = parse_client_request(text)
    assert got["property_type"] == "apartment"
    assert got["property_type_options"] == ["apartment"]


@pytest.mark.parametrize("text", [
    "Need an apartment; do not need to be in FPT.",
    "Need an apartment far from My Khe.",
    "Can tim can ho xa FPT.",
])
def test_filter6_negative_landmark_intent_is_not_an_accepted_area(text):
    got = parse_client_request(text)
    assert "district" not in got
    assert got["excluded_areas"]


# FILTER7 synthetic regressions. These examples are authored, not corpus text.
@pytest.mark.parametrize("text", [
    "Rate is 700k for the whole week.",
    "Rate is 700k for the week.",
    "Rate is 700k for the 2 weeks.",
    "Rate is 700k for 45 days.",
])
def test_filter7_period_labels_can_follow_a_short_phrase(text):
    got = parse_client_request(text)
    assert "max_price" not in got
    assert got["period_price"]["amount"] == 700_000


@pytest.mark.parametrize("text", [
    "The 700k rate is charged per person per month.",
    "The 700k rate is charged per person a month.",
])
def test_filter7_per_person_label_can_follow_a_short_phrase(text):
    got = parse_client_request(text)
    assert "max_price" not in got
    assert got["price_per_person"] == 700_000


def test_filter7_each_period_label_binds_to_the_nearest_amount_only():
    got = parse_client_request("700k for a week or 900k for a week.")
    assert "max_price" not in got
    assert got["period_price"] == {"amount": 900_000, "period": "week"}


def test_filter7_total_money_context_and_filter6_nightly_monthly_boundary():
    assert parse_client_request("4,500,000 VND in total.")["max_price"] == 4_500_000
    got = parse_client_request("Rate 700k/night or 8 million monthly.")
    assert got["period_price"] == {"amount": 700_000, "period": "night"}
    assert got["max_price"] == 8_000_000


@pytest.mark.parametrize("text", [
    "Need a place; no hotel apartment.",
    "Need a place; no serviced apartment.",
    "Can tim cho o, khong lay can ho khach san.",
])
def test_filter7_refusing_an_apartment_subkind_does_not_exclude_apartments(text):
    assert "apartment" not in parse_client_request(text).get("excluded_property_types", [])


# FILTER8 synthetic regressions. These examples are authored, not corpus text.
def test_filter8_repeated_equal_amounts_share_the_single_period_label():
    got = parse_client_request("Maximum 4 million, no more than 4 million per week.")
    assert "max_price" not in got
    assert got["period_price"] == {"amount": 4_000_000, "period": "week"}


@pytest.mark.parametrize(("text", "amount", "period"), [
    ("Budget 120 to 180 USD for 10 days.", 4_680_000, "10_days"),
    ("Can tim cho o 6-8 trieu cho 2 tuan.", 8_000_000, "2_weeks"),
])
def test_filter8_a_range_is_one_price_for_its_period(text, amount, period):
    got = parse_client_request(text)
    assert "max_price" not in got
    assert got["period_price"] == {"amount": amount, "period": period}


@pytest.mark.parametrize(("text", "maximum"), [
    ("Up to 11-12,000,000 VND (in total).", 12_000_000),
    ("Khoang 9-10.000.000d tong.", 10_000_000),
])
def test_filter8_shared_unit_total_ranges_are_monthly_caps(text, maximum):
    got = parse_client_request(text)
    assert got["max_price"] == maximum
    assert "period_price" not in got


def test_filter8_unaccented_everyone_and_sentence_boundaries_are_not_per_person():
    got = parse_client_request("Budget 5 million. Xin chao moi nguoi, cam on moi nguoi.")
    assert got["max_price"] == 5_000_000
    assert "price_per_person" not in got


# FILTER9 synthetic regressions. These sentences are authored, not corpus text.
def test_filter9_phone_replacement_keeps_the_per_person_window_aligned():
    got = parse_client_request("Call 0912345678; ngan sach 3 trieu m\u1ed7i ng\u01b0\u1eddi.")
    assert got["price_per_person"] == 3_000_000
    assert "max_price" not in got


@pytest.mark.parametrize(("text", "amount", "period"), [
    ("Price $121 - $171 for 12 days.", 4_446_000, "12_days"),
    ("USD 301 - USD 401 per week.", 10_426_000, "week"),
])
def test_filter9_currency_on_both_range_ends_is_one_period_price(text, amount, period):
    got = parse_client_request(text)
    assert got["period_price"] == {"amount": amount, "period": period}
    assert "max_price" not in got


@pytest.mark.parametrize("text", [
    "Gia 3tr moi nguoi.",
    "Gia 3tr cho moi nguoi.",
])
def test_filter9_unaccented_per_person_label_must_be_adjacent_to_the_amount(text):
    got = parse_client_request(text)
    assert got["price_per_person"] == 3_000_000
    assert "max_price" not in got


@pytest.mark.parametrize("text", [
    "Gia 3tr xin chao moi nguoi.",
    "Gia 3tr, cam on moi nguoi.",
])
def test_filter9_unaccented_greetings_are_never_per_person_labels(text):
    got = parse_client_request(text)
    assert got["max_price"] == 3_000_000
    assert "price_per_person" not in got


# FILTER10 synthetic regressions. These sentences are authored, not corpus text.
@pytest.mark.parametrize(("text", "months"), [
    ("Need a room, o 3 thang.", 3),
    ("Need a room, thue 6 thang.", 6),
    ("Need a room, can o khoang 2 thang.", 2),
    ("Need a room for 1 month.", 1),
    ("Need a room for 3 months.", 3),
    ("Need a room, 6-month contract.", 6),
    ("Need a room, 6 month lease.", 6),
    ("Need a room from March to May.", 3),
    ("Need a room for 1 year.", 12),
    ("Need a room for 12 months.", 12),
    ("Need a room nua nam.", 6),
])
def test_filter10_stay_length_is_the_requested_duration(text, months):
    assert parse_client_request(text)["lease_months"] == months


@pytest.mark.parametrize("text", [
    "Need a room for 2 weeks.",
    "Need a room for 10 ngay.",
    "Budget 400 per month.",
])
def test_filter10_short_stays_and_price_periods_are_not_lease_lengths(text):
    assert "lease_months" not in parse_client_request(text)


def test_filter10_long_term_is_qualitative_only():
    got = parse_client_request("Need a long term apartment.")
    assert "lease_months" not in got
    assert got["lease_note"] == "long_term"


@pytest.mark.parametrize(("text", "district", "ward"), [
    ("Need an apartment near Golden Bay.", "Sơn Trà", "Sơn Trà"),
    ("Need an apartment near FPT Plaza.", "Ngũ Hành Sơn", "Ngũ Hành Sơn"),
])
def test_filter10_sourced_landmarks_resolve_to_existing_area_levels(text, district, ward):
    got = parse_client_request(text)
    assert got["district"] == district
    assert got["ward"] == ward


def test_filter10_explicit_area_wins_over_a_landmark():
    got = parse_client_request("Need an apartment in Hai Chau near Golden Bay.")
    assert got["district"] == "Hải Châu"
    assert got["ward"] == "Hải Châu"


def test_filter10_dollar_range_with_a_sign_on_each_end_keeps_both_ends():
    got = parse_client_request("Budget $400 - $500 per month.")
    assert got["min_price"] == 10_400_000
    assert got["max_price"] == 13_000_000


# FILTER11 synthetic regressions.  These sentences are authored, not corpus text.
def test_filter11_landmarks_add_to_explicit_areas_instead_of_replacing_them():
    got = parse_client_request("Can thue o An Hai hoac An Thuong.")
    assert len(got["areas"]) >= 2


def test_filter11_bach_dang_landmark_is_not_the_tail_of_tran_bach_dang_street():
    got = parse_client_request("Need an apartment on Tran Bach Dang street.")
    assert "areas" not in got


@pytest.mark.parametrize(("text", "months"), [
    ("Need a 1-2 month contract.", 1), ("Need a 3-6 month lease.", 3),
    ("Need a 3-12 month contract.", 3), ("Need a 6 to 12 month lease.", 6),
    ("Need a 6 hoac 12 month contract.", 6), ("Need a 3-6-12 month lease.", 3),
    ("Need a 3, 6 or 9 month contract.", 3), ("Need a one month rental.", 1),
    ("Need a two months rental.", 2), ("Duration: 2 months.", 2),
    ("Need a 2-month rental.", 2), ("Minimum 3 months.", 3),
    ("At least 6 months.", 6), ("Need 6+ months.", 6),
    ("Need a 1-2 nam lease.", 12),
])
def test_filter11_stay_lengths_choose_the_lowest_requested_duration(text, months):
    assert parse_client_request(text)["lease_months"] == months


@pytest.mark.parametrize("text", [
    "Khong nhan hop dong 3-6-12 thang.", "No 12 month lease.",
    "Need to o 3 tuan; tra tien 1 thang.",
])
def test_filter11_negated_and_weekly_stays_do_not_set_lease_months(text):
    assert "lease_months" not in parse_client_request(text)


@pytest.mark.parametrize(("text", "area_count"), [
    ("Near Panoma.", 1), ("Near Nam Viet A.", 1),
    ("Near FPT City.", 1), ("Near Wyndham Soleil.", 1),
    ("Near Song Han.", 2), ("Near Dragon Bridge.", 2), ("Near Bach Dang.", 2),
])
def test_filter11_sourced_landmarks_have_their_catalogued_areas(text, area_count):
    assert len(parse_client_request(text)["areas"]) >= area_count


# FILTER12 synthetic regressions. These sentences are authored, not corpus text.
@pytest.mark.parametrize(("text", "months"), [
    ("Need a 1\u20133 month lease.", 1),
    ("Need a 2\u20144 month lease.", 2),
    ("Need a 3~5 month lease.", 3),
    ("Need a 3 den 5 month lease.", 3),
    ("Need a 3 toi 5 month lease.", 3),
    ("Need a 3->5 month lease.", 3),
    ("Need a 3 hoac 5 month lease.", 3),
    ("Need a 3, 5 month lease.", 3),
])
def test_filter12_range_separators_choose_the_lower_bound(text, months):
    assert parse_client_request(text)["lease_months"] == months


@pytest.mark.parametrize(("text", "months"), [
    ("Need a 1,5 thang lease.", 1),
    ("Need a 2.5 month lease.", 2),
])
def test_filter12_decimal_stays_round_down_to_whole_months(text, months):
    assert parse_client_request(text)["lease_months"] == months


@pytest.mark.parametrize("text", [
    "Need a room on ngay 3 thang 10.", "Need a room tu thang 10.",
    "Need a room dau thang 10.", "Need a room for a 3 years old child.",
    "Need a room for a 3-year-old child.", "Need a room for a 3 yo child.",
    "Need a room for 1/2 month.",
])
def test_filter12_dates_ages_and_fractions_are_not_stay_lengths(text):
    assert "lease_months" not in parse_client_request(text)


def test_filter12_deposit_months_do_not_hide_the_actual_stay():
    got = parse_client_request("Need a room for 3 months; deposit 1 month and upfront 1 month.")
    assert got["lease_months"] == 3


def test_filter12_pet_negation_does_not_cancel_a_later_duration():
    assert parse_client_request("Need a room; no pets. Need 3 months.")["lease_months"] == 3


def test_filter12_week_minimum_is_not_a_month_duration():
    assert "lease_months" not in parse_client_request("Need a room, minimum 2 weeks or 1 month.")


def test_filter12_commercial_premises_are_not_housing_requests():
    text = "Can thue mat bang kinh doanh trong 3 thang."
    assert is_renter_request(text) is False
    assert parse_client_request(text) == {}


def test_filter12_east_bank_han_river_uses_only_its_sourced_east_area():
    got = parse_client_request("Need an apartment on the east side of Han River.")
    assert got["areas"] == [{"name": "Han River", "district": "Sơn Trà", "ward": "An Hải"}]


def test_filter12_panorama_view_is_not_a_landmark_but_panoma_is_a_catalog_alias():
    assert parse_client_request("Need panorama view in Hai Chau.")["areas"] == [
        {"name": "Hải Châu", "district": "Hải Châu", "ward": "Hải Châu"}
    ]
    assert parse_client_request("Need near Panoma.")["district"] == "Ngũ Hành Sơn"


def test_filter12_wyndham_uses_catalog_and_ward_merge_table():
    # data/building_catalog.json buildings[2] -> Phước Mỹ;
    # data/danang_ward_map.json maps Phước Mỹ to An Hải.
    got = parse_client_request("Need an apartment near Wyndham Soleil.")
    assert got["district"] == "Sơn Trà"
    assert got["ward"] == "An Hải"


@pytest.mark.parametrize("text", [
    "Need an apartment; khong muon Son Tra or My An.",
    "Need an apartment; avoid Son Tra and My An.",
    "Need an apartment; do not send Son Tra or My An.",
    "Need an apartment; not near Son Tra or My An.",
])
def test_filter12_excluded_places_never_enter_wanted_areas(text):
    got = parse_client_request(text)
    assert "areas" not in got
    assert len(got["excluded_areas"]) == 2


@pytest.mark.parametrize("text", [
    "Need an apartment with wifi FPT.", "Need an apartment with FPT Telecom.",
    "I visited FPT City last year.", "I went to FPT City last year.",
])
def test_filter12_provider_and_past_visit_fpt_are_not_wanted_areas(text):
    assert "areas" not in parse_client_request(text)


@pytest.mark.parametrize("text", ["Need an apartment downtown.", "Need an apartment in city centre.", "Can tim can ho trung tam."])
def test_filter12_city_center_terms_mean_hai_chau(text):
    assert parse_client_request(text)["district"] == "Hải Châu"
