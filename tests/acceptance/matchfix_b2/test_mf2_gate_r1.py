"""MATCHFIX B2 gate round 1: NEW product bugs found by the gate (rule G1, each with a reproduction).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or
xfail anything here; make these pass in product code, then remove only the xfail line.
Each test is strict xfail and red today on an AssertionError (gate round 1, merged tree
2d7f582 + lane diff, 23/10).
"""
import pytest

import db
import db.matching as matching
from db import listing_rules, today, vntime
from intake import parser as listing_parser

from mf2_harness import FULL_PARSED, OTHER, OWNER, Harness, fold, render_page


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _ids(result):
    return [i["listing"]["id"] for i in result["items"]]


def test_gate_cross_broker_request_keeps_the_ten_percent_of_an_approx_budget(h):
    # Spec 3.6 + R2WEB one-source rule: the cross-broker reader (db/match.py request_criteria ->
    # db/matching.py client_criteria) must carry every field the matcher reads; budget_approx is missing.
    mine = h.listing(price_vnd=5_400_000)
    theirs = h.listing(uid=OTHER, price_vnd=5_400_000)
    cid = h.client(name="Tam", max_price=5_000_000, budget_approx=True, bedrooms=2)
    own = matching.client_matches(OWNER, db.get_client(cid))
    assert mine in _ids(own), "own match list must allow 5.4tr for 'tầm 5tr'"
    rid = db.create_match_request(OWNER, cid, "2PN tầm 5tr")
    shared = db.match.request_matching_listings(db.get_match_request(rid),
                                                responder_broker_id=OTHER, limit=None)
    assert theirs in _ids(shared), _ids(shared)
    item = [i for i in shared["items"] if i["listing"]["id"] == theirs][0]
    assert "400" in (item.get("over_budget_note") or ""), item.get("over_budget_note")


def test_gate_missing_info_line_reserves_a_slot_like_the_stale_line(h):
    # Spec 3.4 d: "it reserves a slot like the stale line; still at most 3 items".
    # db/today.py today_items: max_viewings = 2 if stale else 3 ignores the missing_info line.
    h.listing(drop=("deposit_months",))
    now = vntime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    for hour in (10, 11, 12):
        db.create_viewing(OWNER, client_name=f"Xem {hour}",
                          scheduled_at=vntime.to_ts(now.replace(hour=hour)))
    kinds = [i["kind"] for i in today.today_items(OWNER, now=now)]
    assert len(kinds) <= 3, kinds
    assert "missing_info" in kinds, kinds
    assert kinds.count("viewing") == 2, kinds


def test_gate_studio_plus_three_bedrooms_matches_studio_or_apartment_not_house(h):
    # Spec 3.5: "matches a studio listing or an apartment with that bedroom count";
    # owner 20/10 item 8: keep the type the client said. db/matching.py _accepts_bedroom
    # returns bedrooms in numeric_choices for every type.
    studio = h.listing(property_type="studio", bedrooms=0, price_vnd=6_000_000)
    apt3 = h.listing(property_type="apartment", bedrooms=3, price_vnd=6_000_000)
    house3 = h.listing(property_type="house", bedrooms=3, price_vnd=6_000_000)
    cid = h.client(name="Stu", property_type="studio", accepted_bedrooms=["studio", 3])
    got = _ids(matching.client_matches(OWNER, db.get_client(cid)))
    assert studio in got and apt3 in got, got          # partner: both kept (owner 23/10 Q5)
    assert house3 not in got, got


def test_gate_reader_reads_or_only_as_a_whole_word():
    # parser.py parse_query: re.search(r"(?:cũng được|hoặc|or)", t) has no word boundary, so
    # 'motorbike', 'for', 'floor', 'door' turn every PN number into a choice.
    # Measured on the 9,960 RentInDanang posts: 921 of 1,363 posts that gained accepted_bedrooms
    # gained it only from 'or' inside another word.
    must_read = listing_parser.parse_query("cần 2PN hoặc 3PN")
    assert sorted(must_read.get("accepted_bedrooms") or []) == [2, 3], must_read
    probe = listing_parser.parse_query("cần 2PN, không lấy 3PN, có chỗ để motorbike")
    assert 3 not in (probe.get("accepted_bedrooms") or []), probe
    probe2 = listing_parser.parse_query("cần 2PN, không lấy 3PN, tầng 5 floor cao")
    assert 3 not in (probe2.get("accepted_bedrooms") or []), probe2


def test_gate_reader_stores_each_bedroom_choice_once():
    # R2WEB prints one chip per bedroom choice; [1, 1, 'studio'] prints 1PN twice.
    got = listing_parser.parse_query("studio hoặc 1PN, 1PN có ban công thì tốt")
    choices = got.get("accepted_bedrooms") or []
    assert len(choices) == len(set(map(str, choices))), choices
    assert {str(c) for c in choices} == {"studio", "1"}, choices


def test_gate_listing_without_photos_reports_photos_missing_like_the_save_gate(h):
    # db/listing_rules.missing_required_fields tests `0 in (None, "", [])` for photos, which is
    # False; write_core._critical_missing (the save gate) treats photos < 1 as missing (R15).
    from listings import write_core
    parsed = {k: v for k, v in FULL_PARSED.items()}
    lid = db.create_listing(OWNER, status="submitted", parsed=parsed,
                            raw_text="Cho thuê căn hộ " + "x" * 60, photo_file_ids=[])
    row = db.get_listing(lid)
    assert write_core._critical_missing(row) == ["photos"]
    assert [m["field"] for m in listing_rules.missing_required_fields(row)] == ["photos"]
    status, body = h.web("GET", f"/api/listing/{lid}")
    assert status == 200, body
    assert [m["field"] for m in body.get("missing_required") or []] == ["photos"], body.get("missing_required")


def test_gate_web_budget_edit_clears_the_approx_flag_like_the_bot(h):
    # Spec 3.6: "A later edit with a hard word clears the flag." The bot path
    # (db/client_rules.merge_requirements) clears it; PUT /api/client/<id> with a new budget_max
    # keeps budget_approx True, so 8.6tr still matches an 8tr budget on the web-edited client.
    status, body = h.web("POST", "/api/clients", {"name": "Web", "budget_max": 5_000_000,
                                                  "budget_approx": True, "bedrooms": 2})
    assert status == 201, body
    cid = body["id"]
    assert db.get_client(cid)["budget_approx"] is True
    # webapp/server.py:357-359: PUT body is {"fields": {...}}
    st, put = h.web("PUT", f"/api/client/{cid}", {"fields": {"budget_max": 8_000_000}})
    assert st == 200, put
    assert db.get_client(cid)["budget_approx"] is False


def test_gate_web_match_card_prints_pet_and_over_budget_notes_together(h, tmp_path):
    # pages-more.js: var note = l.pet_note || l.over_budget_note — the bot prints both lines
    # (feat_clients._match_hits_content), the web card drops the over-budget note.
    banned = h.listing(price_vnd=5_400_000, pet_policy="not_allowed", pet_friendly=False)
    cid = h.client(name="Meo", max_price=5_000_000, budget_approx=True, bedrooms=2, pets="mèo")
    bot_text = fold(h.texts(h.tap(OWNER, f"client:match:{cid}")))
    assert "thu cung" in bot_text and "vuot ngan sach" in bot_text, bot_text
    _, body = h.web("GET", f"/api/client/{cid}/matches")
    assert banned in [i.get("id") for i in body.get("items") or []], body
    _, client_body = h.web("GET", f"/api/client/{cid}")
    page = render_page(tmp_path, "/clients/:id/matches", {"id": cid},
                       {"clientMatches": body, "client": client_body})
    assert not page.get("error"), page.get("error")
    html = fold(page["html"])
    assert "thu cung" in html, page["html"][:600]
    assert "vuot ngan sach" in html, page["html"][:600]
