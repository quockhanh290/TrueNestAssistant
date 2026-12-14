"""S9ONE spec 2-4: on the last home of a viewing [Căn tiếp ›] becomes [Xong]; the renter's end message and the broker's
summary leave only on [Xong] or 2 minutes after the last tap, exactly once per viewing, with the tags in the broker's
message. Owner popup 07/11/2026 after the real-phone run (run7-s9)."""
import pytest

from s9one_harness import (prod, DONE, EARLY, END, LATE, NEXT, RENTER_TG, SECRET_NOTE, T, L, NAMES, Session, app, booked_one,
                           booked_two, confirm, homes, labels, page_ok, payload_text, post, press_tag, rows, rw)


def merged_ends(sess):
    """Round-2 summaries may follow the thanks line in the message edited in place."""
    return [value for value in sess.renter_texts if value and END in value]


def _liked_one(app, rw):
    """One-home viewing, the renter pressed [Ưng] at t0. Returns (session, t0)."""
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    t0 = rw.clock.t
    sess.press("Ưng")
    return sess, t0


# ---- one home: the last home shows Xong, nothing leaves before it ---------------------------------------------------

def test_one_home_the_optional_step_has_done_and_no_next(app, rw):
    sess, _ = _liked_one(app, rw)
    step = sess.buttons()
    assert DONE in step, f"the last (only) home must offer {DONE!r}; buttons {sorted(step)}"
    assert NEXT not in step, "no 'next home' button when there is no next home"
    assert "Đúng như ảnh" in step and "Gõ thêm ghi chú" in step, "the optional points stay"


def test_one_home_liked_sends_nothing_before_done(app, rw):
    sess, t0 = _liked_one(app, rw)
    for extra in (0, 30, 60, EARLY):
        sess.at(t0 + extra).run()
    assert sess.ends() == [], "the renter's summary must wait for Xong (or 2 minutes)"
    assert sess.broker_summaries() == [] and sess.queued_summaries() == [], \
        "the broker hears nothing while the renter may still add points"


def test_one_home_tag_then_done_sends_both_once_and_the_broker_sees_the_tag(app, rw):
    sess, t0 = _liked_one(app, rw)
    sess.at(t0 + 20)
    press_tag(sess, "as_photos")
    press_tag(sess, "quiet")
    sess.at(t0 + 40)
    sess.press(DONE)
    sess.run()                                   # same instant: no 2-minute wait after Xong
    assert len(merged_ends(sess)) == 1, f"one end message right after Xong, got {merged_ends(sess)!r}"
    got = sess.broker_summaries()
    assert len(got) == 1, f"one broker summary right after Xong, got {got!r}"
    assert "Ưng" in got[0] and "Đúng như ảnh" in got[0] and "Yên tĩnh" in got[0], got[0]
    for extra in (60, 300, 3600):
        sess.at(t0 + 40 + extra).run()
    assert len(merged_ends(sess)) == 1 and len(sess.broker_summaries()) == 1, "never a second time"
    assert len(sess.queued_summaries()) == 1


def test_done_leaves_the_message_without_stale_buttons(app, rw):
    sess, _ = _liked_one(app, rw)
    sess.press(DONE)
    left = set(sess.buttons())
    assert DONE not in left and NEXT not in left, f"after Xong the message keeps {sorted(left)}"
    text = sess.screen.get("text") or ""
    assert text.startswith(thanks()) and END in text, \
        f"the old message becomes thanks followed by the summary: {text!r}"


def test_the_end_message_still_has_more_homes_and_stop(app, rw):
    sess, _ = _liked_one(app, rw)
    sess.press(DONE)
    entries = []
    if sess.screen and END in (sess.screen.get("text") or ""):
        entries.append(sess.screen)
    bot = rw.tick()
    entries += [c for c in rw.told_calls(bot) if END in c["text"]]
    assert len(entries) == 1, "exactly one end message, in place or as a new message"
    found = labels(entries[0])
    expected = ({"Xem thêm căn khác"} if entries[0] is sess.screen
                else {"Xem thêm căn khác", "Ẩn tin này"})
    assert set(found) == expected, sorted(found)


def test_the_free_note_still_never_reaches_the_broker(app, rw):
    sess, t0 = _liked_one(app, rw)
    key = homes(page_ok(app, sess.s.rid))[0]["key"]
    assert post(app, sess.s.rid, key, "liked", tags=["bright"], note=SECRET_NOTE)[0] == 200
    sess.press(DONE)
    sess.run()
    assert len(sess.broker_summaries()) == 1
    assert SECRET_NOTE not in sess.broker_summaries()[0] and SECRET_NOTE not in payload_text(rw)


# ---- one home, no Xong: it goes by itself after 2 minutes, once -----------------------------------------------------

def test_without_done_both_messages_leave_two_minutes_after_the_last_tap_once(app, rw):
    sess, t0 = _liked_one(app, rw)
    sess.at(t0 + EARLY).run()
    assert sess.ends() == [] and sess.broker_summaries() == []
    sess.at(t0 + LATE).run()
    assert len(sess.ends()) == 1, f"the end message goes by itself after 2 minutes, got {sess.ends()!r}"
    assert len(sess.broker_summaries()) == 1 and "Ưng" in sess.broker_summaries()[0]
    for extra in (60, 600, 86400):
        sess.at(t0 + LATE + extra).run()
    assert len(sess.ends()) == 1 and len(sess.broker_summaries()) == 1, "never a second time"


def test_each_tag_tap_moves_the_two_minute_mark(app, rw):
    sess, t0 = _liked_one(app, rw)
    sess.at(t0 + 100)
    press_tag(sess, "noisy")
    sess.at(t0 + 100 + EARLY).run()              # > 2 min after Ưng, < 2 min after the tag
    assert sess.ends() == [] and sess.broker_summaries() == [], "a tag tap starts the 2 minutes again"
    sess.at(t0 + 200)
    press_tag(sess, "noisy")                     # untick, at its own time
    sess.at(t0 + 100 + LATE).run()               # past the mark of the tick, before the mark of the untick
    assert sess.ends() == [] and sess.broker_summaries() == [], "unticking a tag also moves the mark"
    sess.at(t0 + 200 + EARLY).run()
    assert sess.ends() == []
    sess.at(t0 + 200 + LATE).run()
    assert len(sess.ends()) == 1
    got = sess.broker_summaries()
    assert len(got) == 1 and "Ồn" not in got[0], got


def test_a_web_save_counts_as_a_tap_for_the_mark(app, rw):
    sess, t0 = _liked_one(app, rw)
    key = homes(page_ok(app, sess.s.rid))[0]["key"]
    sess.at(t0 + 100)
    assert post(app, sess.s.rid, key, "liked", tags=["bright"])[0] == 200
    sess.at(t0 + 100 + EARLY).run()
    assert sess.ends() == []
    sess.at(t0 + 100 + LATE).run()
    assert len(sess.ends()) == 1 and "Sáng" in sess.broker_summaries()[0]


# ---- Xong after the automatic send ----------------------------------------------------------------------------------

def test_done_after_the_automatic_send_sends_nothing_again(app, rw):
    sess, t0 = _liked_one(app, rw)
    sess.at(t0 + LATE).run()
    assert len(sess.ends()) == 1 and len(sess.broker_summaries()) == 1
    sess.at(t0 + LATE + 60)
    out = sess.press(DONE)                       # the old message still shows Xong
    assert not [e for e in out if e["kind"] == "send"], "Xong after the automatic send sends no new message"
    sess.run()
    assert len(sess.ends()) == 1 and len(sess.broker_summaries()) == 1, "nothing is sent twice"
    left = set(sess.buttons())
    assert DONE not in left and NEXT not in left


def test_a_tag_after_the_automatic_send_is_stored_but_not_resent(app, rw):
    sess, t0 = _liked_one(app, rw)
    sess.at(t0 + LATE).run()
    sess.at(t0 + LATE + 30)
    press_tag(sess, "bright")
    assert "bright" in rows(rw, sess.s.rid)[0]["tags"], "the answer is still saved"
    sess.at(t0 + LATE + 30 + LATE).run()
    assert len(sess.ends()) == 1 and len(sess.broker_summaries()) == 1


def test_someone_else_pressing_done_changes_nothing(app, rw):
    sess, t0 = _liked_one(app, rw)
    sess.press(DONE, uid=RENTER_TG + 7)
    sess.run()
    assert sess.ends() == [] and sess.broker_summaries() == []
    sess.at(t0 + LATE).run()
    assert len(sess.ends()) == 1, "the real renter's 2 minutes still run"


# ---- two homes: Căn tiếp › on the first, Xong on the last -----------------------------------------------------------

def test_two_homes_next_on_the_first_done_on_the_second(app, rw):
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    t0 = rw.clock.t
    sess.press("Ưng")
    first = sess.buttons()
    assert {"Ưng", "Không ưng", "Có thể chốt", "Không xem được", "Thêm chi tiết"} <= set(first)
    assert NEXT not in first and DONE not in first, sorted(first)
    sess.press("Không ưng")
    second = sess.buttons()
    assert DONE in second and NEXT not in second, sorted(second)
    sess.at(t0 + 60).run()
    assert sess.ends() == [] and sess.broker_summaries() == [], "every home answered is not the end: Xong or 2 minutes"
    press_tag(sess, "overpriced")
    sess.press(DONE)
    sess.run()
    assert len(merged_ends(sess)) == 1
    got = sess.broker_summaries()
    assert len(got) == 1 and "Giá chưa xứng" in got[0] and "Không ưng" in got[0] and "Ưng" in got[0]


def test_two_homes_the_mark_does_not_start_before_the_last_home_is_answered(app, rw):
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    t0 = rw.clock.t
    sess.press("Ưng")
    sess.at(t0 + 3 * LATE).run()
    assert sess.ends() == [] and sess.broker_summaries() == [], \
        "one home still has no answer: nothing leaves (S9: the broker summary needs every home)"


# ---- Không xem được and the other branches --------------------------------------------------------------------------

def test_could_not_view_on_the_only_home_ends_at_the_reason(app, rw):
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    sess.press("Không xem được")
    assert NEXT not in sess.buttons() and DONE not in sess.buttons(), "the reasons screen keeps its four reasons"
    sess.press("Tới nơi căn đã cho thuê")
    sess.run()                                   # spec Tự áp 5: the reason tap is the closing tap
    assert len(sess.ends()) == 1
    got = sess.broker_summaries()
    assert len(got) == 1 and "Không xem được" in got[0], got
    left = set(sess.buttons())
    assert NEXT not in left and DONE not in left


def test_could_not_view_on_the_first_of_two_goes_to_the_next_home_and_does_not_end(app, rw):
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    t0 = rw.clock.t
    sess.press("Không xem được")
    sess.press("Mình bận")
    now_on = sess.buttons()
    assert {"Ưng", "Không ưng", "Có thể chốt", "Không xem được"} <= set(now_on), "the second home is asked next"
    sess.at(t0 + 3 * LATE).run()
    assert sess.ends() == [] and sess.broker_summaries() == []


def test_liked_then_could_not_view_on_the_last_home_ends_at_the_reason(app, rw):
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    sess.press("Có thể chốt")
    sess.press("Chưa, còn nghĩ")
    sess.press(NEXT)
    sess.press("Không xem được")
    sess.press("Lý do khác")
    sess.run()
    assert len(sess.ends()) == 1
    got = sess.broker_summaries()
    assert len(got) == 1 and "Có thể chốt" in got[0] and "Không xem được" in got[0]


@pytest.mark.parametrize("verdict", ["Có thể chốt", "Không ưng"])
def test_may_close_and_disliked_end_the_same_way_as_liked(app, rw, verdict):
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    sess.press(verdict)
    assert DONE in sess.buttons(), verdict
    sess.press(DONE)
    sess.run()
    if verdict == "Không ưng":
        d5 = {prod("renter.renter_text").get("debrief_none_liked_more", "vi"),
              prod("renter.renter_text").get("debrief_none_liked_open", "vi")}
        assert sum(any(line in value for line in d5) for value in sess.renter_texts) == 1, sess.renter_texts
    else:
        assert len(merged_ends(sess)) == 1, verdict
    assert len(sess.broker_summaries()) == 1, verdict
    assert verdict in sess.broker_summaries()[0]


# ---- two brokers: one broker summary per viewing, one renter end per request ----------------------------------------

def test_two_viewings_closed_one_by_one(app, rw):
    s9 = __import__("s9_harness")
    s = s9.booked_at(app, rw, uids=(L, T), uid=L)
    assert confirm(app, s.rid, T, s.slots[2])[0] == 200
    rw.clock.t = rw.intent(s.rid, T)["slot_at"] + 3600   # both viewings are due
    linh, tuan = Session(app, rw, s, broker=L), Session(app, rw, s, broker=T)
    asks = [c for c in rw.told_calls(rw.tick()) if callbacks_of(c) and "Buổi xem" in c["text"]]
    assert len(asks) == 1
    linh.screen = asks[0]
    total = len(rw.q("SELECT * FROM renter_shortlist WHERE request_id=?", s.rid))
    assert total >= 1
    for index in range(total):
        linh.press("Ưng")
        assert (DONE in linh.buttons()) == (index == total - 1)
    linh.press(DONE)
    linh.at(rw.clock.t + LATE).run()
    tuan.run()
    broker_rows = rw.q("SELECT broker_id,status FROM send_queue WHERE request_id=?"
                       " AND kind='renter_debrief_summary'", s.rid)
    assert len(broker_rows) == 2 and {row["broker_id"] for row in broker_rows} == {L, T}
    assert all(row["status"] == "sent" for row in broker_rows)
    assert len(merged_ends(linh)) == 1, "one renter summary for the request once both viewings are closed"


def answer_viewing(sess, rw, rid, broker):
    """Answer every home of this broker's viewing in the merged debrief message."""
    n = len(rw.q("SELECT * FROM renter_shortlist WHERE request_id=? AND broker_id=?", rid, broker))
    assert n >= 1
    for index in range(n):
        sess.press("Ưng")
        last = index == n - 1
        found = sess.buttons()
        assert (DONE in found) == last, (index, n, sorted(found))
        if last:
            sess.press(DONE)


def thanks():
    from s9one_harness import prod
    return prod("renter.renter_text").get("debrief_thanks", "vi")


def in_quiet_hours(ts):
    from s9one_harness import prod
    return prod("renter.renter_notify").quiet_until(ts) > ts


def button_rows(entry):
    """Rows of visible labels of one message, as Telegram lays them out."""
    markup = entry.get("markup") if "kw" not in entry else entry["kw"].get("reply_markup")
    return [[b.text for b in row] for row in (getattr(markup, "inline_keyboard", None) or [])]


def callbacks_of(call):
    from s9_harness import callbacks
    return callbacks(call)


# ---- quiet hours: the end answers a tap, it does not wait for 07:00 (spec Tự áp 7) ----------------------------------

def test_done_late_in_the_evening_still_gets_the_end_at_once(app, rw):
    import datetime as dt
    from zoneinfo import ZoneInfo
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    vn = ZoneInfo("Asia/Ho_Chi_Minh")
    day = dt.datetime.fromtimestamp(rw.clock.t, vn).date()
    late = dt.datetime(day.year, day.month, day.day, 23, 30, tzinfo=vn).timestamp()
    assert late > rw.clock.t, "harness: the ask went out before 23:30 the same day"
    assert in_quiet_hours(late), "harness: 23:30 must be inside the product's quiet hours (23:00-06:00 since KHOINVITE 09/12, 0d47262c)"
    sess.at(late)
    sess.press("Ưng")
    sess.press(DONE)
    sess.run()
    assert len(merged_ends(sess)) == 1, "the renter just tapped Xong; the summary is not held until 07:00"
    assert len(sess.broker_summaries()) == 1


def test_auto_close_late_in_the_evening_also_goes_at_two_minutes(app, rw):
    import datetime as dt
    from zoneinfo import ZoneInfo
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    vn = ZoneInfo("Asia/Ho_Chi_Minh")
    day = dt.datetime.fromtimestamp(rw.clock.t, vn).date()
    late = dt.datetime(day.year, day.month, day.day, 23, 30, tzinfo=vn).timestamp()
    assert in_quiet_hours(late) and in_quiet_hours(late + LATE), "harness: the tap and the close are in quiet hours"
    sess.at(late)
    sess.press("Ưng")
    sess.at(late + LATE).run()
    assert len(sess.ends()) == 1 and len(sess.broker_summaries()) == 1


# ---- answered in part, then left: the viewing closes by itself 2 hours after the last tap (owner popup 07/11) -------

HOURS2 = 2 * 3600
NO_ANSWER = "chưa trả lời"   # broker line of a home with no answer; en draft "no answer yet" (spec 7)


def _half_answered(app, rw):
    """Two-home viewing, the renter answered only the first (Ưng) at t0 and stopped."""
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    t0 = rw.clock.t
    sess.press("Ưng")
    return sess, t0


def test_half_answered_closes_two_hours_after_the_last_tap_once(app, rw):
    sess, t0 = _half_answered(app, rw)
    sess.at(t0 + HOURS2 - 60).run()
    assert sess.ends() == [] and sess.broker_summaries() == [], "1h59 after the last tap: nothing yet"
    sess.at(t0 + HOURS2 + 60).run()
    got = sess.broker_summaries()
    assert len(got) == 1, f"2h01: the broker gets what was answered, got {got!r}"
    lines = [line for line in got[0].split("\n") if line.startswith("• ")]
    assert len(lines) == 2, f"one line per home of the viewing: {got[0]!r}"
    assert sum("Ưng" in line for line in lines) == 1
    assert sum(NO_ANSWER in line for line in lines) == 1, f"the unanswered home says '{NO_ANSWER}': {got[0]!r}"
    assert len(sess.ends()) == 1, "the renter's end message also goes, once"
    for extra in (60, 3600, 86400):
        sess.at(t0 + HOURS2 + 60 + extra).run()
    assert len(sess.broker_summaries()) == 1 and len(sess.ends()) == 1, "never a second time"


def test_half_answered_a_new_tap_before_two_hours_moves_the_mark(app, rw):
    sess, t0 = _half_answered(app, rw)
    sess.at(t0 + 3600)
    sess.press("Thêm chi tiết")
    press_tag(sess, "bright")                    # still on the first home's optional step
    sess.at(t0 + HOURS2 + 60).run()
    assert sess.ends() == [] and sess.broker_summaries() == [], "the tag at 1h moved the 2-hour mark"
    sess.at(t0 + 3600 + HOURS2 - 60).run()
    assert sess.broker_summaries() == []
    sess.at(t0 + 3600 + HOURS2 + 60).run()
    got = sess.broker_summaries()
    assert len(got) == 1 and "Sáng" in got[0] and NO_ANSWER in got[0], got
    assert len(sess.ends()) == 1


def test_answering_the_rest_after_the_two_hour_close_sends_nothing_again(app, rw):
    sess, t0 = _half_answered(app, rw)
    sess.at(t0 + HOURS2 + 60).run()
    assert len(sess.broker_summaries()) == 1 and len(sess.ends()) == 1
    sess.at(t0 + HOURS2 + 600)
    sess.press("Không ưng")
    assert len(rows(rw, sess.s.rid)) == 2, "the late answer is still stored"
    if DONE in sess.buttons():
        sess.press(DONE)
    for extra in (0, LATE, HOURS2 + 60):
        sess.at(t0 + HOURS2 + 600 + extra).run()
    assert len(sess.broker_summaries()) == 1 and len(sess.ends()) == 1, "closed once, nothing is resent"


def test_a_viewing_with_no_answer_at_all_never_closes_by_itself(app, rw):
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    t0 = rw.clock.t
    sess.at(t0 + HOURS2 + 60).run()
    sess.at(t0 + 3 * HOURS2).run()
    assert sess.broker_summaries() == [] and sess.ends() == [], \
        "no tap means no last tap: S9 reminder rules apply, no partial summary"


# ---- G12 cross-check patches (07/11) --------------------------------------------------------------------------------

def test_done_sits_on_the_same_row_as_add_a_note(app, rw):
    sess, _ = _liked_one(app, rw)
    row = [r for r in button_rows(sess.screen) if "Gõ thêm ghi chú" in r]
    assert len(row) == 1 and DONE in row[0], f"spec 2.2: Xong takes the place of Căn tiếp ›; rows {button_rows(sess.screen)}"


def test_done_callback_fits_telegram_64_bytes(app, rw):
    sess, _ = _liked_one(app, rw)
    found = sess.buttons()
    assert DONE in found, f"the last home must offer {DONE!r}; buttons {sorted(found)}"
    data = found[DONE].callback_data
    assert data and len(data.encode()) <= 64, data


def test_done_pressed_twice_sends_each_message_once(app, rw):
    sess, t0 = _liked_one(app, rw)
    found = sess.buttons()
    assert DONE in found, f"the last home must offer {DONE!r}; buttons {sorted(found)}"
    data = found[DONE].callback_data
    for _ in range(2):
        for entry in sess.tapper.tap(data):
            if entry.get("text"):
                sess.renter_texts.append(entry["text"])
    sess.run()
    sess.at(t0 + LATE).run()
    assert len(set(merged_ends(sess))) == 1 and len(sess.broker_summaries()) == 1
    assert len(sess.queued_summaries()) == 1


@pytest.mark.parametrize("order", ["tick_first", "done_first"])
def test_done_at_the_same_moment_as_the_automatic_close_sends_each_once(app, rw, order):
    sess, t0 = _liked_one(app, rw)
    sess.at(t0 + LATE)
    if order == "tick_first":
        sess.run()
        sess.press(DONE)
    else:
        sess.press(DONE)
        sess.run()
    sess.run()
    sess.at(t0 + 3 * LATE).run()
    assert len(set(merged_ends(sess))) == 1 and len(sess.broker_summaries()) == 1, order


def test_next_home_after_the_rest_was_answered_on_the_web_offers_done(app, rw):
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    sess.press("Ưng")
    assert "Thêm chi tiết" in sess.buttons()
    second = homes(page_ok(app, s.rid))[1]["key"]
    assert post(app, s.rid, second, "disliked")[0] == 200   # the renter finished the viewing in the mini app
    sess.press("Thêm chi tiết")
    on = sess.buttons()
    assert DONE in on and "Ưng" not in on, f"no home is left to ask: thanks + Xong, got {sorted(on)}"
    sess.press(DONE)
    sess.run()
    assert len(merged_ends(sess)) == 1 and len(sess.broker_summaries()) == 1


def test_two_viewings_with_the_clock_between_the_slots(app, rw):
    s9 = __import__("s9_harness")
    s = s9.booked_at(app, rw, uids=(L, T), uid=L)
    assert confirm(app, s.rid, T, s.slots[2])[0] == 200
    linh = Session(app, rw, s, broker=L)
    linh.open_ask()
    assert rw.clock.t < rw.intent(s.rid, T)["slot_at"], "harness: Tuan's viewing is still ahead"
    answer_viewing(linh, rw, s.rid, L)
    linh.run()
    assert len(linh.broker_summaries()) == 1, "Linh's viewing is closed: Linh hears once"
    assert linh.ends() == [], "a viewing is still ahead: no renter summary yet (S9 done rule)"
    tuan = Session(app, rw, s, broker=T)
    tuan.renter_texts = linh.renter_texts         # one renter, one chat
    rw.clock.t = rw.intent(s.rid, T)["slot_at"] + 3600
    asks = [c for c in tuan.tick() if callbacks_of(c) and "Buổi xem" in c["text"]]
    assert len(asks) == 1 and NAMES[T] in asks[0]["text"]
    tuan.screen = asks[0]
    answer_viewing(tuan, rw, s.rid, T)
    tuan.run()
    linh.deliver()
    assert len(tuan.broker_summaries()) == 1 and len(linh.broker_summaries()) == 1
    assert len(merged_ends(tuan)) == 1, "one renter summary once the second viewing is closed"


def test_half_answered_then_the_rest_before_two_hours_uses_the_two_minute_mark(app, rw):
    sess, t0 = _half_answered(app, rw)
    sess.at(t0 + 1800)
    sess.press("Không ưng")                      # the viewing is now fully answered
    sess.at(t0 + 1800 + EARLY).run()
    assert sess.ends() == [] and sess.broker_summaries() == []
    sess.at(t0 + 1800 + LATE).run()
    got = sess.broker_summaries()
    assert len(got) == 1 and NO_ANSWER not in got[0], "closed at 2 minutes, not 2 hours, and nothing is unanswered"
    assert len(sess.ends()) == 1


def test_half_answered_close_late_at_night_sends_the_broker_now_and_the_renter_at_seven(app, rw):
    import datetime as dt
    from zoneinfo import ZoneInfo
    sess, _ = _half_answered(app, rw)
    vn = ZoneInfo("Asia/Ho_Chi_Minh")
    day = dt.datetime.fromtimestamp(rw.clock.t, vn).date()
    tap = dt.datetime(day.year, day.month, day.day, 21, 30, tzinfo=vn).timestamp()
    assert tap > rw.clock.t, "harness: the ask went out before 21:30 the same day"
    sess.at(tap)
    sess.press("Thêm chi tiết")
    press_tag(sess, "quiet")                     # last tap 21:30, the 2-hour close falls at 23:31 (quiet 23:00 since 0d47262c)
    close = tap + HOURS2 + 60
    assert in_quiet_hours(close), "harness: the close must fall inside the product's quiet hours"
    sess.at(close).run()
    assert len(sess.broker_summaries()) == 1, "the broker message has no quiet hours"
    assert sess.ends() == [], "Tự áp 13: the renter's end message after a half-answered close waits for 07:00"
    seven = prod("renter.renter_notify").quiet_until(close)
    sess.at(seven - 60).run()
    assert sess.ends() == []
    sess.at(seven + 1).run()
    assert len(sess.ends()) == 1 and len(sess.broker_summaries()) == 1


# ---- owner popup 07/11: a viewing with no answer stops blocking the renter summary once the reminder is spent -------

DAY = 86400


def test_unanswered_viewing_stops_blocking_the_renter_summary_after_the_reminder(app, rw):
    s9 = __import__("s9_harness")
    s = s9.booked_at(app, rw, uids=(L, T), uid=L)
    assert confirm(app, s.rid, T, s.slots[2])[0] == 200
    rw.clock.t = rw.intent(s.rid, T)["slot_at"] + 3600     # both viewings are due
    linh, tuan = Session(app, rw, s, broker=L), Session(app, rw, s, broker=T)
    tuan.renter_texts = linh.renter_texts                  # one renter chat
    asks = [c for c in linh.tick() if callbacks_of(c) and "Buổi xem" in c["text"]]
    assert len(asks) == 1
    asked = rw.clock.t
    linh.screen = asks[0]
    linh.press("Ưng")                                      # Linh's viewing: 1 of 2 answered; Tuan's: nothing
    linh.at(asked + HOURS2 + 60).run()
    tuan.deliver()
    assert len(linh.broker_summaries()) == 1, "Linh's half-answered viewing closed at 2 hours"
    assert linh.ends() == [], "Tuan's viewing has no answer and its reminder is not spent: no summary yet"
    linh.at(asked + DAY - 60).run()
    assert linh.ends() == []
    linh.at(asked + DAY + 1).run()
    assert [t for t in linh.renter_texts if "còn nhớ buổi xem" in t], "harness: Tuan's one reminder went out"
    reminded = rw.clock.t
    assert linh.ends() == [], "the reminder itself does not end the request"
    linh.at(reminded + HOURS2 - 60).run()
    assert linh.ends() == [], "Tự áp 14: the renter gets 2 hours to answer the reminder"
    linh.at(reminded + HOURS2 + 60).run()
    tuan.deliver()
    ends = linh.ends()
    assert len(ends) == 1, f"the summary goes once the reminder is spent, got {ends!r}"
    assert len([line for line in ends[0].split("\n")[1:] if line.strip()]) == 1, \
        f"only the answered home is listed: {ends[0]!r}"
    assert tuan.broker_summaries() == [], "the broker of the unanswered viewing hears nothing (S9 rule)"
    linh.at(reminded + 3 * DAY).run()
    tuan.deliver()
    assert len(linh.ends()) == 1 and tuan.broker_summaries() == []
