"""RUIFIX12 acceptance harness (Opus round 0, 11/11/2026). Spec: _spec_ruifix12.md (worktree root).

R21: the coder must not edit, rename, skip or xfail anything in this folder. If a test looks wrong, stop and report.
World borrowed from RUIFIX11 / RUIFIX10 item 4 (renterui6 / s9one CB3 world, fake bots, fixed clock rw.clock.t).
"""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
ROOT = _HERE.parents[2]
_P = str(_HERE.parent / "ruifix11")
if _P not in sys.path:
    sys.path.insert(0, _P)

import rf11_harness  # noqa: E402,F401
from rf11_harness import OTHER_REQUEST, REQUEST_LIKE, Asked, Waiting, buttons, label, stale_text, texts  # noqa: E402,F401

NOTE = "Tầng cao gió mạnh, thang máy chậm"
WAIT = 600            # spec 1: the question lives 10 minutes, like the note wait


class AskedAt(Asked):
    """Like rf11 Asked, but the renter types the request-like text ``delay`` seconds after tapping the note button.
    ``t0`` is the clock when the question was asked."""

    def __init__(self, app, rw, delay=0, text=REQUEST_LIKE):
        Waiting.__init__(self, app, rw)
        self.rw, self.others = rw, []
        rw.clock.t += delay
        self.save, self.new = self.ask(text)
        self.t0 = rw.clock.t

    def later(self, seconds):
        self.rw.clock.t = self.t0 + seconds


def asks_question(said_entries):
    """True when these bot outputs carry the save-as-note / new-request question."""
    found = buttons(said_entries)
    return label("debrief_note_or_request_save") in found or label("debrief_note_or_request_new") in found


def dead(a, rw, data, why, notes_before=()):
    """The tap answers "stale", says nothing and leaves the stored notes as they were."""
    said, answers = a.press(data)
    assert a.notes(rw) == list(notes_before), (why, "the stored note changed", a.notes(rw))
    assert said == [], (why, "the tap still did something (note saved or request flow answered)", said)
    assert stale_text() in answers, (why, "the renter is told the button is no longer active", answers)


def source(rel):
    return (ROOT / rel).read_text(encoding="utf-8")
