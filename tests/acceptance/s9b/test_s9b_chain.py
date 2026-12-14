"""S9B spec 4-6: T1 replaces the tag step of a home answered "Có thể chốt", T2 asks the move-in date after deposit or
negotiating, T3 asks to stop the search after deposit and closes through S12. Xong / Căn tiếp ›, the 2-minute mark and
the broker summary keep working; the broker sees nothing new. Owner texts 08/11, decisions Đ3 Đ4 Đ7 (07/11).
ACCEPTANCE FILE: do not edit (R21)."""
from s9b_harness import (  # noqa: F401
    DONE, END, NEXT, RENTER_TG, T, TAG_LABELS, W_CLOSE_NO, W_CLOSE_YES, W_DEPOSIT, W_NEGOTIATE, W_NEXT_WEEK, W_THINK,
    W_THIS_MONTH, W_THIS_WEEK, W_UNSURE, app, chain, data_of, find, followup_data, listings, press_words, prod, rw,
    screen_text, stale_text, start_one, start_two, states, t1, title_of)


def _kinds(rows):
    return [(r["kind"], r["value"], r["source"]) for r in rows]


# ---- T1 sits where the tag step was --------------------------------------------------------------------------------

def test_may_close_shows_t1_instead_of_tags_with_done_on_the_last_home(app, rw):
    sess = start_one(app, rw)
    btns = t1(sess)
    for words in (W_DEPOSIT, W_NEGOTIATE, W_THINK):
        assert find(btns, *words), f"T1 button {words} missing; buttons {sorted(btns)}"
    assert not [t for t in TAG_LABELS if t in btns and "✓ " + t not in btns], f"T1 replaces the tag step: {sorted(btns)}"
    assert DONE in btns and NEXT not in btns, "Xong stays on the last (only) home"
    body = screen_text(sess)
    assert sess.title in body and "bước nào" in body.lower(), body   # RENTERCOPY 07/12 (747e1702): «tới đâu» -> «đang ở bước nào rồi?»
    assert all(len(d.encode()) <= 64 for d in followup_data(sess.screen)), "Telegram callback data is at most 64 bytes"
    assert all(d.startswith("rb:fp:") for d in followup_data(sess.screen))


def test_liked_keeps_the_tag_step_and_two_homes_keep_next_on_t1(app, rw):
    sess = start_two(app, rw)
    btns = t1(sess)
    assert NEXT in btns and DONE not in btns, f"the first of two homes keeps Căn tiếp ›: {sorted(btns)}"
    assert find(btns, *W_DEPOSIT), "T1 is on screen"
    sess.press(NEXT)
    sess.press("Ưng")
    assert "Đúng như ảnh" in sess.buttons() and not find(sess.buttons(), *W_DEPOSIT), "liked keeps the S9 tag step"


# ---- T2 and T3 -----------------------------------------------------------------------------------------------------

def test_negotiating_asks_move_in_then_ends_the_home_without_t3(app, rw):
    sess = start_one(app, rw)
    t1(sess)
    press_words(sess, *W_NEGOTIATE)
    btns = sess.buttons()
    for words in (W_THIS_WEEK, W_NEXT_WEEK, W_THIS_MONTH, W_UNSURE):
        assert find(btns, *words), f"T2 button {words} missing; {sorted(btns)}"
    assert "vào ở" in screen_text(sess).lower()
    assert all(d.startswith("rb:fm:") for d in followup_data(sess.screen))
    press_words(sess, *W_NEXT_WEEK)
    btns = sess.buttons()
    assert not find(btns, *W_CLOSE_YES) and DONE in btns, f"no T3 for negotiating; Xong ends the home: {sorted(btns)}"
    rows = states(rw, sess.s.rid, sess.lid)
    assert _kinds(rows) == [("progress", "negotiating", "t1"), ("move_in", "next_week", "t2")], rows
    assert rows[1]["move_in_date"] == "2026-11-15", "asked Wed 4/11: end of next week is Sun 15/11 (spec 6)"
    assert all(r["viewing_id"] == sess.s.viewing_id for r in rows)


def test_thinking_asks_no_move_in_and_ends_the_home(app, rw):
    sess = start_one(app, rw)
    t1(sess)
    press_words(sess, *W_THINK)
    btns = sess.buttons()
    assert not find(btns, *W_THIS_WEEK) and DONE in btns, sorted(btns)
    assert _kinds(states(rw, sess.s.rid)) == [("progress", "thinking", "t1")]


def test_deposit_asks_move_in_then_t3_and_no_keeps_the_request_open(app, rw):
    sess = start_one(app, rw)
    t1(sess)
    press_words(sess, *W_DEPOSIT)
    press_words(sess, *W_THIS_WEEK)
    btns = sess.buttons()
    assert find(btns, *W_CLOSE_YES) and find(btns, *W_CLOSE_NO), f"T3 after deposit: {sorted(btns)}"
    body = screen_text(sess).lower()
    assert sess.title.lower() in body and "dừng" in body, body
    assert all(d.startswith("rb:fc:") for d in followup_data(sess.screen))
    press_words(sess, *W_CLOSE_NO)
    assert DONE in sess.buttons()
    rows = states(rw, sess.s.rid, sess.lid)
    assert _kinds(rows) == [("progress", "deposited", "t1"), ("move_in", "this_week", "t2"), ("close", "no", "t3")]
    assert rows[1]["move_in_date"] == "2026-11-08", "asked Wed 4/11: end of this week is Sun 8/11"
    assert rw.q("SELECT status FROM renter_requests WHERE id=?", sess.s.rid)[0]["status"] not in ("closed", "expired")


def test_t3_yes_closes_the_request_through_s12_once_and_the_broker_summary_still_goes(app, rw):
    sess = start_one(app, rw)
    t1(sess)
    press_words(sess, *W_DEPOSIT)
    press_words(sess, *W_UNSURE)
    yes = data_of(sess, *W_CLOSE_YES)
    press_words(sess, *W_CLOSE_YES)
    req = rw.q("SELECT status FROM renter_requests WHERE id=?", sess.s.rid)[0]
    assert req["status"] == "closed", "Đ7: yes closes the request with the S12 close (renter_rules.close_request_for)"
    assert DONE in sess.buttons()
    before = len(states(rw, sess.s.rid))
    sess.tapper.tap(yes)                                    # the same button again, on the old message
    assert len(states(rw, sess.s.rid)) == before, "a second yes writes nothing"
    sess.press(DONE)
    sess.at(rw.clock.t + 300).run()
    assert len(sess.broker_summaries()) == 1, "the S9 broker summary still leaves once after the request closed"
    assert not sess.ends(), "Q5 (owner 08/11): no viewing-end message for the renter, only the S12 question"
    sess.at(rw.clock.t + 3 * 3600).run()
    assert not sess.ends() and len(sess.broker_summaries()) == 1, "still nothing later"
    assert _kinds(states(rw, sess.s.rid))[-1] == ("close", "yes", "t3")


def test_unsure_stores_no_date(app, rw):
    sess = start_one(app, rw)
    t1(sess)
    press_words(sess, *W_NEGOTIATE)
    press_words(sess, *W_UNSURE)
    rows = states(rw, sess.s.rid)
    assert _kinds(rows)[-1] == ("move_in", "unsure", "t2") and rows[-1]["move_in_date"] is None, rows


# ---- append-only rows, late presses --------------------------------------------------------------------------------

def test_rows_are_appended_with_their_own_time_and_never_overwritten(app, rw):
    sess = start_one(app, rw)
    t1(sess)
    t_a = rw.clock.t = rw.clock.t + 10
    press_words(sess, *W_NEGOTIATE)
    first = dict(states(rw, sess.s.rid)[0])
    t_b = rw.clock.t = rw.clock.t + 30
    press_words(sess, *W_THIS_MONTH)
    rows = states(rw, sess.s.rid)
    assert len(rows) == 2 and dict(rows[0]) == first, "the first row is untouched by the second answer"
    assert [round(r["created_at"]) for r in rows] == [round(t_a), round(t_b)], rows
    assert rows[1]["move_in_date"] == "2026-11-30"


def test_an_old_t1_button_after_t2_is_stale_and_writes_nothing(app, rw):
    sess = start_one(app, rw)
    t1(sess)
    old = data_of(sess, *W_THINK)
    press_words(sess, *W_DEPOSIT)
    n = len(states(rw, sess.s.rid))
    out = sess.tapper.tap(old)
    assert len(states(rw, sess.s.rid)) == n, "an old message never adds a row"
    assert not [e for e in out if e["kind"] == "edit"], "an old message is not redrawn"
    assert sess.tapper.answers[-1]["text"] == stale_text()


def test_the_same_t1_button_twice_writes_one_row(app, rw):
    sess = start_one(app, rw)
    t1(sess)
    data = data_of(sess, *W_NEGOTIATE)
    sess.tapper.tap(data)
    sess.tapper.tap(data)
    assert [r["value"] for r in states(rw, sess.s.rid)] == ["negotiating"]


def test_another_person_cannot_answer_t1(app, rw):
    sess = start_one(app, rw)
    t1(sess)
    data = data_of(sess, *W_DEPOSIT)
    sess.tapper.tap(data, uid=RENTER_TG + 999)
    rw.table("renter_home_states")
    assert states(rw, sess.s.rid) == []


# ---- S9ONE marks and the broker ------------------------------------------------------------------------------------

def test_t1_and_t2_taps_move_the_two_minute_mark(app, rw):
    sess = start_one(app, rw)
    t0 = rw.clock.t
    t1(sess)
    sess.at(t0 + 100)
    press_words(sess, *W_NEGOTIATE)
    sess.at(t0 + 200).run()
    assert not sess.ends() and not sess.broker_summaries(), "100 s after the T1 tap the viewing is still open"
    sess.at(t0 + 210)
    press_words(sess, *W_NEXT_WEEK)
    sess.at(t0 + 300).run()
    assert not sess.broker_summaries(), "the T2 tap moved the mark to t0+330"
    sess.at(t0 + 340).run()
    assert len(sess.broker_summaries()) == 1 and len(sess.ends()) == 1


def test_the_broker_sees_nothing_new(app, rw):
    sess = start_one(app, rw)
    queued_before = {r["kind"] for r in rw.q("SELECT kind FROM send_queue WHERE broker_id=?", sess.broker)}
    chain(sess, W_DEPOSIT, W_THIS_WEEK, W_CLOSE_NO)
    sess.at(rw.clock.t + 300).run()
    got = sess.broker_summaries()
    assert len(got) == 1 and "Có thể chốt" in got[0], got
    words = ("cọc", "thương lượng", "vào ở", "tuần", "dừng", "ký")
    for text in sess.broker_texts:
        assert not [w for w in words if w in text.lower()], f"S9B answer leaked to the broker: {text!r}"
    queued_after = {r["kind"] for r in rw.q("SELECT kind FROM send_queue WHERE broker_id=?", sess.broker)}
    assert queued_after - queued_before <= {"renter_debrief_summary"}, queued_after - queued_before
    assert rw.q("SELECT COUNT(*) AS n FROM deals")[0]["n"] == 0, "a renter answer never makes a deal"
    assert len(states(rw, sess.s.rid)) == 3


def test_no_step_asks_a_price(app, rw):
    """Đ4: no price question anywhere in the chain."""
    sess = start_one(app, rw)
    seen = []
    t1(sess)
    seen.append(screen_text(sess) + " ".join(sess.buttons()))
    press_words(sess, *W_DEPOSIT)
    seen.append(screen_text(sess) + " ".join(sess.buttons()))
    press_words(sess, *W_THIS_WEEK)
    seen.append(screen_text(sess) + " ".join(sess.buttons()))
    assert len(seen) == 3 and find(sess.buttons(), *W_CLOSE_YES), "the chain reached T3"
    for text in seen:
        assert "giá" not in text.lower() and "triệu" not in text.lower() and "₫" not in text, text
