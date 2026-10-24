"""UISTATES gate round 1 (NEW, rule G1): regressions measured in Codex round 1.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass in product code only.

Reproduction (gate round 1, 24/10, merge tree of ceefb48 plus the lane):
since MULTI, /clients/<id>/matches loads GET /api/send/listings?client_id=,
which returns the whole sendable inventory, matched first, each row with a
"matched" flag (db/send_rules.py:49-78, owner MULTI decision 23/10: one shared
listing selection, matched first). Round 1 changed pages-more.js render() to
treat "no row matched" like "no row at all": every unmatched listing and the
bottom button are dropped. For a client with no criteria the server also sends
"reason" (db/matching.py:81, :588), and then the round 1 page draws only the
header: no listing, no reason sentence, no empty state, no next step.
On main ceefb48 the same client sees the available listing and can pick it.
"""
import json
import os
import re

import pytest

import config
import db
from parity_helpers import web_call
from uis_harness import BROKER, render, scan

GETS = [
    "/api/profile",
    "/api/listing-codes",
    "/api/client/{cid}",
    "/api/client/{cid}/matches",
    "/api/send/listings?client_id={cid}",
]
NO_CRITERIA_REASON = "Khách chưa có tiêu chí"   # db/matching.py:81


@pytest.fixture(scope="module")
def no_criteria_replies(tmp_path_factory):
    """(replies, listing_id, client_id): one available listing, one client with no criteria."""
    mp = pytest.MonkeyPatch()
    tmp = tmp_path_factory.mktemp("uistates_gate_r1_db")
    path = os.path.join(str(tmp), "uistates_gate_r1.db")
    mp.setattr(config, "DB_PATH", path)
    mp.setenv("BOT_DB_PATH", path)
    try:
        db.init_db()
        db.get_or_create_broker(BROKER, f"user{BROKER}", f"User {BROKER}")
        db.set_tier(BROKER, "max")
        lid = db.create_listing(
            BROKER, status="submitted", photo_file_ids=["ph-UIS-1"],
            raw_text="Cho thue can ho toa UISTOA1, 2 phong ngu, Son Tra",
            parsed={"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 9_000_000.0,
                    "building_name": "UISTOA1", "area_m2": 60.0, "furnishing": "full"},
            missing_fields=[])
        cid = db.create_client(BROKER, name="Khách thử UIS1", status="new")
        replies = {}
        for p in GETS:
            p = p.format(lid=lid, cid=cid)
            status, body = web_call("GET", p, None, BROKER)
            replies["GET " + p.split("?")[0]] = [status, json.dumps(body, ensure_ascii=False)]
        return replies, lid, cid
    finally:
        mp.undo()


def test_client_without_criteria_still_sees_reason_or_listings(no_criteria_replies, tmp_path):
    replies, lid, cid = no_criteria_replies
    status, body = replies["GET /api/send/listings"]
    data = json.loads(body)
    # real server: the listing is sendable, unmatched, and the no-criteria reason is sent
    assert status == 200 and [i["id"] for i in data["items"]] == [lid], body
    assert data["items"][0]["matched"] is False and NO_CRITERIA_REASON in data.get("reason", ""), body
    r = render(tmp_path, "/clients/" + cid + "/matches", replies, name="nc")
    s = scan(r["first"]["html"])
    shows_reason = NO_CRITERIA_REASON in s.alltext
    pickable = any(a.get("data-pick") == lid for _t, a in s.attrs)
    # the screen must say something below the header: the server reason or the listing (main ceefb48 shows the listing)
    assert shows_reason or pickable, s.alltext[-400:]


def test_client_without_criteria_can_still_pick_the_listing(no_criteria_replies, tmp_path):
    replies, lid, cid = no_criteria_replies
    r = render(tmp_path, "/clients/" + cid + "/matches", replies, name="nc2")
    s = scan(r["first"]["html"])
    # R16: picking a listing to send from the client page is reachable on main ceefb48
    assert any(a.get("data-pick") == lid for _t, a in s.attrs), s.alltext[-400:]
    assert any("main" in b for b in r["buttons"]), r["buttons"]          # "Xem lại (n)" offered as on main
    assert not re.search(r"\b(anh|chị)\b", " ".join(s.paras), re.I), s.paras


# Coordinator ruling A/B (24/10): the no-criteria client keeps the server reason line AND the listings.
def test_client_without_criteria_sees_the_reason_line_with_the_listings(no_criteria_replies, tmp_path):
    replies, lid, cid = no_criteria_replies
    r = render(tmp_path, "/clients/" + cid + "/matches", replies, name="nc3")
    s = scan(r["first"]["html"])
    assert NO_CRITERIA_REASON in s.alltext, s.alltext[-400:]            # db/matching.py:81, via send_rules reason
    assert any(a.get("data-pick") == lid for _t, a in s.attrs), s.alltext[-400:]


# Coordinator ruling B (24/10): nothing sendable at all -> "Chưa có căn nào còn trống để gửi" (MULTI mock D4),
# not "Chưa có căn khớp" (that title is for: listings exist, none match).
NOTHING_TITLE = "Chưa có căn nào còn trống để gửi"   # tests/acceptance/multi/test_multi_ui.py EMPTY_PICKER_TITLE


@pytest.fixture(scope="module")
def nothing_sendable_replies(tmp_path_factory):
    """(replies, client_id): a client with criteria and only a rented listing."""
    mp = pytest.MonkeyPatch()
    tmp = tmp_path_factory.mktemp("uistates_gate_r1_none_db")
    path = os.path.join(str(tmp), "uistates_gate_r1_none.db")
    mp.setattr(config, "DB_PATH", path)
    mp.setenv("BOT_DB_PATH", path)
    try:
        db.init_db()
        db.get_or_create_broker(BROKER, f"user{BROKER}", f"User {BROKER}")
        db.set_tier(BROKER, "max")
        lid = db.create_listing(
            BROKER, status="submitted", photo_file_ids=["ph-UIS-2"],
            raw_text="Cho thue can ho toa UISTOA2, 2 phong ngu, Son Tra",
            parsed={"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 9_000_000.0,
                    "building_name": "UISTOA2", "area_m2": 60.0, "furnishing": "full"},
            missing_fields=[])
        db.set_listing_status(lid, "rented")
        cid = db.create_client(
            BROKER, name="Khách thử UIS2", status="new", requirements_raw="2PN Sơn Trà dưới 10tr",
            requirements={"bedrooms": 2.0, "district": "Sơn Trà", "max_price": 10_000_000.0})
        replies = {}
        for p in GETS:
            p = p.format(cid=cid)
            status, body = web_call("GET", p, None, BROKER)
            replies["GET " + p.split("?")[0]] = [status, json.dumps(body, ensure_ascii=False)]
        return replies, cid
    finally:
        mp.undo()


def test_nothing_sendable_says_no_listing_to_send(nothing_sendable_replies, tmp_path):
    replies, cid = nothing_sendable_replies
    status, body = replies["GET /api/send/listings"]
    assert status == 200 and json.loads(body)["items"] == [], body     # real server: rented is not sendable
    r = render(tmp_path, "/clients/" + cid + "/matches", replies, name="none")
    s = scan(r["first"]["html"])
    assert NOTHING_TITLE in s.headings, s.headings
    assert "Chưa có căn khớp" not in s.headings, s.headings
    assert not re.search(r"qua bot", s.alltext, re.I), s.alltext[-300:]  # same wrong sentence as Q5
    assert not any("main" in b for b in r["buttons"]), r["buttons"]      # nothing to review


# Gate round 2 (24/10): mutation N5 (show "Sửa nhu cầu" for every empty state) survived.
# Ruling B: the edit-needs link belongs to "no match" only; changing the needs cannot
# make a rented listing sendable. Green on round 2 code.
def test_nothing_sendable_does_not_offer_to_edit_the_needs(nothing_sendable_replies, tmp_path):
    replies, cid = nothing_sendable_replies
    r = render(tmp_path, "/clients/" + cid + "/matches", replies, name="none2")
    s = scan(r["first"]["html"])
    assert NOTHING_TITLE in s.headings, s.headings
    goes = [a["data-go"] for _t, a in s.attrs if "data-go" in a]
    assert not any(g.endswith("/edit") for g in goes), goes
    assert "Sửa nhu cầu" not in s.alltext and "Thử nới ngân sách" not in s.alltext, s.alltext[-300:]


# Q6 (coordinator default 23/10, spec section 3): the heading names the missing item.
# Round 0 tests only check that it starts with "Không tìm thấy"; gate mutation G5
# (heading without the item) survived them. Pin it; green on round 1 code.
from uis_harness import NOT_FOUND_SCREENS, server_replies  # noqa: E402,F401

Q6_TITLES = {"/listings": "Không tìm thấy căn này", "/clients": "Không tìm thấy khách này",
             "/deals": "Không tìm thấy deal này", "/xbroker": "Không tìm thấy yêu cầu này",
             "/tools/templates": "Không tìm thấy mẫu này"}   # spec Q6, ui2.js NOT_FOUND_KINDS


@pytest.mark.parametrize("name,path,list_path", NOT_FOUND_SCREENS, ids=[s[0] for s in NOT_FOUND_SCREENS])
def test_not_found_heading_names_the_item(server_replies, tmp_path, name, path, list_path):
    r = render(tmp_path, path, server_replies, name="q6-" + name)
    s = scan(r["first"]["html"])
    assert Q6_TITLES[list_path] in s.headings, (name, s.headings)