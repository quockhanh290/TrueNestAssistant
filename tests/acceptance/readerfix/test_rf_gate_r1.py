"""READERFIX gate round 1: gaps the round 0 tests did not catch.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Spec: _spec_readerfix.md sections 3.4 (listing naming a studio and a count),
3.5 and 3.7 (requirement edit reads like parse_query), section 8.
Each test first checks its must-stay partners (rule R17, green on the lane),
then the case the lane gets wrong. Every text is written for these tests;
none is copied from a real post, no real phone.
Corpus (RentInDanang posts, read only, gate round 1): item 1 changes 105
posts, item 2 changes 5, item 3 and 4 together about 22.
"""
import pytest

from rf_harness import Harness, bedroom_choices

PHONE = " LH 0905123456"



@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def counts(req):
    return {str(x).rstrip("+") for x in bedroom_choices(req)}


# item 1: "spa" is a business word only as a whole word; "spacious" is not.
SPACIOUS_STUDIO = [
    "Spacious studio apartment near My Khe beach, Son Tra, 7 million per month" + PHONE,
    "Cho thuê spacious studio có ban công lớn, Hải Châu 6tr" + PHONE,
]
BUSINESS_HOUSE = ("Cho thuê nhà nguyên căn Hải Châu 20tr, hợp làm spa, studio, homestay" + PHONE)

# item 2: a studio is a business or room name only when EVERY studio word in
# the text is one (spec 3.4 point 2); a gym or pool word near the unit studio
# does not make it a business studio.
STUDIO_WITH_GYM_NEARBY = [
    "Studio mới 100%, có hồ bơi và gym, studio full nội thất, Sơn Trà 6tr" + PHONE,
    "Cho thuê căn studio Hải Châu 5tr, tầng 1 có phòng gym studio cho cư dân" + PHONE,
]
YOGA_ROOM_2PN = ("Cho thuê căn hộ 2PN Sơn Trà 9tr/tháng, tầng 1 có phòng tập yoga studio" + PHONE)

# item 3: studio and a count joined as an alternative is multi-unit (spec 3.4
# point 3, owner round 4 answer 3: "studio/1br stays empty and the bot asks")
STUDIO_OR_COUNT = [
    "Cho thuê căn hộ studio/1br Sơn Trà, giá 6tr" + PHONE,
    "Cho thuê studio & 1 bedroom, Hải Châu 7tr" + PHONE,
    "Cho thuê căn 1PN hoặc studio, Sơn Trà 6tr" + PHONE,
]
ONE_UNIT = ("Cho thuê căn hộ studio 1 phòng ngủ có ban công, Sơn Trà 7tr" + PHONE, 1.0)

# item 4: a price written after studio, "N căn studio" and a room number are
# multi-unit signs even with one bedroom count (spec 3.4 point 3)
MULTI_UNIT_ONE_COUNT = [
    "Căn hộ dịch vụ Hải Châu, studio: 5tr, 1PN: 7tr" + PHONE,
    "Còn 3 căn studio và căn 1PN, Sơn Trà, giá từ 5tr" + PHONE,
    "Phòng P501 studio, phòng P502 1PN, Hải Châu 6tr" + PHONE,
]
STUDIO_PRICE_K = ("Cho thuê studio Hải Châu 5tr, phí xe 100k studio có thang máy" + PHONE)

# item 5: the bot requirement edit reads bedroom choices exactly like
# parse_query (spec 3.7: "merge_requirements (bot edit) reads the same way
# because it calls parse_query"); a floor, a people count or a price range
# is never a bedroom choice.
EDIT_ONE_COUNT = [
    ("ngân sách 4-5tr, cần 1PN", {"1"}),
    ("tầng 5, cần 1PN, hay gọi em buổi tối", {"1"}),
    ("budget 5-7tr, 2PN", {"2"}),
]


def test_spacious_studio_listing_stays_studio_0pn_bot_equals_web(h):
    # must-stay partner: a house for spa, studio, homestay is a house, no count
    for got in (h.paste_listing(7401, BUSINESS_HOUSE), h.web_listing(BUSINESS_HOUSE)):
        assert (got.get("property_type"), got.get("bedrooms")) == ("house", None), got
    for text in SPACIOUS_STUDIO:
        bot = h.paste_listing(7401, text)
        web = h.web_listing(text)
        # parser._studio_is_business: "(?:spa|...)[^\n.]{0,12}\bstudio" has no
        # word boundary, so "spacious studio" reads as a spa business
        assert (bot.get("property_type"), bot.get("bedrooms")) == ("studio", 0.0), (text, bot)
        assert (web.get("property_type"), web.get("bedrooms")) == ("studio", 0.0), (text, web)


def test_unit_studio_with_a_gym_word_nearby_stays_studio_0pn(h):
    # must-stay partner: a 2PN apartment with a yoga studio room keeps 2PN
    for got in (h.paste_listing(7401, YOGA_ROOM_2PN), h.web_listing(YOGA_ROOM_2PN)):
        assert (got.get("property_type"), got.get("bedrooms")) == ("apartment", 2.0), got
    for text in STUDIO_WITH_GYM_NEARBY:
        bot = h.paste_listing(7401, text)
        web = h.web_listing(text)
        # spec 3.4 point 2 "every studio word"; the lane checks any one
        assert (bot.get("property_type"), bot.get("bedrooms")) == ("studio", 0.0), (text, bot)
        assert (web.get("property_type"), web.get("bedrooms")) == ("studio", 0.0), (text, web)


def test_listing_offering_studio_or_one_bedroom_leaves_bedrooms_empty(h):
    # must-stay partner: one unit named studio with one count keeps the count
    text, beds = ONE_UNIT
    for got in (h.paste_listing(7401, text), h.web_listing(text)):
        assert got.get("bedrooms") == beds, (text, got)
    for text in STUDIO_OR_COUNT:
        web = h.web_listing(text)
        bot = h.paste_listing(7401, text)
        # parser.parse_bedrooms(listing=True): the one-count early return runs
        # before any alternative check and gives 1.0
        assert bot.get("bedrooms") is None, (text, bot)
        assert "bedrooms" in h.confirm_listing(7401), text
        assert web.get("bedrooms") is None, (text, web)
        assert "bedrooms" in h.web_listing_missing(text), text


def test_listing_with_a_price_after_studio_or_several_studio_units_leaves_bedrooms_empty(h):
    # must-stay partner: a studio with a 100k fee and no count stays 0PN
    for got in (h.paste_listing(7401, STUDIO_PRICE_K), h.web_listing(STUDIO_PRICE_K)):
        assert (got.get("property_type"), got.get("bedrooms")) == ("studio", 0.0), got
    text, beds = ONE_UNIT
    assert h.web_listing(text).get("bedrooms") == beds
    for text in MULTI_UNIT_ONE_COUNT:
        web = h.web_listing(text)
        bot = h.paste_listing(7401, text)
        # parser.parse_bedrooms(listing=True): one count and no building word
        # returns that count before the price / "N can studio" / room checks
        assert bot.get("bedrooms") is None, (text, bot)
        assert web.get("bedrooms") is None, (text, web)
        assert "bedrooms" in h.web_listing_missing(text), text


def test_bot_requirement_edit_never_takes_a_floor_or_price_number_as_a_bedroom_choice(h):
    import db
    # must-stay partner: two counts joined by hoặc keep both (spec 3.7)
    cid = db.create_client(7401, name="Bình", phone="0905111262",
                           requirements={"bedrooms": 2.0, "district": "Hải Châu"})
    assert counts(h.edit_client_requirements(7401, cid, "3 hoặc 4PN Hải Châu")) == {"3", "4"}
    for text, want in EDIT_ONE_COUNT:
        # the web reads the same sentence through POST /api/clients/parse
        assert counts(h.web_client(text)) == want, (text, h.web_client(text))
        cid = db.create_client(7401, name="An", phone="0905111263",
                               requirements={"bedrooms": 0, "accepted_bedrooms": ["studio", 2]})
        after = h.edit_client_requirements(7401, cid, text)
        # db/client_rules.merge_requirements "tail" block: a lone digit within
        # 30 characters before "NPN" joins the choices ([4, 1], [5, 1], [5, 2])
        assert counts(after) == want, (text, after)


def test_room_client_that_also_names_a_room_of_the_home_stays_room_bot_equals_web(h):
    """NEW (gate round 1, reproduction): spec 3.7 drops type room only when the
    word phòng is part of a room name; a phòng trọ request that also names a
    private bathroom is still a room client. 0 RentInDanang leads have this
    shape; 2 leads lose room on the lane, both as the spec intends."""
    # must-stay partners (acceptance test_rf_bedroom_choices): no type from phòng ngủ
    assert h.web_client("cần 2 phòng ngủ Hải Châu").get("property_type") != "room"
    assert h.web_client("cần phòng trọ gần trường").get("property_type") == "room"
    # the bot paste needs a name to save (feat_clients asks "Tên khách là gì")
    text = "Khách Lan 0905111264 cần thuê phòng trọ Hải Châu gần trường, có phòng tắm riêng, dưới 3tr"
    web = h.web_client(text)
    saved = h.paste_client(7401, text)
    assert saved, ("paste saved nothing", text)
    # parser.parse_query: any room-name word clears room, even next to phòng trọ
    assert web.get("property_type") == "room", (text, web)
    assert saved.get("property_type") == "room", (text, saved)
