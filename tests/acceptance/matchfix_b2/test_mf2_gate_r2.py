"""MATCHFIX B2 gate round 2: bugs and owner decisions for round 3 (rule G1, each reproduced).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or
xfail anything here; make these pass in product code, then remove only the xfail line.
Each test is strict xfail and red on an AssertionError on the merged tree
76c7322 + lane round 2 (gate round 2, 23/10).
"""
import asyncio

import pytest

import db
import db.matching as matching
from db import client_rules
from intake import parser as listing_parser

import bot
from account import feat_menu
from mf2_harness import (OWNER, FakeChat, FakeMessage, FakeUpdate, FakeUser, Harness,
                         fold)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _cid(item):
    return (item.get("client") or {}).get("id") or item.get("client_id") or item.get("id")


def _web_req(h, text):
    status, body = h.web("POST", "/api/clients/parse", {"kind": "client", "text": text})
    assert status == 200, body
    return (body.get("fields") or {}).get("requirements") or {}


def test_gate_r2_negated_studio_with_dwelling_words_is_not_studio(h):
    # Main 76c7322 reads this right (parser.py studio negation allowed "căn hộ" between
    # "không thuê" and "studio"); the lane's shared studio_negated regex dropped it.
    # READERFIX round 0 measured 2 real RentInDanang leads broken by this.
    text = "Khách Phúc không thuê căn hộ studio, 2PN Hải Châu dưới 12tr"
    got = listing_parser.parse_query(text)
    assert got.get("property_type") != "studio", got
    assert "studio" not in [str(x) for x in got.get("accepted_bedrooms") or []], got
    assert got.get("bedrooms") == 2, got
    web = _web_req(h, text)
    assert web.get("property_type") != "studio", web
    assert "studio" not in [str(x) for x in web.get("accepted_bedrooms") or []], web


def test_gate_r2_budget_under_one_million_is_no_budget(h):
    # Owner 23/10: a budget under 1 million is ignored, treated as no budget.
    for text in ("cần 2PN Hải Châu tầm 200k", "cần 2PN Hải Châu đến 800k",
                 "cần 2PN Hải Châu tối đa 900k"):
        got = listing_parser.parse_query(text)
        assert got.get("max_price") is None, (text, got)
        assert not got.get("budget_approx"), (text, got)
        assert got.get("bedrooms") == 2, (text, got)
        web = _web_req(h, text)
        assert web.get("max_price") is None, (text, web)
    # must-read guard: a real budget is still read
    assert listing_parser.parse_query("cần 2PN tầm 5tr").get("max_price") == 5_000_000


def test_gate_r2_over_budget_note_on_listing_to_clients_bot_and_web(h):
    # Owner 23/10: the over-budget note also shows on "căn hợp khách nào", same sentence bot = web.
    lid = h.listing(price_vnd=5_400_000)
    cid = h.client(name="Tam", max_price=5_000_000, budget_approx=True, bedrooms=2)
    shared = matching.listing_clients(OWNER, db.get_listing(lid))
    item = [i for i in shared["items"] if _cid(i) == cid][0]
    note = item.get("over_budget_note")
    assert note and "400" in note, item
    bot_text = fold(h.texts(h.tap(OWNER, f"lclients:{lid}")))
    assert fold(note) in bot_text, bot_text
    st, body = h.web("GET", f"/api/listing/{lid}/clients")
    assert st == 200, body
    web_item = [i for i in body["items"] if _cid(i) == cid][0]
    assert web_item.get("over_budget_note") == note, web_item


def test_gate_r2_bot_requirement_edit_keeps_bedroom_choices_like_web(h):
    # db/client_rules.merge_requirements copies only keys the client already had, so a client
    # with no accepted_bedrooms who types "2PN hoặc 3PN" keeps only bedrooms 2; the web reader
    # (POST /api/clients/parse) stores [2, 3].
    cid = h.client(name="Mai", district="Hải Châu")
    merged = client_rules.merge_requirements(OWNER, cid, "cần 2PN hoặc 3PN")
    assert sorted(int(x) for x in merged.get("accepted_bedrooms") or []) == [2, 3], merged
    web = _web_req(h, "cần 2PN hoặc 3PN Hải Châu")
    assert sorted(int(x) for x in web.get("accepted_bedrooms") or []) == [2, 3], web


def test_gate_r2_menu_button_never_edits_a_field_the_bot_cannot_edit(h):
    # A published listing with 0 photos: the Today line points at "photos", which is not in
    # db/listing_rules.EDITABLE_LISTING_FIELDS; feat_menu builds editfield:<id>:photos anyway.
    from db import listing_rules
    assert "photos" not in listing_rules.EDITABLE_LISTING_FIELDS
    from mf2_harness import FULL_PARSED
    lid = db.create_listing(OWNER, status="submitted", parsed=dict(FULL_PARSED),
                            raw_text="Cho thuê căn hộ " + "x" * 60, photo_file_ids=[])
    kb = feat_menu.main_menu_keyboard(OWNER)
    calls = [b.callback_data or "" for row in kb.inline_keyboard for b in row]
    assert not [c for c in calls if c.startswith("editfield:") and ":photos:" in c], calls
    assert any(lid in c for c in calls), calls          # the line still opens this listing


def test_gate_r2_start_shows_missing_info_line_with_its_button(h):
    # Guard, green today (not xfail): round 1 item 13 asked for this test and none was added;
    # the gate mutation "bot.cmd_start back to main_menu_keyboard() with no id" survived
    # every test. Keep it green.
    lid = h.listing(drop=("deposit_months",))
    msg = FakeMessage(h, FakeChat(OWNER), FakeUser(OWNER), text="/start")
    cursor = len(h.outbox)

    async def go():
        await bot.cmd_start(FakeUpdate(message=msg), h.ctx(OWNER))
    asyncio.run(go())
    first = h.outbox[cursor:cursor + 1]
    assert first, "no reply to /start"
    assert "thieu thong tin" in fold(h.texts(first)), h.texts(first)
    calls = [c for _, c in h.buttons(first)]
    assert f"editfield:{lid}:deposit_months:0:s:a" in calls, calls
    assert len(h.buttons(first)) <= 6, h.buttons(first)
