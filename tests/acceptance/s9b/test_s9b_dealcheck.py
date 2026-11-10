"""S9B spec 9: no double ask with the DEAL30 deal_check. A "progress question" about one home is T1, T4, T5 or the
DEAL30 deal_check (renter_notify.queue_deal_check, sent by feat_renter_outbox as notice:deal_check). The same home gets
at most ONE progress question per Vietnam calendar day; the question that would be second waits (spec 9.2).
Owner Q1 08/11: a waiting deal_check is DROPPED when the home's latest progress is final (deposited or dropped),
otherwise it is still sent (next day); a deal_check answer appends a progress row, so T4/T5 follow it.
ACCEPTANCE FILE: do not edit (R21)."""
from s9b_harness import (  # noqa: F401
    DAY, HOUR, W_CLOSE_NO, W_DEPOSIT, W_DROP, W_NEGOTIATE, W_THIS_WEEK, W_UNSURE, app, broker_reports, chain,
    closed_at, deal_check_calls, on_screen, press_words, rw, start_one, states, t4_calls, tick_at, vn_date, vn_ts)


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
    """Coordinator 10/11: deal_check -> T5 the same day cannot happen (T5 exists only after deposited, and spec 9.3b drops
    a deal_check when progress is deposited). What holds: the dropped deal_check is not sent, does not count as
    'asked today', and T5 goes out on the move-in day."""
    sess = start_one(app, rw)
    chain(sess, W_DEPOSIT, W_THIS_WEEK, W_CLOSE_NO)        # T5 due Sun 8/11 09:00 VN
    sess.at(vn_ts(8, 7, 1))
    broker_reports(rw, sess.s, sess.lid)
    from s9b_harness import t5_calls
    day = _sweep(sess, vn_ts(8, 7, 10), vn_ts(8, 23, 30), step=HOUR)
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
