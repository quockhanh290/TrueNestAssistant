"""READERFIX gate round 2: gaps left after round 2 on the RentInDanang posts.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Spec: _spec_readerfix.md section 3.4 (owner: a listing that offers several
room types leaves bedrooms empty; one unit named studio with one count keeps
the count) and point 2 (business studio).
Each test first checks its must-stay partners (rule R17, green on the lane),
then the case the lane gets wrong. Every text is written for these tests;
none is copied from a real post, no real phone.
Corpus (RentInDanang posts, read only, gate round 2): of the 23 studio posts
where the lane and the coordinator reference differ, 9 were checked wrong by
hand: item 1 three posts, item 2 two, item 3 two, item 4 one, item 5 one.
"""
import pytest

from rf_harness import Harness

PHONE = " LH 0905123456"



@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def both(h, text):
    return h.paste_listing(7401, text), h.web_listing(text)


def assert_empty_and_asked(h, text):
    bot, web = both(h, text)
    assert bot.get("bedrooms") is None, (text, bot)
    assert web.get("bedrooms") is None, (text, web)
    assert "bedrooms" in h.web_listing_missing(text), text


# item 1: a price after studio is a multi-unit sign also when the price is a
# full number ("7,500,000 VND"), a word sits between studio and the colon
# ("Studio apartment:"), or the price follows a dash later on the same line.
FULL_PRICE_AFTER_STUDIO = [
    "Bảng giá:\nStudio: 7,500,000 VND/month\n1BR with glass partition: 10,000,000 VND/month" + PHONE,
    "- Studio apartment: 7,500,000 VND/month\n- 1-bedroom apartment: 10,000,000 VND/month" + PHONE,
    "Studio on 8th floor - 13,000,000 VND/month\n1-bedroom penthouse - 21,000,000 VND/month" + PHONE,
]
ONE_STUDIO_FULL_PRICE = "Studio apartment Hai Chau\nRent: 6,500,000 VND/month, fully furnished" + PHONE

# item 2: "N căn hộ studio" is a multi-unit sign like "N căn studio".
SEVERAL_STUDIO_UNITS = [
    "Toà mới, chi tiết: 7 căn hộ studio 25m2, 2 căn hộ 2PN 50m2" + PHONE,
    "Còn 2 căn hộ 2PN - 50m2/căn, 10 căn hộ studio - 25m2/căn, Sơn Trà" + PHONE,
]
ONE_STUDIO_UNIT = "Còn 1 căn hộ studio Sơn Trà 5tr, full nội thất" + PHONE

# item 3: the same count written twice (two languages, or title and body) is
# one count, not two room types.
SAME_COUNT_TWICE = [
    "Studio 30m2 - 1 bedroom - river view\nStudio 30m2 - 1 phòng ngủ - view sông, 8tr" + PHONE,
    "Studio rộng, 1-bedroom layout, Son Tra\n* 1 bedroom * available now, 9tr" + PHONE,
]
TWO_COUNTS = "Cho thuê studio, căn 1PN và căn 2PN Hải Châu, giá từ 5tr" + PHONE

# item 4: "2-bedroom" (with a hyphen) is a bedroom count, so the "N bed" early
# return does not turn a studio plus a 2-bedroom unit into 0PN.
HYPHEN_COUNT_BESIDE_BED = "Studio with 1 bed, and a 2-bedroom unit on the top floor, Son Tra" + PHONE
TWO_BEDROOM_HYPHEN = "2-bedroom apartment Son Tra 9tr, fully furnished" + PHONE

# item 5: gym (or yoga) listed as an amenity next to the pool does not make
# the unit a business studio.
GYM_AS_AMENITY = [
    "[Pool & Gym] Studio - available now, Son Tra 6tr" + PHONE,
    "Hồ bơi, gym - studio mới 100% Sơn Trà 6tr" + PHONE,
]
BUSINESS_HOUSE = "Cho thuê nhà nguyên căn Hải Châu 20tr, hợp làm spa, studio, homestay" + PHONE
GYM_STUDIO_FIRST = "Tầng 1 có phòng gym studio cho cư dân. Cho thuê căn studio Hải Châu 5tr" + PHONE
YOGA_ROOM_2PN = "Cho thuê căn hộ 2PN Sơn Trà 9tr/tháng, tầng 1 có phòng tập yoga studio" + PHONE


def test_full_number_price_after_studio_with_a_count_leaves_bedrooms_empty(h):
    # must-stay partner: one studio with a full-number rent and no count is 0PN
    for got in both(h, ONE_STUDIO_FULL_PRICE):
        assert (got.get("property_type"), got.get("bedrooms")) == ("studio", 0.0), got
    for text in FULL_PRICE_AFTER_STUDIO:
        # parser.parse_bedrooms multi_sign: "studio\s*[:\-]\s*\d\s*(?:tr|million|k)"
        # misses "7,500,000", "Studio apartment:" and "on 8th floor - ", so the
        # one-count return gives 1.0
        assert_empty_and_asked(h, text)


def test_several_studio_units_written_can_ho_studio_leave_bedrooms_empty(h):
    # must-stay partner: one căn hộ studio stays studio 0PN
    for got in both(h, ONE_STUDIO_UNIT):
        assert (got.get("property_type"), got.get("bedrooms")) == ("studio", 0.0), got
    for text in SEVERAL_STUDIO_UNITS:
        # multi_sign has "\d+\s*can\s+studio" only; "7 căn hộ studio" gives 2.0
        assert_empty_and_asked(h, text)


def test_the_same_count_written_twice_keeps_that_count(h):
    # must-stay partner: two different counts beside studio stay empty
    assert_empty_and_asked(h, TWO_COUNTS)
    for text in SAME_COUNT_TWICE:
        bot, web = both(h, text)
        # count_terms > 1 counts "1 bedroom" and "1 phòng ngủ" as two types
        assert bot.get("bedrooms") == 1.0, (text, bot)
        assert web.get("bedrooms") == 1.0, (text, web)


def test_hyphen_bedroom_count_beside_n_bed_is_not_read_as_0pn(h):
    # must-stay partner: "2-bedroom" alone reads 2PN
    for got in both(h, TWO_BEDROOM_HYPHEN):
        assert (got.get("property_type"), got.get("bedrooms")) == ("apartment", 2.0), got
    # the early return "\d+\s+beds?" with no "\d+\s*(?:pn|phong ngu|bedrooms?|br)"
    # does not see "2-bedroom" (hyphen) and returns 0.0
    assert_empty_and_asked(h, HYPHEN_COUNT_BESIDE_BED)


def test_gym_listed_as_an_amenity_keeps_the_unit_studio_0pn(h):
    # must-stay partners: a house for spa, studio, homestay; a 2PN with a yoga studio
    for got in both(h, BUSINESS_HOUSE):
        assert (got.get("property_type"), got.get("bedrooms")) == ("house", None), got
    for got in both(h, YOGA_ROOM_2PN):
        assert (got.get("property_type"), got.get("bedrooms")) == ("apartment", 2.0), got
    # every studio word must be a business one (round 2 mutation N11 survived):
    # a gym studio named first does not hide the unit studio named after it
    for got in both(h, GYM_STUDIO_FIRST):
        assert (got.get("property_type"), got.get("bedrooms")) == ("studio", 0.0), got
    for text in GYM_AS_AMENITY:
        bot, web = both(h, text)
        # _studio_is_business: "\bgym\b[^\n.]{0,12}\bstudio\b$" takes "gym] " and
        # "gym - " as a gym studio, so type and bedrooms are lost
        assert (bot.get("property_type"), bot.get("bedrooms")) == ("studio", 0.0), (text, bot)
        assert (web.get("property_type"), web.get("bedrooms")) == ("studio", 0.0), (text, web)
