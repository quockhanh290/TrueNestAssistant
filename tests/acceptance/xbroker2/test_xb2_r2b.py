"""XBROKER2 round 2B acceptance: "Yêu cầu đang tìm" list + "còn trống?" before every send.

Spec: handoff-2026-11-17/xbroker2-spec.md (5, 9b), xbroker2-dupupdate2-decisions.md (A, D, F).
Real paths: web = the real webapp/server.py Handler (GET /api/xbroker, GET/POST /api/propose/<request>,
GET /api/today); db = the shared functions (db.xbroker.confirm_available_before_send,
db.xbroker.open_requests_for, db.listing_rules.refresh_listing). Fresh temporary SQLite per test
(gb_harness). Run through pytest only.
"""
import pathlib
import re
import sqlite3
import sys
import time
from contextlib import closing

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "groupb"))
from gb_harness import OWNER, Harness  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402
from db import listing_rules, today  # noqa: E402

MG = 7821
MG2 = 7822
MGS = [7831, 7832, 7833, 7834, 7835]
ROOT = HERE.parents[2]


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    monkeypatch.setattr(config, "BROKER_GROUP_ID", "")
    real = db.match.settings.get

    def relaxed(key, path=None):         # several requests from one broker in one test
        if key == "BROADCAST_COOLDOWN_HOURS":
            return 0
        if key in ("BROADCAST_DAILY_LIMIT", "BROADCAST_WEEKLY_LIMIT"):
            return 99
        return real(key, path)
    monkeypatch.setattr(db.match.settings, "get", relaxed)
    harness.broker(MG)
    harness.broker(MG2)
    yield harness
    harness.close()


def post(h, uid=OWNER, **req):
    cid = h.client(uid, **req)
    res = db.post_xbroker_request(uid, cid, "web")
    assert res["ok"], res
    return cid, res["request_id"]


def listed(h, uid):
    status, d = h.web("GET", "/api/xbroker", uid=uid)
    assert status == 200, d
    return {r["id"]: r for r in d["requests"]}


def propose(h, mg, rid, ids, ans="available"):
    body = {"listing_ids": ids}
    if ans == "available":
        body["availability"] = {x: "available" for x in ids}
    elif ans:
        body["availability"] = ans
    return h.web("POST", f"/api/propose/{rid}", body, uid=mg)


def age_request(h, rid, days):
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.execute("UPDATE match_requests SET created_at = ? WHERE id = ?",
                     (time.time() - days * 86400, rid))
        conn.commit()


def refresh_rows(h, lid):
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(
            "SELECT * FROM listing_refresh_log WHERE listing_id = ? ORDER BY id", (lid,))]


def status_of(lid):
    return db.get_listing(lid)["status"]


# ------------------------------------------------ (0) cancelling the client closes its request
def _post_status(rid):
    return db.get_match_request(rid)["status"], db.get_match_request(rid).get("closed_reason")


def test_cancel_client_closes_the_open_request_even_after_a_proposal(h):
    lid = h.listing(uid=MG)
    cid, rid = post(h)
    assert propose(h, MG, rid, [lid])[0] == 200          # a proposal exists (status may be 'matched')
    h.listing(uid=OWNER)
    assert db.get_match_request(rid)["status"] in ("open", "matched")
    res = db.client_rules.cancel_client(OWNER, cid)
    assert res["ok"] and res["changed"]
    status, reason = _post_status(rid)
    assert status == "closed" and reason == "client_cancelled"
    assert rid not in listed(h, MG)                      # not on "Yêu cầu đang tìm" any more
    assert db.xbroker.is_xbroker_request(rid)            # the xbroker_posts row stays (history)


def test_cancel_client_closes_an_unanswered_request_and_other_broker_cannot_propose(h):
    lid = h.listing(uid=MG)
    cid, rid = post(h)
    db.client_rules.cancel_client(OWNER, cid)
    assert _post_status(rid) == ("closed", "client_cancelled")
    status, d = propose(h, MG, rid, [lid])
    assert status == 410 and d["kind"] in ("closed", "expired")
    assert db.get_propose_response(rid, MG) is None
    assert rid not in listed(h, MG)
    assert not [i for i in today.today_items(MG) if i["kind"] == "xbroker"]


def test_a_client_that_is_not_cancelled_keeps_the_request_open(h):
    lid = h.listing(uid=MG)
    cid, rid = post(h)
    other = h.client(OWNER, name="Khach khac")
    db.client_rules.cancel_client(OWNER, other)          # a different client is cancelled
    assert db.get_match_request(rid)["status"] in ("open", "matched")
    assert rid in listed(h, MG)
    assert propose(h, MG, rid, [lid])[0] == 200


def test_cancel_is_the_one_closing_path_for_web_and_bot(h):
    """The web DELETE/cancel route and the bot button both call cancel_client."""
    hits = set()
    for path in ROOT.rglob("*.py"):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(("tests/", ".coord/", ".claude/", "scripts/")):
            continue
        text = path.read_text("utf-8", "replace")
        if "status=\"cancelled\"" in text and "update_client(" in text and rel not in ("db/client_rules.py", "db/clients.py"):
            hits.add(rel)
    assert not hits, hits


# ------------------------------------------------ (1) the list
def test_list_has_only_requests_with_a_matching_listing_of_this_broker(h):
    h.listing(uid=MG)                                    # fits the default client (2PN Sơn Trà)
    _c1, near = post(h)
    _c2, far = post(h, name="Khach xa", bedrooms=4, max_price=3_000_000)
    rows = listed(h, MG)
    assert set(rows) == {near}                           # the 4PN request has no matching listing
    r = rows[near]
    assert r["x2"] is True and r["match_count"] == 1 and r["my_count"] == 0
    assert r["cap"] == 15 and r["proposed_total"] == 0 and r["days_left"] == 7
    assert listed(h, MG2) == {}                          # MG2 has no stock: sees nothing


def test_own_request_is_never_in_my_list(h):
    h.listing(uid=OWNER)                                 # OWNER has stock that fits his own request
    _c, rid = post(h)
    assert rid not in listed(h, OWNER)
    h.listing(uid=MG)
    assert rid in listed(h, MG)


def test_request_older_than_7_days_disappears_and_days_left_counts_down(h):
    h.listing(uid=MG)
    _c, rid = post(h)
    age_request(h, rid, 6.5)
    assert listed(h, MG)[rid]["days_left"] == 1
    age_request(h, rid, 8)
    assert rid not in listed(h, MG)
    status, d = h.web("GET", f"/api/propose/{rid}", uid=MG)
    assert status == 410                                 # the detail agrees: closed


def test_answered_request_stays_with_counts(h):
    lid = h.listing(uid=MG)
    _c, rid = post(h)
    assert propose(h, MG, rid, [lid])[0] == 200
    r = listed(h, MG)[rid]
    assert r["my_count"] == 1 and r["proposed_total"] == 1


def test_hub_today_line_counts_unanswered_matching_requests_only(h):
    assert not [i for i in today.today_items(MG) if i["kind"] == "xbroker"]
    lid = h.listing(uid=MG)
    _c, rid = post(h)
    items = today.today_items(MG)
    xb = [i for i in items if i["kind"] == "xbroker"]
    assert len(xb) == 1 and xb[0]["count"] == 1 and xb[0]["target"] == "/xbroker"
    assert len(items) <= 3
    assert propose(h, MG, rid, [lid])[0] == 200
    assert not [i for i in today.today_items(MG) if i["kind"] == "xbroker"]   # answered
    assert not [i for i in today.today_items(MG2) if i["kind"] == "xbroker"]  # no stock


def test_hub_line_is_last_and_keeps_the_three_line_limit(h):
    h.listing(uid=MG)
    post(h)
    items = today.today_items(MG)
    assert items[-1]["kind"] == "xbroker" and len(items) <= 3


# ------------------------------------------------ (2) "còn trống?" before every send
def test_send_without_availability_answers_is_refused_and_writes_nothing(h):
    lid = h.listing(uid=MG)
    _c, rid = post(h)
    status, d = propose(h, MG, rid, [lid], ans=None)
    assert status == 422 and d["kind"] == "availability_required" and d["pending_ids"] == [lid]
    assert db.get_propose_response(rid, MG) is None
    assert refresh_rows(h, lid) == []
    status, d = propose(h, MG, rid, [lid], ans={lid: "maybe"})
    assert status == 422 and d["kind"] == "availability_required"


def test_available_sends_and_logs_the_claim(h):
    lid = h.listing(uid=MG)
    _c, rid = post(h)
    status, d = propose(h, MG, rid, [lid])
    assert status == 200 and d["submitted_ids"] == [lid] and d["rented_ids"] == []
    assert db.get_propose_response(rid, MG)["listing_ids"] == [lid]
    rows = refresh_rows(h, lid)
    assert [r["claimed_status"] for r in rows] == ["available"]
    assert status_of(lid) != "rented"


def test_rented_answer_marks_rented_and_is_not_sent_the_others_are(h):
    a, b = h.listing(uid=MG), h.listing(uid=MG)
    _c, rid = post(h)
    status, d = propose(h, MG, rid, [a, b], ans={a: "rented", b: "available"})
    assert status == 200 and d["submitted_ids"] == [b] and d["rented_ids"] == [a]
    assert status_of(a) == "rented" and status_of(b) != "rented"
    assert db.get_propose_response(rid, MG)["listing_ids"] == [b]
    assert [r["claimed_status"] for r in refresh_rows(h, a)] == ["rented"]


def test_all_rented_sends_nothing(h):
    a = h.listing(uid=MG)
    _c, rid = post(h)
    status, d = propose(h, MG, rid, [a], ans={a: "rented"})
    assert status == 422 and d["kind"] == "all_rented" and d["rented_ids"] == [a]
    assert status_of(a) == "rented"
    assert db.get_propose_response(rid, MG) is None


def test_no_speed_warning_in_the_send_flow_but_the_old_refresh_flow_keeps_it(h):
    ids = [h.listing(uid=MG) for _ in range(3)]
    for lid in ids:                                     # 6 claims in the last 10 minutes
        for _ in range(2):
            db.log_refresh_claim(lid, MG, "available")
    assert db.check_refresh_velocity(MG) is True
    _c, rid = post(h)
    status, d = propose(h, MG, rid, ids)
    assert status == 200
    assert h.outbox_rows("velocity_warning") == []
    assert all(r["velocity_flag"] == 0 for lid in ids for r in refresh_rows(h, lid))
    old = listing_rules.refresh_listing(MG, ids[0], "available", source="test")
    assert old["velocity_warning"] is True              # the legacy refresh flow is unchanged
    assert len(h.outbox_rows("velocity_warning")) == 1


def test_one_listing_to_two_requests_is_confirmed_twice(h):
    lid = h.listing(uid=MG)
    _c1, r1 = post(h)
    _c2, r2 = post(h, name="Khach hai")
    assert propose(h, MG, r1, [lid])[0] == 200
    status, d = propose(h, MG, r2, [lid], ans=None)     # no second answer: refused
    assert status == 422 and d["kind"] == "availability_required"
    assert propose(h, MG, r2, [lid])[0] == 200
    assert len(refresh_rows(h, lid)) == 2               # one claim per send
    assert db.get_propose_response(r1, MG)["listing_ids"] == [lid]
    assert db.get_propose_response(r2, MG)["listing_ids"] == [lid]
    assert propose(h, MG, r2, [lid])[0] == 200          # a re-send asks again
    assert len(refresh_rows(h, lid)) == 3


# ------------------------------------------------ (3) bot = web: one function, one reason code
def test_web_and_the_shared_function_give_the_same_reason_and_text(h):
    lid = h.listing(uid=MG)
    _c, rid = post(h)
    direct = db.xbroker.confirm_available_before_send(MG, [lid], {})
    status, d = propose(h, MG, rid, [lid], ans=None)
    assert (status, d["kind"], d["error_vi"]) == (422, direct["reason"], direct["text_vi"])
    assert direct["pending"] == d["pending_ids"] == [lid]


def test_only_the_shared_functions_write_proposals(h):
    """No second path: proposal saves and the availability step have one caller each."""
    hits = {"save_propose_response(": set(), "confirm_available_before_send(": set()}
    for path in ROOT.rglob("*.py"):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(("tests/", ".coord/", ".claude/", "scripts/")):
            continue
        text = path.read_text("utf-8", "replace")
        for needle, found in hits.items():
            if needle in text and ("db." + needle in text or "xbroker." + needle in text):
                found.add(rel)
    assert hits["confirm_available_before_send("] == {"webapp/api.py"}
    assert hits["save_propose_response("] == {"webapp/api.py"}


# ------------------------------------------------ (4) caps are still checked (3 per broker, 15 per request)
def test_cap_3_per_broker_is_still_checked_with_answers(h):
    ids = [h.listing(uid=MG) for _ in range(4)]
    _c, rid = post(h)
    status, d = propose(h, MG, rid, ids)
    assert status == 422 and d["kind"] == "broker_cap"
    assert refresh_rows(h, ids[0]) == []                # refused before any confirmation


def test_cap_15_per_request_is_still_checked(h):
    _c, rid = post(h)
    for mg in MGS:
        h.broker(mg)
        mine = [h.listing(uid=mg) for _ in range(3)]
        db.save_propose_response(rid, mg, mine, {x: 80 for x in mine})
    lid = h.listing(uid=MG)
    status, d = propose(h, MG, rid, [lid])
    assert status == 409 and d["kind"] == "request_full"
    assert refresh_rows(h, lid) == []
    assert listed(h, MG)[rid]["proposed_total"] == 15
