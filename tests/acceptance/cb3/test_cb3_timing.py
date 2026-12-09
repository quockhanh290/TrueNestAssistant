"""CB3 D7, D8, D9, spec section 4: the table of messages, quiet hours, no duplicates, broker reminders."""
import pytest

from cb3_harness import (DAY, HOUR, L, M, NAMES, N1, PHONES, RENTER_TG, SLOTS, T, T0, app, buttons, confirm, decline,
                         ints, leaks, need, offer_homes, page_of, pick_homes, post_times, rw, stage, vn_ts)

ALL_KINDS = {"notice:proposals", "notice:no_offer", "notice:nudge", "notice:expired", "notice:booked",
             "notice:declined", "notice:broker_silent", "notice:slots_gone", "notice:viewing_changed"}


def first_offer(rw, mr):
    at = rw.q("SELECT MIN(created_at) m FROM match_responses WHERE request_id=?", mr)[0]["m"]
    assert at, "harness: no offer"
    return at


def web_urls(call):
    return [b.web_app.url for b in buttons(call) if getattr(b, "web_app", None)]


# ---- proposals -----------------------------------------------------------------------------------------------------

def test_first_message_not_before_one_minute(rw):      # RENTER_FIRST_NOTICE_MINUTES 15 -> 1 (Khanh 09/12)
    rid, mr, _ = rw.scene()
    rw.clock.t = first_offer(rw, mr) + 59
    rw.plan()
    assert rw.notices(rid, "notice:proposals") == []


def test_first_message_at_fifteen_minutes_counts_what_shows(app, rw):
    rid, mr, _ = rw.scene()
    rw.clock.t = first_offer(rw, mr) + 900
    bot = rw.tick()
    calls = rw.told_calls(bot)
    assert len(calls) == 1 and page_of(app, rid)["summary"]["homes"] in ints(calls[0]["text"])
    assert 5 in ints(calls[0]["text"])
    assert len(web_urls(calls[0])) == 1 and "/offers/" in web_urls(calls[0])[0] and rid in web_urls(calls[0])[0]
    assert [r["ref"] for r in rw.log(rid, "notice:proposals")] == ["1"]


def test_a_hidden_home_is_not_counted(app, rw):
    rid, mr, ids = rw.scene()
    rw.set_status(ids["e"], "rented")
    rw.clock.t = first_offer(rw, mr) + 900
    text = rw.told(rw.tick())[0]
    assert page_of(app, rid)["summary"]["homes"] == 4 and 4 in ints(text) and 5 not in ints(text)


def test_nothing_is_sent_when_nothing_shows(rw):
    rid, mr, lid = rw.one_home_request(L)
    rw.set_status(lid, "rented")
    rw.clock.t = first_offer(rw, mr) + 900
    assert rw.told(rw.tick()) == []
    assert rw.notices(rid, "notice:proposals") == [], "N=0 must not send"


def test_two_ticks_do_not_send_twice(rw):
    rid, mr, _ = rw.scene()
    rw.clock.t = first_offer(rw, mr) + 900
    bot = rw.tick()
    rw.clock.advance(30)
    rw.tick(bot)
    rw.plan()
    assert len(rw.told(bot)) == 1 and len(rw.notices(rid, "notice:proposals")) == 1


def _second(rw):
    rid, mr, _ = rw.one_home_request(L)
    rw.clock.t = first_offer(rw, mr) + 900
    bot = rw.tick()
    assert len(rw.told(bot)) == 1
    sent = rw.clock.t
    lid = rw.home(T, 12_500_000)
    rw.clock.t = sent + 600
    rw.offer(T, mr, [lid])
    return rid, bot, sent


def test_the_next_message_waits_thirty_minutes(rw):    # RENTER_NOTICE_GAP_MINUTES 180 -> 30 (Khanh 09/12)
    rid, bot, sent = _second(rw)
    rw.clock.t = sent + 30 * 60 - 1
    rw.tick(bot)
    assert len(rw.told(bot)) == 1


def test_the_next_message_at_three_hours_counts_every_home_on_show(rw):
    """OFFERNEW2 (owner popup 12/11/2026, Q2) flips the N of this CB3 test on purpose: N = homes new since the last
    message (one home added by Tuan), not every home on show (2). Spec .coord/_spec_offernew2.md section 4.
    The test name is kept so the history stays traceable; the timing and ref checks are unchanged."""
    rid, bot, sent = _second(rw)
    rw.clock.t = sent + 30 * 60
    rw.tick(bot)
    assert len(rw.told(bot)) == 2 and offer_homes(rw.told(bot)[1]) == [1]   # RENTERMSG2: the bold homes part
    assert [r["ref"] for r in rw.log(rid, "notice:proposals")] == ["1", "2"]


def test_no_new_home_means_no_next_message(rw):
    rid, mr, _ = rw.one_home_request(L)
    rw.clock.t = first_offer(rw, mr) + 900
    bot = rw.tick()
    rw.clock.advance(hours=6)
    rw.tick(bot)
    assert len(rw.told(bot)) == 1


def test_a_home_after_the_list_is_closed_sends_nothing(rw):
    rid, mr, _ = rw.one_home_request(L)
    assert rw.rules.close_request_for(RENTER_TG, rid, rw.clock.t) == "closed"
    rw.clock.advance(hours=1)
    assert rw.told(rw.tick()) == [] and rw.notices(rid) == []


# ---- no offer: KHOINVITE (Khanh 09/12) replaced the 2 hour message by the stock suggestion (30 minutes / 24 hours) -----
# The suggestion has its own scenes in tests/acceptance/kho/test_kho_invite.py. Here: without a matching home in the
# stock nothing is sent at all (there is nothing to open), the old "edit your request" message is gone.

@pytest.mark.parametrize("bridged", [True, False], ids=["after the bridge", "before the bridge"])
def test_no_stock_means_no_suggestion_and_no_old_two_hour_message(rw, bridged):
    rid = rw.request(bridge=bridged)
    for t in (T0 + 30 * 60, T0 + 2 * HOUR, T0 + 30 * HOUR):
        rw.clock.t = t
        rw.plan()
    assert rw.notices(rid) == [] and rw.log(rid) == []


def test_no_message_when_an_offer_exists(rw):
    rid, _, _ = rw.one_home_request(L)
    rw.clock.t = T0 + 2 * HOUR
    rw.plan()
    assert rw.notices(rid, "notice:no_offer") == []


def test_no_message_after_the_renter_closed(rw):
    rid = rw.request()
    rw.rules.close_request_for(RENTER_TG, rid, rw.clock.t)
    rw.clock.t = T0 + 3 * HOUR
    rw.plan()
    assert rw.notices(rid) == []


# ---- quiet hours ---------------------------------------------------------------------------------------------------

def test_last_second_before_22_goes_out(rw):
    rw.at(0, 20, 30)
    rw.one_home_request(L)
    rw.at(0, 22, 59, 59)
    assert len(rw.told(rw.tick())) == 1


def test_22_sharp_waits_until_seven(rw):
    rw.at(0, 21)
    rid, _, _ = rw.one_home_request(L)
    rw.at(0, 23)
    bot = rw.tick()
    assert rw.told(bot) == []
    rows = rw.notices(rid)
    assert len(rows) == 1 and rows[0]["next_try_at"] == vn_ts(1, 6), "the row keeps next_try_at = the next 06:00"


def test_0559_still_quiet_and_six_sharp_sends_once(rw):
    rw.at(0, 21, 30)
    rw.one_home_request(L)
    rw.at(0, 23, 30)
    bot = rw.tick()
    rw.at(1, 5, 59, 59)
    rw.tick(bot)
    assert rw.told(bot) == []
    rw.at(1, 6)
    rw.tick(bot)
    assert len(rw.told(bot)) == 1


def test_the_first_proposal_message_also_waits_for_seven(rw):
    rw.at(0, 22, 50)
    rid, mr, _ = rw.one_home_request(L)
    rw.at(0, 23, 10)
    bot = rw.tick()
    assert rw.told(bot) == []
    rw.at(1, 6)
    rw.tick(bot)
    assert len(rw.told(bot)) == 1 and 1 in ints(rw.told(bot)[0])


def test_the_booked_message_to_the_renter_also_waits_for_seven(app, rw):
    s = stage(app, rw, slots=(vn_ts(2, 9), vn_ts(2, 10)))
    rw.at(1, 23)
    assert confirm(app, s.rid, L, vn_ts(2, 9))[0] == 200
    bot = rw.tick()
    assert rw.told(bot) == []
    rw.at(2, 6)
    rw.tick(bot)
    assert len(rw.told(bot)) == 1


def test_the_broker_who_confirms_at_night_sees_the_contact_at_once(app, rw):
    s = stage(app, rw, slots=(vn_ts(2, 9),))
    rw.at(1, 23)
    status, body = confirm(app, s.rid, L, vn_ts(2, 9))
    assert status == 200 and "0977888999" in str(body)


# ---- nudge, expired ---------------------------------------------------------------------------------------------

def _told_proposals(rw):
    rid, mr, lid = rw.one_home_request(L)
    rw.clock.t = first_offer(rw, mr) + 900
    bot = rw.tick()
    assert len(rw.told(bot)) == 1
    return rid, bot, rw.log(rid, "notice:proposals")[0]["created_at"]


def test_nudge_at_24_hours_once(rw):
    rid, bot, first = _told_proposals(rw)
    rw.clock.t = first + DAY - 1
    rw.tick(bot)
    assert rw.notices(rid, "notice:nudge") == []
    rw.clock.t = first + DAY
    rw.tick(bot)
    rw.clock.advance(days=2)
    rw.tick(bot)
    assert len(rw.notices(rid, "notice:nudge")) == 1 and len(rw.told(bot)) == 2


def test_no_nudge_after_a_shortlist(app, rw):
    rid, mr, _ = rw.one_home_request(L)
    rw.clock.t = first_offer(rw, mr) + 900
    bot = rw.tick()
    pick_homes(app, rid, L)
    rw.clock.advance(days=2)
    rw.tick(bot)
    assert rw.notices(rid, "notice:nudge") == []


def test_expired_gets_one_message(rw):
    rid = rw.request()
    rw.clock.t = rw.rr(rid)["expires_at"] + 1
    rw.renter.expire_requests(now=rw.clock.t)
    assert rw.rr(rid)["status"] == "expired"
    bot = rw.tick()
    rw.clock.advance(hours=1)
    rw.tick(bot)
    assert len(rw.notices(rid, "notice:expired")) == 1 and rw.notices(rid, "notice:expired")[0]["sent_at"]


def test_closing_it_yourself_sends_no_expired_message(rw):
    rid = rw.request()
    rw.rules.close_request_for(RENTER_TG, rid, rw.clock.t)
    rw.clock.advance(days=8)
    rw.plan()
    assert rw.notices(rid, "notice:expired") == []


# ---- broker silent -----------------------------------------------------------------------------------------------

def _asked(app, rw, **kw):
    s = stage(app, rw, **kw)
    rw.deliver()
    stamps = [r["notified_at"] for r in rw.intents(s.rid)]
    assert stamps and all(stamps), "notified_at is written when the broker is told"
    return s, max(stamps)


def test_renter_is_told_after_24_hours_of_silence_without_a_name(app, rw):
    s, at = _asked(app, rw)
    rw.clock.t = at + DAY - 1
    rw.plan()
    assert rw.notices(s.rid, "notice:broker_silent") == []
    rw.clock.t = at + DAY
    bot = rw.tick()
    rw.clock.advance(hours=4)
    rw.tick(bot)
    rows = rw.notices(s.rid, "notice:broker_silent")
    assert sorted(r["ref"] for r in rw.log(s.rid, "notice:broker_silent")) == sorted([str(L), str(T)]) and len(rows) == 2
    texts = [t for t in rw.told(bot)]
    assert texts and not leaks(" ".join(texts), (NAMES[L], NAMES[T], PHONES[L], PHONES[T]))


def test_a_broker_who_booked_is_not_called_silent(app, rw):
    s, at = _asked(app, rw)
    assert confirm(app, s.rid, L, s.slots[0])[0] == 200
    rw.clock.t = at + DAY
    rw.plan()
    assert [r["ref"] for r in rw.log(s.rid, "notice:broker_silent")] == [str(T)]


def test_a_silent_broker_can_still_book_while_the_time_is_open(app, rw):
    s, at = _asked(app, rw)
    rw.clock.t = at + DAY
    rw.tick()
    assert confirm(app, s.rid, T, s.slots[3])[0] == 200


def test_broker_reminder_at_twelve_hours_once(app, rw):
    s, at = _asked(app, rw, slots=(vn_ts(2, 9),))
    rw.clock.t = at + 12 * HOUR - 1
    rw.dispatch()
    assert rw.asks(kind="renter_viewing_nudge") == []
    rw.clock.t = at + 12 * HOUR
    rw.dispatch()
    rw.clock.advance(hours=1)
    rw.dispatch()
    rows = rw.asks(kind="renter_viewing_nudge")
    assert sorted(r["broker_id"] for r in rows) == sorted([L, T]), "one per broker, once"
    assert all(r["reminded_at"] for r in rw.intents(s.rid))


def test_broker_reminder_respects_quiet_hours(app, rw):
    rw.at(0, 11)
    s, at = _asked(app, rw, slots=(vn_ts(2, 9),))
    rw.clock.t = at + 12 * HOUR
    rw.dispatch()
    rw.at(1, 5, 59)
    rw.dispatch()
    assert rw.asks(kind="renter_viewing_nudge") == []
    rw.at(1, 6)
    rw.dispatch()
    assert len(rw.asks(kind="renter_viewing_nudge")) == 2


def test_no_reminder_to_a_broker_who_answered(app, rw):
    s, at = _asked(app, rw, slots=(vn_ts(2, 9), vn_ts(2, 14)))
    assert confirm(app, s.rid, L, vn_ts(2, 9))[0] == 200
    assert decline(app, s.rid, T)[0] == 200
    rw.clock.t = at + 12 * HOUR
    rw.dispatch()
    assert rw.asks(kind="renter_viewing_nudge") == []


def test_a_broker_reminder_carries_nothing_of_the_renter(app, rw):
    s, at = _asked(app, rw, slots=(vn_ts(2, 9),))
    rw.clock.t = at + 12 * HOUR
    rw.dispatch()
    bot = rw.deliver()
    sent = rw.told(bot, L)
    assert sent and not leaks(" ".join(sent))


# ---- slots gone ---------------------------------------------------------------------------------------------------

def test_slots_gone_when_the_last_slot_is_under_four_hours(app, rw):
    s = stage(app, rw, uids=(L,), slots=(vn_ts(1, 14),))
    rw.at(1, 10)
    rw.plan()
    assert rw.notices(s.rid, "notice:slots_gone") == [], "exactly 4 hours is still fine"
    rw.at(1, 10, 0, 1)
    bot = rw.tick()
    assert len(rw.notices(s.rid, "notice:slots_gone")) == 1
    urls = web_urls(rw.told_calls(bot)[0])
    assert "/schedule/" in urls[0] and s.rid in urls[0]


def test_slots_gone_not_sent_while_one_slot_remains(app, rw):
    s = stage(app, rw, uids=(L,), slots=(vn_ts(1, 14), vn_ts(2, 14)))
    rw.at(1, 12)
    rw.plan()
    assert rw.notices(s.rid, "notice:slots_gone") == []


def test_slots_gone_needs_a_waiting_broker(app, rw):
    s = stage(app, rw, uids=(L,), slots=(vn_ts(1, 14),))
    assert confirm(app, s.rid, L, vn_ts(1, 14))[0] == 200
    rw.at(1, 12)
    rw.plan()
    assert rw.notices(s.rid, "notice:slots_gone") == []


def test_new_times_earn_a_new_slots_gone_message(app, rw):
    s = stage(app, rw, uids=(L,), slots=(vn_ts(1, 14),))
    rw.at(1, 11)
    rw.tick()
    assert post_times(app, s.rid, [vn_ts(2, 14)])[0] == 200
    rw.at(2, 11)
    rw.tick()
    refs = [r["ref"] for r in rw.log(s.rid, "notice:slots_gone")]
    assert refs == ["1", "2"], refs


# ---- the ask to a broker is not held by quiet hours ------------------------------------------------------------------

def test_the_ask_to_a_broker_goes_out_at_night_and_is_stamped_when_made(app, rw):
    rw.at(0, 23)
    s = stage(app, rw, slots=(vn_ts(1, 9),))
    assert [r["notified_at"] for r in rw.intents(s.rid)] == [rw.clock.t] * 2, "notified_at belongs to the transaction"
    bot = rw.deliver()
    assert [r["status"] for r in rw.asks()] == ["sent", "sent"]
    assert len(rw.told_calls(bot, L)) == 1 and len(rw.told_calls(bot, T)) == 1


def test_a_message_is_due_at_the_moment_it_is_made_outside_quiet_hours():
    quiet = need("renter.renter_notify", "_quiet_until")
    for hour, minute in ((6, 0), (7, 30), (12, 0), (22, 59)):
        t = vn_ts(0, hour, minute)
        assert quiet(t) == t, (hour, minute)
    assert quiet(vn_ts(0, 5, 59)) == vn_ts(0, 6)
    assert quiet(vn_ts(0, 23)) == vn_ts(1, 6)
