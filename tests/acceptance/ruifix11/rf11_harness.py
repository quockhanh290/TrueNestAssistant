"""RUIFIX11 acceptance harness (Opus round 0, 11/11/2026). Spec: _spec_ruifix11.md (worktree root).

R21: the coder must not edit, rename, skip or xfail anything in this folder. If a test looks wrong, stop and report.
World borrowed from RUIFIX10 item 4 (renterui6 / s9one CB3 world with fake bots, rules-only reader).
"""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_P = str(_HERE.parent / "ruifix10")
if _P not in sys.path:
    sys.path.insert(0, _P)

import rf10_harness  # noqa: E402,F401
from rf10_harness import REQUEST_LIKE, Waiting, buttons, texts  # noqa: E402,F401

OTHER_REQUEST = "studio Hải Châu 8tr"


def label(kind):
    from renter import renter_text
    return renter_text.get(kind, "vi")


def stale_text():
    from renter import renter_text
    return renter_text.get("stale", "vi")


class Asked(Waiting):
    """Waiting for a note, the renter typed a request-like text: the bot asked "save as note / new request?"."""

    def __init__(self, app, rw, text=REQUEST_LIKE):
        super().__init__(app, rw)
        self.others = []                                       # Next home / Finish of the verdict screen (dn / dx)
        for e in self.r.sess.tapper.out:
            for row in getattr(e.get("markup"), "inline_keyboard", None) or []:
                for btn in row:
                    data = str(getattr(btn, "callback_data", "") or "")
                    if data.startswith(("rb:dn:", "rb:dx:")) and data not in self.others:
                        self.others.append(data)
        self.save, self.new = self.ask(text)

    def ask(self, text):
        """Types ``text`` during the note wait; returns the (save, new) callback data of the question it gets."""
        found = buttons(self.r.say(text))
        s, n = label("debrief_note_or_request_save"), label("debrief_note_or_request_new")
        assert s in found and n in found, ("harness: RUIFIX10 asks before saving a request-like text", sorted(found))
        return str(found[s].callback_data), str(found[n].callback_data)

    def press(self, data):
        """Taps a button; returns (bot texts, query answers) of that tap."""
        answers = self.r.sess.tapper.answers
        before = len(answers)
        out = self.r.tap(data)
        return texts(out), [a.get("text") for a in answers[before:]]
