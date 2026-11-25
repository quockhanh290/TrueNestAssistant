"""UX bot khách đợt 2, D1 clarified by Khanh 25/11 ("Gửi tin mới cho buổi sau"):
- the renter answered every home of the day's question -> when a later viewing passes its hour + 1 h, ONE new question
  for the homes still open that day;
- the renter did not answer -> the old question is sent again once (test_uxr2_day_merge.py);
- at most 2 debrief questions per renter per day (re-send included);
- the 24 h reminder is counted per viewing: a viewing that never got an answer is reminded once.
Spec: docs/specs/ux-renter-bot-2026-11-24.md, "Quyết định" D1 + its 25/11 clarification.

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

World: same as test_uxr2_day_merge.py (09:00 Linh 2 homes, 11:00 Tuấn 1 home, 15:00 Mai 1 home, Wed 04/11/2026).
Found on the first Codex code (25/11, gate probe): once the 10:05 question was answered, the 11:00 and 15:00
viewings were never asked nor reminded, so the renter and those brokers never got a summary.
"""
from uxr2_harness import (  # noqa: F401
    L, M, NAMES, RENTER_TG, T, app, callbacks, rw, text_of, vn_ts, walk)
from s9one_harness import Session  # noqa: E402
from test_uxr2_day_merge import CHECKS, _day, _questions  # noqa: E402


def _answer(app, rw, s, message):
    sess = Session(app, rw, s, broker=L)
    sess.screen = message
    seen, _taps = walk(sess, "liked")
    return seen


def test_after_the_10_05_question_is_answered_12_05_sends_one_new_question_for_the_11_00_home(app, rw):
    s = _day(app, rw)
    first = _questions(rw, CHECKS[0])
    assert len(first) == 1, "setup: 10:05 sends one question"
    seen = _answer(app, rw, s, first[0])
    assert len(seen) == 2, f"setup: the renter answers Linh's two homes on the 10:05 message: {seen}"
    later = _questions(rw, CHECKS[1])
    assert len(later) == 1, f"12:05, 10:05 question fully answered: exactly ONE new question; got {len(later)}"
    body = text_of(later[0])
    assert NAMES[T] in body, f"the new question asks the 11:00 viewing (Tuấn): {body!r}"
    assert NAMES[L] not in body, f"it is not the answered 09:00 question sent again: {body!r}"


def test_a_day_never_gets_more_than_two_questions_when_the_renter_answers_each_one(app, rw):
    s = _day(app, rw)
    total = 0
    for at in CHECKS:
        found = _questions(rw, at)
        total += len(found)
        for message in found:
            _answer(app, rw, s, message)
    assert total <= 2, f"D1: at most 2 debrief questions per renter per day; got {total}"
    assert total == 2, f"answered at once, the later viewings still get one new question; got {total}"


def test_a_viewing_never_answered_that_day_is_reminded_once_the_next_day(app, rw):
    s = _day(app, rw)
    for at in CHECKS:
        for message in _questions(rw, at):
            _answer(app, rw, s, message)        # Linh + Tuấn answered; Mai's 15:00 home is never asked that day
    told = []
    for at in (vn_ts(2, 16, 10), vn_ts(2, 18, 0)):
        rw.clock.t = at
        told += [c for c in rw.told_calls(rw.tick()) if NAMES[M] in text_of(c)]
    assert len(told) == 1, \
        f"the 15:00 viewing (Mai), never answered, gets exactly one reminder or question within 24 h + 1 h: {told}"
