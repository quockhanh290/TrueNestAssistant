"""B3 spec section 3: the bot path. [Gõ thêm ghi chú] (rb:dm) -> [Xóa ghi chú] (rb:dd) -> confirm (rb:dy) / keep (rb:dk).
Buttons are found by callback action (fixed by the spec), never by label or whole sentence. Red today: no rb:dd button."""
import b3_harness  # noqa: F401
from b3_harness import (NOTE, OTHER_TG, RENTER_TG, Renter, answered, buttons, cb, homes, notes, page_ok,
                        stale_answers, with_note)
from b3_harness import app, rw  # noqa: F401


def _actions(out):
    return {data.split(":")[1]: data for data in buttons(out) if data.startswith("rb:")}


def test_note_button_offers_delete_only_when_a_note_exists(app, rw):
    s, sess, r, tail, home = with_note(app, rw)
    out = r.tap(cb("dm", tail, home))
    acts = _actions(out)
    assert acts.get("dd") == cb("dd", tail, home), ("no delete button next to the note question", acts)
    assert any(NOTE in (e.get("text") or "") for e in out), "the renter should see which note would be deleted"
    # the second home has no note: its note question has no delete button
    other = [h["key"] for h in homes(page_ok(app, s.rid)) if h["key"] != home][0]
    from renter import renter_debrief
    from db import vntime
    renter_debrief.record(RENTER_TG, s.rid, other, "disliked", now=vntime.now().timestamp())
    assert "dd" not in _actions(r.tap(cb("dm", tail, other))), "a home without a note must not offer delete"


def test_delete_asks_first_and_deletes_nothing_yet(app, rw):
    s, sess, r, tail, home = with_note(app, rw)
    out = r.tap(cb("dd", tail, home))
    acts = _actions(out)
    assert acts.get("dy") == cb("dy", tail, home) and acts.get("dk") == cb("dk", tail, home), \
        ("the delete tap must ask with a yes and a keep button", acts)
    assert NOTE in notes(rw, s.rid).values(), "the first tap must not delete"
    assert not stale_answers(sess)


def test_confirm_deletes_the_note_in_the_db(app, rw):
    s, sess, r, tail, home = with_note(app, rw)
    before = answered(rw, s.rid)
    r.tap(cb("dd", tail, home))
    r.tap(cb("dy", tail, home))
    assert all(v is None for v in notes(rw, s.rid).values()), notes(rw, s.rid)
    assert answered(rw, s.rid) == before, "only the note goes"
    assert not stale_answers(sess)


def test_keep_does_not_delete(app, rw):
    s, sess, r, tail, home = with_note(app, rw)
    r.tap(cb("dd", tail, home))
    out = r.tap(cb("dk", tail, home))
    assert NOTE in notes(rw, s.rid).values()
    assert not stale_answers(sess), "keep is a real answer, not a stale button"
    assert out, "keep must tell the renter something (edit or reply)"


def test_confirm_again_after_delete_is_not_an_error(app, rw):
    s, sess, r, tail, home = with_note(app, rw)
    r.tap(cb("dd", tail, home))
    r.tap(cb("dy", tail, home))
    r.tap(cb("dy", tail, home))                              # a double tap or an old message
    assert all(v is None for v in notes(rw, s.rid).values())
    assert not stale_answers(sess)
    assert "dd" not in _actions(r.tap(cb("dm", tail, home))), "no delete button once the note is gone"


def test_another_renter_cannot_delete(app, rw):
    s, sess, r, tail, home = with_note(app, rw)
    other = Renter(sess, OTHER_TG)
    other.tap(cb("dd", tail, home))
    other.tap(cb("dy", tail, home))
    assert NOTE in notes(rw, s.rid).values(), "another renter wiped the note"
    assert stale_answers(sess), "another renter's tap is answered as stale"
    r.tap(cb("dy", tail, home))                              # the owner still can
    assert all(v is None for v in notes(rw, s.rid).values())


def test_restart_between_ask_and_confirm_still_deletes(app, rw):
    s, sess, r, tail, home = with_note(app, rw)
    r.tap(cb("dd", tail, home))
    fresh = Renter(sess, RENTER_TG)                          # new process: empty user_data
    fresh.tap(cb("dy", tail, home))
    assert all(v is None for v in notes(rw, s.rid).values())


def test_delete_ends_the_note_wait_and_a_later_text_is_not_a_note(app, rw):
    from renter import renter_debrief
    from db import vntime
    s, sess, r, tail, home = with_note(app, rw)
    r.tap(cb("dm", tail, home))                              # waiting for a note again
    r.tap(cb("dd", tail, home))
    assert renter_debrief.get_note_wait(RENTER_TG, vntime.now().timestamp()) is None, "the wait must end on delete"
    r.tap(cb("dy", tail, home))
    r.say("Bếp nhỏ")
    assert all(v is None for v in notes(rw, s.rid).values()), ("a text after delete became a note", notes(rw, s.rid))


def test_a_new_note_after_delete_is_saved(app, rw):
    s, sess, r, tail, home = with_note(app, rw)
    r.tap(cb("dd", tail, home))
    r.tap(cb("dy", tail, home))
    assert all(v is None for v in notes(rw, s.rid).values()), "harness: the note is deleted first"
    r.tap(cb("dm", tail, home))
    r.say("Bếp nhỏ")
    assert "Bếp nhỏ" in notes(rw, s.rid).values(), notes(rw, s.rid)
