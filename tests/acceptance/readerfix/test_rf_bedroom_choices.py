"""READERFIX acceptance, part F (owner 23/10, added to READERFIX, no new lane):
a broker client text naming two bedroom counts keeps both counts, and a
client text that only names "phòng ngủ" is not a "phòng trọ" client, on the
bot paste, the bot requirement edit and the web paste alike (gate round 0,
G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

CLIENTBR-WEB (owner 23/10, runs after READERFIX) decides whether a typed
"4PN" means exactly 4 or "4 or more" (stored "4+"). These tests pin only the
LIST of bedroom numbers (counts() strips a trailing "+"), never whether 4 is
exactly 4 or 4+, so they stay valid after CLIENTBR-WEB lands.

Real paths (rule R7): bot paste clients:new -> clients:addmode:paste -> text
-> clients:pasteok (feat_clients.py parse_client_freetext -> parser.parse_query);
bot edit client:editfield:<id>:requirements -> text (db/client_rules.py
merge_requirements -> parser.parse_query); web POST /api/clients/parse
(webapp/server.py -> webapp/api_clients_deals.py parse_text_api).

Sources (rule R8), measured 23/10 on main b4c2be1:
  parser.parse_query reads bedroom numbers with r"(\\d+)\\s*(?:pn|phòng ngủ|
    phong ngu)" only: "3 hoặc 4PN" -> accepted_bedrooms [4] (the 3 is lost),
    "4-5PN" -> bedrooms 5.0 and no accepted_bedrooms (the 4 is lost).
  parser.PROPERTY_TYPES has the bare key "phòng" -> "room" and
    parse_property_type is a substring search, so every accented
    "N phòng ngủ" client reads property_type "room" ("4 phòng ngủ trở lên",
    "2 phòng ngủ"); db/matching._passes_hard then keeps only room listings.
  RID leads (979 kept), spec section 1 point 7.
All texts are written for these tests (no real post, no real phone).
"""
import pytest

from rf_harness import Harness, bedroom_choices



def counts(req):
    """Bedroom choices with a trailing '+' stripped: pins the list of numbers,
    not whether a count means exactly N or N or more (CLIENTBR-WEB)."""
    return {str(x).rstrip("+") for x in bedroom_choices(req)}


# must read both counts
TWO_COUNTS = [
    ("Khách Lan 0905111251 cần 3 hoặc 4PN Hải Châu dưới 20tr", {"3", "4"}),
    ("Khách Mai 0905111252 cần 4-5PN Sơn Trà dưới 30tr", {"4", "5"}),
    ("Khách Hoa 0905111253 cần căn 4 - 5 PN Sơn Trà dưới 30tr", {"4", "5"}),
]

# must stay one count (rule R17, as many as TWO_COUNTS); all pass on b4c2be1:
# a number before people, a floor or a price is not a bedroom choice
ONE_COUNT = [
    ("Khách Nga 0905111254 2 người ở, cần 3PN Hải Châu dưới 20tr", {"3"}),
    ("Khách Hạnh 0905111255 thích tầng 5, cần 2PN Sơn Trà dưới 12tr", {"2"}),
    ("Khách Phong 0905111256 ngân sách 4-5tr, cần 1PN Cẩm Lệ", {"1"}),
]

# must not be a room client
NOT_ROOM = [
    "Khách Tâm 0905111257 cần 4 phòng ngủ trở lên Sơn Trà dưới 30tr",
    "Khách Sơn 0905111258 cần 2 phòng ngủ Hải Châu dưới 12tr",
]

# must stay a room client (rule R17); all pass on b4c2be1
STILL_ROOM = [
    "Khách Tùng 0905111259 cần phòng trọ Hải Châu dưới 3tr",
    "Khách Vũ 0905111260 cần thuê phòng gần trường, Liên Chiểu dưới 3tr",
]


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.mark.parametrize("text,want", TWO_COUNTS, ids=["hoac", "range", "range_spaced"])
def test_two_bedroom_counts_keep_both_bot_equals_web(h, text, want):
    web = h.web_client(text)
    saved = h.paste_client(7401, text)
    assert saved, "paste saved nothing"
    # b4c2be1: "3 hoặc 4PN" -> {4}, "4-5PN" -> {5} on both sides
    assert counts(web) == want, web
    assert counts(saved) == want, saved


def test_one_count_texts_stay_one_count_and_the_first_pair_reads_both(h):
    for text, want in ONE_COUNT:
        assert counts(h.web_client(text)) == want, text
        saved = h.paste_client(7401, text)
        assert saved and counts(saved) == want, (text, saved)
    web = h.web_client(ONE_COUNT[2][0])
    assert web.get("max_price") == 5_000_000.0, web     # the price range stays a price
    text, want = TWO_COUNTS[0]
    assert counts(h.web_client(text)) == want, text


def test_bot_requirement_edit_with_two_counts_keeps_both(h):
    import db
    cid = db.create_client(7401, name="Bình", phone="0905111261",
                           requirements={"bedrooms": 2.0, "district": "Hải Châu",
                                         "max_price": 20_000_000.0})
    assert counts(db.get_client(cid)) == {"2"}                       # guard
    after = h.edit_client_requirements(7401, cid, "3 hoặc 4PN Hải Châu dưới 20tr")
    # db/client_rules.merge_requirements -> parse_query -> [4] on b4c2be1
    assert counts(after) == {"3", "4"}, after
    after = h.edit_client_requirements(7401, cid, "4-5PN Hải Châu dưới 30tr")
    assert counts(after) == {"4", "5"}, after


def test_phong_ngu_client_is_not_a_room_client_bot_equals_web(h):
    for text in NOT_ROOM:
        web = h.web_client(text)
        saved = h.paste_client(7401, text)
        assert saved, ("paste saved nothing", text)
        # b4c2be1: PROPERTY_TYPES "phòng" -> "room" on both sides
        assert web.get("property_type") != "room", (text, web)
        assert saved.get("property_type") != "room", (text, saved)
        # no other type word in the text: no type is invented either
        assert not web.get("property_type") and not saved.get("property_type"), (text, web, saved)
        assert "4" in counts(web) or "2" in counts(web), (text, web)


def test_room_words_stay_room_and_a_house_with_bedrooms_stays_a_house(h):
    for text in STILL_ROOM:
        assert h.web_client(text).get("property_type") == "room", text
        saved = h.paste_client(7401, text)
        assert saved and saved.get("property_type") == "room", (text, saved)
    web = h.web_client("Khách Lộc 0905111262 cần nhà 4 phòng ngủ trở lên Sơn Trà dưới 30tr")
    assert web.get("property_type") == "house", web
    # the first NOT_ROOM text, web side: reads room on b4c2be1
    assert h.web_client(NOT_ROOM[0]).get("property_type") != "room"


def test_bot_requirement_edit_phong_ngu_does_not_make_a_room_client(h):
    import db
    cid = db.create_client(7401, name="Cường", phone="0905111263",
                           requirements={"bedrooms": 3.0, "district": "Sơn Trà",
                                         "max_price": 30_000_000.0})
    assert not db.get_client(cid).get("property_type")               # guard
    after = h.edit_client_requirements(7401, cid, "4 phòng ngủ trở lên Sơn Trà dưới 30tr")
    # merge_requirements copies parse_query property_type "room" on b4c2be1
    assert after.get("property_type") != "room", after
    assert "4" in counts(after), after
