"""UX bot khách đợt 1, section 0.4: one type-A contract for both bots.
Spec: docs/specs/ux-renter-bot-2026-11-24.md section 0.4.

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

The same function `type_a_trace` drives the broker bot (rf:renew, BTNLOCK harness) and the renter bot (rb:dc) and
returns the shape of what Telegram shows: rows of the locked keyboard (first character of each label), whether a tap on
✓ edits/sends anything, whether Choose again restores the question, and the keyboard after a late Choose again.
The two bots run in two tests (each needs its own temporary database); both compare against the ONE expected trace.
The broker test is a GUARD (green today); the renter test is the new behaviour.
"""
import pathlib
import sys

_BTN = str(pathlib.Path(__file__).resolve().parent.parent / "btnlock")
if _BTN not in sys.path:
    sys.path.insert(0, _BTN)

from btnlock_harness import OWNER, ask, h, labels as b_labels, tap_on, toasts as b_toasts  # noqa: E402,F401
from uxr_harness import UID, Renter, deal_check_bubble, rows as r_rows, rw, world  # noqa: E402,F401

EXPECTED = {
    "locked_rows": [("✓",), ("↩",)],       # two rows of one button: ✓ <label>, then ↩
    "check_tap_silent": True,               # ✓ only toasts
    "check_tap_toast": True,
    "again_restores": True,                 # ≤ 10 min: question text + buttons come back
    "late_rows": [("✓",)],                  # > 10 min: only ✓ stays
    "late_toast_has_10": True,
}


def type_a_trace(drv):
    """drv: question(), answer(), tap(data) -> entries, rows() -> [[(label, data)]], text(), toasts(), advance(s)."""
    drv.question()
    text0 = drv.text()
    labels0 = [l for row in drv.rows() for l, _d in row]
    drv.answer()
    locked = drv.rows()
    trace = {"locked_rows": [tuple(l[:1] for l, _d in row) for row in locked]}
    if len(locked) != 2:
        return trace
    out = drv.tap(locked[0][0][1])
    trace["check_tap_silent"] = out == []
    trace["check_tap_toast"] = any(drv.toasts())
    drv.advance(9 * 60)
    drv.tap(drv.rows()[1][0][1])
    trace["again_restores"] = drv.text() == text0 and [l for row in drv.rows() for l, _d in row] == labels0
    drv.answer()
    drv.advance(10 * 60 + 1)
    drv.tap(drv.rows()[1][0][1])
    trace["late_rows"] = [tuple(l[:1] for l, _d in row) for row in drv.rows()]
    trace["late_toast_has_10"] = any("10" in t for t in drv.toasts())
    return trace


class BrokerDriver:
    def __init__(self, h):
        self.h = h

    def question(self):
        lid = self.h.listing()
        self.lid = lid
        self.q = ask(self.h, OWNER, "Căn Toà Test đăng đã lâu. Căn còn trống không ạ?",
                     [[("✅ Còn trống", f"rf:renew:{lid}")], [("🏠 Đã thuê", f"rf:rented:{lid}")],
                      [("💸 Giảm giá", f"rf:discount:{lid}")], [("Bỏ qua", "rf:skip:")]])

    def answer(self):
        tap_on(self.h, self.q, f"rf:renew:{self.lid}")

    def tap(self, data):
        return tap_on(self.h, self.q, data)

    def rows(self):
        markup = getattr(self.q.msg, "reply_markup", None)
        return [[(b.text, b.callback_data) for b in row] for row in (getattr(markup, "inline_keyboard", None) or [])]

    def text(self):
        return self.q.msg.text

    def toasts(self):
        return b_toasts(self.h)

    def advance(self, seconds):
        self.h.clock.advance(seconds)


class RenterDriver:
    def __init__(self, world):
        self.world = world

    def question(self):
        self.rid = self.world.request(tg=UID, lang="en", bridge=False)
        self.r = Renter(self.world, UID, "en")
        self.q = deal_check_bubble(self.r, self.rid)

    def answer(self):
        self.r.tap(self.q, f"rb:dc:{self.rid[3:]}:d:L-dc-1")

    def tap(self, data):
        return self.r.tap(self.q, data)

    def rows(self):
        return r_rows(self.q)

    def text(self):
        return self.q.text

    def toasts(self):
        return self.r.toasts()

    def advance(self, seconds):
        self.world.clock.t += seconds


def test_guard_broker_rf_renew_follows_the_type_a_contract(h):              # GUARD (BTNLOCK 2a reference)
    assert type_a_trace(BrokerDriver(h)) == EXPECTED


def test_renter_rb_dc_follows_the_same_type_a_contract_as_the_broker_bot(world):
    trace = type_a_trace(RenterDriver(world))
    assert trace == EXPECTED, f"rb:dc must behave like rf:renew (spec 0.4): got {trace}, expected {EXPECTED}"
