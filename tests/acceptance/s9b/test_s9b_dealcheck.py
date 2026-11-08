"""S9B spec 9: no double ask with the DEAL30 deal_check. A "progress question" about one home is T1, T4, T5 or the
DEAL30 deal_check (renter_notify.queue_deal_check, sent by feat_renter_outbox as notice:deal_check). The same home gets
at most ONE progress question per Vietnam calendar day; the question that would be second waits (spec 9.2).
Only the same-day rule is tested here; what happens on the next day is owner question Q1 of the spec.
ACCEPTANCE FILE: do not edit (R21)."""
from s9b_harness import (  # noqa: F401
    DAY, HOUR, W_CLOSE_NO, W_DEPOSIT, W_NEGOTIATE, W_THIS_WEEK, W_UNSURE, app, broker_reports, chain, closed_at,
    deal_check_calls, rw, start_one, states, t4_calls, tick_at, vn_date, vn_ts)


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
    assert len(deal_check_calls(later)) <= 1, "DEAL30: never asked twice"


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


def test_t5_waits_when_the_deal_check_went_the_same_day(app, rw):
    sess = start_one(app, rw)
    chain(sess, W_DEPOSIT, W_THIS_WEEK, W_CLOSE_NO)        # T5 due Sun 8/11
    sess.at(vn_ts(5, 7, 1))
    broker_reports(rw, sess.s, sess.lid)
    first = tick_at(sess, vn_ts(5, 7, 10))
    assert len(deal_check_calls(first)) == 1
    from s9b_harness import t5_calls
    same_day = _sweep(sess, vn_ts(5, 7, 40), vn_ts(5, 23, 30), step=HOUR)
    assert not t5_calls(same_day), "one progress question per home per day"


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
