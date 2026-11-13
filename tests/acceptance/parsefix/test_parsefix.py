"""PARSEFIX acceptance, round 0. Spec: spec.md next to this file.
Scope (coordinator 1/11): property type, words in links, bedrooms, available date. Those four are outside
listing_ai._AI_FIELDS, so the rule is what the broker sees even with AI on. Price and street stay as they are:
the test_guard_ blocks for them only hold today's behaviour.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail anything here.
If a test looks wrong, stop and report file:line and the reason.

Run from the tree root:
    LISTING_AI=0 python -m pytest <path>/test_parsefix.py -q -p no:cacheprovider
Tree root = $PF_ROOT or the current directory. Every DB here is a temp file.

Texts marked RID are real posts from rental.db (phones masked, cut to the lines that matter); the six digit
tag is the end of the RID row id. verify_texts.py checks each RID line is in the corpus and not in the holdout.
Texts marked SYN are written by hand, for a case the corpus cannot show.
test_guard_ tests stay green before and after the work (G10). They check meaning, not sentences.
"""
import datetime as dt
import os
import sys
import tempfile

ROOT = os.path.abspath(os.environ.get("PF_ROOT") or os.getcwd())
os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="parsefix_"), "scratch.db")
os.environ["LISTING_AI"] = "0"
os.environ["ANTHROPIC_API_KEY"] = ""
sys.path.insert(0, ROOT)

import pytest  # noqa: E402

from ai import listing_ai  # noqa: E402
from intake import parser as P  # noqa: E402
from db import listing_rules, vntime  # noqa: E402


TODAY = dt.date(2026, 11, 1)


@pytest.fixture(autouse=True)
def pinned_clock(monkeypatch):
    monkeypatch.setattr(vntime, "today", lambda: TODAY)


def read(text):
    return listing_ai.read_listing(text, 0)["fields"]


def pin(monkeypatch, day):
    monkeypatch.setattr(vntime, "today", lambda: day)


# ------------------------------------------------------------------ RID texts, reused across fields
HOUSE_URL = """2-BEDROOM HOUSE IN AN HAI BAC
Location: An Hai Bac ward, Son Tra district
Price: 20,000,000 VND / month (~$760 USD)
Available now
Group for more options: t.me/ApartmentsforrentDaNang"""                         # RID 994559
GARDEN = """2BR GARDEN HOUSE FOR RENT
📍 Location: Hoang Cong Chat Street, Ngu Hanh Son District, Da Nang (Close to Son Thuy Beach)
📐 Layout: 2 Storeys | 2 Bedrooms | 3 Bathrooms | Front & Back Private Gardens
💰 Rental Price: $880 USD / month (22 Million VND / month)"""                    # RID 330521
ALLEY = """3BR for rent
🏡 3BR House | Alley Hoang Dieu
📍 Location: Hoang Dieu Alley, Central Hai Chau District
💰 Price: $1,200 USD / month (30 Million VND)"""                                 # RID 998882
TELE_URL = """Brand new 1br 15mil
📍 Loc: Coastal Area, Son Tra / Ngu Hanh Son – Near My Khe Beach, Da Nang
100% Brand-New 1-Bedroom Layout
💸 Price: $566 | 43,500 ₽ (15M VND)
🌐 https://t.me/DanestApartment"""                                               # RID 708568
WEEKLY_MIL = """🏠1 Bedroom Apartment
Street: Nguyen Duc An street, Son Tra
- Brand new 100% Apartment
- Have cleaning weekly, good wifi 400mbs
📆Available now
🛍Price: 11,5 mil"""                                                             # RID 877960
TIME_WEEK = """🏠1 Bedroom Apartment
Street: Nghiem Xuan Yem street, Khue My
- Free cleaning one time/week
📆Available 23th Oct
🛍Price: 9 mil"""                                                                # RID 153999
SPACED_MONTH = """📍 Location: Ho Nghinh Street, Son Tra District
• 1 Separate bedroom
• Weekly room cleaning
📅 Available from September 26th
💰 Price from: 12,000,000 VND / month"""                                         # RID 816988


# ------------------------------------------------------------------ a, b: property type
TYPE_READS = [
    ("house_word_with_url", HOUSE_URL, "house"),
    ("three_story", """🔝 BRAND NEW 3-STORY HOUSE – THAI THI BOI FRONTAGE, THANH KHE
🏡 Property Type: 3-Story Private House (50m² × 3 floors | 3 side-alley open lightwells)
💰 Rent: 35,000,000 VND/month
📲 WhatsApp: 0*****534 | Telegram: @haunii_apartment""", "house"),                # RID 597940
    ("house_for_rent_more_apartments", """🏡 Brand-New 3-Bedroom House for Rent in Son Tra – Jacuzzi, Bathtub & Modern Kitchen
🏠 Entire house | 3 Bedrooms | 4 Bathrooms
👉 More apartments & houses for rent in Da""", "house"),                          # RID 214282
    ("market_header_says_apartment", """4 phòng ngủ 5 phòng tắm Căn hộ/Chung cư cao cấp
🏡✨ Whole House – Son Tra, Da Nang 🌊
• 4 spacious bedrooms – all with balconies 🛏️🌿""", "house"),                     # RID 282279
    ("house_and_apartment_footer", """2-story house (70m² per floor)
• 3 bedrooms
💰 Price: 20 million VND/month
House and apartment for rent in Da Nang""", "house"),                             # RID 559590
    ("garden_house", GARDEN, "house"),
    ("br_house", ALLEY, "house"),
    ("house_word_first", "🏡 HOUSE 3 BEDROOMS FOR RENT – FPT, NGU HANH SON, DANANG List Properties on Telegram: https://t.me/Danang_Apartments", "house"),  # RID 784529
    ("villa_over_nha_header", """4 phòng ngủ 4 phòng tắm Nhà
4-BEDROOM VILLA IN CENTRAL HOA XUAN""", "villa"),                                 # RID 644945
    ("villa_with_hashtags", """🏡 PRIVATE POOL VILLA FOR RENT NEAR NON NUOC BEACH
📍 Hoa Hai, Da Nang
#nhadatdanang #nhadepdanang""", "villa"),                                         # RID 995357
]


@pytest.mark.parametrize("tid,text,want", TYPE_READS, ids=[c[0] for c in TYPE_READS])
def test_property_type_reads(tid, text, want):
    assert read(text).get("property_type") == want


TYPE_NOT = [
    # A word inside a link, a handle or a hashtag says nothing about the home.
    ("only_in_telegram_link", TELE_URL, "apartment"),
    ("only_in_tag", "Cho thuê 1PN Sơn Trà, giá 9 triệu #danangapartment", "apartment"),   # SYN
    ("only_in_handle", "Cho thuê 1PN Sơn Trà, giá 9 triệu, Telegram: @haunii_apartment", "apartment"),   # SYN
    ("house_hidden_in_nhanh", "Cho thuê 1PN Sơn Trà, giá 9 triệu, liên hệ nhanh nhé", "house"),   # SYN
    # Words that hold nhà but name something else.
    ("nha_hang_shop", """📍 Vị trí: Dương Đình Nghệ – 2 mặt tiền, vị trí đẹp, dễ nhận diện
💵 Giá thuê: 40 triệu/tháng
👉 Phù hợp làm nhà hàng, café, showroom, văn phòng kết hợp kinh doanh và nhiều mô hình khác.""", "house"),  # RID 033198
    ("toa_nha_chdv", "CHDV 1PN có hồ bơi, tòa nhà có thang máy, giá 9 triệu", "house"),   # SYN
    # phòng ngủ is not a rented room; parse_query already knows this.
    ("phong_ngu_only", "Cho thuê 2 phòng ngủ full nội thất, Sơn Trà, giá 12 triệu", "room"),   # SYN
]


@pytest.mark.parametrize("tid,text,never", TYPE_NOT, ids=[c[0] for c in TYPE_NOT])
def test_property_type_false_reads_go(tid, text, never):
    assert read(text).get("property_type") != never


GUARD_TYPE = [
    ("Cho thuê căn hộ 2PN Sơn Trà, giá 12 triệu", "apartment"),
    ("Cho thuê nhà nguyên căn 3 tầng Hải Châu, giá 20 triệu", "house"),
    ("Cho thuê nha nguyen can Hai Chau, gia 20 trieu", "house"),
    ("Cho thuê phòng trọ gần ĐH Duy Tân, giá 2 triệu", "room"),
    ("Cho thuê biệt thự hồ bơi Ngũ Hành Sơn, giá 50 triệu", "villa"),
    ("Studio apartment, 7 million/month", "studio"),
    ("Luxury villa for rent, 5 bedrooms, $2,000/month", "villa"),
    # English words that hold "house" and are not one.
    ("Modern 1 bedroom near the coffee house, 8 million/month", None),
    ("1 bedroom, housekeeping twice a week, 8 million/month", None),
    ("1 bedroom, house rules: no smoking, 8 million/month", None),
    ("1-BEDROOM PENTHOUSE – AN THƯỢNG 29, 20 million/month", None),   # open question Q2: stays empty
    ("Comfortable 1-Bedroom for Rent in Son Tra, 45m²", None),
    ("Guest house room near the beach", None),
]


@pytest.mark.parametrize("text,want", GUARD_TYPE)
def test_guard_property_type(text, want):
    assert read(text).get("property_type") == want


@pytest.mark.parametrize("text,want", [("nhà", "house"), ("căn hộ", "apartment"), ("phòng trọ", "room"),
                                       ("villa", "villa"), ("studio", "studio"), ("phòng", "room")])
def test_guard_field_answer_reader_is_unchanged(text, want):
    """The bot field answer calls parse_property_type with no flag (feat_intake.py:2819)."""
    assert P.parse_property_type(text)[0] == want


def test_guard_default_call_does_not_learn_english_house():
    assert P.parse_property_type("whole house for rent")[0] is None


def test_guard_client_search_reader_is_unchanged():
    assert P.parse_query("tìm nhà 2pn sơn trà").get("property_type") == "house"
    assert P.parse_query("tìm 2 phòng ngủ sơn trà").get("property_type") is None


# ------------------------------------------------------------------ g: bedrooms
BED_READS = [
    ("bdr", "🏠 1BDR APARTMENT - NEAR KHUÊ MỸ\n📍Location: Bùi Tá Hán\n🛏 1bdr\n💰 Price: 9,500,000 vnđ/month", 1),   # RID 999120
    ("separate", "New Apartment for Rent on Ngo May Street\n⛳️ Area: 45m²; airy layout with a balcony\n⛳️ 1 separate bedroom, 1 kitchen, 1 bathroom", 1),   # RID samples n=0
    ("word_one", "🏡 ONE BEDROOM FULLY FURNISHED APARTMENT - AN THUONG AREA - NEAR THE BEACH", 1),   # RID 513756
    ("word_two_hyphen", "Beautiful two-bedroom apartment near the river, 15 million/month", 2),     # SYN of 'two-bedroom', 9 rows
    ("adjective", "Fully furnished villa with 4 spacious bedrooms and a pool", 4),                  # SYN of '4 spacious bedrooms', 8 rows
]


@pytest.mark.parametrize("tid,text,want", BED_READS, ids=[c[0] for c in BED_READS])
def test_bedrooms_reads(tid, text, want):
    assert read(text).get("bedrooms") == want


GUARD_BED = [
    ("2 living rooms, big kitchen", None),
    ("1 king bed and a sofa", None),
    ("two bathrooms and one kitchen", None),
    ("one of the best bedrooms in town", None),
    ("🏠 Studio & 1 Bedroom\n📅 Available from October 5", None),
    ("Studio apartment for rent, 25m²", 0),
    ("Cho thuê căn 2PN Hải Châu", 2),
    ("3 bedrooms, 2 bathrooms", 3),
]


@pytest.mark.parametrize("text,want", GUARD_BED)
def test_guard_bedrooms(text, want):
    assert read(text).get("bedrooms") == want


def test_studio_with_a_word_count_stays_a_mixed_post():
    assert read("Studio and one bedroom units available").get("bedrooms") is None


def test_guard_bedroom_field_answer_is_unchanged():
    assert P.parse_bedrooms("2")[0] is None
    assert P.parse_bedrooms("2 pn")[0] == 2


# ------------------------------------------------------------------ price stays as it is
GUARD_PRICE = [
    ("Studio $500/week, fully furnished", None),                       # tests/test_small_intake.py:39
    ("💰 6,000,000 VND/night (Weekend: +6,500,000 VND)", None),         # RID 549958
    ("1.2 million per night", None),
    ("5 million per week", None),
    ("weekly rate 4 million", None),
    ("800k a day", None),
    ("Studio 600k/night, near the beach", None),
    ("💰 Rent: 13,000,000 VND/month (~$490 USD) (Negotiable)", 13_000_000),
    ("💰 6,500,000 VND/mo (~$245 USD)", 6_500_000),
    ("Studio $500/month", 13_000_000),
    ("Rent: $600/month, deposit 15 million", 15_600_000),              # a VND deposit does not replace a USD rent
    ("Rent $700 per month, service fee 500,000 VND", 18_200_000),
    ("giá 900k", 900_000),                                             # a low labelled amount alone still reads
    ("Cho thuê phòng trọ giá 1.200.000đ/tháng", 1_200_000),
    ("Free cleaning 2 times/week. Giá 10 triệu/tháng", 10_000_000),
    ("12tr", 12_000_000),
    ("Price: 9 mil", 9_000_000),
]


@pytest.mark.parametrize("text,want", GUARD_PRICE)
def test_guard_price(text, want):
    assert read(text).get("price_vnd") == want


# ------------------------------------------------------------------ street stays as it is
GUARD_STREET = [
    ("Cho thuê căn hộ đường Ngũ Hành Sơn, Đà Nẵng", "Hành Sơn"),
    ("**Street: Ngu Hanh Son street, My An**", "Hành Sơn"),                            # RID 199076
    ("Location: Ngu Hanh Son Street", "Hành Sơn"),                                     # RID 195378
    ("Địa chỉ: 123 Ngũ Hành Sơn, Đà Nẵng", "Hành Sơn"),
    ("Cho T.h.u.ê Nhà 3 tầng 2 mặt kiệt ôtô đường Núi Thành - Hòa Cường", "Núi Thành"),   # RID 966670: a real street
    ("📍 Location: Dong Giang Street, Son Tra District (High floor, level 2; quiet area near the river and Dragon Bridge)", "Đông Giang"),   # RID 358199: a real street
    ("📍Location: Bùi Tá Hán", "Bùi Tá Hán"),
]


@pytest.mark.parametrize("text,part", GUARD_STREET)
def test_guard_street(text, part):
    assert part in (read(text).get("street") or "")


# ------------------------------------------------------------------ h: dates
SEP_1 = dt.date(2026, 9, 1)
DATE_READS = [
    ("first_oct", "📆Available 2nd Oct", "2026-10-02"),                 # RID 601820
    ("on_8th_oct", "📅 Available on 8th Oct", "2026-10-08"),            # RID 469338
    ("oct_13th", "📅 Status: Available Oct 13th", "2026-10-13"),        # RID 162647
    ("colon_oct_1st", "🗓 Available: Oct 1st", "2026-10-01"),           # RID 646487
    ("from_4th_oct", "📅 Available from 4th Oct", "2026-10-04"),        # SYN of the brief's '4th Oct'
    ("23th_is_a_typo_that_reads", TIME_WEEK, "2026-10-23"),
    ("spaced_post", SPACED_MONTH, "2026-09-26"),
    ("from_d_month", "📅 Available from 7 October", "2026-10-07"),     # RID 800021
    ("colon", "🗓 Available: September 26", "2026-09-26"),             # RID 559920
    ("no_from", "🗓 Available October 4", "2026-10-04"),               # RID 550278
    ("short_sep", "📅 Nhận phòng từ 25/09 / Available from 25 Sep", "2026-09-25"),   # RID 235757
    ("with_year", "📅 Available from: October 21, 2026", "2026-10-21"),   # RID 816112
    ("move_in_from", "🗓Status: Available for move-in from October 7th", "2026-10-07"),   # RID 762771
    ("ready_to_move", "🗓️ Status: Ready to move in October 3, 2026", "2026-10-03"),   # RID 132082
    ("bold", "📅 **Available from October 1st**", "2026-10-01"),       # RID 420696
    ("trailing_words", "📅 Available from October 5 fully furnished", "2026-10-05"),
]


@pytest.mark.parametrize("tid,text,want", DATE_READS, ids=[c[0] for c in DATE_READS])
def test_english_dates_read_when_ahead(tid, text, want, monkeypatch):
    pin(monkeypatch, SEP_1)
    assert read(text).get("available_from") == want


@pytest.mark.parametrize("value,want", [("oct 9th", "2026-10-09"), ("4th oct", "2026-10-04"), ("9 october", "2026-10-09"),
                                        ("october 9", "2026-10-09"), ("from october 9th", "2026-10-09"),
                                        ("october 9, 2026", "2026-10-09"), ("sept 30", "2026-09-30")])
def test_normalize_reads_english_dates_for_bot_and_web(value, want, monkeypatch):
    """normalize_available_from is the one door: parser, bot field answer and web form all pass through it."""
    pin(monkeypatch, SEP_1)
    assert listing_rules.normalize_available_from(value) == want


# The rule of 21/10 (memory project-e2e-decisions-21-10): a stated date already past means free now, it is
# never moved to next year. The 6 month window of db/listing_rules.py (commit e41b781) keeps a far past day
# and month as next year: on 1/11 a bare 15/1 means January. English words must follow the same two rules.
PAIRS = [("september 30", "30/09"), ("september 20", "20/09"), ("october 1", "1/10"), ("november 1", "1/11"),
         ("december 5", "5/12"), ("february 20", "20/02"), ("april 30", "30/04"), ("may 1", "1/05"),
         ("january 15", "15/01"), ("oct 9th", "9/10")]
DAYS = [dt.date(2026, 11, 1), dt.date(2026, 9, 30), dt.date(2027, 1, 2), dt.date(2026, 6, 15), dt.date(2026, 12, 31)]


@pytest.mark.parametrize("words,digits", PAIRS)
@pytest.mark.parametrize("today", DAYS, ids=str)
def test_month_names_follow_the_digit_rule(words, digits, today):
    got = listing_rules.normalize_available_from(words, today=today)
    assert got == listing_rules.normalize_available_from(digits, today=today)


def test_past_date_in_a_post_means_free_now():
    assert read("Available from September 30").get("available_from") == "2026-11-01"


def test_past_date_with_a_year_means_free_now():
    assert read("📅 Available from: October 21, 2026").get("available_from") == "2026-11-01"


def test_far_past_month_stays_next_year():
    assert read("Available from February 20").get("available_from") == "2027-02-20"


GUARD_DATE = [
    "Gym available from 6am to 10pm",
    "Pool available from 8:00 to 22:00",
    "Available from 12 million/month",
    "Available from 2 bedrooms up",
    "Available from 1 to 3 bedrooms",
    "Available may vary by season",
    "Built in October 2024, renovated Sep 2025",
    "Lease until October 5",
    "Deposit due by Oct 5",
    "Contract 12 months from March",
    "Fully furnished – move-in ready",
]


@pytest.mark.parametrize("text", GUARD_DATE)
def test_guard_no_date_without_an_availability_word(text):
    assert read(text).get("available_from") is None


@pytest.mark.parametrize("text,want", [("Available now", "2026-11-01"), ("trống từ 20/09", "2026-11-01"),
                                       ("trống từ 15/12", "2026-12-15"), ("Available from 2026-12-01", "2026-12-01"),
                                       ("Trống ngay", "2026-11-01")])
def test_guard_dates_that_already_read(text, want):
    assert read(text).get("available_from") == want


def test_guard_future_month_name_stays():
    assert listing_rules.normalize_available_from("from october 1", today=dt.date(2026, 9, 30)) == "2026-10-01"


# ------------------------------------------------------------------ one reader for bot and web
PARITY = [HOUSE_URL, GARDEN, ALLEY, TELE_URL, WEEKLY_MIL, TIME_WEEK, SPACED_MONTH,
          "🏠 1BDR APARTMENT - NEAR KHUÊ MỸ\n📍Location: Bùi Tá Hán\n🛏 1bdr\n💰 Price: 9,500,000 vnđ/month",
          "📍 Khue My Dong 7 Street – Ngu Hanh Son District, Da Nang\n🗓 Available October 4"]


@pytest.mark.parametrize("text", PARITY)
def test_guard_bot_and_web_read_the_same(text):
    from webapp import api_clients_deals as W
    body, status = W.parse_text_api("listing", text, None)
    assert status == 200
    bot = read(text)
    for k in ("price_vnd", "bedrooms", "property_type", "street", "available_from"):
        assert body["fields"].get(k) == bot.get(k), k


def test_guard_rule_fields_stand_when_ai_answers(monkeypatch):
    """property_type, bedrooms, available_from are outside listing_ai._AI_FIELDS: the rule stays the reader."""
    monkeypatch.setattr(listing_ai, "_call_model", lambda text, **k: {"price_vnd": 9_000_000})
    listing_ai._CACHE.clear()
    text = "🏠 1BDR near the river\nwhole house for rent\n🗓 Available from 2026-12-01\nGiá 9 triệu"
    plain = P.parse_listing(text)["fields"]
    got = listing_ai.read_listing(text, 0)["fields"]
    listing_ai._CACHE.clear()
    for k in ("property_type", "bedrooms", "available_from"):
        assert got.get(k) == plain.get(k), k
