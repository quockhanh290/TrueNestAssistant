"""S9 hotfix 04/11: a request with no renter name (every real request so far) must still record answers and queue the
broker summary. Found on real Telegram: renter_debrief._broker_summary took the first word of an empty name."""
import sqlite3
from contextlib import closing

import pytest

from s9_harness import L, RENTER_TG, answer_all, app, at_ask, booked_at, homes, page_ok, rows, rw, summaries  # noqa: F401


@pytest.mark.parametrize("name", ["", "   "])
def test_nameless_request_records_answers_and_summary(app, rw, name):
    s = booked_at(app, rw, uids=(L,), uid=L)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_requests SET name=? WHERE id=?", (name, s.rid))
        conn.commit()
    at_ask(s, L)
    answer_all(app, s, "liked")
    last = homes(page_ok(app, s.rid))[-1]
    status, _body = app.call(
        "POST", "/api/renter/debrief/" + s.rid, uid=RENTER_TG,
        body={"home": last["key"], "verdict": "liked", "tags": [], "finish": True})
    assert status == 200
    assert rows(rw, s.rid), "no answer was stored"
    found = summaries(rw, L)
    assert len(found) == 1, f"expected one broker summary, found {len(found)}"
    assert "—" in found[0]["payload"], "a nameless renter is written as '—' in the broker summary"
