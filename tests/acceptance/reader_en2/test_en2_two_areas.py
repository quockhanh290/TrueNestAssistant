"""READER-EN2 acceptance, part D: a place on two units and the beach store
both old districts, no ward, and match a listing in either (owner decisions
23/10/2026 Q1 and Q2; gate round 0, rules G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Owner Q1 (23/10): My Khe (Sơn Trà + Ngũ Hành Sơn) and Dragon Bridge / Han
river (Hải Châu + Sơn Trà) store both districts, no ward; matching takes a
listing in either district. Owner Q2: "near the beach" / "beach" store Sơn
Trà + Ngũ Hành Sơn by the same mechanism.

Storage (spec 3.1, measured on 0f503be): the existing list column
accepted_areas (db/core.py:107) holds the districts, district and ward stay
empty. The column already takes a list of catalog names
(db/clients.py:81-127 _validated_choice_lists), and the matcher already uses
it before district and ward (db/matching.py:266-268 hard filter, 350-354
score). What is missing at 0f503be: no reader fills it, the bot and web
labels print only district, and the web create / update refuse the key
(webapp/api_clients_deals.py:229-232 and 314-316, unknown_field).

The label for two districts is "Sơn Trà, Ngũ Hành Sơn": the districts in
locations.OLD_DISTRICTS order joined by ", ", the same comma list that
db/match.py request_summary_line prints for accepted_areas.

Rule R17: every must-read text is paired with a must-stay-empty text.
"""
import pytest

from en2_harness import OWNER, TR, Harness, row_areas


BASE = "Khách {name} {phone}: looking for a 2PN apartment {tail}"
ST, HC, NHS, TK = "Sơn Trà", "Hải Châu", "Ngũ Hành Sơn", "Thanh Khê"
NOTHING = (None, None, frozenset())
MYKHE = (None, None, frozenset({ST, NHS}))
BRIDGE = (None, None, frozenset({HC, ST}))
MYKHE_LABEL = "Sơn Trà, Ngũ Hành Sơn"
# Cập nhật 17/11 theo V6.5 981e8846 (Khanh 17/11 e/h): địa danh đứng riêng đọc theo luật 5 km
# (3 km khi có "near/close to"): district, ward trống; accepted_areas = các phường trong bán kính
# (đo trên danh mục hiện tại 17/11). Bãi biển không tên ("near the beach") vẫn là MYKHE ở trên.
AH, AK, HCU = "An Hải", "An Khê", "Hòa Cường"
NEAR_MY_KHE = (None, None, frozenset({AH, HC, NHS}))                 # near My Khe, 3 km
NEAR_BRIDGE = (None, None, frozenset({AH, HCU, HC, TK}))             # close to Dragon Bridge, 3 km
BY_HAN_RIVER = (None, None, frozenset({AH, AK, HCU, HC, ST, TK}))    # by the Han river, 5 km
NEAR_MY_KHE_LABEL = "An Hải, Hải Châu, Ngũ Hành Sơn"

# (id, must-read tail, expected row areas), must-stay-empty tail
TWO_UNIT = [
    (("my_khe", "near My Khe beach", NEAR_MY_KHE), "near the lake"),
    (("dragon_bridge", "close to Dragon Bridge", NEAR_BRIDGE), "close to a bridge"),
    (("han_river", "by the Han river", BY_HAN_RIVER), "by the river"),
]
BEACH = [
    (("near_the_beach", "near the beach"), "does not need to be by the beach"),
    (("walking_distance", "walking distance to the beach"), "away from the beach, somewhere quiet"),
    (("not_too_far", "not too far from the beach"),
     "please don't send places on a busy road, a noisy street or close to the beach"),
    (("beachfront", "beachfront if possible"), "near An Bang beach"),
]


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _phone(n):
    return f"0905222{n:03d}"


@pytest.mark.parametrize("pair", TWO_UNIT, ids=[p[0][0] for p in TWO_UNIT])
def test_a_place_on_two_units_stores_both_districts_and_no_ward(h, pair):
    """Cập nhật 17/11 theo V6.5 981e8846: tên test giữ nguyên; nay lưu các phường trong bán kính, không ward/district."""
    (_id, tail, expected), empty_tail = pair
    saved = h.paste_client(BASE.format(name="Anna", phone=_phone(401), tail=tail))
    assert saved is not None, "paste flow saved nothing"
    assert row_areas(saved) == expected, (tail, row_areas(saved))
    other = h.paste_client(BASE.format(name="Ben", phone=_phone(402), tail=empty_tail))
    assert other is not None
    assert row_areas(other) == NOTHING, (empty_tail, row_areas(other))


@pytest.mark.parametrize("pair", BEACH, ids=[p[0][0] for p in BEACH])
def test_the_beach_stores_son_tra_and_ngu_hanh_son(h, pair):
    """A negated or excluded beach ("does not need to be by", "away from", a
    "don't send ..." list that runs across commas, client_request.py:339
    _exclusion_spans) and a named beach outside Da Nang (An Bàng is in Hội An) store
    no beach districts; "not too far from the beach" is a wish, not a
    negation (8 of the 979 leads say it that way, spec section 1)."""
    (_id, tail), empty_tail = pair
    saved = h.paste_client(BASE.format(name="Cleo", phone=_phone(410), tail=tail))
    assert saved is not None
    assert row_areas(saved) == MYKHE, (tail, row_areas(saved))
    other = h.paste_client(BASE.format(name="Dora", phone=_phone(411), tail=empty_tail))
    assert other is not None
    assert row_areas(other)[2] != frozenset({ST, NHS}), (empty_tail, row_areas(other))
    assert row_areas(other) == NOTHING, (empty_tail, row_areas(other))


def test_a_two_district_client_matches_a_listing_in_either_district(h):
    """Same set on the bot (db.matching.client_matches, the matcher the bot
    match screen calls) and the web (GET /api/client/<id>/matches), and from
    the listing side (GET /api/listing/<id>/clients).
    Cập nhật 17/11 theo V6.5 981e8846: "near My Khe" lưu An Hải, Hải Châu, Ngũ Hành Sơn (3 km), nên căn Hải Châu
    nay khớp; căn Thanh Khê (ngoài 3 km) là căn không được khớp."""
    import db
    from db import matching
    son_tra = h.add_listing(ST, "An Hải")
    nhs = h.add_listing(NHS, NHS)
    hai_chau = h.add_listing(HC, HC)
    thanh_khe = h.add_listing(TK, TK)
    saved = h.paste_client(BASE.format(name="Eli", phone=_phone(420), tail="near My Khe beach, under 15tr"))
    assert row_areas(saved) == NEAR_MY_KHE, row_areas(saved)
    bot_ids = {i["listing"]["id"] for i in matching.client_matches(OWNER, db.get_client(saved["id"]))["items"]}
    assert bot_ids == {son_tra, nhs, hai_chau}, bot_ids
    status, body = h.web("GET", f"/api/client/{saved['id']}/matches")
    assert status == 200, body
    assert {i["id"] for i in body["items"]} == bot_ids, body["items"]
    for lid, wanted in ((son_tra, True), (nhs, True), (hai_chau, True), (thanh_khe, False)):
        status, body = h.web("GET", f"/api/listing/{lid}/clients")
        assert status == 200, body
        assert (saved["id"] in {i["id"] for i in body["items"]}) is wanted, (lid, body["items"])
    # R17: a client with no area still matches all three (unchanged rule)
    open_client = h.paste_client(BASE.format(name="Fred", phone=_phone(421), tail="near the lake, under 15tr"))
    assert row_areas(open_client) == NOTHING
    open_ids = {i["listing"]["id"] for i in matching.client_matches(OWNER, db.get_client(open_client["id"]))["items"]}
    assert open_ids == {son_tra, nhs, hai_chau, thanh_khe}, open_ids


def test_bot_and_web_print_both_districts_with_one_label(h):
    """Bot confirm line "📍 Khu vực:" (feat_clients.py:375-376), bot client
    card "💰 Nhu cầu:" (feat_clients.py:1073 via _client_req_summary) and the
    web client (GET /api/client/<id>: accepted_areas and area_label, the
    shared label WARDFORM adds) print the same "Sơn Trà, Ngũ Hành Sơn". A
    one-district client keeps its one name.
    Cập nhật 17/11 theo V6.5 981e8846: "near My Khe" -> nhãn là các phường trong 3 km, cùng một chuỗi trên bot và web."""
    confirm = h.paste_confirm(BASE.format(name="Gia", phone=_phone(430), tail="near My Khe beach"))
    assert f"📍 Khu vực: <b>{NEAR_MY_KHE_LABEL}</b>" in confirm, confirm
    h.tap(OWNER, "clients:pasteok")
    import db
    saved = [c for c in db.list_clients(OWNER, limit=100) if c.get("phone") == _phone(430)][0]
    card = h.detail_text(saved["id"])
    assert NEAR_MY_KHE_LABEL in card, card
    status, body = h.web("GET", f"/api/client/{saved['id']}")
    assert status == 200, body
    assert set(body.get("accepted_areas") or []) == set(NEAR_MY_KHE[2]), body
    assert body.get("area_label") == NEAR_MY_KHE_LABEL, body
    one = h.paste_confirm(BASE.format(name="Hai", phone=_phone(431), tail="in Son Tra"))
    assert f"📍 Khu vực: <b>{ST}</b>" in one, one
    assert NEAR_MY_KHE_LABEL not in one and MYKHE_LABEL not in one, one


def test_editing_the_area_replaces_both_districts_on_bot_and_web(h):
    """Spec 3.1 edit rule: an edit that names no place keeps both districts;
    an edit that names one area replaces both with that one; an edit that
    names a two-unit place on a one-district client stores both. Bot edit =
    client:editfield:<id>:requirements (merge_requirements); web edit = PUT
    /api/client/<id> (db/clients.py:455-458 resets accepted_areas when the
    district changes).
    Cập nhật 17/11 theo V6.5 981e8846: "near My Khe" / "close to Dragon Bridge" -> các phường trong 3 km."""
    saved = h.paste_client(BASE.format(name="Ivy", phone=_phone(440), tail="near My Khe beach"))
    assert row_areas(saved) == NEAR_MY_KHE, row_areas(saved)
    kept = h.edit_requirements(saved["id"], "2PN dưới 12tr")
    assert row_areas(kept) == NEAR_MY_KHE, row_areas(kept)
    assert kept.get("budget_max") == 12 * TR
    status, body = h.web("PUT", f"/api/client/{saved['id']}", {"fields": {"urgency": "urgent"}})
    assert status == 200, body
    import db
    assert row_areas(db.get_client(saved["id"])) == NEAR_MY_KHE
    status, body = h.web("PUT", f"/api/client/{saved['id']}", {"fields": {"district": TK}})
    assert status == 200, body
    web_one = row_areas(db.get_client(saved["id"]))
    assert web_one[0] == TK and web_one[2] <= {TK}, web_one
    other = h.paste_client(BASE.format(name="Jay", phone=_phone(441), tail="near the beach"))
    assert row_areas(other) == MYKHE, row_areas(other)
    bot_one = h.edit_requirements(other["id"], "2PN Hải Châu dưới 15tr")
    assert bot_one.get("district") == HC and row_areas(bot_one)[2] <= {HC}, row_areas(bot_one)
    back = h.edit_requirements(other["id"], "2PN close to Dragon Bridge")
    assert row_areas(back) == NEAR_BRIDGE, row_areas(back)


def test_web_create_with_the_parsed_fields_saves_the_same_row_as_the_bot(h):
    """Bot = web: the mini app form filled from POST /api/clients/parse and
    sent to POST /api/clients stores the same area and move-in date as the bot
    paste of the same text (accepted_areas is refused as unknown_field at
    0f503be, webapp/api_clients_deals.py:229-235)."""
    h.freeze_today(__import__("datetime").date(2026, 10, 23))
    text = BASE.format(name="Kim", phone=_phone(450), tail="near the beach, move in from 1 December")
    bot_row = h.paste_client(text)
    assert row_areas(bot_row) == MYKHE, row_areas(bot_row)
    req = h.web_requirements(text)
    body = {"name": "Kim web", "phone": _phone(451), "bedrooms": req.get("bedrooms"),
            "district": req.get("district") or "", "ward": req.get("ward") or "",
            "accepted_areas": req.get("accepted_areas") or [],
            "move_in_date": req.get("move_in_date")}
    status, out = h.web("POST", "/api/clients", body)
    assert status == 201, out
    import db
    web_row = db.get_client(out["id"])
    assert row_areas(web_row) == row_areas(bot_row), (row_areas(web_row), row_areas(bot_row))
    assert web_row.get("move_in_date") == bot_row.get("move_in_date") == "2026-12-01"


def test_paste_fix_area_reads_the_same_places_before_saving(h):
    """Paste fix "📍 Khu vực" (feat_clients.py:515-524 at 3d84d4a): a typed
    two-unit place stores both districts; a typed unit replaces both with
    one. Refreshed on 3d84d4a: the fix step reads with the shared reader
    (spec 3.1), so a bare typed "Hải Châu" follows owner ruling 24/10 (HOIAN
    name clash): district Hải Châu, no ward. Main 3d84d4a still stores ward
    Hải Châu here, because the fix step calls client_area(text) without the
    parse_query district that turns the clash rule on.
    Cập nhật 17/11 theo V6.5 981e8846: gõ "near My Khe" -> các phường trong 3 km."""
    _picker, replies, row = h.paste_fix_text(
        BASE.format(name="Lia", phone=_phone(460), tail="under 15tr"), "district", "near My Khe")
    assert f"📍 Khu vực: <b>{NEAR_MY_KHE_LABEL}</b>" in replies[-1], replies[-1]
    assert row_areas(row) == NEAR_MY_KHE, row_areas(row)
    _picker, replies, row = h.paste_fix_text(
        BASE.format(name="Max", phone=_phone(461), tail="near My Khe beach"), "district", "Hải Châu")
    assert f"📍 Khu vực: <b>{HC}</b>" in replies[-1], replies[-1]
    assert row_areas(row)[0] == HC and row_areas(row)[2] <= {HC}, row_areas(row)
    assert row_areas(row)[1] is None, row_areas(row)
