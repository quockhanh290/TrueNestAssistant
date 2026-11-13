"""RUIFIX10 item 2 - a renter's note keeps its line breaks.
Today the shared renter_debrief.record joins every whitespace run into one space, so a note typed on several lines
(bot message or web text box) is stored as one line.  Default (Opus, spec _spec_ruifix10.md section 2), in the shared
record (bot = web): line breaks are kept; inside each line whitespace runs become one space and the line is trimmed;
blank lines at the start/end are dropped and a run of blank lines inside becomes one blank line; \\r\\n counts as a
line break; typed phone numbers are still removed; a note that is only whitespace is still None (keeps the old one).
Meaning only (G10): notes are read from renter_debrief."""
import rf10_harness  # noqa: F401
from rf10_harness import Waiting
from rui6_harness import RENTER_TG, L, booked_two  # noqa: F401
from rui6_harness import app, rw  # noqa: F401
from s9one_harness import post


def _record(w, note):
    from renter import renter_debrief
    from db import vntime
    saved = renter_debrief.answer(RENTER_TG, w.rid, w.home)
    assert saved, ("harness: the note button names this renter's home", w.note_data)
    return renter_debrief.record(RENTER_TG, w.rid, w.home, saved["verdict"], tags=saved["tags"], reason=saved["reason"],
                                 note=note, now=vntime.now().timestamp())


def test_2a_shared_record_keeps_line_breaks(app, rw):
    w = Waiting(app, rw)
    _body, status = _record(w, "\n\n  Bếp   nhỏ  \r\n\n\n\n  Tầng cao   gió mạnh \n  \n")
    assert status == 200, status
    assert w.notes(rw) == ["Bếp nhỏ\n\nTầng cao gió mạnh"], w.notes(rw)


def test_2b_bot_note_on_two_lines_is_stored_on_two_lines(app, rw):
    w = Waiting(app, rw)
    w.r.say("Bếp nhỏ\nTầng cao gió mạnh")
    assert w.notes(rw) == ["Bếp nhỏ\nTầng cao gió mạnh"], w.notes(rw)


def test_2c_web_note_on_two_lines_is_stored_on_two_lines(app, rw):
    w = Waiting(app, rw)
    status, body = post(app, w.s.rid, w.home, "liked", note="Bếp nhỏ\nTầng cao gió mạnh")
    assert status == 200, (status, body)
    assert w.notes(rw) == ["Bếp nhỏ\nTầng cao gió mạnh"], w.notes(rw)


def test_2d_phone_on_its_own_line_removed_lines_kept(app, rw):
    w = Waiting(app, rw)
    _record(w, "Chủ nhà dễ chịu\n0905 123 456\nBếp nhỏ")
    got = w.notes(rw)
    assert len(got) == 1 and "905" not in got[0] and "123 456" not in got[0], got
    lines = got[0].split("\n")
    assert "Chủ nhà dễ chịu" in lines and "Bếp nhỏ" in lines, ("both text lines kept as lines", got)


# ---- guards (green today, must stay green) -------------------------------------------------------------------------

def test_2_guard_one_line_note_unchanged(app, rw):
    w = Waiting(app, rw)
    _record(w, "  Bếp   nhỏ, tầng cao  ")
    assert w.notes(rw) == ["Bếp nhỏ, tầng cao"], w.notes(rw)


def test_2_guard_whitespace_only_keeps_old_note(app, rw):
    w = Waiting(app, rw)
    _record(w, "Bếp nhỏ")
    for blank in ("\n\n", " \r\n \t ", "\n \n"):
        _body, status = _record(w, blank)
        assert status == 200, (repr(blank), status)
        assert w.notes(rw) == ["Bếp nhỏ"], (repr(blank), w.notes(rw))


def test_2_guard_over_500_still_refused(app, rw):
    w = Waiting(app, rw)
    _body, status = _record(w, "a\n" * 251)
    assert status == 400, status
