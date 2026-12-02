"""B3 acceptance harness (Opus round 0, 12/11/2026). Spec: .coord/b3/spec.md.

R21: the coder must not edit, rename, skip or xfail anything in this folder. If a test looks wrong, stop and report.
Worlds are borrowed from RUIFIX9 (bot renter with its own user_data) and RENTERUI6 / S9ONE (CB3 world, real threaded
server signed with the renter bot token, Phone = the real mini app at 390x844). Tests check meaning, not sentences.
"""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("ruifix9", "ruifix8", "renterui6", "renterui5", "renterui2", "s9one", "s9", "cb3", "clientbot"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import rf9_harness  # noqa: E402,F401
from rf9_harness import Renter  # noqa: E402,F401
from rui6_harness import (L, RENTER_TG, Session, at_ask, booked_two, homes, page_ok, post,  # noqa: E402,F401
                          app, phone, rw)
from rui5_harness import BAR, bar_count, confirm_answer, text_of, watch_posts  # noqa: E402,F401

NOTE = "Tầng cao gió mạnh, thang máy chậm"
OTHER_TG = RENTER_TG + 4242          # a second renter with no claim on this request
CLEAR_API = "/api/renter/debrief/{}/clear-note"


def notes(rw, rid):
    """{listing_id: note} for every answered home of the request (None = no note)."""
    rw.table("renter_debrief")
    return {str(r["listing_id"]): r["note"] for r in rw.q(
        "SELECT listing_id, note FROM renter_debrief WHERE request_id=?", rid)}


def answered(rw, rid):
    rw.table("renter_debrief")
    return {str(r["listing_id"]): (r["verdict"], r["tags"], r["reason"]) for r in rw.q(
        "SELECT listing_id, verdict, tags, reason FROM renter_debrief WHERE request_id=?", rid)}


def buttons(out):
    """Every inline button in a list of bot outputs, as {callback_data: label}."""
    found = {}
    for entry in out:
        markup = entry.get("markup")
        for row in getattr(markup, "inline_keyboard", None) or []:
            for b in row:
                if getattr(b, "callback_data", None):
                    found[b.callback_data] = b.text
    return found


def stale_answers(sess):
    from renter import renter_text
    words = {renter_text.get("stale", lang) for lang in ("vi", "en")}
    return [a for a in sess.tapper.answers if a.get("text") in words]


def with_note(app, rw, note=NOTE):
    """Verdict 'liked' on the first home, then the bot note flow saves ``note``.
    Returns (world, session, renter, request tail, home key)."""
    from renter import renter_text
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    sess.press(renter_text.get("debrief_verdict_liked", "vi"))
    # 5d2c959b (UX bot khach dot 2, Khanh 25/11): the verdict now moves straight to the next home; the note button lives
    # on the optional card behind "Them chi tiet" (rb:do), so open that card first.
    sess.press(renter_text.get("debrief_add_details", "vi"))
    found = sess.buttons()
    label = renter_text.get("debrief_note", "vi")
    assert label in found, ("harness: the note button follows a verdict", sorted(found))
    data = found[label].callback_data                       # rb:dm:<request tail>:<home>
    r = Renter(sess, RENTER_TG)
    r.tap(data)
    r.say(note)
    assert note in notes(rw, s.rid).values(), ("harness: the note is saved", notes(rw, s.rid))
    _rb, _dm, tail, home = data.split(":")
    return s, sess, r, tail, home


def cb(action, tail, home):
    return f"rb:{action}:{tail}:{home}"
