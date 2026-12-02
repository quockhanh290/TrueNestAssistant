"""RUIFIX10 acceptance harness (Opus round 0, 11/11/2026). Spec: _spec_ruifix10.md (worktree root).

R21: the coder must not edit, rename, skip or xfail anything in this folder. If a test looks wrong, stop and report.
Worlds are borrowed from RUIFIX9 (matchcode fresh temp DB; renterui6 / s9one CB3 world with fake bots).
"""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_P = str(_HERE.parent / "ruifix9")
if _P not in sys.path:
    sys.path.insert(0, _P)

import rf9_harness  # noqa: E402,F401
from rf9_harness import Renter  # noqa: E402

NOTE = "Tầng cao gió mạnh, thang máy chậm"
REQUEST_LIKE = "Cần căn 2 phòng ngủ Sơn Trà dưới 15tr"


def notes(rw, rid):
    return [r["note"] for r in rw.q("SELECT note FROM renter_debrief WHERE request_id=? AND note IS NOT NULL", rid)]


def buttons(entries):
    """{label: button} of every inline button in the given bot outputs."""
    found = {}
    for e in entries:
        markup = e.get("markup")
        for row in getattr(markup, "inline_keyboard", None) or []:
            for b in row:
                found[b.text] = b
    return found


def texts(entries):
    return [e.get("text") for e in entries if e.get("text")]


class Waiting:
    """A renter who just chose a verdict and tapped "Gõ thêm ghi chú" (same world as RUIFIX9 item 2)."""

    def __init__(self, app, rw):
        from renter import renter_text
        from rui6_harness import RENTER_TG, booked_two
        from s9one_harness import Session
        self.s = booked_two(app, rw)
        sess = Session(app, rw, self.s)
        sess.open_ask()
        sess.press(renter_text.get("debrief_verdict_liked", "vi"))
        details = renter_text.get("debrief_add_details", "vi")           # 5d2c959b: the note sits behind "Thêm chi tiết"
        assert details in sess.buttons(), ("harness: Add details follows a verdict", sorted(sess.buttons()))
        sess.press(details)
        found = sess.buttons()
        label = renter_text.get("debrief_note", "vi")
        assert label in found, ("harness: the note button is on the details card", sorted(found))
        self.note_data = found[label].callback_data            # rb:dm:<request tail>:<home>
        self.r = Renter(sess, RENTER_TG)
        asked = [e for e in self.r.tap(self.note_data) if e.get("text")]
        assert asked, "harness: the bot asks for the note"
        parts = self.note_data.split(":")
        self.rid, self.home = "rr:" + parts[2], parts[3]

    def notes(self, rw):
        return notes(rw, self.s.rid)
