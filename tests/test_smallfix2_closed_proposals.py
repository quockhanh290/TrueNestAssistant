"""SMALLFIX 2 (29/11): the renter closes the request. A broker who only sent proposals (no visit booked) is told once,
homes merged, first name only. A broker with a booked visit keeps the old message; an unrelated broker hears nothing."""
import json
import sys
import pathlib
from contextlib import closing
import sqlite3

import pytest

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
for sub in ("salefix", "cb3", "clientbot", "compare", "contactlog", "reqedit"):
    p = str(_ACC / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from salefix_harness import L, RENTER_TG, app, booked, rw  # noqa: E402,F401

ONLY_PROPOSED, OTHER_PROPOSED, UNRELATED = 880001, 880002, 880003
KIND = "renter_proposal_closed"


def _propose(rw, rid, broker_id, listing_ids, struck=()):
    with closing(sqlite3.connect(rw.path)) as conn:
        ids = json.loads(conn.execute("SELECT match_request_ids FROM renter_requests WHERE id=?", (rid,)).fetchone()[0])
        assert ids, "request has no match request"
        conn.execute("INSERT INTO match_responses (id, request_id, responder_broker_id, responder_username, listing_id,"
                     " listing_ids, match_scores, messages, created_at, updated_at, struck_listing_ids)"
                     " VALUES (?,?,?,?,?,?,'[]','[]',1,1,?)",
                     (f"mresp:t{broker_id}", ids[0], broker_id, "x", listing_ids[0],
                      json.dumps(listing_ids), json.dumps(list(struck))))
        conn.commit()


def _close(app, rid):
    return app.call("POST", "/api/renter/request/" + rid + "/close", uid=RENTER_TG, body={})


def _rows(rw, kind=KIND):
    return rw.q("SELECT * FROM send_queue WHERE kind=? ORDER BY broker_id", kind)


def test_proposal_only_broker_is_told_once_and_the_booked_broker_keeps_the_old_message(app, rw):
    s = booked(app, rw, uids=(L,), uid=L)
    _propose(rw, s.rid, ONLY_PROPOSED, ["tg:a1", "tg:a2", "tg:a3"], struck=("tg:a3",))
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_requests SET name=? WHERE id=?", ("Lan Nguyen Thi", s.rid))
        conn.commit()
    status, body = _close(app, s.rid)
    assert status == 200 and body["status"] == "closed", (status, body)
    rows = _rows(rw)
    told = [r["broker_id"] for r in rows]
    proposers = {r["responder_broker_id"] for r in rw.q("SELECT responder_broker_id FROM match_responses")}
    assert set(told) == proposers - {L} and len(told) == len(set(told)) and ONLY_PROPOSED in told, (told, proposers)
    payload = json.loads([r for r in rows if r["broker_id"] == ONLY_PROPOSED][0]["payload"])
    assert payload["n"] == 2 and "phone" not in json.dumps(payload) and payload["name"] == "Lan", payload
    old = rw.q("SELECT * FROM send_queue WHERE kind='renter_viewing_cancelled' AND broker_id=?", L)
    assert len(old) == 1 and json.loads(old[0]["payload"]).get("closed"), old
    assert _close(app, s.rid)[1]["already"] is True
    assert len(_rows(rw)) == len(told)                              # closing again tells nobody twice
    assert not [r for r in _rows(rw) if r["broker_id"] in (UNRELATED, L)]


def test_booked_and_unrelated_brokers_are_not_told(app, rw):
    s = booked(app, rw, uids=(L,), uid=L)
    _close(app, s.rid)
    assert L not in [r["broker_id"] for r in _rows(rw)] and UNRELATED not in [r["broker_id"] for r in _rows(rw)]


def test_message_text_merges_homes_and_uses_the_broker_pronoun(app, rw):
    from renter import renter_text
    text = renter_text.broker_viewing_text("closed_proposed", 880001, name="Lan", n=3)
    assert "Lan" in text and "3 căn" in text and "0123" not in text
