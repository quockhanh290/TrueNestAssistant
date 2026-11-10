"""S9B spec 9: no double ask with the DEAL30 deal_check. A "progress question" about one home is T1, T4, T5 or the
DEAL30 deal_check (renter_notify.queue_deal_check, sent by feat_renter_outbox as notice:deal_check). The same home gets
at most ONE progress question per Vietnam calendar day; the question that would be second waits (spec 9.2).
Owner Q1 08/11: a waiting deal_check is DROPPED when the home's latest progress is final (deposited or dropped),
otherwise it is still sent (next day); a deal_check answer appends a progress row, so T4/T5 follow it.
ACCEPTANCE FILE: do not edit (R21)."""
import pytest

from s9b_harness import (  # noqa: F401
    DONE, DAY, HOUR, W_CLOSE_NO, W_DEPOSIT, W_DROP, W_NEGOTIATE, W_THIS_WEEK, W_UNSURE, app, broker_reports, chain,
    closed_at, deal_check_calls, on_screen, press_words, rw, set_quiet, start_one, states, t1, t4_calls,
    t5_calls, tick_at, vn_date, vn_ts)


def _sweep(sess, start, end, step):
    out, t = [], start
    while t <= end:
        out += tick_at(sess, t)
        t += step
    return out


def test_deal_check_waits_when_t1_was_asked_the_same_day(app, rw):
    sess = start_one(app, rw)
    chain(sess, W_NEGOTIATE, W_UNSURE)                    # T1 asked and answered Wed 4/11 about 10:00
    sess.at(vn_ts(1, 10, 30))
    broker_reports(rw, sess.s, sess.lid)                  # the broker reports the home closed the same morning
    assert len(rw.notices(sess.s.rid, kind="notice:deal_check")) == 1, "DEAL30 still queues its question"
    same_day = _sweep(sess, vn_ts(1, 13, 30), vn_ts(1, 21, 30), step=HOUR)
    assert not deal_check_calls(same_day), "T1 already asked about this home today"
    later = _sweep(sess, vn_ts(2, 7, 5), vn_ts(3, 21), step=2 * HOUR)
    assert len(deal_check_calls(later)) == 1, "Q1: not final (negotiating) -> still sent, once, the next day"


def test_t4_waits_when_the_deal_check_went_the_same_day(app, rw):
    sess = start_one(app, rw)
    chain(sess, W_NEGOTIATE, W_UNSURE)
    c = closed_at(rw, sess.s.viewing_id)
    sess.at(vn_ts(2, 7, 30))
    broker_reports(rw, sess.s, sess.lid)
    first = tick_at(sess, vn_ts(2, 8))
    assert len(deal_check_calls(first)) == 1, "the deal_check goes at 08:00 Thu 5/11 (3 h gap and quiet hours ok)"
    assert vn_date(c + DAY) == vn_date(vn_ts(2, 8)), "harness: T4 +24 h falls on the same Vietnam day"
    same_day = _sweep(sess, c + DAY + 60, vn_ts(2, 23, 30), step=HOUR)
    assert not t4_calls(same_day), "the deal_check already asked about this home today"


def test_t5_goes_on_its_day_when_the_deal_check_is_dropped_for_deposited(app, rw):
    """Spec 9.3b, DEPOSITED branch only: a deal_check that comes due on the move-in day of a deposited home is dropped
    (not sent, not counted as 'asked today') and T5 goes out that day. T5 also exists for NEGOTIATING homes (spec 8);
    there the deal_check is NOT dropped and the same-day clash is covered by
    test_t5_waits_when_the_deal_check_went_the_same_day below (gate 10/11)."""
    sess = start_one(app, rw)
    chain(sess, W_DEPOSIT, W_THIS_WEEK, W_CLOSE_NO)        # T5 due Sun 8/11 09:00 VN
    sess.at(vn_ts(5, 7, 1))                               # Sun 8/11 = move-in day (vn_ts(8) would be Wed 11/11)
    broker_reports(rw, sess.s, sess.lid)
    day = _sweep(sess, vn_ts(5, 7, 10), vn_ts(5, 23, 30), step=HOUR)
    assert deal_check_calls(day) == [], "deal_check dropped: latest progress deposited (spec 9.3b)"
    assert len(t5_calls(day)) == 1, "T5 still asked on the move-in day"


def test_the_deal_check_answer_is_kept_and_s9b_rows_are_untouched(app, rw):
    """Both records stay: DEAL30 keeps renter_deal_checks, S9B never rewrites its rows (spec 3 and 9.3)."""
    sess = start_one(app, rw)
    chain(sess, W_NEGOTIATE, W_UNSURE)
    before = [dict(r) for r in states(rw, sess.s.rid)]
    sess.at(vn_ts(2, 9))
    broker_reports(rw, sess.s, sess.lid)
    got = deal_check_calls(tick_at(sess, vn_ts(2, 9, 5)))
    assert len(got) == 1
    data = [b.callback_data for row in got[0]["kw"]["reply_markup"].inline_keyboard for b in row
            if (b.callback_data or "").startswith("rb:dc:") and ":d:" in b.callback_data][0]
    sess.tapper.tap(data)
    assert rw.q("SELECT answer FROM renter_deal_checks WHERE request_id=?", sess.s.rid)[0]["answer"] == "deposited"
    after = [dict(r) for r in states(rw, sess.s.rid)]
    assert after[:len(before)] == before, "older S9B rows are never changed"
    assert len(before) == 2
    new = after[len(before):]
    assert [(r["kind"], r["value"], r["source"]) for r in new] == [("progress", "deposited", "deal_check")],         "Q1: the deal_check answer appends one progress row"


# ---- owner Q1 08/11 ------------------------------------------------------------------------------------------------

def test_deal_check_is_dropped_when_t1_said_deposited(app, rw):
    sess = start_one(app, rw)
    chain(sess, W_DEPOSIT, W_UNSURE, W_CLOSE_NO)          # final for deal_check: Đã đặt cọc/ký
    sess.at(vn_ts(1, 10, 30))
    broker_reports(rw, sess.s, sess.lid)
    assert len(rw.notices(sess.s.rid, kind="notice:deal_check")) == 1, "DEAL30 still queues it"
    sent = _sweep(sess, vn_ts(1, 13, 30), vn_ts(4, 21), step=3 * HOUR)
    assert not deal_check_calls(sent), "Q1: the latest state is final -> the deal_check is dropped"


def test_deal_check_is_dropped_when_t4_said_dropped(app, rw):
    sess = start_one(app, rw)
    chain(sess, W_NEGOTIATE, W_UNSURE)
    c = closed_at(rw, sess.s.viewing_id)
    t4 = t4_calls(tick_at(sess, c + DAY + 60))
    assert len(t4) == 1
    on_screen(sess, t4[0])
    press_words(sess, *W_DROP)                            # Bỏ căn này, Thu 5/11 about 10:00
    sess.at(rw.clock.t + 600)
    broker_reports(rw, sess.s, sess.lid)
    assert not deal_check_calls(_sweep(sess, rw.clock.t + HOUR, vn_ts(5, 21), step=3 * HOUR))


def test_a_deal_check_not_renting_answer_stops_t4(app, rw):
    """Q1: the answer is a state row (not_renting -> dropped), so the T4 reminders follow it."""
    sess = start_one(app, rw)
    chain(sess, W_NEGOTIATE, W_UNSURE)                    # closed Wed 4/11 about 10:00; T4 due Thu 10:00, Sat 10:00
    sess.at(vn_ts(1, 16))
    broker_reports(rw, sess.s, sess.lid)
    assert not deal_check_calls(tick_at(sess, vn_ts(1, 16, 5))), "T1 was asked today (rule 9)"
    got = deal_check_calls(tick_at(sess, vn_ts(2, 7, 5)))
    assert len(got) == 1, "not final (negotiating): sent the next morning"
    data = [b.callback_data for row in got[0]["kw"]["reply_markup"].inline_keyboard for b in row
            if (b.callback_data or "").startswith("rb:dc:") and ":x:" in b.callback_data][0]
    sess.tapper.tap(data)
    last = states(rw, sess.s.rid)[-1]
    assert (last["kind"], last["value"], last["source"]) == ("progress", "dropped", "deal_check"), last
    c = closed_at(rw, sess.s.viewing_id)
    assert not t4_calls(_sweep(sess, c + DAY + 60, c + 4 * DAY, step=6 * HOUR)), "dropped -> no T4"


# ---- gate 10/11: the third direction (deal_check -> T5) for a NEGOTIATING home ------------------------------------------

def test_t5_waits_when_the_deal_check_went_the_same_day(app, rw):
    """Spec 8 + 9.1 + 9.3b: T5 exists for negotiating homes and their deal_check is NOT dropped, so both can fall on the
    move-in day. The deal_check went first: T5 waits for the next Vietnam day."""
    sess = start_one(app, rw)
    chain(sess, W_NEGOTIATE, W_THIS_WEEK)                 # Wed 4/11: negotiating, move-in Sun 8/11, no T3
    _sweep(sess, vn_ts(1, 12), vn_ts(4, 21), step=3 * HOUR)   # T4 +24 h and +3 days go on their own days
    sess.at(vn_ts(5, 7, 1))
    broker_reports(rw, sess.s, sess.lid)
    first = tick_at(sess, vn_ts(5, 7, 10))
    assert len(deal_check_calls(first)) == 1, "the deal_check goes Sun 07:10 (not final: negotiating)"
    same_day = _sweep(sess, vn_ts(5, 7, 40), vn_ts(5, 23, 30), step=HOUR)
    assert not t5_calls(same_day), "one progress question per home per day: T5 waits"
    nxt = _sweep(sess, vn_ts(6, 7, 5), vn_ts(6, 23), step=HOUR)
    assert len(t5_calls(nxt, sess.title)) == 1, "T5 goes the next day, once"


def test_deal_check_waits_when_t1_was_skipped_with_done_the_same_day(app, rw):
    """Spec 9.1: 'asked today' includes the T1 that appeared when the renter pressed Co the chot, even when T1 was left
    unanswered with [Xong] (no t1 row; Q4). A same-day deal_check waits for the next day."""
    sess = start_one(app, rw)
    t1(sess)
    sess.press(DONE)                                      # Wed 4/11 about 10:00, no progress row
    assert not states(rw, sess.s.rid), "control: skipping T1 writes no row"
    sess.at(vn_ts(1, 10, 30))
    broker_reports(rw, sess.s, sess.lid)
    same_day = _sweep(sess, vn_ts(1, 13, 30), vn_ts(1, 21, 30), step=HOUR)
    assert not deal_check_calls(same_day), "T1 appeared today (Co the chot pressed today)"
    later = _sweep(sess, vn_ts(2, 7, 5), vn_ts(2, 21), step=2 * HOUR)
    assert len(deal_check_calls(later)) == 1, "sent the next day, once"


# ---- gate 10/11, S9BFIX-1: two progress questions about one home due in the SAME outbox batch ---------------------------

def _progress_questions(calls):
    return len(deal_check_calls(calls)) + len(t4_calls(calls)) + len(t5_calls(calls))


@pytest.mark.xfail(strict=True, reason="S9BFIX-1: outbox_batch lets two progress questions of one home out in one batch")
def test_deal_check_and_t4_due_in_one_batch_send_only_one(app, rw):
    """Spec 9.1/9.2/14: asked_today only sees sent_at, so two questions claimed in the same batch both went (gate probe
    10/11: deal_check=1, t4=1). Only one may go; the other waits for the next Vietnam day."""
    sess = start_one(app, rw)
    chain(sess, W_NEGOTIATE, W_UNSURE)
    c = closed_at(rw, sess.s.viewing_id)
    sess.at(c + DAY - 60)
    broker_reports(rw, sess.s, sess.lid)                  # queued 1 minute before T4 +24 h; no tick in between
    batch = tick_at(sess, c + DAY + 60)
    assert _progress_questions(batch) == 1, (
        f"one home, one batch: deal_check={len(deal_check_calls(batch))} t4={len(t4_calls(batch))}")
    rest = _sweep(sess, c + DAY + HOUR, vn_ts(2, 23, 30), step=HOUR)
    assert _progress_questions(rest) == 0, "nothing more about this home the same day"
    nxt = _sweep(sess, vn_ts(3, 7, 5), vn_ts(3, 21), step=2 * HOUR)
    sent = batch + nxt
    assert len(deal_check_calls(sent)) == 1 and len(t4_calls(sent)) == 1, "the other one goes the next day"


@pytest.mark.xfail(strict=True, reason="S9BFIX-1: outbox_batch lets two progress questions of one home out in one batch")
def test_t4_and_t5_held_to_a_late_quiet_end_send_only_one(app, rw):
    """Quiet hours end 13:00: T4 +3 days (Sun ~12:00) and T5 (Sun 09:00) both wait to Sun 13:00 and meet in one batch.
    Only one may go; the other goes the next day."""
    sess = start_one(app, rw)
    chain(sess, W_NEGOTIATE, W_THIS_WEEK, done=False)     # Wed 4/11: negotiating, move-in Sun 8/11; viewing still open
    set_quiet("22:00", "13:00")                           # after the debrief ask (10:00) went out
    tick_at(sess, vn_ts(2, 12))                           # first tick Thu 12:00 closes the viewing (2-minute rule)
    c = closed_at(rw, sess.s.viewing_id)
    assert vn_date(c + 3 * DAY) == vn_date(vn_ts(5, 12)) and c + 3 * DAY < vn_ts(5, 13), \
        "harness: T4 +3 days falls on the move-in day, before the quiet end"
    _sweep(sess, vn_ts(2, 13), vn_ts(5, 12, 55), step=HOUR)
    batch = tick_at(sess, vn_ts(5, 13, 5))
    assert _progress_questions(batch) == 1, (
        f"one home, one batch: t4={len(t4_calls(batch))} t5={len(t5_calls(batch))}")
    nxt = _sweep(sess, vn_ts(6, 13, 5), vn_ts(6, 21), step=2 * HOUR)
    sent = batch + nxt
    assert len(t5_calls(sent)) == 1 and _progress_questions(sent) == 2, "the other one goes the next day"
