"""RUIFIX9 item 3 (Khanh approved 11/11 popup) - rating a home again must not wipe its note.
Today renter_debrief.record upserts note=excluded.note, so a verdict tap in the bot (record(..., note=None)) or a web
post whose note box was left empty (pages-debrief.js starts every draft with note: '') erases the saved note.
Default (spec _spec_ruifix9.md section 3): in the shared renter_debrief.record (bot = web), a missing or blank note keeps
the saved one; a new non-blank note still replaces it.  Meaning only (G10): notes are read from renter_debrief."""
import rf9_harness  # noqa: F401
from rf9_harness import Renter
from rui6_harness import RENTER_TG, L, booked_two  # noqa: F401
from rui6_harness import app, rw  # noqa: F401
from s9one_harness import Session, post

NOTE = "Tầng cao gió mạnh, thang máy chậm"


def _rows(rw, rid):
    return [(r["verdict"], r["note"]) for r in rw.q("SELECT verdict, note FROM renter_debrief WHERE request_id=?"
                                                     " AND note IS NOT NULL", rid)]


def _with_note(app, rw):
    """Verdict 'liked', then the bot note flow saves NOTE. Returns (world, renter, note button data, home key)."""
    from renter import renter_text
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    sess.press(renter_text.get("debrief_verdict_liked", "vi"))
    sess.press(renter_text.get("debrief_add_details", "vi"))
    found = sess.buttons()
    label = renter_text.get("debrief_note", "vi")
    assert label in found, ("harness: the note button follows a verdict", sorted(found))
    data = found[label].callback_data                       # rb:dm:<request tail>:<home>
    r = Renter(sess, RENTER_TG)
    r.tap(data)
    r.say(NOTE)
    assert _rows(rw, s.rid) == [("liked", NOTE)], ("harness: the note is saved", _rows(rw, s.rid))
    parts = data.split(":")
    return s, r, parts, parts[3]


def test_3a_bot_rerate_keeps_the_note(app, rw):
    s, r, parts, home = _with_note(app, rw)
    r.tap(f"rb:dv:{parts[2]}:{home}:d")                     # the renter changes the verdict to 'disliked'
    rows = _rows(rw, s.rid)
    assert rows and rows[0][1] == NOTE, ("re-rating in the bot wiped the note", rows)
    assert rows[0][0] == "disliked", ("harness: the new verdict was recorded", rows)


def test_3b_web_rerate_with_empty_note_box_keeps_the_note(app, rw):
    """The web page sends note '' when the box was not touched."""
    s, _r, _parts, home = _with_note(app, rw)
    status, body = post(app, s.rid, home, "disliked", note="")
    assert status == 200, (status, body)
    assert _rows(rw, s.rid) == [("disliked", NOTE)], ("a web re-rate with an empty note box wiped it", _rows(rw, s.rid))


def test_3c_web_rerate_without_note_field_keeps_the_note(app, rw):
    s, _r, _parts, home = _with_note(app, rw)
    status, body = post(app, s.rid, home, "liked", tags=("bright",))
    assert status == 200, (status, body)
    assert _rows(rw, s.rid) == [("liked", NOTE)], ("a web re-rate without a note field wiped it", _rows(rw, s.rid))


def test_3d_shared_record_none_and_blank_keep_the_note(app, rw):
    from renter import renter_debrief
    from db import vntime
    s, _r, _parts, home = _with_note(app, rw)
    for note in (None, "", "   "):
        _b, status = renter_debrief.record(RENTER_TG, s.rid, home, "may_close", note=note, now=vntime.now().timestamp())
        assert status == 200, (note, status)
        assert _rows(rw, s.rid) == [("may_close", NOTE)], (repr(note), _rows(rw, s.rid))


# ---- guards: a new note still replaces the old one (green today, must stay green) -----------------------------------

def test_3_guard_new_web_note_replaces(app, rw):
    s, _r, _parts, home = _with_note(app, rw)
    status, body = post(app, s.rid, home, "liked", note="Bếp nhỏ")
    assert status == 200, (status, body)
    assert _rows(rw, s.rid) == [("liked", "Bếp nhỏ")], _rows(rw, s.rid)


def test_3_guard_new_bot_note_replaces(app, rw):
    s, r, parts, _home = _with_note(app, rw)
    r.tap(":".join(parts))
    r.say("Bếp nhỏ")
    assert _rows(rw, s.rid) == [("liked", "Bếp nhỏ")], _rows(rw, s.rid)
