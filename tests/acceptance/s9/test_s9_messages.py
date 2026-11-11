"""S9 spec sections 4, 5 and 7: the ask, the reminder, the end message, the broker summary, /my, bot = web."""
import pytest

from s9_harness import (L, NAMES, RENTER_TG, SECRET_NOTE, T, Tapper, answer_all, app, at_ask, booked_at, callbacks,
                        confirm, homes, markup_buttons, page_ok, payload_text, post, rows, rw, sent_texts, summaries,
                        vn_ts, web_urls)
from contactlog_harness import cancel_visit  # noqa: E402

DAY = 86400


def asks(rw, rid):
    return rw.notices(rid, "notice:debrief_ask")


def ask_calls(rw, bot):
    return [c for c in rw.told_calls(bot) if callbacks(c) and "Buổi xem" in c["text"]]


# ---- the ask -------------------------------------------------------------------------------------------------------

def test_no_ask_goes_out_before_one_hour_after_the_viewing(app, rw):
    s = booked_at(app, rw)
    at_ask(s, extra=-1)
    bot = rw.tick()
    assert ask_calls(rw, bot) == []


def test_one_ask_per_viewing_goes_out_at_one_hour_with_four_buttons(app, rw):
    s = booked_at(app, rw)
    at_ask(s)
    bot = rw.tick()
    calls = ask_calls(rw, bot)
    assert len(calls) == 1
    text = calls[0]["text"]
    assert NAMES[L] in text and "09:00" in text
    first = homes(page_ok(app, s.rid))[0]
    assert first["title"] in text
    assert len(callbacks(calls[0])) == 4
    assert all(len(d.encode()) <= 64 for d in callbacks(calls[0]))
    assert [r["ref"] for r in rw.log(s.rid, "notice:debrief_ask")] == [rw.intent(s.rid, L)["viewing_id"]]
    rw.clock.t += 3600
    assert ask_calls(rw, rw.tick()) == [], "never twice"


def test_two_brokers_give_two_separate_asks(app, rw):
    s = booked_at(app, rw, uids=(L, T))
    assert confirm(app, s.rid, T, s.slots[2])[0] == 200
    rw.clock.t = rw.intent(s.rid, T)["slot_at"] + 3600
    texts = [c["text"] for c in ask_calls(rw, rw.tick())]
    assert len(texts) == 2
    assert sum(NAMES[L] in t for t in texts) == 1 and sum(NAMES[T] in t for t in texts) == 1


def test_an_ask_due_in_quiet_hours_waits_until_seven_vietnam_time(app, rw):
    s = booked_at(app, rw, slots=(vn_ts(1, 19),))
    rw.clock.t = vn_ts(1, 22, 30)
    assert ask_calls(rw, rw.tick()) == []
    rw.clock.t = vn_ts(2, 6, 59)
    assert ask_calls(rw, rw.tick()) == []
    rw.clock.t = vn_ts(2, 7, 0)
    assert len(ask_calls(rw, rw.tick())) == 1


def test_a_viewing_cancelled_before_the_hour_gets_no_ask_and_no_reminder(app, rw):
    s = booked_at(app, rw)
    rw.tick()
    assert len(asks(rw, s.rid)) == 1, "the ask is already waiting in the queue before the cancel"
    cancel_visit(app, s)
    for extra in (3600, 3600 + DAY + 60):
        rw.clock.t = s.slot + extra
        bot = rw.tick()
        assert ask_calls(rw, bot) == []
        assert not [t for t in sent_texts(bot, RENTER_TG) if "còn nhớ buổi xem" in t]


# ---- pressing the bot buttons ---------------------------------------------------------------------------------------

def test_a_tap_in_the_bot_is_stored_like_a_tap_in_the_page(app, rw):
    s = booked_at(app, rw)
    at_ask(s)
    call = ask_calls(rw, rw.tick())[0]
    tapper = Tapper(rw)
    labels = {b.text: b.callback_data for b in markup_buttons({"markup": call["kw"]["reply_markup"]})}
    out = tapper.tap(labels["Ưng"])
    stored = rows(rw, s.rid)
    assert len(stored) == 1 and stored[0]["verdict"] == "liked"
    edits = [e for e in out if e["kind"] == "edit"]
    assert edits and "Đã ghi" in edits[-1]["text"], "the same message turns into the optional step"
    step = {b.text: b for b in markup_buttons(edits[-1])}
    assert {"Đúng như ảnh", "Ồn", "Căn tiếp ›"} <= set(step)
    # RUIFIX11: theo RUIFIX8 muc 6 - the note button is now a bot callback (rb:dm) that waits for the typed note.
    note = step["Gõ thêm ghi chú"]
    assert getattr(note, "web_app", None) is None and str(note.callback_data or "").startswith("rb:dm:"),         "notes are typed in the bot after the note button"
    assert homes(page_ok(app, s.rid))[0]["verdict"] == "liked"


def test_could_not_view_in_the_bot_asks_why_and_stores_the_reason(app, rw):
    s = booked_at(app, rw)
    at_ask(s)
    call = ask_calls(rw, rw.tick())[0]
    tapper = Tapper(rw)
    labels = {b.text: b.callback_data for b in markup_buttons({"markup": call["kw"]["reply_markup"]})}
    out = tapper.tap(labels["Không xem được"])
    why = {b.text: b.callback_data for b in markup_buttons([e for e in out if e["kind"] == "edit"][-1])}
    assert set(why) >= {"Môi giới huỷ/đổi giờ", "Tới nơi căn đã cho thuê", "Mình bận", "Lý do khác"}
    tapper.tap(why["Tới nơi căn đã cho thuê"])
    stored = rows(rw, s.rid)
    assert [(r["verdict"], r["reason"]) for r in stored] == [("not_viewed", "already_rented")]


def test_someone_else_pressing_the_buttons_changes_nothing(app, rw):
    s = booked_at(app, rw)
    at_ask(s)
    call = ask_calls(rw, rw.tick())[0]
    data = callbacks(call)[0]
    Tapper(rw).tap(data, uid=RENTER_TG + 7)
    assert rows(rw, s.rid) == []


# ---- the reminder ---------------------------------------------------------------------------------------------------

def _sent_ask(app, rw):
    s = booked_at(app, rw)
    at_ask(s)
    assert len(ask_calls(rw, rw.tick())) == 1
    s.asked = rw.clock.t
    return s


def reminders(bot):
    return [t for t in sent_texts(bot, RENTER_TG) if "còn nhớ buổi xem" in t]


def test_the_reminder_comes_once_24_hours_after_the_ask_if_nothing_was_tapped(app, rw):
    s = _sent_ask(app, rw)
    rw.clock.t = s.asked + DAY - 60
    assert reminders(rw.tick()) == []
    rw.clock.t = s.asked + DAY + 1
    bot = rw.tick()
    assert len(reminders(bot)) == 1
    call = [c for c in rw.told_calls(bot) if "còn nhớ buổi xem" in c["text"]][0]
    assert any("/debrief/" in u and s.rid in u for u in web_urls(call))
    rw.clock.t += 3 * DAY
    assert reminders(rw.tick()) == [], "only one reminder"


def test_no_reminder_once_one_home_was_answered(app, rw):
    s = _sent_ask(app, rw)
    key = homes(page_ok(app, s.rid))[0]["key"]
    assert post(app, s.rid, key, "disliked")[0] == 200
    rw.clock.t = s.asked + DAY + 1
    assert reminders(rw.tick()) == []


# ---- the end message ------------------------------------------------------------------------------------------------

def test_the_end_message_comes_once_with_more_homes_and_stop(app, rw):
    s = _sent_ask(app, rw)
    answer_all(app, s, "liked")
    rw.clock.t += 125
    bot = rw.tick()
    ends = [c for c in rw.told_calls(bot) if "Tóm tắt các căn bạn đã xem" in c["text"]]
    assert len(ends) == 1
    urls = web_urls(ends[0])
    assert any("/offers/" in u and s.rid in u for u in urls)
    stop = [d for d in callbacks(ends[0])]
    assert len(stop) == 1
    status_before = rw.q("SELECT status FROM renter_requests WHERE id=?", s.rid)[0]["status"]
    out = Tapper(rw).tap(stop[0])
    assert [e for e in out if e["kind"] == "edit"], "stop only edits the message"
    assert rw.q("SELECT status FROM renter_requests WHERE id=?", s.rid)[0]["status"] == status_before
    rw.clock.t += 60
    assert [c for c in rw.told_calls(rw.tick()) if "Tóm tắt các căn bạn đã xem" in c["text"]] == []


# ---- the broker -----------------------------------------------------------------------------------------------------

def test_the_broker_gets_one_summary_of_their_own_homes_when_all_are_answered(app, rw):
    s = booked_at(app, rw, uids=(L, T))
    assert confirm(app, s.rid, T, s.slots[2])[0] == 200
    at_ask(s, L)
    hs = homes(page_ok(app, s.rid))
    assert post(app, s.rid, hs[0]["key"], "may_close", tags=["as_photos", "bright"], note=SECRET_NOTE)[0] == 200
    assert summaries(rw, L) == [], "not before every home of the viewing has an answer"
    answer_all(app, s, "disliked", tags=["overpriced"])
    status, _body = app.call(
        "POST", "/api/renter/debrief/" + s.rid, uid=RENTER_TG,
        body={"home": hs[-1]["key"], "verdict": "disliked", "tags": ["overpriced"], "finish": True})
    assert status == 200
    assert len(summaries(rw, L)) == 1 and summaries(rw, T) == []
    bot = rw.deliver()
    texts = sent_texts(bot, L)
    text = [t for t in texts if "Khách" in t and "căn của" in t]
    assert len(text) == 1
    body = text[0]
    assert "Giá chưa xứng" in body and "Không ưng" in body
    assert SECRET_NOTE not in body and SECRET_NOTE not in payload_text(rw)
    assert NAMES[T] not in body
    from s9_harness import CONTACT, PHONES
    assert CONTACT not in body and PHONES[T] not in body
    answer_all(app, s, "liked")
    assert len(summaries(rw, L)) == 1, "one summary per viewing, changes do not resend"


# ---- /my ------------------------------------------------------------------------------------------------------------

def test_my_shows_the_debrief_door_only_after_the_asking_hour(app, rw):
    s = booked_at(app, rw)
    at_ask(s, extra=-60)
    before = [u for e in Tapper(rw).my() for b in markup_buttons(e) for u in [getattr(getattr(b, "web_app", None),
                                                                                       "url", "")] if "/debrief/" in u]
    assert before == []
    at_ask(s)
    after = [u for e in Tapper(rw).my() for b in markup_buttons(e) for u in [getattr(getattr(b, "web_app", None),
                                                                                      "url", "")] if "/debrief/" in u]
    assert len(after) == 1 and s.rid in after[0]
