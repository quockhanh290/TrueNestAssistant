"""B8 — the S9 summary a broker receives after the renter's answers must not lie or show a placeholder name.

Spec: coordinator addendum 06/11 (run5 report, defect 2). Measured on real Telegram: the broker got
"Khách — đã xem 1 căn của anh lúc 09:00 05/11: <home>: Không xem được" — the opening line says the renter saw the
home when she answered "could not view", and the renter's name is "—" when she has none.
Rules:
 1. renter_text.BROKER_VIEWING_TEXT["debrief_summary"] opens with "đã xem {total} căn". When some home was answered
    "not_viewed", the opening line must not claim all of them were seen: with 1 seen of 2 it says 1 (or says "of");
    with none seen it makes no "đã xem N căn" claim at all. Proposed key in BROKER_VIEWING_TEXT (Codex: this name):
      debrief_summary_partial  "Khách {name} đã xem {seen}/{total} căn của anh/chị lúc {at}:"
      debrief_summary_none     "Khách {name} chưa xem được căn nào của anh/chị lúc {at}:"
 2. A renter with no name is shown with a neutral word, never "Khách —" and never a bare dash. Proposed key
    debrief_guest = "bạn khách" in BROKER_VIEWING_TEXT (used as {name} when the request has no name).
Tests read the queued text (send_queue kind renter_debrief_summary), not a fixed sentence.
"""
import json
import pathlib
import re
import sqlite3
import sys
from contextlib import closing

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "s9"))

from s9_harness import RENTER_TG, answer_all, at_ask, booked_at, homes, page_ok, post, summaries  # noqa: E402
from salefix_harness import *  # noqa: F401,F403
from salefix_harness import L, app, rw  # noqa: F401


def summary_text(rw, rid):
    rows = summaries(rw, L)
    assert len(rows) == 1, f"expected one summary for the broker, found {len(rows)}"
    return json.loads(rows[0]["payload"])["text"]


def answer(app, s, verdicts):
    keys = [h["key"] for h in homes(page_ok(app, s.rid))]
    assert len(keys) == len(verdicts), (keys, verdicts)
    for index, (key, verdict) in enumerate(zip(keys, verdicts)):
        reason = "renter_busy" if verdict == "not_viewed" else None
        payload = {"home": key, "verdict": verdict, "tags": [], "finish": index == len(keys) - 1}
        if reason is not None:
            payload["reason"] = reason
        status, body = app.call("POST", "/api/renter/debrief/" + s.rid, uid=RENTER_TG, body=payload)
        assert status == 200, (status, body)


def drop_name(rw, rid):
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_requests SET name='' WHERE id=?", (rid,))
        conn.commit()


def test_one_seen_of_two_is_not_reported_as_two_seen(app, rw):
    s = booked_at(app, rw)
    at_ask(s)
    answer(app, s, ["liked", "not_viewed"])
    text = summary_text(rw, s.rid)
    head = text.split("\n")[0]
    assert not re.search(r"đã xem\s+2\s+căn", head), f"the opening line says both homes were seen: {head!r}"
    assert "1" in head, f"the opening line should say how many were seen: {head!r}"


def test_nothing_seen_makes_no_seen_claim(app, rw):
    s = booked_at(app, rw)
    at_ask(s)
    answer(app, s, ["not_viewed", "not_viewed"])
    head = summary_text(rw, s.rid).split("\n")[0]
    assert not re.search(r"đã xem\s+\d+\s+căn", head), f"the opening line says homes were seen: {head!r}"


def test_everything_seen_keeps_the_plain_sentence(app, rw):
    s = booked_at(app, rw)
    at_ask(s)
    answer(app, s, ["liked", "disliked"])
    head = summary_text(rw, s.rid).split("\n")[0]
    assert re.search(r"đã xem\s+2\s+căn", head), head


def test_a_renter_without_a_name_is_not_a_dash(app, rw):
    s = booked_at(app, rw)
    drop_name(rw, s.rid)
    at_ask(s)
    answer(app, s, ["liked", "liked"])
    head = summary_text(rw, s.rid).split("\n")[0]
    assert "—" not in head and "Khách -" not in head, f"a placeholder dash stands for the name: {head!r}"
    assert head.strip().startswith("Khách"), head
