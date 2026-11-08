"""S9B spec 7-8: T4 reminders at +24 h and +3 days after the viewing CLOSED, only for homes still negotiating or
thinking, stopping after +3 days or at a final answer; T5 on the move-in date, also when the request is closed, inside
the quiet hours of db/settings (RENTER_QUIET_START / RENTER_QUIET_END). Owner Đ5 Đ6 (07/11), texts 08/11.
One fixed clock (rw.clock): the viewing is Wed 4/11/2026 09:00 VN, the debrief ask 10:00. ACCEPTANCE FILE (R21)."""
from s9b_harness import (  # noqa: F401
    DAY, DONE, HOUR, NEXT, W_CLOSE_NO, W_CLOSE_YES, W_DEPOSIT, W_DROP, W_FELL, W_MOVED, W_NEGOTIATE, W_NEXT_WEEK,
    W_NOT_YET, W_THINK, W_THIS_WEEK, W_UNSURE, app, chain, closed_at, data_of, find, listings, on_screen,
    press_words, rw, set_quiet, stale_text, start_one, start_two, states, t1, t4_calls, t5_calls, tick_at, title_of,
    vn_ts)


def _sweep(sess, start, end, step=HOUR):
    """Tick every `step` seconds from start to end; all renter messages sent."""
    out, t = [], start
    while t <= end:
        out += tick_at(sess, t)
        t += step
    return out


# ---- T4 --------------------------------------------------------------------------------------------------------------

def test_negotiating_gets_t4_at_24h_and_3_days_after_the_close_and_then_never(app, rw):
    sess = start_one(app, rw)
    chain(sess, W_NEGOTIATE, W_UNSURE)
    c = closed_at(rw, sess.s.viewing_id)
    assert not t4_calls(_sweep(sess, c + 60, c + DAY - 600)), "nothing before +24 h"
    first = t4_calls(tick_at(sess, c + DAY + 60), sess.title)
    assert len(first) == 1, "one T4 at +24 h"
    btns = on_screen(sess, first[0]).buttons()
    assert find(btns, *W_DEPOSIT) and find(btns, *W_NEGOTIATE) and find(btns, *W_DROP), sorted(btns)
    assert not find(btns, *W_THINK), "T4 offers Bỏ căn này, not Chưa, còn nghĩ"
    assert "tin" in (first[0]["text"] or "").lower()
    assert not t4_calls(_sweep(sess, c + DAY + 2 * HOUR, c + 3 * DAY - 600, step=6 * HOUR))
    assert len(t4_calls(tick_at(sess, c + 3 * DAY + 60), sess.title)) == 1, "one T4 at +3 days"
    assert not t4_calls(_sweep(sess, c + 3 * DAY + HOUR, c + 9 * DAY, step=6 * HOUR)), "never after +3 days"
    assert len(rw.notices(sess.s.rid, kind="notice:followup_remind")) == 2


def test_thinking_also_gets_t4(app, rw):
    sess = start_one(app, rw)
    chain(sess, W_THINK)
    c = closed_at(rw, sess.s.viewing_id)
    assert len(t4_calls(tick_at(sess, c + DAY + 60), sess.title)) == 1


def test_t4_counts_from_the_close_not_from_the_answer(app, rw):
    """Two homes, only the first answered: the viewing closes 2 hours after the last tap (S9ONE partial)."""
    sess = start_two(app, rw)
    title = title_of(app, sess.s.rid, 0)
    t1(sess)
    press_words(sess, *W_NEGOTIATE)
    press_words(sess, *W_UNSURE)
    t_a = rw.clock.t
    tick_at(sess, t_a + HOUR)
    tick_at(sess, t_a + 2 * HOUR + 60)
    c = closed_at(rw, sess.s.viewing_id)
    assert c >= t_a + 2 * HOUR
    assert not t4_calls(tick_at(sess, t_a + DAY + 120)), "24 h after the answer but not after the close"
    assert len(t4_calls(tick_at(sess, c + DAY + 60), title)) == 1


def test_deposit_and_liked_homes_get_no_t4(app, rw):
    sess = start_two(app, rw)
    t1(sess)
    press_words(sess, *W_DEPOSIT)
    press_words(sess, *W_UNSURE)
    press_words(sess, *W_CLOSE_NO)
    sess.press(NEXT)
    sess.press("Ưng")
    sess.press(DONE)
    c = closed_at(rw, sess.s.viewing_id)
    assert not t4_calls(_sweep(sess, c + 60, c + 4 * DAY, step=3 * HOUR))
    assert len(states(rw, sess.s.rid)) == 3, "the deposit home has its three rows"


def test_t4_dropped_stops_the_last_reminder(app, rw):
    sess = start_one(app, rw)
    chain(sess, W_NEGOTIATE, W_UNSURE)
    c = closed_at(rw, sess.s.viewing_id)
    first = t4_calls(tick_at(sess, c + DAY + 60), sess.title)
    assert len(first) == 1
    on_screen(sess, first[0])
    press_words(sess, *W_DROP)
    assert states(rw, sess.s.rid)[-1]["value"] == "dropped" and states(rw, sess.s.rid)[-1]["source"] == "t4"
    assert not t4_calls(_sweep(sess, c + DAY + HOUR, c + 5 * DAY, step=6 * HOUR)), "a final answer stops T4"


def test_t4_deposit_goes_on_to_move_in_and_t3_and_stops_t4(app, rw):
    sess = start_one(app, rw)
    chain(sess, W_THINK)
    c = closed_at(rw, sess.s.viewing_id)
    on_screen(sess, t4_calls(tick_at(sess, c + DAY + 60), sess.title)[0])
    press_words(sess, *W_DEPOSIT)
    assert find(sess.buttons(), *W_NEXT_WEEK), "T2 follows a T4 deposit"
    press_words(sess, *W_NEXT_WEEK)
    assert find(sess.buttons(), *W_CLOSE_YES), "T3 follows a deposit"
    press_words(sess, *W_CLOSE_NO)
    assert [(r["kind"], r["source"]) for r in states(rw, sess.s.rid)][-3:] == [
        ("progress", "t4"), ("move_in", "t2"), ("close", "t3")]
    assert not t4_calls(_sweep(sess, c + DAY + HOUR, c + 4 * DAY, step=6 * HOUR))


def test_an_old_t4_button_after_the_next_answer_is_stale(app, rw):
    sess = start_one(app, rw)
    chain(sess, W_NEGOTIATE, W_UNSURE)
    c = closed_at(rw, sess.s.viewing_id)
    on_screen(sess, t4_calls(tick_at(sess, c + DAY + 60), sess.title)[0])
    old_drop = data_of(sess, *W_DROP)
    second = t4_calls(tick_at(sess, c + 3 * DAY + 60), sess.title)
    on_screen(sess, second[0])
    press_words(sess, *W_NEGOTIATE)
    n = len(states(rw, sess.s.rid))
    sess.tapper.tap(old_drop)
    assert len(states(rw, sess.s.rid)) == n and states(rw, sess.s.rid)[-1]["value"] == "negotiating"
    assert sess.tapper.answers[-1]["text"] == stale_text()


def test_t4_waits_for_the_end_of_the_quiet_hours(app, rw):
    sess = start_one(app, rw)
    chain(sess, W_NEGOTIATE, W_UNSURE)
    c = closed_at(rw, sess.s.viewing_id)
    set_quiet("09:00", "13:00")                 # +24 h falls at about 10:00, inside the quiet hours
    assert not t4_calls(_sweep(sess, c + DAY + 60, vn_ts(2, 12, 55), step=30 * 60))
    assert len(t4_calls(tick_at(sess, vn_ts(2, 13, 5)), sess.title)) == 1


def test_t4_stops_when_the_request_is_closed(app, rw):
    sess = start_two(app, rw)
    t1(sess)
    press_words(sess, *W_NEGOTIATE)
    press_words(sess, *W_UNSURE)
    sess.press(NEXT)
    t1(sess)
    press_words(sess, *W_DEPOSIT)
    press_words(sess, *W_UNSURE)
    press_words(sess, *W_CLOSE_YES)           # the second home: "Yes, I'm done" closes the request (S12)
    sess.press(DONE)
    c = closed_at(rw, sess.s.viewing_id)
    assert not t4_calls(_sweep(sess, c + 60, c + 4 * DAY, step=3 * HOUR)), "a closed request gets no T4"
    assert len(states(rw, sess.s.rid)) == 5


# ---- T5 --------------------------------------------------------------------------------------------------------------

def test_t5_on_the_move_in_date_once(app, rw):
    sess = start_one(app, rw)
    chain(sess, W_DEPOSIT, W_THIS_WEEK, W_CLOSE_NO)        # Wed 4/11 -> Sun 8/11
    assert not t5_calls(_sweep(sess, vn_ts(1, 12), vn_ts(4, 21), step=3 * HOUR)), "nothing before Sun 8/11"
    assert not t5_calls(tick_at(sess, vn_ts(5, 6, 30))), "06:30 is inside the quiet hours"
    got = t5_calls(_sweep(sess, vn_ts(5, 7, 5), vn_ts(5, 12), step=30 * 60), sess.title)
    assert len(got) == 1, "one T5 on the morning of Sun 8/11"
    btns = on_screen(sess, got[0]).buttons()
    assert find(btns, *W_MOVED) and find(btns, *W_FELL) and find(btns, *W_NOT_YET), sorted(btns)
    assert "nhận nhà" in (got[0]["text"] or "").lower()
    assert not t5_calls(_sweep(sess, vn_ts(5, 13), vn_ts(9, 12), step=6 * HOUR)), "T5 is asked once"
    assert not rw.notices(sess.s.rid, kind="notice:followup_remind"), "a deposit home never gets T4"


def test_t5_comes_after_the_request_was_closed(app, rw):
    """Đ6: the move-in question is asked even when the request is closed."""
    sess = start_one(app, rw)
    chain(sess, W_DEPOSIT, W_NEXT_WEEK, W_CLOSE_YES)       # Sun 15/11; the request is closed now
    assert rw.q("SELECT status FROM renter_requests WHERE id=?", sess.s.rid)[0]["status"] == "closed"
    got = t5_calls(_sweep(sess, vn_ts(12, 7, 5), vn_ts(12, 12), step=30 * 60), sess.title)
    assert len(got) == 1, "T5 on Sun 15/11 for a closed request"
    on_screen(sess, got[0])
    yes = data_of(sess, *W_MOVED)
    press_words(sess, *W_MOVED)
    last = states(rw, sess.s.rid)[-1]
    assert (last["kind"], last["value"], last["source"]) == ("moved", "moved_in", "t5")
    n = len(states(rw, sess.s.rid))
    sess.tapper.tap(yes)
    assert len(states(rw, sess.s.rid)) == n, "pressing again writes nothing"


def test_t5_waits_for_a_late_quiet_end(app, rw):
    sess = start_one(app, rw)
    chain(sess, W_DEPOSIT, W_THIS_WEEK, W_CLOSE_NO)
    set_quiet("22:00", "13:00")
    assert not t5_calls(_sweep(sess, vn_ts(5, 7, 5), vn_ts(5, 12, 55), step=30 * 60))
    assert len(t5_calls(tick_at(sess, vn_ts(5, 13, 5)), sess.title)) == 1


def test_unsure_and_dropped_never_get_t5(app, rw):
    sess = start_two(app, rw)
    t1(sess)
    press_words(sess, *W_DEPOSIT)
    press_words(sess, *W_UNSURE)
    press_words(sess, *W_CLOSE_NO)
    sess.press(NEXT)
    t1(sess)
    press_words(sess, *W_NEGOTIATE)
    press_words(sess, *W_THIS_WEEK)
    sess.press(DONE)
    c = closed_at(rw, sess.s.viewing_id)
    title2 = title_of(app, sess.s.rid, 1)
    t4 = t4_calls(tick_at(sess, c + DAY + 60), title2)
    assert len(t4) == 1
    on_screen(sess, t4[0])
    press_words(sess, *W_DROP)                               # the this-week home is dropped before Sunday
    assert not t5_calls(_sweep(sess, c + DAY + HOUR, vn_ts(28, 12), step=12 * HOUR)), \
        "no date (unsure) and a dropped home never get T5"


# ---- owner answers 08/11 (popup Q3, Q4, Q6) ------------------------------------------------------------------------

def test_t5_goes_at_nine_not_earlier(app, rw):
    """Q3: T5 at 09:00 VN on the move-in date."""
    sess = start_one(app, rw)
    chain(sess, W_DEPOSIT, W_THIS_WEEK, W_CLOSE_NO)        # Sun 8/11
    assert not t5_calls(_sweep(sess, vn_ts(5, 7, 5), vn_ts(5, 8, 55), step=10 * 60)), "not before 09:00"
    assert len(t5_calls(tick_at(sess, vn_ts(5, 9, 5)), sess.title)) == 1


def test_skipping_t1_with_done_counts_as_thinking_and_gets_t4(app, rw):
    """Q4 (owner CHANGE 08/11): Có thể chốt + Xong without a T1 answer = còn nghĩ: T4 at +24 h and +3 days."""
    sess = start_one(app, rw)
    t1(sess)
    sess.press(DONE)
    c = closed_at(rw, sess.s.viewing_id)
    assert len(t4_calls(tick_at(sess, c + DAY + 60), sess.title)) == 1, "+24 h"
    assert len(t4_calls(tick_at(sess, c + 3 * DAY + 60), sess.title)) == 1, "+3 days"
    assert not t4_calls(_sweep(sess, c + 3 * DAY + HOUR, c + 6 * DAY, step=6 * HOUR))


def test_t5_not_yet_asks_once_more_after_three_days_then_never(app, rw):
    """Q6: T5 'Chưa' -> one more T5 three days later at 09:00, then silence."""
    sess = start_one(app, rw)
    chain(sess, W_DEPOSIT, W_THIS_WEEK, W_CLOSE_NO)        # Sun 8/11
    first = t5_calls(tick_at(sess, vn_ts(5, 9, 5)), sess.title)
    assert len(first) == 1
    on_screen(sess, first[0])
    old = data_of(sess, *W_MOVED)
    press_words(sess, *W_NOT_YET)
    assert states(rw, sess.s.rid)[-1]["value"] == "not_yet"
    assert not t5_calls(_sweep(sess, vn_ts(5, 12), vn_ts(8, 8, 55), step=3 * HOUR)), "nothing before Wed 11/11 09:00"
    second = t5_calls(_sweep(sess, vn_ts(8, 9, 5), vn_ts(8, 12), step=30 * 60), sess.title)
    assert len(second) == 1, "one more T5 three days after 'Chưa'"
    n = len(states(rw, sess.s.rid))
    sess.tapper.tap(old)
    assert len(states(rw, sess.s.rid)) == n, "the first T5 is an old message now"
    on_screen(sess, second[0])
    press_words(sess, *W_NOT_YET)
    assert not t5_calls(_sweep(sess, vn_ts(8, 13), vn_ts(16, 12), step=6 * HOUR)), "after the second T5: silence"
