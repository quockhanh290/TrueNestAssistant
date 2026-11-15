"""B8 spec 1 + Khanh Q2: when the renter is asked to rate the broker of a viewing.

Asked once per viewing (viewing_id), only after the viewing closed with how in done / auto / partial, at least one home
really seen, not rated yet, at most 7 days after the viewing, profile not deleted. Bot Xong keeps the S9ONE thanks +
summary and then sends ONE new star message (Khanh Q6, gate-1 11/11); a viewing that closes by itself sends ONE separate
question (notice:review_ask) and never a reminder. Cancelled viewings and viewings where every home was "Không xem được"
are never asked.
"""
import contextlib

import pytest

from b8_harness import (  # noqa: F401
    DAY, HOUR, L, LATE, RENTER_TG, all_callbacks, app, assert_asked_once, assert_never_asked, auto_closed, booked_one,
    booked_two, bot_done, closed_how, due, is_review_ask, liked_one, prod, review_due, rw, Session, ticks, web_done)


# ---- bot Xong (how=done): thanks + summary as S9ONE, then ONE new star message (Q6) -----------------------------------

def test_bot_done_keeps_thanks_then_sends_one_review_question(app, rw):
    sess, _ = bot_done(app, rw)          # the Q6 order is asserted inside bot_done
    assert closed_how(rw, sess.s.viewing_id) == "done"
    assert is_review_ask(sess.screen), f"the new message asks 1-5 stars; buttons {sorted(sess.buttons())}"
    assert any("bỏ qua" in label.lower() for label in sess.buttons()), "the question can be skipped"
    for data in all_callbacks(sess.screen):
        assert len(data.encode()) <= 64, ("Telegram callback limit", data)


def test_bot_done_never_sends_a_second_question_or_a_reminder(app, rw):
    sess, t0 = bot_done(app, rw)
    calls = ticks(sess, (t0 + 10, t0 + LATE, t0 + HOUR * 3, t0 + DAY, t0 + DAY * 3, t0 + DAY * 6))
    assert_never_asked(calls, why="(asked in place on Xong; Khanh Q2: no reminder)")


def test_due_is_true_right_after_bot_done(app, rw):
    sess, _ = bot_done(app, rw)
    assert due(rw, sess.s.viewing_id) is True


# ---- web Xong (how=done): the page carries the question --------------------------------------------------------------

def test_web_done_lists_the_viewing_in_review_due(app, rw):
    s = web_done(app, rw)
    found = review_due(app, s.rid)
    assert [r.get("viewing") for r in found] == [s.viewing_id], found
    assert found[0].get("broker_name"), "the step names the broker"
    assert due(rw, s.viewing_id) is True


def test_web_done_sends_no_bot_question(app, rw):
    s = web_done(app, rw)
    sess = Session(app, rw, s)
    t = rw.clock.t
    assert_never_asked(ticks(sess, (t + 10, t + LATE, t + DAY, t + DAY * 3)), why="(web Xong asks on the page)")


def test_review_due_is_empty_before_the_viewing_closes(app, rw):
    sess, _ = liked_one(app, rw)
    assert review_due(app, sess.s.rid) == [], "not closed yet: nothing to rate"
    assert due(rw, sess.s.viewing_id) is False


# ---- closed without the renter's tap: ONE separate question ----------------------------------------------------------

def test_auto_close_sends_exactly_one_question_over_three_days(app, rw):
    _, calls = auto_closed(app, rw)
    assert_asked_once(calls, "(how=auto, Khanh Q2: one message, never again)")


def test_auto_close_question_is_one_notice_row(app, rw):
    sess, _ = auto_closed(app, rw)
    rows = rw.notices(sess.s.rid, "notice:review_ask")
    assert len(rows) == 1, f"one notice:review_ask per viewing, got {len(rows)}"


def test_ticking_again_at_the_same_instant_sends_nothing_more(app, rw):
    sess, t0 = liked_one(app, rw)
    first = ticks(sess, (t0 + LATE, t0 + LATE + 30))
    again = ticks(sess, (t0 + LATE + 30, t0 + LATE + 30, t0 + LATE + 31))
    assert_asked_once(first + again, "(two ticks in a row)")


def test_partial_close_with_one_home_seen_asks_once(app, rw):
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    t0 = rw.clock.t
    sess.press("Ưng")                                   # first home seen, the second never answered
    calls = ticks(sess, (t0 + LATE, t0 + HOUR, t0 + 2 * HOUR + LATE, t0 + 3 * HOUR, t0 + DAY, t0 + 3 * DAY))
    assert closed_how(rw, s.viewing_id) == "partial", "harness: two hours later the viewing closes as partial"
    assert_asked_once(calls, "(how=partial with one home seen)")


def test_partial_close_where_nothing_was_seen_never_asks(app, rw):
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    t0 = rw.clock.t
    sess.press("Không xem được")
    sess.press("Mình bận")                              # first home not seen, the second never answered
    calls = ticks(sess, (t0 + LATE, t0 + 2 * HOUR + LATE, t0 + DAY, t0 + 3 * DAY))
    assert closed_how(rw, s.viewing_id) == "partial", "harness: the viewing closes as partial"
    assert_never_asked(calls, sess.screen, "(no home seen = the renter never met the broker)")
    assert due(rw, s.viewing_id) is False


def test_every_home_not_viewed_never_asks(app, rw):
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    t0 = rw.clock.t
    sess.press("Không xem được")
    sess.press("Tới nơi căn đã cho thuê")
    assert closed_how(rw, s.viewing_id) == "reason"
    calls = ticks(sess, (t0 + 5, t0 + LATE, t0 + DAY, t0 + 3 * DAY))
    assert_never_asked(calls, sess.screen, "(how=reason)")
    assert due(rw, s.viewing_id) is False
    assert review_due(app, s.rid) == []


# ---- cancelled viewings ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("who", ["renter", "broker"])
def test_cancelled_viewing_is_never_asked(app, rw, who):
    s = booked_one(app, rw)
    rw.bind()
    with contextlib.closing(prod("db.core").connect(rw.path)) as conn:
        conn.execute("UPDATE renter_contact_intents SET status='cancelled', cancelled_by=? WHERE viewing_id=?",
                     (who, s.viewing_id))
        conn.commit()
    sess = Session(app, rw, s)
    t = rw.intent(s.rid, L)["slot_at"]
    calls = ticks(sess, (t + HOUR, t + HOUR + LATE, t + 3 * HOUR, t + DAY, t + 3 * DAY))
    assert_never_asked(calls, why=f"(cancelled by the {who})")
    assert due(rw, s.viewing_id) is False


# ---- due(): the five conditions ------------------------------------------------------------------------------------------

def test_due_stops_after_seven_days_from_the_viewing(app, rw):
    s = web_done(app, rw)
    slot = rw.intent(s.rid, L)["slot_at"]
    assert due(rw, s.viewing_id, slot + 6 * DAY) is True
    assert due(rw, s.viewing_id, slot + 8 * DAY) is False, "spec 1.4: more than 7 days after the viewing"


def test_due_is_false_once_the_profile_is_deleted(app, rw):
    s = web_done(app, rw)
    _, status = prod("renter.renter_profile").delete(RENTER_TG)
    assert status == 200
    assert due(rw, s.viewing_id) is False, "spec 1.5: no question after the profile is deleted"


def test_due_is_false_for_an_unknown_viewing(app, rw):
    web_done(app, rw)
    assert due(rw, "vw:000000000000") is False
