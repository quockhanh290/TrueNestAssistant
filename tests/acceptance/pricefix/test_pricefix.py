"""PRICEFIX acceptance, round 0. Spec: spec.md next to this file.
Five price / street faults the PARSEFIX round left out (parsefix/spec.md section 6): the night-rate guard, a USD
amount beating a written VND amount, a stray small amount (motorbike, fee, ruble, zero), a currency badge
("₫x - 55"), and a street that is really an area name.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail anything here.
If a test looks wrong, stop and report file:line and the reason.

Run from the tree root:
    LISTING_AI=0 python -m pytest <path>/test_pricefix.py -q -p no:cacheprovider
Tree root = $PC_ROOT or the current directory. Every DB here is a temp file. No key is used.

Every text is SYN: written by hand in the shape of a real RID post (numbers and names changed), so the file does
not hold corpus text. AI is on by default in the product; these tests run the rule path (LISTING_AI=0), which is
what the broker sees when AI fails and what the three direct parse_listing calls in feat_intake.py return.
test_guard_ tests stay green before and after the work (G10). They check meaning, not sentences.
Questions with no decision are in questions.md; no test here depends on them (marked Q# where a case is close).
"""
import os
import re
import sys
import tempfile
import unicodedata

ROOT = os.path.abspath(os.environ.get("PC_ROOT") or os.getcwd())
os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="pricefix_"), "scratch.db")
os.environ["LISTING_AI"] = "0"
os.environ["ANTHROPIC_API_KEY"] = ""
sys.path.insert(0, ROOT)

import pytest  # noqa: E402

from ai import listing_ai  # noqa: E402
from intake import parser as P  # noqa: E402

M = 1_000_000


def read(text):
    return listing_ai.read_listing(text, 0)["fields"]


def price(text):
    return read(text).get("price_vnd")


def street(text):
    return read(text).get("street")


def fold(s):
    s = unicodedata.normalize("NFD", (s or "").replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


# ------------------------------------------------------------------ 1. the night-rate guard (parser.py "nightly/weekly")
# A post that says "weekly cleaning" or "cleaning one time/week" is not a night-rate post.
GUARD_FIXED = [
    ("weekly_spaced_month",
     "📍 Location: Pham Van Dong Street, Son Tra\n• Weekly room cleaning\n💰 Price from: 9,500,000 VND / month", 9_500_000),
    ("cleaning_weekly_mil",
     "🏠1 Bedroom Apartment\nStreet: Le Van Duyet street, Son Tra\n- Have cleaning weekly, good wifi\n📆Available now\n🛍Price: 10,5 mil",
     10_500_000),
    ("time_per_week_mil",
     "🏠 Studio\n- Free cleaning one time/week\n- Washing machine\n🛍Price: 7 mil", 7 * M),
    ("per_week_cleaning_spaced",
     "Apartment for rent, Hai Chau\nCleaning twice per week included\nRent: 12 mil / month", 12 * M),
    ("daily_cleaning_words",
     "Brand new 2BR, daily cleaning of the lobby, weekly pest control\n💰 Price: 15,000,000 VND", 15 * M),
]


@pytest.mark.parametrize("tid,text,want", GUARD_FIXED, ids=[x[0] for x in GUARD_FIXED])
def test_weekly_cleaning_is_not_a_night_rate(tid, text, want):
    assert price(text) == want


# A real night or week rate stays unread (the intake asks the broker again).
GUARD_NIGHT_STAYS = [
    "💰 6,000,000 VND/night (Weekend: +6,500,000 VND)",
    "5 million per week, fully furnished",
    "Nightly rate 1.2 million VND",
    "Studio $500/week, fully furnished",
    "Cleaning weekly. Rate: 1.2 million per night",              # a cleaning word does not hide a real night rate
]


@pytest.mark.parametrize("text", GUARD_NIGHT_STAYS)
def test_guard_night_and_week_rates_stay_unread(text):
    assert price(text) is None


GUARD_MONTH_READS = [
    ("Cleaning per week included. Rent: 10 triệu/tháng", 10 * M),
    ("💰 Rent: 13,000,000 VND/month (~$490 USD) (Negotiable)", 13 * M),
    ("Price: 9 mil", 9 * M),
    ("Weekly cleaning, monthly rent 11 million", 11 * M),
]


@pytest.mark.parametrize("text,want", GUARD_MONTH_READS)
def test_guard_month_posts_still_read(text, want):
    assert price(text) == want


# ------------------------------------------------------------------ 2. USD must not beat a written VND amount
USD_VND = [
    ("usd_then_million_vnd",
     "2BR GARDEN HOUSE FOR RENT\n📍 Location: Phan Tu Street, Ngu Hanh Son District, Da Nang\n"
     "💰 Rental Price: $880 USD / month (22 Million VND / month)", 22 * M),
    ("usd_then_million_vnd_short",
     "3BR for rent\n📍 Location: Tran Phu Street, Hai Chau District\n💰 Price: $1,200 USD / month (30 Million VND)", 30 * M),
    ("usd_ruble_vnd",
     "Brand new 1br\n📍 Loc: My Khe, Son Tra\n💸 Price: $566 | 43,500 ₽ (15M VND)", 15 * M),
    ("usd_ruble_vnd_half_million",
     "Studio near the sea\n💸 Price: $700 | 53,800 ₽ (18.5M VND)", int(18.5 * M)),
    ("usd_then_trieu",
     "Villa cho thuê\n💰 Giá: $2,000/month (khoảng 52 triệu VND)", 52 * M),
]


@pytest.mark.parametrize("tid,text,want", USD_VND, ids=[x[0] for x in USD_VND])
def test_written_vnd_beats_usd(tid, text, want):
    assert price(text) == want


USD_STAYS = [
    ("Studio $500/month", 13 * M),
    ("Rent: $600/month, deposit 15 million", 15_600_000),            # a VND deposit is not the rent
    ("Rent $700 per month, service fee 500,000 VND", 18_200_000),
    ("Price: 450 USD / month, equals 11,500,000 VND", 11_500_000),
    ("Apartment for rent\nRent: 15,000,000 VND/month ($580)", 15 * M),
    ("💰 Rent: 13,000,000 VND/month (~$490 USD) (Negotiable)", 13 * M),
    ("Price: $400", 10_400_000),
    ("Villa cho thuê\n💰 Giá: $2,000/month (khoảng 52 triệu VND)", 52 * M),
]


@pytest.mark.parametrize("text,want", USD_STAYS)
def test_guard_usd_alone_or_after_vnd(text, want):
    assert price(text) == want


# ------------------------------------------------------------------ 3. a stray small amount is not the rent
SMALL = [
    ("motorbike_range_words",
     "🌟 Apartment for rent at 12 Hoang Van Thu Street\nRent: 7 million VND\n"
     "* Motorbikes available for rent at the apartment, rental price only 1-1.5 million VND/month\n"
     "- Electricity 4,000 VND/kWh", 7 * M),
    ("motorbike_range_digits",
     "Apartment for rent, Son Tra\nRent: 6 million VND\nMotorbike for rent: Price: Only 1,000,000 – 1,500,000 VND/month\n"
     "Water 300,000 VND/person", 6 * M),
    ("scooter_line_first",
     "Scooter rental from the building: price 1-1.5 million/month\nStudio rent: 5.5 million VND", int(5.5 * M)),
    ("ruble_range",
     "Apartment, An Thuong\n💸 Price: $491 – $509 | 37,700 – 39,100 ₽ (13M – 13.5M VND)", 13 * M),
    ("electricity_k",
     "Căn hộ 1PN gần biển\nGiá điện 4k/số\nGiá thuê: 6 triệu/tháng", 6 * M),
    ("management_fee",
     "»» Giá đã bao gồm phí quản lý 720.000đ/tháng,\n💰 Giá thuê 19 triệu/tháng", 19 * M),
]


@pytest.mark.parametrize("tid,text,want", SMALL, ids=[x[0] for x in SMALL])
def test_small_amount_is_not_the_rent(tid, text, want):
    assert price(text) == want


def test_a_price_is_never_zero_or_tiny_when_the_amount_is_garbled():
    """The product never stores 0 or a few thousand as a rent: unread (None) or a plausible number, nothing else."""
    for text in ["🏡 Villa for rent\n💰 Price: 5x,000,000 VND / month (~$2,000)",
                 "️Giá chỉ 5.x00tr/tháng",
                 "🏙 Studio\n💰 Price: xx tr / month"]:
        v = price(text)
        assert v is None or v >= 500_000, (text, v)


SMALL_STAYS = [
    ("giá 900k", 900_000),                                              # a low labelled amount alone still reads
    ("Cho thuê phòng trọ giá 1.200.000đ/tháng", 1_200_000),
    ("Phòng trọ cho thuê: giá thuê 1 - 1.5 triệu/tháng", 1 * M),       # a cheap room: a range is its minimum
    ("Room for rent 1,500,000 VND/month", 1_500_000),
    ("Rent: 12 million/month. Motorbike 120k per month", 12 * M),
    ("Studio for rent 7 million. Parking 100k/month", 7 * M),
    ("Apartment. 💰 Price: 9 million/month. Deposit 1 month. Internet fee 200k", 9 * M),
    ("Price: 11-16 million/month", 11 * M),
]


@pytest.mark.parametrize("text,want", SMALL_STAYS)
def test_guard_small_real_rents_and_ranges_stay(text, want):
    assert price(text) == want


# ------------------------------------------------------------------ 4. the currency badge "₫x - 55"
BADGE = [
    ("filler_9999999",
     "🏠 1-BEDROOM APARTMENT FOR RENT\n₫9,999,999 - 55\n\n🏠 1-BEDROOM APARTMENT FOR RENT\n"
     "📍 Khue My Dong 7, Da Nang\n💰 13,000,000 VND/month\n🏡 Ready to move in", 13 * M),
    ("badge_is_a_tenth",
     "Da Nang House for rent\n₫5,500,000 - 55\n\nVILLA NAM VIET A | 4 BEDROOMS | 55M VND/MONTH\n💰 55,000,000 VND/month", 55 * M),
    ("badge_small_beside_usd_vnd",
     "2BR Apartment for rent ₫1,500,000 - 55 🏠 2BR APARTMENT – MY AN 📍 Address: My Da Dong 12, My An "
     "💰 580 USD/month (~15 million VND/month)", 15 * M),
    ("badge_inline_only_12m",
     "🏡 2-BEDROOM APARTMENT FOR RENT – VU DINH LONG ₫1,200,000 - 55 ✨ Available now – only 12,000,000 VND/month!", 12 * M),
    ("badge_with_long_tail",
     "₫8,500,000 - 50506\n🏡 AVAILABLE NOW – 1-Bedroom, Khue My\n💰 Rent: 11,000,000 VND/month", 11 * M),
]


@pytest.mark.parametrize("tid,text,want", BADGE, ids=[x[0] for x in BADGE])
def test_badge_is_not_the_rent(tid, text, want):
    assert price(text) == want


BADGE_STAYS = [
    ("₫8,000,000 - 55\n1BR for rent\n💰 Price: 8,000,000 VND/month", 8 * M),       # the badge happens to equal the rent
    ("₫12,000,000 - 55\n1BR for rent\nRent: 12 triệu", 12 * M),
    ("Studio ₫7,000,000 - 55\nRent: 7 million VND", 7 * M),
    ("1BR for rent, 💰 Rent: 9.5 million/month", int(9.5 * M)),
    ("🏡 VILLA FOR RENT NEAR MY KHE BEACH\n✨ Monthly rent: VND 35–40 million/month (negotiable)", 35 * M),   # a VND range is not a badge
    ("₫8,500,000 - 50506\n🏡 AVAILABLE NOW – 1-Bedroom, Khue My\n💰 Rent: 11,000,000 VND/month", 11 * M),
]


@pytest.mark.parametrize("text,want", BADGE_STAYS)
def test_guard_badge_equal_to_real_rent(text, want):
    assert price(text) == want


# ------------------------------------------------------------------ 5. a street that is an area name
STREET_AREA = [
    ("street_dash_area", "Apartment\n📍 Khue Bac 2 Street – Ngu Hanh Son Area, Da Nang"),
    ("street_label_district", "Apartment for rent – Ngu Hanh Son\nStreet: Ngu Hanh Son District"),
    ("location_street_dash", "🌇 PENTHOUSE 2 BEDROOM WITH POOL\n📌 Location: Vu Mong Nguyen Street - Ngu Hanh Son • Near the beach"),
    ("street_en_dash_city", "📍 Nguyen Lu Street – Ngu Hanh Son, Da Nang\n1 bedroom"),
]


@pytest.mark.parametrize("tid,text", STREET_AREA, ids=[x[0] for x in STREET_AREA])
def test_area_name_is_not_a_street(tid, text):
    got = fold(street(text))
    assert "hanh son" not in got, got


STREET_STAYS = [
    ("🏡✨ LONG-TERM HOUSE FOR RENT – NGŨ HÀNH SƠN\n3 bedrooms, fully furnished", None),   # no street at all
    ("Brand New Apartment | 2BR Ngu Hanh Son Area\nFully furnished", None),
    ("Cho thuê căn hộ đường Ngũ Hành Sơn, Đà Nẵng", "Hành Sơn"),
    ("**Street: Ngu Hanh Son street, My An**", "Hành Sơn"),
    ("Location: Ngu Hanh Son Street", "Hành Sơn"),
    ("Địa chỉ: 123 Ngũ Hành Sơn, Đà Nẵng", "Hành Sơn"),
    ("🏠1 Bedroom Apartment\nStreet: Nguyen Duc An street, Son Tra", "Nguyễn Đức An"),
    ("📍 Location: Hoang Cong Chat Street, Ngu Hanh Son District, Da Nang", "Hoàng Công Chất"),
    ("Cho T.h.u.ê Nhà 3 tầng 2 mặt kiệt ôtô đường Núi Thành - Hòa Cường", "Núi Thành"),
]


@pytest.mark.parametrize("text,part", STREET_STAYS)
def test_guard_real_streets_stay(text, part):
    got = street(text) or ""
    if part is None:
        assert "hanh son" not in fold(got)
    else:
        assert part in got


def test_guard_district_stays_when_the_street_is_dropped():
    """The district comes from the area word; dropping a fake street must not drop the district."""
    f = read("Apartment\n📍 Khue Bac 2 Street – Ngu Hanh Son Area, Da Nang")
    assert f.get("district") == "Ngũ Hành Sơn"


# ------------------------------------------------------------------ bot and web read the same
PARITY = [t for _, t, _ in GUARD_FIXED[:2]] + [t for _, t, _ in USD_VND[:2]] + [t for _, t, _ in SMALL[:2]] + \
         [t for _, t, _ in BADGE[:2]] + [t for _, t in STREET_AREA[:2]]


@pytest.mark.parametrize("text", PARITY)
def test_guard_bot_and_web_read_the_same(text):
    """feat_intake.py calls parser.parse_listing directly in three places; the web goes through read_listing.
    With AI off both must give the same price and street."""
    direct = P.parse_listing(text)["fields"]
    via = read(text)
    assert direct.get("price_vnd") == via.get("price_vnd")
    assert direct.get("street") == via.get("street")


def test_guard_parse_price_signature_and_none_pair():
    assert P.parse_price("no money here") == (None, None)
    v, c = P.parse_price("Price: 9 mil")
    assert v == 9 * M and c
