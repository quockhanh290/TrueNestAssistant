"""XBROKER2 round 2A acceptance: client-detail entry, listing caps, no held slot.

Spec: handoff-2026-11-17/xbroker2-spec.md, xbroker2-dupupdate2-decisions.md (A, D, F).
Real paths: web = the real webapp/server.py Handler (GET /api/client/<id>,
GET /api/send/listings (the Căn hợp screen), POST /api/propose/<request>); db = the shared functions.
Fresh temporary SQLite per test (gb_harness). Run through pytest only.
"""
import pathlib
import sys
import time

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "groupb"))
from gb_harness import OWNER, Harness  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402

MGS = [7811, 7812, 7813, 7814, 7815, 7816]


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    monkeypatch.setattr(config, "BROKER_GROUP_ID", "")
    yield harness
    harness.close()


def post(h, uid=OWNER, **req):
    """A client of OWNER plus an XBROKER2 request for it (the shared writer)."""
    cid = h.client(uid, **req)
    res = db.post_xbroker_request(uid, cid, "web")
    assert res["ok"], res
    return cid, res["request_id"]


def propose(h, mg, rid, ids):
    # R2B: every send also answers "Căn còn trống?" for each listing
    return h.web("POST", f"/api/propose/{rid}",
                 {"listing_ids": ids, "availability": {x: "available" for x in ids}}, uid=mg)


def stock(h, mg, n):
    h.broker(mg)
    return [h.listing(uid=mg) for _ in range(n)]


# ------------------------------------------------ (1) client detail entry flag
def test_detail_flag_present_only_when_no_matching_stock(h):
    cid = h.client(OWNER)
    status, d = h.web("GET", f"/api/client/{cid}")
    assert status == 200
    assert d["xbroker"] == {"open_request_id": None}          # no stock at all -> entry

    h.listing(uid=OWNER)                                      # a matching listing
    status, d = h.web("GET", f"/api/client/{cid}")
    assert d["xbroker"] == {"open_request_id": None}          # has a match -> entry too (UX-BROKER-REST 8b, 24/11)

    far = h.client(OWNER, name="Khach xa", bedrooms=4, max_price=3_000_000)
    status, d = h.web("GET", f"/api/client/{far}")
    assert d["xbroker"] == {"open_request_id": None}          # stock exists but none fits


def test_detail_flag_is_the_same_answer_as_the_match_screen(h):
    h.listing(uid=OWNER)
    fit = h.client(OWNER, name="Hop")
    nofit = h.client(OWNER, name="Khong hop", bedrooms=4, max_price=3_000_000)
    for cid in (fit, nofit):
        s1, detail = h.web("GET", f"/api/client/{cid}")
        s2, matches = h.web("GET", f"/api/send/listings?client_id={cid}")
        assert s1 == 200 and s2 == 200
        assert detail["xbroker"] == matches.get("xbroker")


def test_detail_flag_shows_open_request_and_hides_for_closed_client(h):
    cid = h.client(OWNER)
    status, body = h.web("POST", f"/api/clients/{cid}/xbroker", {})
    assert status == 200, body
    status, d = h.web("GET", f"/api/client/{cid}")
    assert d["xbroker"] == {"open_request_id": body["request_id"]}   # "Đang tìm"
    db.update_client(cid, broker_id=OWNER, status="cancelled")
    status, d = h.web("GET", f"/api/client/{cid}")
    assert d["closed"] is True and d["xbroker"] is None


def test_detail_page_script_has_the_entry_and_uses_the_same_api():
    src = (HERE.parents[2] / "webapp" / "static" / "v2" / "pages-lists.js").read_text("utf-8")
    assert "c.xbroker" in src and "data-xpost" in src
    assert "API.postXbroker(id, xpostKey)" in src
    assert "Đang tìm liên môi giới" in src and "Đăng tìm liên môi giới" in src


# --------------------------------------------------------- (2) listing caps
def test_broker_cap_three_per_request_and_other_broker_still_sends(h):
    _cid, rid = post(h)
    a = stock(h, MGS[0], 4)
    b = stock(h, MGS[1], 3)
    status, body = propose(h, MGS[0], rid, a[:4])
    assert status == 422 and body["error"] == "broker_cap", body
    status, body = propose(h, MGS[0], rid, a[:3])
    assert status == 200 and body["submitted_count"] == 3, body
    status, body = propose(h, MGS[0], rid, a[:4])             # 4th of the same broker
    assert status == 422 and body["error"] == "broker_cap"
    status, body = propose(h, MGS[1], rid, b)                 # another broker is fine
    assert status == 200, body


def test_request_cap_fifteen_the_sixteenth_listing_is_refused(h):
    _cid, rid = post(h)
    owned = {mg: stock(h, mg, 3) for mg in MGS}
    for mg in MGS[:5]:                                        # 5 x 3 = 15
        status, body = propose(h, mg, rid, owned[mg])
        assert status == 200, (mg, body)
    status, body = propose(h, MGS[5], rid, owned[MGS[5]][:1])  # the 16th
    assert status == 409 and body["error"] == "request_full", body
    assert body["kind"] == "request_full" and "15" in body["error_vi"]
    # a broker that already proposed may still replace its own list (no growth)
    status, body = propose(h, MGS[0], rid, owned[MGS[0]][:2])
    assert status == 200, body


def test_request_cap_counts_only_the_room_left(h):
    _cid, rid = post(h)
    owned = {mg: stock(h, mg, 3) for mg in MGS}
    for mg in MGS[:4]:                                        # 12 so far
        assert propose(h, mg, rid, owned[mg])[0] == 200
    assert db.xbroker.proposal_refusal(rid, MGS[4], owned[MGS[4]]) is None   # 12 + 3 = 15 fits
    status, body = propose(h, MGS[4], rid, owned[MGS[4]])
    assert status == 200, body
    ref = db.xbroker.proposal_refusal(rid, MGS[5], owned[MGS[5]][:1])
    assert ref and ref["reason"] == "request_full"


def test_one_function_decides_and_save_refuses_without_writing(h):
    _cid, rid = post(h)
    ids = stock(h, MGS[0], 4)
    ref = db.xbroker.proposal_refusal(rid, MGS[0], ids)
    assert ref and ref["reason"] == "broker_cap"
    assert db.match.propose_refusal(MGS[0], db.get_propose_request(rid), ids)["kind"] == "broker_cap"
    assert db.save_propose_response(rid, MGS[0], ids, {}) is False
    assert db.get_propose_response(rid, MGS[0]) is None       # nothing written
    assert db.save_propose_response(rid, MGS[0], ids[:3], {}) is True


def test_old_group_flow_is_not_capped_by_the_new_rule(h):
    cid = h.client(OWNER)
    rid = db.create_match_request(OWNER, cid, "x")            # not an xbroker request
    assert db.xbroker.proposal_refusal(rid, MGS[0], list(range(9))) is None
    h.broker(MGS[0])
    ref = db.match.propose_refusal(MGS[0], db.get_propose_request(rid), [])
    assert ref and ref["kind"] == "no_slot"                   # old flow still needs its held slot


# ------------------------------------------- (3) no held slot, no 3 responders
def test_four_brokers_propose_without_any_held_slot(h):
    _cid, rid = post(h)
    for mg in MGS[:4]:
        ids = stock(h, mg, 1)
        status, body = propose(h, mg, rid, ids)               # no hold_slot call first
        assert status == 200, (mg, body)
    from db import renter_owner
    assert renter_owner.request_cap(db.get_propose_request(rid)) > 3
    assert db.get_propose_request(rid)["status"] == "open"    # never flips to matched at 3


def test_hold_has_no_responder_limit_and_a_hold_never_expires(h):
    _cid, rid = post(h)
    for mg in MGS[:5]:
        stock(h, mg, 1)
    kinds = [db.match.hold_slot(rid, mg)["kind"] for mg in MGS[:5]]
    assert kinds == ["held"] * 5, kinds                       # the 4th/5th are not "full"
    released = db.match.release_expired_slots(now=time.time() + 4 * 3600)
    assert all(r["request_id"] != rid for r in released)      # xbroker holds are never released
    assert len(db.list_responses(rid)) == 5


def test_requests_screen_keeps_a_request_with_three_or_more_responses(h):
    _cid, rid = post(h)
    for mg in MGS[:4]:
        assert propose(h, mg, rid, stock(h, mg, 1))[0] == 200
    h.broker(MGS[5])
    assert rid in [r["id"] for r in db.match.list_requests_for(MGS[5])]
