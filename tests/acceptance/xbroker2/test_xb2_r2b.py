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
