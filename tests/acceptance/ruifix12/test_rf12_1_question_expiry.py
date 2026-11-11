"""RUIFIX12 item 1 (backlog B1) - the "save as note / new request?" question has a time limit.
Default (Opus, spec _spec_ruifix12.md section 1): the question lives 10 minutes counted from the moment it was asked
(same length as the note wait, but its own clock: a question asked 5 minutes into the note wait still lives its full
10 minutes). A tap after that answers renter_text "stale", stores no note and starts no request.
Meaning only (G10): notes read from renter_debrief, buttons found by their renter_text label, time moved with
rw.clock.t (the world's fixed clock), "expired" is the existing stale answer."""
import pytest

import rf12_harness  # noqa: F401
from rf12_harness import WAIT, AskedAt, REQUEST_LIKE, dead
from rui6_harness import app, rw  # noqa: F401


@pytest.fixture(autouse=True)
def _no_ai(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


@pytest.mark.parametrize("which", ["save", "new"])
def test_1_tap_after_ten_minutes_is_stale(app, rw, which):
    a = AskedAt(app, rw)
    a.later(WAIT + 1)
    dead(a, rw, getattr(a, which), f"'{which}' tapped 10 min 1 s after the question")


def test_1_expired_question_is_dead_for_both_buttons(app, rw):
    a = AskedAt(app, rw)
    a.later(WAIT + 1)
    dead(a, rw, a.save, "expired save")
    dead(a, rw, a.new, "expired new request, after the expired save")


# ---- guards: inside the 10 minutes the question works exactly as in RUIFIX10 / RUIFIX11 ---------------------------

def test_1_guard_save_inside_the_limit_counted_from_the_question(app, rw):
    """Asked 5 minutes into the note wait, tapped 9 min 50 s later: the note wait has ended, the question has not."""
    a = AskedAt(app, rw, delay=300)
    a.later(WAIT - 10)
    a.press(a.save)
    assert a.notes(rw) == [REQUEST_LIKE], a.notes(rw)


def test_1_guard_new_request_inside_the_limit(app, rw):
    a = AskedAt(app, rw, delay=300)
    a.later(WAIT - 10)
    said, answers = a.press(a.new)
    assert a.notes(rw) == [], a.notes(rw)
    assert said, ("the request flow answers the held text", said, answers)
