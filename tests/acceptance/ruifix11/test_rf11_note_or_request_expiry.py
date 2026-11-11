"""RUIFIX11 (gate RUIFIX10 note) - the "save as note / new request?" question of RUIFIX10 item 4 must not outlive
what the renter did next. Spec _spec_ruifix11.md:
  1. /start, /my, /cancel and every other button that ends the note wait (RUIFIX9 rule) also drop the held text;
     a later tap on either button of that question answers "Nút này không còn hiệu lực." (renter_text "stale"),
     stores no note and starts no request.
  2. every question carries its own short code in the callback data; a tap whose code is not the code of the text
     held now (an older question) answers "stale" and does not touch the held text. callback_data <= 64 bytes.
Guards: the buttons of the current question still work exactly as in RUIFIX10 (4c save, 4d new request).
Meaning only (G10): notes are read from renter_debrief; buttons are found by their renter_text label; "stale" is the
renter_text kind the bot already uses for dead buttons; the code format is free."""
import pytest

import rf11_harness  # noqa: F401
from rf11_harness import OTHER_REQUEST, REQUEST_LIKE, Asked, stale_text, texts
from rui6_harness import app, rw  # noqa: F401


@pytest.fixture(autouse=True)
def _no_ai(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


def _dead(a, rw, data, why):
    said, answers = a.press(data)
    assert a.notes(rw) == [], (why, "a note was stored", a.notes(rw))
    assert said == [], (why, "the tap still did something (note saved or request flow answered)", said)
    assert stale_text() in answers, (why, "the renter is told the button is no longer active", answers)


# ---- 1. leaving the question drops the held text ------------------------------------------------------------------

@pytest.mark.parametrize("command", ["start", "my", "cancel"])
@pytest.mark.parametrize("which", ["save", "new"])
def test_1_command_drops_the_question(app, rw, command, which):
    a = Asked(app, rw)
    a.r.command(command)
    _dead(a, rw, getattr(a, which), f"/{command} then '{which}'")


@pytest.mark.parametrize("which", ["save", "new"])
def test_1_another_button_drops_the_question(app, rw, which):
    a = Asked(app, rw)
    assert a.others, "harness: the verdict screen has Next home / Finish"
    a.r.tap(a.others[-1])
    _dead(a, rw, getattr(a, which), f"button {a.others[-1]!r} then '{which}'")


# ---- 2. an older question's buttons are dead ------------------------------------------------------------------------

def _two_questions(app, rw):
    """Question A on REQUEST_LIKE, then the renter taps the note button again and types OTHER_REQUEST: question B."""
    a = Asked(app, rw)
    old = (a.save, a.new)
    a.r.tap(a.note_data)
    a.save, a.new = a.ask(OTHER_REQUEST)
    return a, old


@pytest.mark.parametrize("which", [0, 1])
def test_2_old_question_button_is_stale(app, rw, which):
    a, old = _two_questions(app, rw)
    _dead(a, rw, old[which], "button of the older question")
    a.press(a.save)                                            # the held text is untouched: B still saves B
    assert a.notes(rw) == [OTHER_REQUEST], ("the old tap consumed or changed the held text", a.notes(rw))


def test_2_each_question_has_its_own_code(app, rw):
    a, old = _two_questions(app, rw)
    assert set(old).isdisjoint({a.save, a.new}), ("two questions share callback data", old, (a.save, a.new))
    for data in (*old, a.save, a.new):
        assert data.startswith("rb:"), data
        assert len(data.encode("utf-8")) <= 64, ("Telegram callback_data limit", data)


def test_2_button_without_a_code_is_stale(app, rw):
    """Messages sent before this change carry rb:nq:s / rb:nq:n with no code: they cannot name the held text."""
    a = Asked(app, rw)
    if a.save == "rb:nq:s":
        pytest.fail("the question still carries no code (rb:nq:s)")
    _dead(a, rw, "rb:nq:s", "pre-RUIFIX11 save button")
    _dead(a, rw, "rb:nq:n", "pre-RUIFIX11 new-request button")


# ---- guards ---------------------------------------------------------------------------------------------------------

def test_guard_current_question_save_still_works(app, rw):
    a, _old = _two_questions(app, rw)
    a.press(a.save)
    assert a.notes(rw) == [OTHER_REQUEST], a.notes(rw)


def test_guard_current_question_new_request_still_works(app, rw):
    a = Asked(app, rw)
    via_button, _answers = a.press(a.new)
    assert a.notes(rw) == [], a.notes(rw)
    typed = texts(a.r.say(REQUEST_LIKE))                       # same text typed plainly (RUIFIX10 4d)
    assert via_button and via_button == typed, (via_button, typed)


def test_guard_second_tap_on_the_same_button_is_stale(app, rw):
    a = Asked(app, rw)
    a.press(a.save)
    assert a.notes(rw) == [REQUEST_LIKE], a.notes(rw)
    said, answers = a.press(a.save)
    assert said == [] and stale_text() in answers, (said, answers)
    assert a.notes(rw) == [REQUEST_LIKE], a.notes(rw)
