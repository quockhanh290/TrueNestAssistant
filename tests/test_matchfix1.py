"""MATCHFIX1: studio read from a price-table ad, "or less" read as approx, villa as house.

Real tin text below is copied from the RID export (tg_listings ids in each comment).
"""
import os
import sqlite3

import pytest

import db
from broker_clients.client_request import read_budget
from db import matching, renter, renter_scan
from intake.parser import parse_property_type

# tg:be83759e155b - 2-bedroom home at Monarchy; the footer is a price list of OTHER homes.
TIN_MONARCHY = (
    "\U0001F337 A SPACIOUS 2-BEDROOM HOME AT MONARCHY \U0001F3E1 ⸻ * Prime location near the Han River & "
    "Dragon Bridge \U0001F306 * Fully furnished * Modern & comfortable living space * Spacious 2-bedroom "
    "layout * Swimming pool & gym * Close to cafés, restaurants & convenience stores \U0001F4B5 "
    "Flexible payment options ⸻ ✅ If you need to find a house, villa or apartment in Da Nang at "
    "all price ranges, please contact me. I will support the search for free. ❌ List of available "
    "apartments in Da Nang (not limited to this building): \U0001F449 Studio: < 10M \U0001F449 1 Bedroom: "
    "8–15M | 15–20M \U0001F449 2 Bedroom: 10–20M \U0001F4DE Contact my Zalo / WhatsApp: "
    "\U0001F4F2 Telegram: @Asta_ApartmentDN")
# tg:1228f38792c1 - 1,2,3 bedroom apartment for rent; footer lists "Studio: under 10M".
TIN_AN_THUONG = (
    "\U0001F3E1 1,2,3 BEDROOM APARTMENT FOR RENT – NEAR AN THUONG, MY AN \U0001F30A ₫2 - 50507 "
    "\U0001F3E1 1,2,3 BEDROOM APARTMENT FOR RENT – NEAR AN THUONG, MY AN \U0001F30A \U0001F4CD Pham "
    "huu kinh , Da Nang ✨ Fully furnished, modern & cozy ✨ Bright and comfortable living space "
    "✨ Prime location near My Khe Beach ✨ Close to cafés, restaurants & convenience stores "
    "✨ Suitable for short-term & long-term stays —————— ✅ Looking for a "
    "house, villa or apartment in Da Nang? I can help you find the right place for free. ❌ Available "
    "apartment list in Da Nang: \U0001F449 Studio: under 10M \U0001F449 1 Bedroom: 8–15M | 15–20M "
    "\U0001F449 2 Bedroom: 10–20M Join my Telegram group to explore more apartments for rent in Da Nang! "
    "\U0001F37A Link: https://t.me/+T72zKrbOaBczZDU1 \U0001F4DE Contact my Zalo / WhatsApp: \U0001F4F2 "
    "Telegram: @Chunghome")
# tg:b5fb3f738c96 - a real studio.
TIN_STUDIO = (
    "\U0001F525 GIANG VĂN MINH – HẢI CHÂU | STUDIO | 6.5M ₫65 \U0001F525 GIANG VĂN "
    "MINH – HẢI CHÂU | STUDIO | 6.5M \U0001F4CD Giang Văn Minh, Hải Châu "
    "\U0001F4B0 6.5M VND/month \U0001F9FA Private washing machine | \U0001F4F6 WiFi | \U0001F6D7 Elevator "
    "\U0001F30D Foreign tenants welcome ✨ Convenient location with essential amenities – great value!")
# tg:6857d1389c0d - a real studio whose site header says "1 phong ngu": must stay studio.
TIN_STUDIO_1PN = (
    "1 phòng ngủ 1 phòng tắm Căn hộ/Chung cư cao cấp\n"
    "₫11,000,000\n\n\U0001F3E1 STUDIO 35M² FULLY FURNISHED – AN THUONG 29\n\n"
    "\U0001F4CD Address: An Thuong 29 Street\n\n✨ 35m², fully furnished, large window")


def _type(text):
    return parse_property_type(text, listing=True)[0]


def test_two_bedroom_home_with_studio_price_list_is_apartment():
    assert _type(TIN_MONARCHY) == "apartment"


def test_multi_bedroom_apartment_with_studio_price_list_is_apartment():
    assert _type(TIN_AN_THUONG) == "apartment"


def test_two_bedroom_count_beats_a_studio_word_without_price_table():
    assert _type("Cho thue 2 PN full noi that, gan bien. Studio cung co san.") != "studio"
    assert _type("2-bedroom apartment for rent, also studio 6M") == "apartment"


def test_real_studios_stay_studio():
    assert _type(TIN_STUDIO) == "studio"
    assert _type(TIN_STUDIO_1PN) == "studio"           # "1 phong ngu" header is not a 2+ bedroom count
    assert _type("Studio: 6tr/thang, An Thuong") == "studio"


# ---- Bug 2: "or less" is a ceiling, never "about" ----

@pytest.mark.parametrize("text", [
    "18 million VND or less",
    "around 18 million or less",
    "around $18 million VND or less",
    "budget 18 million VND or below",
    "about 18m a month or less",
    "18 million ₫/month or less",
    "khoảng 18 triệu đổ lại",
    "tầm 18tr trở xuống",
])
def test_ceiling_words_win_over_around(text):
    got = read_budget(text)
    assert got["max_price"] == 18_000_000
    assert got["budget_approx"] is False
    assert got["min_price"] is None


def test_plain_around_stays_approximate():
    assert read_budget("around 18 million")["budget_approx"] is True
    assert read_budget("tầm 18tr")["budget_approx"] is True


def _world(parsed, **client):
    db.get_or_create_broker(7301, "a", "A")
    listing = db.create_listing(7301, photo_file_ids=["p1"], parsed=parsed, status="submitted")
    fields = {"areas": [{"district": "Hải Châu"}, {"district": "Sơn Trà"}],
              "property_type": "apartment", "accepted_bedrooms": [1, 2]}
    fields.update(client)
    rid = renter.create_request(7302, "R", fields, "x", path=None)
    return listing, renter_scan.bridge_request(rid)


@pytest.fixture
def fresh():
    path = os.environ["BOT_DB_PATH"]
    if os.path.exists(path):
        os.remove(path)
    db.init_db()
    renter.migrate(None)
    return path


def test_around_or_less_request_receives_cheap_apartment(fresh):
    budget = read_budget("around 18 million VND or less")
    fields = {"budget_max": budget["max_price"], "budget_approx": budget["budget_approx"]}
    _listing, mr_id = _world({"price_vnd": 8_500_000, "bedrooms": 1, "district": "Hải Châu",
                              "property_type": "apartment"}, **fields)
    assert renter_scan.prefilter_broker_ids(mr_id) == [7301]


# ---- Bug 3: villa is a house ----

def _hard(listing_type, client_type, price=60_000_000):
    listing = {"parsed": {"price_vnd": price, "bedrooms": 5, "district": "Sơn Trà",
                          "property_type": listing_type}}
    client = {"budget_max": 78_000_000, "accepted_bedrooms": ["4+"],
              "property_type": client_type, "district": "Sơn Trà"}
    return matching._passes_hard(listing, client)


def test_house_client_accepts_villa():
    assert _hard("villa", "house") is True


def test_villa_client_takes_villa_only():
    assert _hard("villa", "villa") is True
    assert _hard("house", "villa") is False


def test_apartment_client_rejects_villa():
    assert _hard("villa", "apartment") is False


def test_house_client_still_takes_house_and_rejects_apartment():
    assert _hard("house", "house") is True
    assert _hard("apartment", "house") is False


# ---- MATCHFIX1b: building-intro sentences do not cost a real studio its label ----
@pytest.mark.parametrize("text", [
    "Cho thue studio 6tr/thang An Thuong. Toà nhà còn studio, 1PN, 2PN",
    "Studio for rent 6M near My Khe. Building also has 2 bedroom units",
    "Studio 30m2 full noi that. Toa nha con studio / 1PN / 2PN gia tot",
])
def test_studio_with_building_unit_list_stays_studio(text):
    assert _type(text) == "studio"


@pytest.mark.parametrize("text", [
    "Cho thue can ho 2PN Monarchy. Bang gia: Studio, 1PN, 2PN",
    "Cho thue 2 PN full noi that, gan bien. Studio cung co san.",
    "Studio 6M. 2 bedroom apartment for rent near My Khe",
])
def test_own_multi_bedroom_count_still_beats_studio_word(text):
    assert _type(text) != "studio"


# ---- LO2RED: the studio-led unit list written one option per line (holdout grp:28524177797235757, studio at main) ----
def test_building_option_lines_led_by_studio_stay_studio():
    text = ("Toa can ho moi - Con Dau 18, Hoa Xuan\nChi tiet can ho / Apartment options:\n"
            "• Studio: 6 căn | 7.500.000đ/tháng\n• 1PN: 12 căn | 9.000.000đ/tháng\n"
            "• 2PN: 4 căn | 14.000.000đ/tháng\n• 2PN lớn – tầng tum: 1 căn")
    assert _type(text) == "studio"


@pytest.mark.parametrize("text", [
    # the home's own 2PN is stated in prose; the option lines below do not make it a studio
    "Cho thue can ho 2PN full noi that\n• Studio: 6tr\n• 2PN: 12tr",
    # a 2PN line that comes before any studio line is the home's size
    "• 2PN 70m2 full noi that\n• Studio gym tang 5",
])
def test_option_lines_do_not_hide_an_own_two_bedroom(text):
    assert _type(text) != "studio"


# ---- MATCHFIX1b: "or more" / "tro len" is a FLOOR ----
@pytest.mark.parametrize("text", [
    "khoang 15tr tro len", "từ 15 triệu trở lên", "15 million or more", "15 million VND and above",
    "15tr/thang tro len",
])
def test_open_ended_up_budget_is_a_floor(text):
    got = read_budget(text)
    assert got["min_price"] == 15_000_000 and got["max_price"] is None


def test_floor_and_ceiling_together():
    got = read_budget("15tr tro len, toi da 20tr")
    assert got["min_price"] == 15_000_000 and got["max_price"] == 20_000_000


@pytest.mark.parametrize("text", ["15 million or less", "15tr tro xuong", "khoang 15tr tro xuong"])
def test_open_ended_down_budget_stays_a_ceiling(text):
    got = read_budget(text)
    assert got["max_price"] == 15_000_000 and got["min_price"] is None


# ---- MATCHFIX1b: "tren 15tr" (above 15tr) is a FLOOR; "tren" before a non-amount is not a cue ----
@pytest.mark.parametrize("text", ["trên 15tr", "trên 15 triệu", "tren 15tr/thang", "can ho tren 15 trieu"])
def test_tren_before_amount_is_a_floor(text):
    got = read_budget(text)
    assert got["min_price"] == 15_000_000 and got["max_price"] is None


@pytest.mark.parametrize("text", ["can ho tren duong Vo Nguyen Giap, duoi 15tr", "tang tren cung, toi da 15tr"])
def test_tren_not_before_amount_keeps_the_ceiling(text):
    got = read_budget(text)
    assert got["max_price"] == 15_000_000 and got["min_price"] is None
