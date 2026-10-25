"""UISTATES known gaps kept for after A+B (gate round 2, 24/10, rule G1).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Each case is a strict xfail: it is red today by
AssertionError and must turn green, with its mark removed by the gate, in the
lane that fixes it.

Measured in gate round 2 on the merge tree of ceefb48 plus the lane, with the
real server replies and 390px screenshots (C:\\tmp\\ui2_shots):
  * the client card on /clients/<id>/matches says "Khách này chưa có yêu cầu
    cụ thể" for a client who has a district, a budget and a room count, because
    GET /api/send/listings returns the client as id and name only and the page
    builds its need tags from that (pages-more.js render, needTags(c)); this is
    on main ceefb48 since MULTI;
  * with listings but no match the page draws the empty state, then the count
    line "1 căn phù hợp" next to "0 căn khớp", then an empty "Hợp với khách"
    heading above "Tất cả căn còn trống";
  * a client with no criteria gets the advice "Thử nới ngân sách hoặc khu vực
    của khách." while the server reason says to add criteria, and that reason
    is drawn under every listing, below the first screen;
  * nothing sendable has no next step (no way to the listings);
  * when the broker's only available listings lack a photo, the mini app says
    "Chưa có căn nào còn trống để gửi" while the bot says the photo reason
    (feat_sendclient.s2c_start), so bot and web disagree.
"""
import json
import os
import re

import pytest

import config
import db
from parity_helpers import web_call
from uis_harness import BROKER, empty_match_replies, render, scan  # noqa: F401
from test_uistates_gate_r1 import GETS, NO_CRITERIA_REASON, no_criteria_replies, nothing_sendable_replies  # noqa: F401

AFTER_AB = "UISTATES gap kept for after A+B (gate round 2, 24/10)"


def _page(replies, tmp_path, path, name):
    r = render(tmp_path, path, replies, name=name)
    return scan(r["first"]["html"])


# G2 (CLIENTBR-WEB gate r1, 24/10): mark removed, the test passes on the lane because
# /api/send/listings now carries the client's accepted_bedrooms and bedroom_choice_labels;
# the district/budget-only case stays pinned in clientbr_web/test_cbw_gate_r1.py.
def test_client_with_needs_is_not_called_without_needs(empty_match_replies, tmp_path):
    replies, _lid, cid = empty_match_replies
    s = _page(replies, tmp_path, "/clients/" + cid + "/matches", "ab1")
    assert "chưa có yêu cầu cụ thể" not in s.alltext, s.alltext[:400]


@pytest.mark.xfail(strict=True, reason=AFTER_AB + ": empty Hợp với khách heading under the empty state")
def test_no_match_draws_no_empty_matched_heading(empty_match_replies, tmp_path):
    replies, _lid, cid = empty_match_replies
    s = _page(replies, tmp_path, "/clients/" + cid + "/matches", "ab2")
    assert "Hợp với khách" not in s.headings, s.headings


@pytest.mark.xfail(strict=True, reason=AFTER_AB + ": count line says căn phù hợp while nothing matches")
def test_no_match_count_line_does_not_call_unmatched_listings_suitable(empty_match_replies, tmp_path):
    replies, _lid, cid = empty_match_replies
    s = _page(replies, tmp_path, "/clients/" + cid + "/matches", "ab3")
    assert "Chưa có căn khớp" in s.alltext, s.alltext[:400]
    assert not re.search(r"\d+ căn phù hợp", s.alltext), s.alltext[:600]


@pytest.mark.xfail(strict=True, reason=AFTER_AB + ": no-criteria client gets the loosen-budget advice")
def test_no_criteria_client_is_not_told_to_loosen_the_budget(no_criteria_replies, tmp_path):
    replies, _lid, cid = no_criteria_replies
    s = _page(replies, tmp_path, "/clients/" + cid + "/matches", "ab4")
    assert NO_CRITERIA_REASON in s.alltext, s.alltext[-400:]
    assert "Thử nới ngân sách" not in s.alltext, s.alltext[:600]


@pytest.mark.xfail(strict=True, reason=AFTER_AB + ": the no-criteria reason is drawn below every listing")
def test_no_criteria_reason_comes_before_the_listings(no_criteria_replies, tmp_path):
    replies, _lid, cid = no_criteria_replies
    s = _page(replies, tmp_path, "/clients/" + cid + "/matches", "ab5")
    assert NO_CRITERIA_REASON in s.alltext and "UISTOA1" in s.alltext, s.alltext[-400:]
    assert s.alltext.index(NO_CRITERIA_REASON) < s.alltext.index("UISTOA1"), s.alltext[-600:]


@pytest.mark.xfail(strict=True, reason=AFTER_AB + ": nothing sendable is a dead end")
def test_nothing_sendable_offers_a_way_to_the_listings(nothing_sendable_replies, tmp_path):
    replies, cid = nothing_sendable_replies
    s = _page(replies, tmp_path, "/clients/" + cid + "/matches", "ab6")
    assert "Chưa có căn nào còn trống để gửi" in s.alltext, s.alltext[:400]
    goes = [a["data-go"] for _t, a in s.attrs if "data-go" in a]
    assert any(g.startswith("/listings") for g in goes), goes


@pytest.fixture(scope="module")
def no_photo_replies(tmp_path_factory):
    """(replies, client_id): a client with needs and one available listing with no photo."""
    mp = pytest.MonkeyPatch()
    tmp = tmp_path_factory.mktemp("uistates_after_ab_db")
    path = os.path.join(str(tmp), "uistates_after_ab.db")
    mp.setattr(config, "DB_PATH", path)
    mp.setenv("BOT_DB_PATH", path)
    try:
        db.init_db()
        db.get_or_create_broker(BROKER, f"user{BROKER}", f"User {BROKER}")
        db.set_tier(BROKER, "max")
        db.create_listing(
            BROKER, status="submitted", photo_file_ids=[],
            raw_text="Cho thue can ho toa UISTOA4, 2 phong ngu, Son Tra",
            parsed={"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 9_000_000.0,
                    "building_name": "UISTOA4", "area_m2": 60.0, "furnishing": "full"},
            missing_fields=[])
        cid = db.create_client(
            BROKER, name="Khách thử UIS4", status="new", requirements_raw="2PN Sơn Trà dưới 10tr",
            requirements={"bedrooms": 2.0, "district": "Sơn Trà", "max_price": 10_000_000.0})
        replies = {}
        for p in GETS:
            p = p.format(cid=cid)
            status, body = web_call("GET", p, None, BROKER)
            replies["GET " + p.split("?")[0]] = [status, json.dumps(body, ensure_ascii=False)]
        return replies, cid
    finally:
        mp.undo()


@pytest.mark.xfail(strict=True, reason=AFTER_AB + ": web and bot disagree when listings only lack a photo")
def test_listings_without_photo_get_the_photo_reason_like_the_bot(no_photo_replies, tmp_path):
    replies, cid = no_photo_replies
    status, body = replies["GET /api/send/listings"]
    assert status == 200 and json.loads(body)["items"] == [], body     # not sendable: no photo
    s = _page(replies, tmp_path, "/clients/" + cid + "/matches", "ab7")
    # the bot answers with photo_rules.REASON_MESSAGES["no_photo"] in this case (feat_sendclient.s2c_start)
    assert re.search(r"\bảnh\b", s.alltext), s.alltext[:400]
