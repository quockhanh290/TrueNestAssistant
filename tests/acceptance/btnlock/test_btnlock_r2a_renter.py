"""BTNLOCK lượt 2a (24/11/2026): renter bot rb:dc pressed twice. Spec: docs/specs/btnlock-r2-2026-11-24.md section 2.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail anything in this folder.

Measured 24/11 (renter/renter_deal_check.py record_answer + renter_followup.append_deal_check): every tap UPSERTs the
answer AND appends one renter_home_states row without a `seen` check, so the second tap adds a second progress row and
moves `seen` under the follow-up buttons still open. Built on the S9B harness (real feat_renter.on_callback; every tap is
a fresh message, like an old copy of the question).
"""
import pathlib
import sys

_S9B = str(pathlib.Path(__file__).resolve().parent.parent / "s9b")
if _S9B not in sys.path:
    sys.path.insert(0, _S9B)

from s9b_harness import (  # noqa: E402,F401
    W_NEGOTIATE, W_UNSURE, app, broker_reports, chain, deal_check_calls, rw, start_one, states, tick_at, vn_ts)


def _dc_data(sess, rw, code):
    sess.at(vn_ts(2, 9))
    broker_reports(rw, sess.s, sess.lid)
    got = deal_check_calls(tick_at(sess, vn_ts(2, 9, 5)))
    assert len(got) == 1, "setup: the deal check question is sent"
    return [b.callback_data for row in got[0]["kw"]["reply_markup"].inline_keyboard for b in row
            if (b.callback_data or "").startswith("rb:dc:") and f":{code}:" in b.callback_data][0]


def test_rbdc_same_answer_twice_appends_one_row(app, rw):
    sess = start_one(app, rw)
    chain(sess, W_NEGOTIATE, W_UNSURE)
    data = _dc_data(sess, rw, "d")
    sess.tapper.tap(data)
    rows = [dict(r) for r in states(rw, sess.s.rid)]
    answered = rw.q("SELECT answered_at FROM renter_deal_checks WHERE request_id=?", sess.s.rid)[0]["answered_at"]
    sess.at(vn_ts(2, 9, 20))
    out = sess.tapper.tap(data)
    assert [dict(r) for r in states(rw, sess.s.rid)] == rows, "the second tap appended a progress row"
    assert rw.q("SELECT answered_at FROM renter_deal_checks WHERE request_id=?",
                sess.s.rid)[0]["answered_at"] == answered, "the second tap rewrote the stored answer"
    assert not [c for c in out if c.get("method") == "send_message"], "the second tap must not send a message"


def test_rbdc_first_answer_still_appends_its_row(app, rw):                     # GUARD (S9B Q1 rule kept)
    sess = start_one(app, rw)
    chain(sess, W_NEGOTIATE, W_UNSURE)
    before = len(states(rw, sess.s.rid))
    sess.tapper.tap(_dc_data(sess, rw, "d"))
    assert len(states(rw, sess.s.rid)) == before + 1
