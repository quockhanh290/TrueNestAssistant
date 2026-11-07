"""S9ONE: the end of a viewing debrief waits for [Xong] or 2 minutes after the last tap.

Spec: .coord/s9one/spec.md. Written 07/11/2026 by the coordinator before any code exists. The world, the fixed clock,
the fake Telegram and the phone come from the S9 / CB3 harnesses; nothing here sleeps, time moves with rw.clock.t.

The tests look for buttons by their visible label ("Xong", "Căn tiếp ›", "Ưng" ...) and for messages by the start of
the approved sentences ("Tóm tắt các căn bạn đã xem", "Khách ..." + one "• " line per home), never by callback_data layout or whole text.
"""
import pathlib
import sys
from types import SimpleNamespace

_HERE = pathlib.Path(__file__).resolve().parent
_S9 = str(_HERE.parent / "s9")
if _S9 not in sys.path:
    sys.path.insert(0, _S9)

from s9_harness import (  # noqa: E402,F401
    CONTACT, L, NAMES, PHONES, RENTER_TG, ROOT, SECRET_NOTE, T, Tapper, prod, vn_ts, answer_all, app, at_ask, booked_at, callbacks,
    confirm, get_page, homes, markup_buttons, page_ok, payload_text, phone, post, post_times, rows, rw, sent_texts,
    summaries, web_urls)
from cb3_harness import SLOTS, home_keys, page_of, post_shortlist  # noqa: E402

DONE = "Xong"
NEXT = "Căn tiếp ›"
END = "Tóm tắt các căn bạn đã xem"
WAIT = 120          # spec 3: the viewing closes by itself 2 minutes after the last tap
EARLY = WAIT - 5    # a tick a little before the mark
LATE = WAIT + 5     # a tick a little after the mark (the real tick runs every 30 s, the spec allows that slack)


def booked_one(app, rw, uid=L):
    """A viewing with exactly ONE home of this broker (the case tried on the real phone 07/11)."""
    for broker, number in PHONES.items():
        rw.named_broker(broker, phone=number)
    rid, mr, ids = rw.scene(lang="vi", tg=RENTER_TG)
    keys = home_keys(page_of(app, rid), uid)
    assert keys, "harness: this broker has no home in the sample"
    status, body = post_shortlist(app, rid, keys[:1])
    assert status == 200, (status, body)
    status, body = post_times(app, rid)
    assert status == 200, (status, body)
    s = SimpleNamespace(rid=rid, mr=mr, ids=ids, rw=rw)
    s.slot = SLOTS[0]
    status, body = confirm(app, rid, uid, s.slot)
    assert status == 200, (status, body)
    s.viewing_id = rw.intent(rid, uid)["viewing_id"]
    assert len(rw.q("SELECT * FROM renter_shortlist WHERE request_id=? AND broker_id=?", rid, uid)) == 1, \
        "harness: the one-home viewing has more than one home"
    return s


def booked_two(app, rw, uid=L):
    """The S9 default: every home of broker L, which is two homes in the sample."""
    s = booked_at(app, rw, uids=(uid,), uid=uid)
    n = len(rw.q("SELECT * FROM renter_shortlist WHERE request_id=? AND broker_id=?", s.rid, uid))
    assert n == 2, f"harness: expected two homes for this broker, found {n}"
    return s


def labels(entry):
    """{visible label: button} of one message (a send call of the tick, or an edit of a tap)."""
    if "kw" in entry:
        return {b.text: b for b in markup_buttons({"markup": entry["kw"].get("reply_markup")})}
    return {b.text: b for b in markup_buttons(entry)}


def last_edit(out):
    edits = [e for e in out if e["kind"] == "edit"]
    assert edits, f"the tap did not edit the message: {out!r}"
    return edits[-1]


class Session:
    """One renter going through the bot, with every message the renter and the broker received counted."""

    def __init__(self, app, rw, s, broker=L):
        self.app, self.rw, self.s, self.broker = app, rw, s, broker
        self.tapper = Tapper(rw)
        self.renter_texts = []     # every text the renter saw arrive or change, in order
        self.broker_texts = []     # every text the broker bot sent to the broker
        self.screen = None         # the message the renter is looking at (send call or edit)

    # -- time and queues --
    def at(self, t):
        self.rw.clock.t = t
        return self

    def tick(self):
        bot = self.rw.tick()
        calls = self.rw.told_calls(bot)
        self.renter_texts += [c["text"] for c in calls]
        return calls

    def deliver(self):
        bot = self.rw.deliver()
        got = sent_texts(bot, self.broker)
        self.broker_texts += got
        return got

    def run(self):
        """One renter tick and one broker send round at the current clock, as the real bot does every 30 s."""
        self.tick()
        self.deliver()
        return self

    # -- the ask message --
    def open_ask(self, uid=None):
        at_ask(self.s, uid or self.broker)
        calls = [c for c in self.tick() if callbacks(c) and "Buổi xem" in c["text"]]
        assert len(calls) == 1, f"expected the one ask message, got {len(calls)}"
        self.screen = calls[0]
        return self.screen

    def buttons(self):
        assert self.screen is not None, "no message on screen"
        return labels(self.screen)

    def press(self, label, uid=RENTER_TG):
        found = self.buttons()
        assert label in found, f"no button {label!r} on screen; buttons are {sorted(found)}"
        data = getattr(found[label], "callback_data", None)
        assert data, f"{label!r} is not a callback button"
        out = self.tapper.tap(data, uid=uid)
        for entry in out:
            if entry.get("text"):
                self.renter_texts.append(entry["text"])
        edits = [e for e in out if e["kind"] == "edit"]
        if edits:
            self.screen = edits[-1]
        return out

    # -- what arrived --
    def ends(self):
        return [t for t in self.renter_texts if t and t.startswith(END)]

    def broker_summaries(self):
        """The S9 broker summary: opens with "Khách ..." and lists one "• home — verdict" line per home (its opening line
        has three forms, salefix B8: all seen / some seen / none seen)."""
        return [t for t in self.broker_texts if t.startswith("Khách") and "\n• " in t]

    def queued_summaries(self):
        return summaries(self.rw, self.broker)


def tag_label(code):
    return {"as_photos": "Đúng như ảnh", "bright": "Sáng", "quiet": "Yên tĩnh", "broker_helpful": "Môi giới nhiệt tình",
            "noisy": "Ồn", "damp": "Mùi/ẩm", "overpriced": "Giá chưa xứng"}[code]


def press_tag(sess, code):
    """Tags show as 'Ồn' or '✓ Ồn' once chosen."""
    name = tag_label(code)
    found = sess.buttons()
    label = name if name in found else "✓ " + name
    return sess.press(label)
