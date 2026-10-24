"""READERFIX acceptance, part B: a client text that refuses a studio in the
common broker wordings ("ko cần", "kg cần", "không muốn", "không thích",
"ko phải", "không lấy", "không tìm") is not saved as a studio client, on the bot paste,
the bot requirement edit and the web paste alike (gate round 0, G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Not duplicated here: "không cần studio" on the broker paste belongs to
MATCHFIX B2 (tests/acceptance/matchfix_b2_paste/test_sf_a_broker_paste.py,
owner 23/10); "không cần" / "ko cần" in the renter reader belongs to SMALLFIX
(tests/acceptance/smallfix/test_sf_a_reader_studio.py). READERFIX runs after
both lanes and covers the other wordings.

Real paths (rule R7): bot paste clients:new -> clients:addmode:paste -> text
-> clients:pasteok (feat_clients.py:437-848, parse_query at :306); bot edit
client:editfield:<id>:requirements -> text (db/client_rules.py:142-155
merge_requirements -> parse_query); web POST /api/clients/parse
(webapp/server.py:349 -> webapp/api_clients_deals.py:36 -> feat_clients.py:306).

Sources (rule R8), measured 23/10 on 2d7f582:
  parser.py:784-786 parse_query sets bedrooms 0.0 for any "studio" unless the
    negation regex at :785 matches; it knows "không phải", "không thuê",
    "not a", "no studios" only, and "kh(o|ô)ng" never matches "ko" or "k".
  parser.py:829-834 keeps property_type studio under the same regex.
  every NEGATED text below reads bedrooms 0.0, property_type studio.
  "không tìm studio" is the one Vietnamese refusal wording outside the
    2d7f582 regex found in the 320 RentInDanang leads (spec section 1).
  "không thuê căn hộ studio, 2PN" reads bedrooms 2.0 on 2d7f582 (guard).
  RID corpus counts: spec _spec_readerfix.md section 1.
All texts are written for these tests (no real post, no real phone).
"""
import pytest

from rf_harness import Harness, bedroom_choices, is_studio_choice


# must read: (text, the one bedroom count asked for)
NEGATED = [
    ("Khách Lan 0905111201 cần 2PN, ko cần studio, Hải Châu dưới 10tr", "2"),
    ("Khách Minh 0905111202 kg cần studio, cần 2PN Sơn Trà dưới 10tr", "2"),
    ("Khách Hoa 0905111203 không muốn studio, cần 1PN Sơn Trà dưới 8tr", "1"),
    ("Khách Tú 0905111204 không thích studio, cần 1PN Hải Châu dưới 8tr", "1"),
    ("Khách Nam 0905111205 ko phải studio, 2PN Hải Châu dưới 12tr", "2"),
    ("Khách Vy 0905111206 không lấy studio, cần 1PN Thanh Khê dưới 8tr", "1"),
    ("Khách Quý 0905111207 1PN riêng biệt, không tìm studio, Sơn Trà dưới 9tr", "1"),
]

# must stay a studio client (rule R17: as many as NEGATED); all pass today
STILL_STUDIO = [
    "Khách Mai 0905111211 cần studio Hải Châu dưới 7tr",
    "Khách Lý 0905111212 cần studio, không nuôi pet, Sơn Trà dưới 7tr",
    "Khách Quân 0905111213 không cần cọc nhiều, cần studio Hải Châu dưới 7tr",
    "Khách Hà 0905111214 cần studio, không ở tầng trệt, dưới 7tr",
    "Khách Kim 0905111215 studio không cần ban công, Sơn Trà dưới 7tr",
    "Khách Long 0905111216 không phải đi xa, cần studio gần biển dưới 7tr",
    "Khách Tín 0905111219 không tìm được chỗ ưng, cần studio Hải Châu dưới 7tr",
]

# owner 23/10 Q4: a bare "k" is not a negation word (only ko, kg, không), and
# a price written with k ("100k") never negates the studio after it; all pass
# on 2d7f582. (text, the max price the client keeps)
K_NOT_NEGATION = [
    ("Khách Khoa 0905111242 k cần studio, cần 2PN Sơn Trà dưới 10tr", 10_000_000.0),
    ("Khách Kha 0905111243 ưu tiên k studio, Hải Châu dưới 7tr", 7_000_000.0),
    ("Khách Khôi 0905111244 cần studio Hải Châu dưới 6tr, gửi xe 100k studio có thang máy",
     6_000_000.0),
]


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.mark.parametrize("text,beds", NEGATED, ids=[f"neg{i}" for i in range(1, 8)])
def test_negated_studio_paste_is_not_a_studio_client_bot_equals_web(h, text, beds):
    saved = h.paste_client(7401, text)
    assert saved, "paste saved nothing"
    web = h.web_client(text)
    # parser.py:784-786 / :829-834: bot and web both read bedrooms 0.0 + studio
    assert not is_studio_choice(web), web
    assert bedroom_choices(web) == {beds}, web
    assert not is_studio_choice(saved), saved
    assert bedroom_choices(saved) == {beds}, saved


def test_plain_studio_stays_studio_and_negations_with_other_words_too(h):
    # must-stay probes on bot and web (all pass on 2d7f582)
    for text in STILL_STUDIO:
        saved = h.paste_client(7401, text)
        assert saved and is_studio_choice(saved), (text, saved)
        assert is_studio_choice(h.web_client(text)), text
    for text, max_price in K_NOT_NEGATION:
        saved = h.paste_client(7401, text)
        assert saved and is_studio_choice(saved), (text, saved)
        assert saved.get("budget_max") == max_price, (text, saved)
        web = h.web_client(text)
        assert is_studio_choice(web) and web.get("max_price") == max_price, (text, web)
    # must-stay guard (passes on 2d7f582, parser.py:785 "không thuê căn hộ"):
    # a negation with the dwelling words in between is still a negation
    web = h.web_client("Khách Phúc 0905111217 không thuê căn hộ studio, 2PN Hải Châu dưới 12tr")
    assert not is_studio_choice(web) and bedroom_choices(web) == {"2"}, web
    # the first NEGATED text, web side: reads bedrooms 0.0 + studio today
    web = h.web_client(NEGATED[0][0])
    assert not is_studio_choice(web), web


def test_bot_requirement_edit_ko_can_studio_keeps_the_two_bedroom_client(h):
    import db
    # db/clients.py:20-22: requirements is a parse_query-style dict
    cid = db.create_client(7401, name="Bình", phone="0905111218",
                           requirements={"bedrooms": 2.0, "district": "Hải Châu",
                                         "max_price": 12_000_000.0})
    before = db.get_client(cid)
    assert bedroom_choices(before) == {"2"}, before          # guard
    after = h.edit_client_requirements(7401, cid, "2PN Hải Châu, ko cần studio, dưới 12tr")
    # db/client_rules.py:149 parse_query -> bedrooms 0.0, property_type studio
    assert not is_studio_choice(after), after
    assert bedroom_choices(after) == {"2"}, after


def test_edit_khong_can_studio_nua_drops_studio_and_keeps_one_bedroom(h):
    """Owner 23/10 Q2: a client who takes a studio or a 1PN, and the broker
    types "không cần studio nữa": studio goes, 1PN stays, on the bot and the
    web alike. The mini app has no free-text requirement edit (its
    "Yêu cầu khác" box is stored as text only, webapp/api_clients_deals.py:307-351,
    and its bedroom chip is single choice), so the web side here is: the
    same words read no studio on POST /api/clients/parse, and the mini app
    client page (GET /api/client/<id>) shows the edited client as 1PN only.
    Measured 23/10: GET /api/client/<id> returns the scalar bedrooms only (no
    accepted_bedrooms, on 2d7f582 and on the B2 WIP), so the page check
    catches a studio-only result but not a kept [studio, 1]; the bot row
    assertions above it are the ones that pin the kept choices."""
    import db
    req = {"accepted_bedrooms": ["studio", 1], "district": "Sơn Trà",
           "max_price": 9_000_000.0}
    cid = db.create_client(7401, name="Đào", phone="0905111247", requirements=req)
    assert bedroom_choices(db.get_client(cid)) == {"studio", "1"}     # guard
    after = h.edit_client_requirements(7401, cid, "không cần studio nữa")
    # db/client_rules.py:149 parse_query -> bedrooms 0.0 + studio, and
    # db/clients.py:446-455 replaces [studio, 1] with [0]: a studio-only client
    assert bedroom_choices(after) == {"1"}, after
    assert not is_studio_choice(after), after
    web_row = h.web_client_row(cid)
    assert bedroom_choices(web_row) == {"1"} and not is_studio_choice(web_row), web_row
    assert not is_studio_choice(h.web_client("không cần studio nữa"))
