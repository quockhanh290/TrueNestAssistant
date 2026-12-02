"""RUIFIX8 item 6 - the bot's "Gõ thêm ghi chú" button after a verdict really lets the renter add a note.
Today it opens /v2/debrief, which lands on the NEXT home (or the summary): there is no way to note the home just
answered. Default (spec): the button is a bot callback; the bot asks for the note; the renter's next text message is
saved as the note of that home (renter_debrief, the shared function the web uses) and the bot confirms.
Meaning only (G10)."""
import asyncio
import types

import rf8_harness  # noqa: F401
from rui6_harness import RENTER_TG, L, booked_two  # noqa: F401
from rui6_harness import app, rw  # noqa: F401
from s9one_harness import Session
from cb_harness import FakeBot, FakeChat, FakeMessage, FakeQuery, FakeUpdate, FakeUser

NOTE = "Tầng cao gió mạnh, thang máy chậm"


class Renter:
    """One renter whose context (user_data) lives across updates, as in python-telegram-bot."""

    def __init__(self, sess, uid=RENTER_TG):
        self.sess, self.uid = sess, uid
        self.out = sess.tapper.out
        self.ctx = types.SimpleNamespace(bot=FakeBot(sess.tapper), user_data={}, chat_data={}, application=None, args=[])

    def tap(self, data):
        from renter import feat_renter
        self.sess.rw.bind()
        user, chat = FakeUser(self.uid, "vi"), FakeChat(self.uid)
        msg = FakeMessage(self.sess.tapper, chat, user, text="old")
        start = len(self.out)
        asyncio.run(feat_renter.on_callback(FakeUpdate(user, chat, query=FakeQuery(self.sess.tapper, data, user, msg)),
                                            self.ctx))
        return self.out[start:]

    def say(self, text):
        from renter import feat_renter
        self.sess.rw.bind()
        user, chat = FakeUser(self.uid, "vi"), FakeChat(self.uid)
        start = len(self.out)
        asyncio.run(feat_renter.on_text(FakeUpdate(user, chat, message=FakeMessage(self.sess.tapper, chat, user,
                                                                                    text=text)), self.ctx))
        return self.out[start:]


    def cancel(self):
        from renter import feat_renter
        self.sess.rw.bind()
        user, chat = FakeUser(self.uid, "vi"), FakeChat(self.uid)
        start = len(self.out)
        asyncio.run(feat_renter.on_cancel(FakeUpdate(user, chat, message=FakeMessage(self.sess.tapper, chat, user,
                                                                                      text="/cancel")), self.ctx))
        return self.out[start:]


def _notes(rw, rid):
    return [r["note"] for r in rw.q("SELECT note FROM renter_debrief WHERE request_id=? AND note IS NOT NULL", rid)]


def _after_verdict(app, rw):
    from renter import renter_text
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    sess.press(renter_text.get("debrief_verdict_liked", "vi"))
    # 5d2c959b (25/11, UX bot khach dot 2): a verdict now shows one "Thêm chi tiết" button (rb:do); the note button
    # "Gõ thêm ghi chú" (rb:dm) moved to the optional-details screen behind it. Same note flow, one tap deeper.
    sess.press(renter_text.get("debrief_add_details", "vi"))
    label = renter_text.get("debrief_note", "vi")
    assert label in sess.buttons(), ("harness: the note button follows a verdict", sorted(sess.buttons()))
    return s, sess, sess.buttons()[label]


def test_6_note_button_then_text_saves_the_note_of_that_home(app, rw):
    s, sess, button = _after_verdict(app, rw)
    data = getattr(button, "callback_data", None)
    assert data, ("the note button only opens the web page, which shows the next home, not this one's note",
                  getattr(getattr(button, "web_app", None), "url", None))
    r = Renter(sess)
    asked = [e for e in r.tap(data) if e.get("text")]
    assert asked, "the bot asks for the note"
    replies = [e for e in r.say(NOTE) if e.get("text")]
    assert _notes(rw, s.rid) == [NOTE], _notes(rw, s.rid)
    assert replies, "the bot confirms the note"


def test_6_guard_text_without_the_button_is_not_a_note(app, rw):
    s, sess, _button = _after_verdict(app, rw)
    Renter(sess).say(NOTE)
    assert _notes(rw, s.rid) == [], "a plain message became a debrief note"


def test_6_cancel_clears_the_waiting_note(app, rw):
    """gate 1 (11/11): after /cancel the next text is not a note."""
    s, sess, button = _after_verdict(app, rw)
    r = Renter(sess)
    r.tap(button.callback_data)
    r.cancel()
    r.say(NOTE)
    assert _notes(rw, s.rid) == [], "/cancel did not end the note wait"
