"""RUIFIX9 item 2 - the 10-minute "type your note" wait in the renter bot catches only a message meant as the note.
Today (feat_renter.on_text) the next text within 10 minutes after "Gõ thêm ghi chú" is saved as the note, whatever it
answers. Defaults (Opus, spec _spec_ruifix9.md section 2):
  - the wait is used by exactly one text message (as today), and that message is the note only when it is not a
    reply to another message; a reply to the bot's note question itself is a note;
  - a text that replies to a different message goes the normal way (not a note) and ends the wait;
  - any other bot action after the tap (next home / finish buttons, /start, /my, /cancel) ends the wait; a tag tap
    on the same home and a second tap on the note button keep it;
  - typed phone numbers never reach the stored note (SEC2 R3), inside the shared renter_debrief.record (bot = web);
    a note that is only a phone number is not a note.
Meaning only (G10): notes are read from renter_debrief, never from the exact bot sentences."""
import datetime as dt

import rf9_harness  # noqa: F401
from rf9_harness import Renter
from rui6_harness import RENTER_TG, L, booked_two  # noqa: F401
from rui6_harness import app, rw  # noqa: F401
from s9one_harness import Session

NOTE = "Tầng cao gió mạnh, thang máy chậm"


def _notes(rw, rid):
    return [r["note"] for r in rw.q("SELECT note FROM renter_debrief WHERE request_id=? AND note IS NOT NULL", rid)]


class Waiting:
    """A renter who just chose a verdict and tapped "Gõ thêm ghi chú"."""

    def __init__(self, app, rw):
        from renter import renter_text
        self.s = booked_two(app, rw)
        sess = Session(app, rw, self.s)
        sess.open_ask()
        sess.press(renter_text.get("debrief_verdict_liked", "vi"))
        next_home = sess.buttons()
        details_label = renter_text.get("debrief_add_details", "vi")
        assert details_label in next_home, ("harness: Add details follows a verdict", sorted(next_home))
        sess.press(details_label)
        found = sess.buttons()
        label = renter_text.get("debrief_note", "vi")
        assert label in found, ("harness: the note button is on the details card", sorted(found))
        self.note_data = found[label].callback_data
        datas = [str(getattr(b, "callback_data", "") or "") for b in found.values()]
        self.tags = [d for d in datas if d.startswith("rb:dt:")]                       # refine this same home
        self.others = [d for d in datas if d.startswith("rb:") and d.split(":")[1] not in ("dm", "dt")]  # dn / dx
        self.r = Renter(sess, RENTER_TG)
        before = len(self.r.sent)
        asked = [e for e in self.r.tap(self.note_data) if e.get("text")]
        assert asked and len(self.r.sent) > before, "harness: the bot asks for the note"
        self.ask = self.r.sent[-1]

    def notes(self, rw):
        return _notes(rw, self.s.rid)


def _saved_text():
    from renter import renter_text
    return renter_text.get("debrief_note_saved", "vi")


# ---- guards (green today, must stay green) -------------------------------------------------------------------------

def test_2_guard_plain_text_after_the_tap_is_the_note(app, rw):
    w = Waiting(app, rw)
    out = w.r.say(NOTE)
    assert w.notes(rw) == [NOTE], w.notes(rw)
    assert any(e.get("text") == _saved_text() for e in out), "the bot confirms the note"


def test_2_guard_reply_to_the_note_question_is_the_note(app, rw):
    w = Waiting(app, rw)
    w.r.say(NOTE, reply_to=w.ask)
    assert w.notes(rw) == [NOTE], w.notes(rw)


def test_2_guard_after_ten_minutes_it_is_not_a_note(app, rw, monkeypatch):
    from db import vntime
    w = Waiting(app, rw)
    real = vntime.now
    monkeypatch.setattr(vntime, "now", lambda *a, **k: real(*a, **k) + dt.timedelta(minutes=11))
    out = w.r.say(NOTE)
    assert w.notes(rw) == [], w.notes(rw)
    assert [e for e in out if e.get("text")], "the message still gets the normal answer"


def test_2_guard_nine_minutes_is_still_the_note(app, rw, monkeypatch):
    from db import vntime
    w = Waiting(app, rw)
    real = vntime.now
    monkeypatch.setattr(vntime, "now", lambda *a, **k: real(*a, **k) + dt.timedelta(minutes=9))
    w.r.say(NOTE)
    assert w.notes(rw) == [NOTE], w.notes(rw)


def test_2_guard_only_one_message_is_taken(app, rw):
    w = Waiting(app, rw)
    w.r.say(NOTE)
    w.r.say("Thêm một câu nữa")
    assert w.notes(rw) == [NOTE], w.notes(rw)


def test_2_guard_cancel_ends_the_wait(app, rw):
    w = Waiting(app, rw)
    w.r.command("cancel")
    w.r.say(NOTE)
    assert w.notes(rw) == [], w.notes(rw)


def test_2f_guard_second_tap_on_the_note_button_keeps_waiting(app, rw):
    """Counterpart of 2c: tapping the note button itself again is not 'another action'."""
    w = Waiting(app, rw)
    w.r.tap(w.note_data)
    w.r.say(NOTE)
    assert w.notes(rw) == [NOTE], w.notes(rw)


def test_2j_guard_tag_tap_on_the_same_home_keeps_waiting(app, rw):
    """A tag (ồn, sáng...) refines the same home's answer: the bot asked nothing new, the note still belongs here."""
    w = Waiting(app, rw)
    assert w.tags, "harness: the verdict screen has tag buttons"
    w.r.tap(w.tags[0])
    w.r.say(NOTE)
    assert w.notes(rw) == [NOTE], w.notes(rw)


# ---- new rules (red today) -----------------------------------------------------------------------------------------

def test_2a_reply_to_another_message_is_not_a_note(app, rw):
    """The renter quotes an older bot message: they are answering that, not writing the note."""
    w = Waiting(app, rw)
    out = w.r.say(NOTE, reply_to=w.r.screen)
    assert w.notes(rw) == [], ("a reply to another bot message became the note", w.notes(rw))
    assert [e for e in out if e.get("text")] and all(e.get("text") != _saved_text() for e in out), \
        "the message goes the normal way instead"


def test_2b_reply_elsewhere_ends_the_wait(app, rw):
    w = Waiting(app, rw)
    w.r.say("Căn kia thì sao?", reply_to=w.r.screen)
    w.r.say(NOTE)
    assert w.notes(rw) == [], ("the wait outlived a message that answered something else", w.notes(rw))


def test_2c_another_button_ends_the_wait(app, rw):
    """After the tap the renter presses Next home / Finish: the bot's last question is no longer this note."""
    w = Waiting(app, rw)
    assert w.others, "harness: the verdict screen has another bot button"
    w.r.tap(w.others[0])
    w.r.say(NOTE)
    assert w.notes(rw) == [], (f"text after tapping {w.others[0]!r} became the note", w.notes(rw))


def test_2d_my_command_ends_the_wait(app, rw):
    w = Waiting(app, rw)
    w.r.command("my")
    w.r.say(NOTE)
    assert w.notes(rw) == [], ("text after /my became the note", w.notes(rw))


def test_2e_start_command_ends_the_wait(app, rw):
    w = Waiting(app, rw)
    w.r.command("start")
    w.r.say(NOTE)
    assert w.notes(rw) == [], ("text after /start became the note", w.notes(rw))


def test_2g_phone_number_never_reaches_the_note(app, rw):
    w = Waiting(app, rw)
    w.r.say("Chủ nhà dễ chịu, gọi 0905 123 456 nhé")
    notes = w.notes(rw)
    assert len(notes) == 1 and "123 456" not in notes[0] and "0905" not in notes[0], notes
    assert "Chủ nhà dễ chịu" in notes[0], notes


def test_2h_phone_only_is_not_a_note(app, rw):
    w = Waiting(app, rw)
    w.r.say("0905123456")
    assert w.notes(rw) == [], w.notes(rw)


def test_2i_shared_record_strips_phones_for_the_web_too(app, rw):
    """bot = web: the phone rule lives in renter_debrief.record, which the web note endpoint also calls."""
    from renter import renter_debrief
    from db import vntime
    w = Waiting(app, rw)
    parts = w.note_data.split(":")                     # rb:dm:<request tail>:<home>
    rid, home = "rr:" + parts[2], parts[3]
    saved = renter_debrief.answer(RENTER_TG, rid, home)
    assert saved, ("harness: the note button names this renter's home", w.note_data)
    _body, status = renter_debrief.record(RENTER_TG, rid, home, saved["verdict"], tags=saved["tags"],
                                          reason=saved["reason"], note="Ok, số chủ nhà +84 905 123 456",
                                          now=vntime.now().timestamp())
    notes = w.notes(rw)
    assert status == 200 and len(notes) == 1 and "905" not in notes[0], (status, notes)
