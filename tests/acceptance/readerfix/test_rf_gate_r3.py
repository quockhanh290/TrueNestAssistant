"""READERFIX gate round 3: coordinator rulings Q-A and Q-B, and the gaps the
round 3 lane opened on the RentInDanang posts.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Spec: _spec_readerfix.md section 3.4 (owner: a listing that offers several
room types leaves bedrooms empty; one unit named studio keeps 0PN, or its one
count). Coordinator rulings 24/10: Q-A a bot answer "ko phải studio" reads
empty, not 0; Q-B "Studio 30m2, 2 beds" reads 0 bedrooms, the rule sees
"2-bedroom" and runs after the multi-unit check.
The two ruling tests are green on the lane and pin the rulings (they kill
round 2 mutations N18 and N1). Every other test was a strict xfail in round 3 (marks removed by the
round 4 gate): its must-stay partners first, then the round 3 gap.
Every text is written for these tests; none is copied from a real post.
Corpus (RentInDanang posts, read only, gate round 3): item 1 changes 471
posts that main and the coordinator reference both read studio 0PN.
"""
import pytest

from rf_harness import Harness

PHONE = " LH 0905123456"


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def both(h, text):
    return h.paste_listing(7401, text), h.web_listing(text)


# ruling Q-A: the bot bedrooms answer goes through feat_listings._validate_edit
def test_ruling_qa_bot_bedrooms_answer_ko_phai_studio_is_not_0():
    from listings import feat_listings
    assert feat_listings._validate_edit("bedrooms", "studio")[0] == 0.0
    assert feat_listings._validate_edit("bedrooms", "2PN")[0] == 2.0
    for text in ("ko phải studio", "không phải studio", "not a studio"):
        value, error = feat_listings._validate_edit("bedrooms", text)
        # parse_bedrooms default path: a refused studio is not 0 bedrooms
        assert value is None and error, (text, value)


# ruling Q-B: "N beds" in a one-unit studio post is beds, not bedrooms
QB_STUDIO_BEDS = [
    "Studio 30m2, 2 beds, Son Tra 7tr" + PHONE,
    "Studio with 1 bed, Hai Chau 5tr" + PHONE,
]
QB_AFTER_MULTI = [
    # a hyphen count is a count (Q-B must see "2-bedroom")
    "Studio with 1 bed, and a 2-bedroom unit on the top floor, Son Tra" + PHONE,
    # several room types win over the N beds rule
    "Studio: 6tr, 1PN: 8tr, studio có 2 beds, Hải Châu" + PHONE,
]


def test_ruling_qb_n_beds_in_a_studio_is_0pn_after_the_multi_unit_check(h):
    for text in QB_STUDIO_BEDS:
        for got in both(h, text):
            assert (got.get("property_type"), got.get("bedrooms")) == ("studio", 0.0), (text, got)
    for text in QB_AFTER_MULTI:
        for got in both(h, text):
            assert got.get("bedrooms") is None, (text, got)


# item 1: a studio post that names no bedroom count is one studio, 0PN,
# whatever building, unit, apartment, room number or price words it has.
# The multi-unit signs only matter when the post also names a count.
STUDIO_NO_COUNT = [
    "Studio unit for rent in Son Tra, 6tr" + PHONE,
    "Cozy studio in a new building, Hai Chau 5tr" + PHONE,
    "Studio for rent, the apartment is fully furnished, 6tr" + PHONE,
    "Căn hộ studio tòa nhà mới, Hải Châu 5tr" + PHONE,
    "Studio Hải Châu, giá: 5,500,000 VND/tháng" + PHONE,
    "Phòng P302 studio full nội thất, Sơn Trà 5tr" + PHONE,
    "1 bed 1 bath apartment/condo\nStudio apartment Hai Chau, 6th floor, 9,000,000 VND/month" + PHONE,
]
PLAIN_STUDIO = "Cho thuê căn hộ studio full nội thất Hải Châu 6tr" + PHONE


def test_studio_post_with_no_count_stays_studio_0pn_whatever_building_words(h):
    for got in both(h, PLAIN_STUDIO):
        assert (got.get("property_type"), got.get("bedrooms")) == ("studio", 0.0), got
    for text in STUDIO_NO_COUNT:
        bot, web = both(h, text)
        # parser.parse_bedrooms (round 3): _listing_has_multiple_room_types runs
        # before any count is found, so "unit", "building", "apartment",
        # "tòa nhà", "P302" or "giá: 5,500,000" alone give empty bedrooms
        assert (bot.get("property_type"), bot.get("bedrooms")) == ("studio", 0.0), (text, bot)
        assert (web.get("property_type"), web.get("bedrooms")) == ("studio", 0.0), (text, web)


# item 2: one unit, one count: the singular word apartment (also in the
# Marketplace header "apartment/condo") is not a multi-unit sign, and a header
# "1 bed" with "1 bedroom" in the body is the same count.
ONE_UNIT_ONE_COUNT = [
    "1 bed 1 bath apartment/condo\nBright studio with balcony, Son Tra 10tr\n1 bedroom, private balcony" + PHONE,
    "Studio apartment for rent, the apartment has 1 bedroom, Hai Chau 8tr" + PHONE,
]
TWO_COUNTS = "Cho thuê studio, căn 1PN và căn 2PN Hải Châu, giá từ 5tr" + PHONE


def test_one_studio_unit_with_one_count_keeps_the_count_despite_apartment_word(h):
    for got in both(h, TWO_COUNTS):
        assert got.get("bedrooms") is None, got
    for text in ONE_UNIT_ONE_COUNT:
        bot, web = both(h, text)
        # "(?<!studio )apartments?" and "\d+ beds? plus any count" are multi-unit signs today
        assert bot.get("bedrooms") == 1.0, (text, bot)
        assert web.get("bedrooms") == 1.0, (text, web)


# item 3: a hyphen count joined to studio by a slash, and "studio và 2PN",
# are alternatives (several room types).
ALTERNATIVES = [
    "1-bedroom / studio apartment on Dang Vu Hy, Son Tra 12tr" + PHONE,
    "Cho thuê theo tháng, loại studio và 2PN, 40-70m2, Sơn Trà" + PHONE,
]
ONE_UNIT = "Cho thuê căn hộ studio 1 phòng ngủ có ban công, Sơn Trà 7tr" + PHONE


def test_hyphen_count_slash_studio_and_studio_va_count_leave_bedrooms_empty(h):
    for got in both(h, ONE_UNIT):
        assert got.get("bedrooms") == 1.0, got
    for text in ALTERNATIVES:
        bot, web = both(h, text)
        # the alternative sign allows no hyphen before "bedroom" and no "và"
        assert bot.get("bedrooms") is None, (text, bot)
        assert web.get("bedrooms") is None, (text, web)
        assert "bedrooms" in h.web_listing_missing(text), text


# item 4: a refused studio with "N beds" is not 0 bedrooms (0 means studio).
NEGATED_WITH_BEDS = "Không phải studio, căn 2 beds Sơn Trà 7tr" + PHONE


def test_refused_studio_with_n_beds_is_not_read_as_0pn(h):
    for got in both(h, "Không phải studio, căn 2PN Sơn Trà 7tr" + PHONE):
        assert got.get("bedrooms") == 2.0, got
    for got in both(h, NEGATED_WITH_BEDS):
        # _legacy_parse_bedrooms: the N bed early return runs before the
        # negation branch and gives 0.0 on a post that refuses studio
        assert got.get("bedrooms") != 0.0, got
