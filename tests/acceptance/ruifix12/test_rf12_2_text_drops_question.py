"""RUIFIX12 item 2 (backlog B2) - any text message the renter sends ends the open "save as note / new request?"
question. Default (Opus, spec _spec_ruifix12.md section 2): the held text is dropped first, then the new message is
handled as it is today (outside a note wait: the normal request path; inside a new note wait: saved as the note, or a
NEW question if it looks like a request). A later tap on the old question answers renter_text "stale".
Meaning only (G10): notes read from renter_debrief, buttons found by their renter_text label."""
import pytest

import rf12_harness  # noqa: F401
from rf12_harness import NOTE, OTHER_REQUEST, Asked, asks_question, dead, texts
from rui6_harness import app, rw  # noqa: F401


@pytest.fixture(autouse=True)
def _no_ai(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


@pytest.mark.parametrize("which", ["save", "new"])
def test_2_other_text_outside_the_wait_kills_the_question(app, rw, which):
    a = Asked(app, rw)
    out = a.r.say(OTHER_REQUEST)
    assert texts(out) and not asks_question(out), ("the new text goes the normal way", texts(out))
    dead(a, rw, getattr(a, which), f"'{which}' after the renter typed another message")


def test_2_note_typed_in_a_new_wait_kills_the_old_question(app, rw):
    """Question held, the renter taps the note button again and types a plain note: that note is stored and the
    old question can no longer overwrite it with the held request-like text."""
    a = Asked(app, rw)
    a.r.tap(a.note_data)
    a.r.say(NOTE)
    assert a.notes(rw) == [NOTE], ("harness: a plain note in the wait is saved", a.notes(rw))
    dead(a, rw, a.save, "old question's save after a newer note", notes_before=[NOTE])


# ---- guards ---------------------------------------------------------------------------------------------------------

def test_2_guard_other_text_is_answered_like_any_text(app, rw):
    a = Asked(app, rw)
    out = a.r.say(OTHER_REQUEST)
    assert texts(out), "the renter's new message gets the normal answer"
    assert a.notes(rw) == [], ("typing outside the wait stores no note", a.notes(rw))

