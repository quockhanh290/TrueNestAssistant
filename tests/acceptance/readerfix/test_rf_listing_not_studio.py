"""READERFIX acceptance, part A: a listing that says it is NOT a studio is not
saved as a studio, on the bot paste and on the web paste alike (gate round 0,
rules G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Real paths (rule R7): bot = feat_intake._process_buffer (feat_intake.py:443,
parse at :469, draft write :508); web = POST /api/listings/parse through a
real HTTP server (webapp/server.py:286 -> webapp/api_clients_deals.py:30).
Both call parser.parse_listing, so bot = web is asserted on the same text.

Sources (rule R8), measured 23/10 on 2d7f582:
  parser.py:276-281 parse_property_type returns the first PROPERTY_TYPES key
    found anywhere in the text; "studio" is the first key (parser.py:36), so
    "căn hộ 1PN, không phải studio" -> property_type studio, bedrooms 1.0.
  parser.py:137-138 parse_bedrooms negation knows "không phải" / "không
    thuê" / "not a" / "no studios" only: "căn hộ 2 phòng ngủ ko phải studio"
    -> bedrooms 0.0.
  commit 54a81d1 names the first gap as known and not fixed; todo item 40.
  RID corpus counts: spec _spec_readerfix.md section 1.
All texts are written for these tests (no real post, no real phone).
"""
import pytest

from rf_harness import Harness


PHONE = " LH 0905123456"

# must read: the post denies being a studio -> (type, bedrooms)
NOT_STUDIO = [
    ("Cho thuê căn hộ 1PN Sơn Trà, không phải studio, 8tr/tháng" + PHONE, "apartment", 1.0),
    ("Căn hộ 2 phòng ngủ ko phải studio, Hải Châu 12tr" + PHONE, "apartment", 2.0),
    ("Apartment 1 bedroom, not a studio, 500$ per month" + PHONE, "apartment", 1.0),
    ("Nhà nguyên căn 3PN không phải studio, Cẩm Lệ 15tr" + PHONE, "house", 3.0),
    ("Cho thuê căn hộ 1PN chứ không phải studio, Ngũ Hành Sơn 7tr" + PHONE, "apartment", 1.0),
]
NOT_STUDIO_NO_COUNT = "Cho thuê căn hộ ko phải studio, Hải Châu 8tr" + PHONE

# must stay studio (rule R17: as many as the must-read probes); all pass today
STILL_STUDIO = [
    "Cho thuê studio 30m2 Hải Châu 6tr" + PHONE,
    "Căn hộ studio full nội thất Sơn Trà 6tr" + PHONE,
    "Studio không có bếp riêng, Sơn Trà 5tr" + PHONE,
    "Studio, không gian thoáng, không cần cọc, Hải Châu 5tr" + PHONE,
    "Không cần cọc, studio Hải Châu 5tr" + PHONE,
]

# owner 23/10 Q1: a post naming a studio AND a bedroom count (a building with
# several unit types) leaves the bedroom count empty, and the bot asks for it
# like any missing required field; today it is saved as studio 0PN
STUDIO_AND_COUNT = [
    "Toà nhà cho thuê studio và căn 2PN, Hải Châu, giá từ 5tr" + PHONE,
    "Cho thuê căn hộ dịch vụ: studio 5tr, 1PN 7tr, 2PN 10tr, Sơn Trà" + PHONE,
]

# must stay studio 0PN (rule R17): numbers that are not a bedroom count, and
# owner 23/10 Q4: a price written with k never negates the studio after it.
# (text, price) - all pass on 2d7f582
STUDIO_WITH_OTHER_NUMBERS = [
    ("Cho thuê studio 30m2 cho 2 người, Hải Châu 6tr" + PHONE, 6_000_000.0),
    ("Cho thuê studio Hải Châu 5tr, phí xe 100k studio có thang máy" + PHONE, 5_000_000.0),
]

# owner 23/10 round 3, point 1: a post that starts with the Marketplace form
# line "N phòng ngủ N phòng tắm" keeps that count even when the body says
# studio. (text, bedrooms)
HEADER_AND_STUDIO = [
    # the bodies carry a multi-unit sign (toà nhà, a second unit type), so
    # only the form line keeps the count
    ("1 phòng ngủ 1 phòng tắm Căn hộ/chung cư\nToà nhà mới gần biển Mỹ Khê, "
     "căn studio rộng 40m2, Sơn Trà 6tr/tháng" + PHONE, 1.0),
    ("2 phòng ngủ 1 phòng tắm Căn hộ/chung cư\nToà nhà căn hộ dịch vụ có studio "
     "và căn 2PN, Hải Châu 9tr/tháng" + PHONE, 2.0),
]
# must stay (rule R17, pass on 2d7f582): a form line without any studio word
HEADER_NO_STUDIO = [
    ("2 phòng ngủ 2 phòng tắm Căn hộ/chung cư\nCho thuê căn hộ Hải Châu 12tr" + PHONE, 2.0),
    ("3 phòng ngủ 2 phòng tắm Nhà\nCho thuê nhà nguyên căn Cẩm Lệ 15tr" + PHONE, 3.0),
]

# owner 23/10 round 4: the English form line "N bed N bath" is NOT trusted; a
# post with only that line, a studio and a multi-unit sign keeps the count empty
EN_HEADER_MULTI_UNIT = [
    "1 bed 1 bath Apartment/Condo\nBrand new building, studio on the 3rd floor and "
    "2 bedroom units, from 8 million per month" + PHONE,
]
# must stay (rule R17, pass on 2d7f582): English form lines without studio
EN_HEADER_NO_STUDIO = [
    ("2 beds 2 baths Apartment/Condo\nNew apartment near the beach, 15 million" + PHONE, 2.0),
]

# owner 23/10 round 3, point 1c: studio as a business use or a gym / yoga room
# name is not the unit, the post keeps its count. (text, type, bedrooms)
BUSINESS_STUDIO = [
    ("Cho thuê căn hộ 2PN Sơn Trà 9tr/tháng, tầng 1 có phòng tập yoga studio" + PHONE,
     "apartment", 2.0),
    ("Cho thuê nhà nguyên căn 3PN Hải Châu 15tr, phù hợp làm văn phòng, spa, studio" + PHONE,
     "house", 3.0),
    # no count at all: a house is not 0PN, the count stays empty (the bot asks)
    ("Cho thuê nhà nguyên căn Hải Châu 20tr, hợp làm spa, studio, homestay" + PHONE,
     "house", None),
]
# owner 23/10 round 3: only a real multi-unit post empties the count, so a
# one-unit post naming a studio and one bedroom count keeps that count
SINGLE_UNIT_STUDIO_COUNT = [
    ("Cho thuê căn hộ studio 1 phòng ngủ có ban công, Sơn Trà 7tr" + PHONE, 1.0),
    ("Studio apartment for rent, 1 bedroom, near the beach, 500$ per month" + PHONE, 1.0),
]

# must stay studio 0PN (rule R17, pass on 2d7f582): a real studio near a gym,
# a real studio that may serve as an office
STUDIO_NEAR_BUSINESS = [
    "Cho thuê studio gần phòng tập gym, Hải Châu 5tr" + PHONE,
    "Cho thuê studio làm văn phòng được, Sơn Trà 6tr" + PHONE,
]


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def test_bot_paste_listing_not_studio_is_an_apartment_with_one_bedroom(h):
    # must-stay partners (pass on 2d7f582): a real studio is still a studio
    for text in STILL_STUDIO:
        got = h.paste_listing(7401, text)
        assert got.get("property_type") == "studio", (text, got)
        assert got.get("bedrooms") == 0.0, (text, got)
    got = h.paste_listing(7401, NOT_STUDIO[0][0])
    assert got.get("bedrooms") == 1.0, got          # passes since 54a81d1
    # parser.py:276-281: the "studio" key wins -> property_type studio
    assert got.get("property_type") == "apartment", got


def test_bot_paste_listing_ko_phai_studio_keeps_two_bedrooms(h):
    text, ptype, beds = NOT_STUDIO[1]
    got = h.paste_listing(7401, text)
    # parser.py:137-138 has no "ko phải": reads bedrooms 0.0
    assert got.get("bedrooms") == beds, got
    assert got.get("property_type") == ptype, got
    # no count at all: a denied studio is not 0PN, the count stays empty
    got = h.paste_listing(7401, NOT_STUDIO_NO_COUNT)
    assert got.get("bedrooms") is None, got


def test_web_paste_listing_not_studio_equals_bot(h):
    for text in STILL_STUDIO:
        web = h.web_listing(text)
        assert web.get("property_type") == "studio", (text, web)
    for text, ptype, beds in NOT_STUDIO:
        web = h.web_listing(text)
        bot = h.paste_listing(7401, text)
        assert (bot.get("property_type"), bot.get("bedrooms")) == \
            (web.get("property_type"), web.get("bedrooms")), (text, bot, web)
        # webapp/api_clients_deals.py:30 -> parse_listing: property_type studio
        assert web.get("property_type") == ptype, (text, web)
        assert web.get("bedrooms") == beds, (text, web)


def test_listing_naming_studio_and_a_bedroom_count_leaves_bedrooms_empty(h):
    # must-stay partners (pass on 2d7f582): a one-unit studio stays studio 0PN
    for text, price in STUDIO_WITH_OTHER_NUMBERS:
        bot = h.paste_listing(7401, text)
        web = h.web_listing(text)
        for got in (bot, web):
            assert got.get("bedrooms") == 0.0, (text, got)
            assert got.get("property_type") == "studio", (text, got)
            assert got.get("price_vnd") == price, (text, got)
    # a 1PN post that denies being a studio keeps its 1PN (passes since 54a81d1)
    assert h.paste_listing(7401, NOT_STUDIO[0][0]).get("bedrooms") == 1.0
    for text in STUDIO_AND_COUNT:
        web = h.web_listing(text)
        bot = h.paste_listing(7401, text)
        # parser.py:137-139: any studio word returns bedrooms 0.0 first
        assert bot.get("bedrooms") is None, (text, bot)
        assert "bedrooms" in h.confirm_listing(7401), text
        assert web.get("bedrooms") is None, (text, web)
        assert "bedrooms" in h.web_listing_missing(text), text


def test_marketplace_form_line_count_wins_over_a_studio_word(h):
    # must-stay partners (pass on 2d7f582): a form line with no studio word
    for text, beds in HEADER_NO_STUDIO:
        for got in (h.paste_listing(7401, text), h.web_listing(text)):
            assert got.get("bedrooms") == beds, (text, got)
    for text, beds in HEADER_AND_STUDIO:
        bot = h.paste_listing(7401, text)
        web = h.web_listing(text)
        # parser.py:137-139: the studio word returns bedrooms 0.0 first
        assert bot.get("bedrooms") == beds, (text, bot)
        assert web.get("bedrooms") == beds, (text, web)
        assert "bedrooms" not in h.confirm_listing(7401), text
        assert "bedrooms" not in h.web_listing_missing(text), text


def test_english_form_line_is_not_trusted_on_a_multi_unit_studio_post(h):
    # must-stay partners (pass on 2d7f582): an English form line without studio
    for text, beds in EN_HEADER_NO_STUDIO:
        for got in (h.paste_listing(7401, text), h.web_listing(text)):
            assert got.get("bedrooms") == beds, (text, got)
    for text in EN_HEADER_MULTI_UNIT:
        bot = h.paste_listing(7401, text)
        web = h.web_listing(text)
        # parser.py:137-139: the studio word returns bedrooms 0.0 first
        assert bot.get("bedrooms") is None, (text, bot)
        assert web.get("bedrooms") is None, (text, web)
        assert "bedrooms" in h.confirm_listing(7401), text
        assert "bedrooms" in h.web_listing_missing(text), text


def test_one_unit_studio_post_with_one_bedroom_count_keeps_the_count(h):
    # must-stay partners (pass on 2d7f582): numbers that are not a count
    for text, price in STUDIO_WITH_OTHER_NUMBERS:
        assert h.paste_listing(7401, text).get("bedrooms") == 0.0, text
    for text, beds in SINGLE_UNIT_STUDIO_COUNT:
        bot = h.paste_listing(7401, text)
        web = h.web_listing(text)
        # parser.py:137-139: the studio word returns bedrooms 0.0 first
        assert bot.get("bedrooms") == beds, (text, bot)
        assert web.get("bedrooms") == beds, (text, web)


def test_business_or_gym_studio_name_keeps_the_bedroom_count(h):
    # must-stay partners (pass on 2d7f582): a real studio stays studio 0PN
    for text in STUDIO_NEAR_BUSINESS:
        for got in (h.paste_listing(7401, text), h.web_listing(text)):
            assert got.get("bedrooms") == 0.0, (text, got)
            assert got.get("property_type") == "studio", (text, got)
    for text, ptype, beds in BUSINESS_STUDIO:
        bot = h.paste_listing(7401, text)
        web = h.web_listing(text)
        # parser.py:137-139: any studio word returns bedrooms 0.0 first
        assert bot.get("bedrooms") == beds, (text, bot)
        assert web.get("bedrooms") == beds, (text, web)
        # parser.py:276-281: the "studio" key wins over căn hộ / nhà
        assert (bot.get("property_type"), web.get("property_type")) == (ptype, ptype), \
            (text, bot, web)
