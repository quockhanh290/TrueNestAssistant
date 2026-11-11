"""RUIFIX12 item 3 (backlog B4) - checked, no bug (spec _spec_ruifix12.md section 3).
feat_renter on_callback 'dm' stores the wait (rid, home, until) BEFORE sending the ask, then adds ask_id from the sent
message. If the send fails, the exception leaves the handler and the wait has no ask_id. renter_debrief.note_is_meant
then reads: plain text (no reply) -> the note, as when the ask was sent; a reply to any message -> not the note
(reply_to_id is never None, waiting.get('ask_id') is None), so it goes the normal way. These guards pin that.
Meaning only (G10): notes read from renter_debrief; the failed send is modelled by the wait without ask_id."""
import pytest

import rf12_harness  # noqa: F401
from rf12_harness import NOTE, Waiting
from rui6_harness import app, rw  # noqa: F401


@pytest.fixture(autouse=True)
def _no_ai(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


def _no_ask_id(app, rw):
    w = Waiting(app, rw)
    wait = w.r.ctx.user_data.get("debrief_note")
    assert wait and "until" in wait, ("harness: the note wait is held in user_data", wait)
    wait.pop("ask_id", None)                                   # what a failed send of the ask leaves behind
    return w


def test_4_guard_plain_text_is_still_the_note(app, rw):
    w = _no_ask_id(app, rw)
    w.r.say(NOTE)
    assert w.notes(rw) == [NOTE], w.notes(rw)


def test_4_guard_reply_to_another_message_is_not_the_note(app, rw):
    w = _no_ask_id(app, rw)
    out = w.r.say(NOTE, reply_to=w.r.screen)
    assert w.notes(rw) == [], ("a reply to an older bot message is not the note", w.notes(rw))
    assert [e for e in out if e.get("text")], "the message still gets the normal answer"
