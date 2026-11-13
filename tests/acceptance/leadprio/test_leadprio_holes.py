"""LEADPRIO hole tests (04/11/2026). Spec: .coord/clientbot/spec-leadprio.md L5, L6, L7.

Three holes the LEADPRIO mutation run left open (24/27 caught). Each test here goes red under the matching
in-process mutation in .coord/clientbot/leadprio_holes_mutations.py.

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.
"""
import json
import sqlite3
from contextlib import closing

import pytest

from leadprio_harness import MIN, RENTER_TG, need, w  # noqa: F401
from test_leadprio import SIX, _fill_five, _six_at_50, ok

LOW, LOW2, LATE = 7201, 7203, 7202


# ---------------------------------------------------------------- L5 the window decision is stored once
def test_a_broker_at_50_who_joins_after_the_first_send_does_not_start_a_window(w):
    w.broker_with(LOW, 36)
    w.broker_with(LOW2, 36)
    _rid, mr, bot = w.start()
    first = w.first_sent_at(mr)
    w.at(first + 5 * MIN)
    w.broker_with(LATE, 50)                           # joins the round, lead not sent to them yet
    assert ok(w.submit(LOW, 36, mr=mr)), \
        "nobody was at 50 at the first send: the round stays open, a later 50 does not start a window"
    w.dispatch(bot)
    w.send_ticks(bot, n=4)
    assert w.lead_messages(bot, LATE), "harness: the late broker must get this round's lead"
    w.at(first + 10 * MIN)
    assert ok(w.submit(LOW2, 36, mr=mr)), "sending the lead to the late broker does not start a window either"
    rounds = w.q("SELECT has_window, window_ends_at FROM lead_rounds WHERE match_request_id=?", mr)
    assert len(rounds) == 1 and not rounds[0]["has_window"] and rounds[0]["window_ends_at"] is None, \
        "the decision stored at the first send is never rewritten"


def test_a_lead_sent_later_in_the_round_does_not_move_the_window(w):
    high = 7204
    w.broker_with(high, 50)
    w.broker_with(LOW, 36)
    _rid, mr, bot = w.start()
    first = w.first_sent_at(mr)
    stored = w.q("SELECT first_sent_at, window_ends_at FROM lead_rounds WHERE match_request_id=?", mr)
    assert stored[0]["window_ends_at"], "harness: a broker at 50 at the first send opens a window"
    w.at(first + 20 * MIN)
    w.broker_with(LATE, 50)
    w.dispatch(bot)
    w.send_ticks(bot, n=4)
    assert w.lead_messages(bot, LATE), "harness: the late broker must get this round's lead"
    assert w.q("SELECT first_sent_at, window_ends_at FROM lead_rounds WHERE match_request_id=?", mr) == stored, \
        "a later send keeps the first send time and the window end"
    w.at(first + 31 * MIN)
    assert ok(w.submit(LOW, 36, mr=mr)), "the window ends 30 minutes after the first send, not after a later one"


# ---------------------------------------------------------------- L6 old rows that stored 3 or 10
@pytest.mark.parametrize("stored", [3, 10])
def test_an_old_row_that_stored_3_or_10_brokers_still_holds_exactly_five(w, stored):
    rid, mr, _bot = _six_at_50(w)
    with closing(sqlite3.connect(w.path)) as conn:
        fields = json.loads(conn.execute(
            "SELECT parsed_fields FROM renter_requests WHERE id=?", (rid,)).fetchone()[0] or "{}")
        fields["max_brokers"] = stored
        conn.execute("UPDATE renter_requests SET parsed_fields=? WHERE id=?",
                     (json.dumps(fields, ensure_ascii=False), rid))
        conn.commit()
    assert w.cap(mr) == 5, f"a row written before LEADPRIO with max_brokers={stored} still caps at 5"
    for uid in SIX[:5]:
        assert ok(w.submit(uid, 50, mr=mr)), "five brokers get a slot whatever the old row says"
    body, code = w.submit(SIX[5], 50, mr=mr)
    assert code == 410 and body.get("kind") == "full", "the sixth broker is refused"
    assert len(w.slots(mr)) == 5


# ---------------------------------------------------------------- L7 only the owner, also when full
def test_only_the_owner_can_ask_for_more_even_when_the_round_is_full(w):
    request_more = need("renter.renter_rules", "request_more")
    post_more = need("webapp.api_renter", "post_more")
    rid, mr, _bot = _fill_five(w, extra=[(SIX[5], 50)])
    stranger = RENTER_TG + 1
    assert not request_more(stranger, rid, w.clock.t).get("ok"), "shared rule: a stranger cannot ask"
    body, _code = post_more(stranger, rid)
    assert not body.get("ok"), "web: a stranger cannot ask"
    w.tap_renter("rb:more:%s" % rid, uid=stranger)
    assert w.cap(mr) == 5, "no path let a stranger open five more slots"
    assert request_more(RENTER_TG, rid, w.clock.t).get("ok"), "harness: the round really was full for the owner"
    assert w.cap(mr) == 10
