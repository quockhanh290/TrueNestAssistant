"""UX bot khách đợt 1, section 3.4: the note question after a viewing has [Skip]; after Skip a typed text is not a note.
Spec: docs/specs/ux-renter-bot-2026-11-24.md section 3.4.

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

World: the S9ONE/RUIFIX9 viewing world (booked_two, real debrief verdict buttons), driven by the uxr Renter so the
note question is a real message whose keyboard is read. Fixed by the gate: Skip = rb:dz:<request tail>:<home key>.
"""
import pathlib
import sys

for _sub in ("s9one", "s9", "cb3", "contactlog", "clientbot", "compare"):
    _p = str(pathlib.Path(__file__).resolve().parent.parent / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from s9one_harness import RENTER_TG, Session, app, booked_two, rw  # noqa: E402,F401
from uxr_harness import Renter, datas, rows  # noqa: E402

NOTE = "Tầng cao gió mạnh, thang máy chậm"


def _notes(rw, rid):
    return [r["note"] for r in rw.q("SELECT note FROM renter_debrief WHERE request_id=? AND note IS NOT NULL", rid)]


def _note_question(app, rw):
    from renter import renter_text
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    sess.press(renter_text.get("debrief_verdict_liked", "vi"))
    sess.press(renter_text.get("debrief_add_details", "vi"))
    found = sess.buttons()
    label = renter_text.get("debrief_note", "vi")
    assert label in found, ("harness: the note button follows a verdict", sorted(found))
    renter = Renter(rw, RENTER_TG, "vi", username=None)
    screen = renter.show("verdict screen", None)
    renter.tap(screen, found[label].callback_data)
    asked = [e["bubble"] for e in renter.out if e["kind"] in ("reply", "send")]
    assert asked, "harness: the bot asks for the note"
    return s, renter, asked[-1]


def test_note_question_has_a_skip_button(app, rw):
    s, _renter, ask = _note_question(app, rw)
    skip = [d for d in datas(ask) if d.startswith("rb:dz:" + s.rid[3:] + ":")]
    assert skip, f"the note question carries [Skip] = rb:dz:<tail>:<home>; keyboard is {rows(ask)}"


def test_after_skip_a_typed_text_is_not_saved_as_the_note(app, rw):
    s, renter, ask = _note_question(app, rw)
    skip = [d for d in datas(ask) if d.startswith("rb:dz:")]
    assert skip, f"the note question carries [Skip]; keyboard is {rows(ask)}"
    renter.tap(ask, skip[0])
    renter.say(NOTE)
    assert _notes(rw, s.rid) == [], f"after Skip the next text must not become the note: {_notes(rw, s.rid)}"


def test_guard_without_skip_the_next_text_is_the_note(app, rw):          # GUARD (RUIFIX8 6)
    s, renter, _ask = _note_question(app, rw)
    renter.say(NOTE)
    assert _notes(rw, s.rid) == [NOTE]
