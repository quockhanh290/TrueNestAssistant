"""CB3 spec sections 8, 9, 10: after the booking, the end of a request, and the lock on editing."""
import json
import sqlite3
from contextlib import closing

import pytest

from cb3_harness import (BROKER_TOKEN, CONTACT, DAY, H, HOUR, L, M, N1, NAMES, OTHER_TG, RENTER_TG, SCHED, SLOTS, T, T0,
                         app, booked, broker_key, confirm, get_times, leaks, need, page_of, pick_homes, post_shortlist,
                         post_times, prod, rw, slot_states, stage, view, vn_ts)

SIDES = ["bot", "web"]


def cancel_viewing(app, rw, side, vid):
    if side == "bot":
        return prod("listings.write_core").close_viewing(L, vid, "cancelled")["ok"]
    return app.call("POST", f"/api/viewing/{vid}/cancel", uid=L, token=BROKER_TOKEN, body={})[0] == 200


def move_viewing(app, rw, side, vid, ts):
    if side == "bot":
        return prod("listings.write_core").reschedule_viewing(L, vid, ts, source="bot")["ok"]
    return app.call("POST", f"/api/viewing/{vid}/reschedule", uid=L, token=BROKER_TOKEN, body={"scheduled_at": ts})[0] == 200


def broker_texts(rw, uid):
    """send_queue rows to a broker that are neither a lead nor this lane's ask and reminder."""
    return rw.q("SELECT * FROM send_queue WHERE broker_id=? AND kind NOT IN"
                " ('renter_lead','renter_viewing_ask','renter_viewing_nudge')", uid)


# ---- the broker changes his mind ------------------------------------------------------------------------------------

@pytest.mark.parametrize("side", SIDES)
def test_a_cancel_tells_the_renter_and_reopens_the_hour(app, rw, side):
    s = booked(app, rw)
    assert cancel_viewing(app, rw, side, s.viewing_id)
    assert rw.intent(s.rid, L)["status"] == "cancelled"
    assert len(rw.notices(s.rid, "notice:viewing_changed")) == 1
    assert slot_states(view(app, s.rid, T)[1])[s.slot] == "free"
    assert confirm(app, s.rid, T, s.slot)[0] == 200


@pytest.mark.parametrize("side", SIDES)
def test_a_move_tells_the_renter_and_keeps_the_booking(app, rw, side):
    s = booked(app, rw)
    new = vn_ts(2, 15)
    assert move_viewing(app, rw, side, s.viewing_id, new)
    intent = rw.intent(s.rid, L)
    assert intent["status"] == "booked" and intent["slot_at"] == new
    assert len(rw.notices(s.rid, "notice:viewing_changed")) == 1
    rw.at(0, 12)
    assert any(ch in " ".join(rw.told(rw.tick())) for ch in ("15:00", "15h"))


def test_a_move_ignores_the_one_hour_gap(app, rw):
    s = stage(app, rw)
    assert confirm(app, s.rid, L, SLOTS[0])[0] == 200
    assert confirm(app, s.rid, T, SLOTS[1])[0] == 200
    moved = prod("listings.write_core").reschedule_viewing(L, rw.intent(s.rid, L)["viewing_id"], SLOTS[1], source="bot")
    assert moved["ok"] and rw.intent(s.rid, L)["slot_at"] == SLOTS[1]


def test_two_moves_give_two_messages(app, rw):
    s = booked(app, rw)
    assert move_viewing(app, rw, "bot", s.viewing_id, vn_ts(2, 15))
    assert move_viewing(app, rw, "bot", s.viewing_id, vn_ts(2, 16))
    assert len(rw.notices(s.rid, "notice:viewing_changed")) == 2


def test_a_move_to_the_same_time_tells_nobody(app, rw):
    s = booked(app, rw)
    assert move_viewing(app, rw, "bot", s.viewing_id, s.slot)
    assert rw.notices(s.rid, "notice:viewing_changed") == []


@pytest.mark.parametrize("outcome", ["done", "no_show"])
def test_a_viewing_closed_as_held_or_missed_changes_nothing_for_the_renter(app, rw, outcome):
    s = booked(app, rw)
    rw.at(1, 12)
    assert prod("listings.write_core").close_viewing(L, s.viewing_id, outcome)["ok"]
    assert rw.notices(s.rid, "notice:viewing_changed") == []
    assert rw.intent(s.rid, L)["status"] == "booked"


def test_an_ordinary_viewing_behaves_as_before(app, rw):
    wc = prod("listings.write_core")
    rw.named_broker(L)
    lid = rw.home(L)
    client = rw.db.create_client(L, name="K", phone="0905000111")
    made = wc.schedule_viewing(L, client_id=client, listing_ids=[lid], scheduled_at=vn_ts(1, 9))
    assert made["ok"]
    assert wc.reschedule_viewing(L, made["viewing_id"], vn_ts(1, 10), source="bot")["kind"] == "rescheduled"
    assert wc.close_viewing(L, made["viewing_id"], "cancelled")["ok"]
    assert rw.notices() == []


# ---- the renter cancels one visit -----------------------------------------------------------------------------------

def _cancel(app, rid, key, uid=RENTER_TG):
    return app.call("POST", SCHED + rid + "/cancel", uid=uid, body={"key": key})


def test_the_renter_cancels_one_visit(app, rw):
    s = booked(app, rw)
    key = broker_key(page_of(app, s.rid), NAMES[L])
    status, body = _cancel(app, s.rid, key)
    assert status == 200, body
    assert rw.intent(s.rid, L)["status"] == "cancelled"
    assert rw.viewings(L)[0]["status"] == "cancelled"
    assert len(broker_texts(rw, L)) == 1, "the broker gets one message"
    assert slot_states(view(app, s.rid, T)[1])[s.slot] == "free"


def test_the_broker_gets_nothing_new_with_the_cancel(app, rw):
    s = booked(app, rw)
    assert _cancel(app, s.rid, broker_key(page_of(app, s.rid), NAMES[L]))[0] == 200
    assert leaks([r["payload"] for r in broker_texts(rw, L)], (CONTACT, "Monarchy X")) == []


@pytest.mark.parametrize("who", ["unknown key", "not booked"])
def test_a_wrong_cancel_changes_nothing(app, rw, who):
    s = booked(app, rw)
    key = "nosuchkey00" if who == "unknown key" else broker_key(page_of(app, s.rid), NAMES[T])
    status, _ = _cancel(app, s.rid, key)
    assert status >= 400
    assert rw.intent(s.rid, L)["status"] == "booked" and rw.intent(s.rid, T)["status"] == "pending"


def test_another_renter_cannot_cancel(app, rw):
    s = booked(app, rw)
    status, _ = _cancel(app, s.rid, broker_key(page_of(app, s.rid), NAMES[L]), uid=OTHER_TG)
    assert status == 404 and rw.intent(s.rid, L)["status"] == "booked"


# ---- the renter closes the request ----------------------------------------------------------------------------------

def test_closing_cancels_future_visits_and_tells_those_brokers_once(app, rw):
    s = booked(app, rw)
    assert rw.rules.close_request_for(RENTER_TG, s.rid, rw.clock.t) == "closed"
    assert rw.viewings(L)[0]["status"] == "cancelled" and rw.intent(s.rid, L)["status"] == "cancelled"
    assert len(broker_texts(rw, L)) == 1
    closed = rw.match.pending_close_notices()
    assert L not in [n["broker_id"] for n in closed], "one message: not a second one as not chosen"


def test_a_past_visit_is_not_cancelled_by_closing(app, rw):
    s = booked(app, rw)
    rw.at(1, 18)
    assert rw.rules.close_request_for(RENTER_TG, s.rid, rw.clock.t) == "closed"
    assert rw.viewings(L)[0]["status"] == "scheduled"


def test_the_not_chosen_message_waits_for_the_renter_then_skips_the_booked_broker_and_is_sent_once(app, rw):
    """Spec 13b: match_requests closing while the renter request is still chosen holds the message back."""
    s = booked(app, rw, uids=(L, T))               # everyone offered, Linh booked, Tuan waiting, Mai and Hung not picked
    rw.at(0, 10)
    early = rw.match.close_request(s.mr, reason="expired") + rw.match.pending_close_notices()
    assert early == [], "told 'not chosen' while the renter request is still open"
    assert rw.rr(s.rid)["status"] == "chosen"
    assert rw.rules.close_request_for(RENTER_TG, s.rid, rw.clock.t) == "closed"
    ids = sorted(n["broker_id"] for n in rw.match.pending_close_notices())
    assert ids == sorted([T, M, H]), ids
    assert rw.match.pending_close_notices() == []


def test_a_pending_broker_can_still_book_after_the_match_closed(app, rw):
    s = stage(app, rw)
    rw.match.close_request(s.mr, reason="expired")
    assert rw.rr(s.rid)["status"] == "chosen"
    assert confirm(app, s.rid, T, SLOTS[1])[0] == 200
    assert rw.intent(s.rid, T)["status"] == "booked"


@pytest.mark.parametrize("how", ["broker cancelled", "renter cancelled"])
def test_a_broker_whose_visit_was_cancelled_is_never_told_he_was_not_chosen(app, rw, how):
    s = booked(app, rw, uids=(L, T))
    if how == "broker cancelled":
        assert cancel_viewing(app, rw, "bot", s.viewing_id)
    else:
        assert _cancel(app, s.rid, broker_key(page_of(app, s.rid), NAMES[L]))[0] == 200
    assert rw.intent(s.rid, L)["status"] == "cancelled"
    rw.match.close_request(s.mr, reason="expired")
    assert rw.rules.close_request_for(RENTER_TG, s.rid, rw.clock.t) == "closed"
    ids = [n["broker_id"] for n in rw.match.pending_close_notices()]
    assert L not in ids and T in ids, ids
    if how == "renter cancelled":
        assert len(broker_texts(rw, L)) == 1, "the cancel message and nothing else"


def test_the_close_message_has_no_renter_row_for_the_virtual_client(app, rw):
    s = booked(app, rw)
    rw.rules.close_request_for(RENTER_TG, s.rid, rw.clock.t)
    closed = rw.match.pending_close_notices()
    assert closed and rw.PH not in [n["broker_id"] for n in closed]


# ---- expiry -----------------------------------------------------------------------------------------------------

def _late(app, rw):
    """Booked on day 6 at 18:00: later than the seven days of the request (day 7, 08:00 + a few minutes of the scene)."""
    return booked(app, rw, slots=(vn_ts(6, 18),))


def test_a_future_visit_holds_the_request_open_past_its_date(app, rw):
    s = _late(app, rw)
    now = rw.at(7, 9)
    assert now > rw.rr(s.rid)["expires_at"]
    rw.renter.expire_requests(now=now)
    row = rw.rr(s.rid)
    assert row["status"] == "chosen" and row["phone"] == CONTACT


def test_it_expires_one_day_after_the_last_visit_to_the_second(app, rw):
    s = _late(app, rw)
    end = vn_ts(7, 18)
    rw.clock.t = end - 1
    rw.renter.expire_requests(now=rw.clock.t)
    assert rw.rr(s.rid)["status"] == "chosen"
    rw.clock.t = end
    rw.renter.expire_requests(now=rw.clock.t)
    row = rw.rr(s.rid)
    assert row["status"] == "expired" and row["phone"] is None and row["contact_channel"] is None


def test_a_chosen_request_with_no_visit_expires_on_its_date(app, rw):
    s = stage(app, rw)
    rw.clock.t = rw.rr(s.rid)["expires_at"]
    rw.renter.expire_requests(now=rw.clock.t)
    row = rw.rr(s.rid)
    assert row["status"] == "expired" and row["phone"] is None and row["contact_channel"] is None


def test_an_early_visit_does_not_shorten_the_seven_days(app, rw):
    s = booked(app, rw)
    now = rw.at(3, 9)
    rw.renter.expire_requests(now=now)
    assert rw.rr(s.rid)["status"] == "chosen"


def test_a_cancelled_visit_holds_nothing(app, rw):
    s = _late(app, rw)
    assert cancel_viewing(app, rw, "bot", s.viewing_id)
    now = rw.at(7, 9)
    rw.renter.expire_requests(now=now)
    assert rw.rr(s.rid)["status"] == "expired"


def test_the_match_closing_first_leaves_the_visit_and_the_number_alone(app, rw):
    """match_requests closes itself after 7 days: the real job, in the real order."""
    s = _late(app, rw)
    rw.at(7, 9)
    assert rw.match.expire_old_requests() >= 1
    assert rw.mrow(s.mr)["status"] == "closed"
    row = rw.rr(s.rid)
    assert row["status"] == "chosen" and row["phone"] == CONTACT and row["contact_channel"] == "phone"
    assert rw.viewings(L)[0]["status"] == "scheduled" and rw.intent(s.rid, L)["status"] == "booked"


def test_sync_closed_then_finishes_it_after_the_visit(app, rw):
    s = _late(app, rw)
    rw.at(7, 9)
    rw.match.expire_old_requests()
    rw.at(7, 18)
    prod("db.renter_owner").sync_closed(now=rw.clock.t)
    row = rw.rr(s.rid)
    assert row["status"] in ("expired", "closed") and row["phone"] is None and row["contact_channel"] is None


def test_the_match_closing_on_a_chosen_request_with_no_visit_ends_it(app, rw):
    s = stage(app, rw)
    rw.at(7, 9)
    rw.match.expire_old_requests()
    row = rw.rr(s.rid)
    assert row["status"] == "expired" and row["phone"] is None and row["contact_channel"] is None


# ---- deleting the number -------------------------------------------------------------------------------------------

def _closed(rw, s):
    assert rw.rules.close_request_for(RENTER_TG, s.rid, rw.clock.t) == "closed"


def _expired_one(rw, s):
    assert rw.renter.expire_request(s.rid, now=rw.clock.t)


def _expired_all(rw, s):
    rw.clock.t = rw.rr(s.rid)["expires_at"]
    rw.renter.expire_requests(now=rw.clock.t)


@pytest.mark.parametrize("end", [_closed, _expired_one, _expired_all], ids=["closed", "expired one", "expired all"])
def test_every_way_out_deletes_the_number_and_the_channel(app, rw, end):
    s = stage(app, rw)
    end(rw, s)
    row = rw.rr(s.rid)
    assert row["status"] in ("closed", "expired")
    assert row["phone"] is None and row["contact_channel"] is None


@pytest.mark.parametrize("end", [_closed], ids=["closed"])
def test_the_number_leaves_the_client_of_the_broker_who_booked(app, rw, end):
    """Changed 05/11/2026 for S5 (owner decisions 04/11 + 05/11, .coord/clientbot/s5-s12-spec.md sections 1, 2, 9).

    Was test_the_number_stays_in_the_client_of_the_broker_who_booked, which asserted the number stayed on the broker's
    client card after the request closed or expired. S5 reversed that: when a request ends every broker loses the
    renter's number; only the log stays (the card itself, the viewing row, the intent with contact_released_at).

    Narrowed 24/11/2026 (UX-FIX 7.2 rule b, docs/specs/ux-fix-2026-11-23.md ~280 and ~306-312): only the renter closing
    her own request BEFORE the viewing hour still takes the number (the future visit is cancelled with origin renter).
    The "expired one" case moved to test_an_expired_request_leaves_the_number_with_the_broker_who_booked."""
    s = booked(app, rw)
    assert rw.clients(L)[0]["phone"] == CONTACT, "control: the confirm put the number on the card"
    end(rw, s)
    assert rw.rr(s.rid)["phone"] is None
    cards = rw.clients(L)
    assert len(cards) == 1, "the card itself is kept"
    assert not cards[0]["phone"] and CONTACT not in json.dumps(dict(cards[0]), ensure_ascii=False, default=str)
    assert rw.intent(s.rid, L)["contact_released_at"] is not None, "the log of the release stays"


def test_an_expired_request_leaves_the_number_with_the_broker_who_booked(app, rw):
    """Khanh 24/11/2026 (UX-FIX 7.2 rule b4, M2; docs/specs/ux-fix-2026-11-23.md ~280, ~312, ~334): when the request
    expires, a broker who confirmed a viewing KEEPS the renter's number, even when the viewing was still ahead (that
    viewing is cancelled with an origin other than "renter"). Only the renter's own copy on the request is deleted."""
    s = booked(app, rw)
    assert rw.clients(L)[0]["phone"] == CONTACT, "control: the confirm put the number on the card"
    _expired_one(rw, s)
    row = rw.rr(s.rid)
    assert row["status"] == "expired"
    assert row["phone"] is None and row["contact_channel"] is None, "the renter's own copy still goes"
    cards = rw.clients(L)
    assert len(cards) == 1 and cards[0]["phone"] == CONTACT, "the broker who confirmed keeps the number"
    assert rw.intent(s.rid, L)["contact_released_at"] is not None, "the log of the release stays"


def test_a_closed_request_of_another_status_also_loses_the_number(app, rw):
    rid = rw.request()
    assert "contact_channel" in rw.columns("renter_requests")
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_requests SET phone=?, contact_channel='zalo' WHERE id=?", (CONTACT, rid))
        conn.commit()
    rw.rules.close_request_for(RENTER_TG, rid, rw.clock.t)
    assert rw.rr(rid)["phone"] is None and rw.rr(rid)["contact_channel"] is None


# ---- lock ---------------------------------------------------------------------------------------------------------

CHANGE = {"changes": {"max_price": 14_000_000}}


def test_a_page_opened_before_sending_cannot_save_afterwards(app, rw):
    rid, _, _ = rw.scene()
    assert app.call("GET", "/api/renter/request/" + rid, uid=RENTER_TG)[0] == 200    # opened while editable
    pick_homes(app, rid, L)
    assert post_times(app, rid)[0] == 200
    before = rw.rr(rid)["parsed_fields"]
    status, body = app.call("PUT", "/api/renter/request/" + rid, uid=RENTER_TG, body=CHANGE)
    assert status == 409 and body["error"] == "not_editable", (status, body)
    assert rw.rr(rid)["parsed_fields"] == before


def test_the_count_of_brokers_is_locked_too(app, rw):
    # LEADPRIO L6 (owner 2/11): the renter's 3/5/10 choice is gone, so there is no count left to lock.
    # That a cap cannot be changed on bot or web is pinned in tests/acceptance/leadprio.
    assert not hasattr(rw.rules, "set_max_brokers")


def test_closing_stays_open_at_chosen(app, rw):
    s = stage(app, rw)
    assert rw.status(s.rid)["editable"] is False and rw.status(s.rid)["reason"] == "chosen"
    assert rw.rules.close_request_for(RENTER_TG, s.rid, rw.clock.t) == "closed"


def test_control_a_new_broker_is_told_while_the_request_is_open(app, rw):
    rid, mr, _ = rw.scene()
    rw.home(N1, 11_500_000)
    rw.dispatch()
    assert rw.lead_row(mr, N1) is not None


def test_dispatch_finds_no_new_brokers_after_sending(app, rw):
    s = stage(app, rw)
    rw.home(N1, 11_500_000)
    rw.dispatch()
    rw.clock.advance(hours=2)
    rw.dispatch()
    assert rw.lead_row(s.mr, N1) is None


def test_a_broker_already_told_can_still_hold_and_propose(app, rw):
    rw.named_broker(N1)
    rid, mr, _ = rw.scene()
    lid = rw.home(N1, 11_500_000)
    rw.dispatch()
    assert rw.lead_row(mr, N1) is not None
    pick_homes(app, rid, L)
    assert post_times(app, rid)[0] == 200
    held = rw.match.hold_slot(mr, N1)
    assert held["kind"] == "held", held
    rw.offer(N1, mr, [lid])
    assert any(h["price_vnd"] == 11_500_000 for h in page_of(app, rid)["homes"])


def test_a_late_offer_still_earns_the_renter_a_message(app, rw):
    rw.named_broker(N1)
    rid, mr, _ = rw.scene()
    lid = rw.home(N1, 11_500_000)
    rw.dispatch()
    rw.at(0, 8, 20)
    bot = rw.tick()
    assert len(rw.told(bot)) == 1
    pick_homes(app, rid, L)
    assert post_times(app, rid)[0] == 200
    rw.offer(N1, mr, [lid])
    rw.at(0, 12)
    rw.tick(bot)
    assert [r["ref"] for r in rw.log(rid, "notice:proposals")] == ["1", "2"]


def test_the_request_does_not_reopen_for_a_second_active_one(app, rw):
    s = stage(app, rw)
    assert rw.rr(s.rid)["status"] == "chosen"
    assert rw.renter.get_active_request(RENTER_TG)["id"] == s.rid


def test_the_match_closing_alone_ends_a_chosen_request_with_no_visit(app, rw):
    """Only the match closes (the renter's own date is not reached): sync_closed must finish the chosen request."""
    s = stage(app, rw)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE match_requests SET status='closed', closed_reason='expired' WHERE id=?", (s.mr,))
        conn.commit()
    assert rw.rr(s.rid)["status"] == "chosen"
    prod("db.renter_owner").sync_closed(now=rw.clock.t)
    row = rw.rr(s.rid)
    assert row["status"] == "expired" and row["phone"] is None and row["contact_channel"] is None


def test_a_cancelled_visit_carries_no_hour(app, rw):
    s = _late(app, rw)
    assert cancel_viewing(app, rw, "bot", s.viewing_id)
    assert rw.intent(s.rid, L)["status"] == "cancelled" and rw.intent(s.rid, L)["slot_at"] is None


def test_a_second_cancel_of_the_same_booking_is_refused_and_tells_nobody_again(app, rw):
    s = booked(app, rw)
    key = broker_key(page_of(app, s.rid), NAMES[L])
    assert _cancel(app, s.rid, key)[0] == 200
    queued = rw.q("SELECT 1 FROM send_queue WHERE kind='renter_viewing_cancelled'")
    status, body = _cancel(app, s.rid, key)
    assert status == 409 and body.get("error") == "not_booked", (status, body)
    assert rw.q("SELECT 1 FROM send_queue WHERE kind='renter_viewing_cancelled'") == queued


# The mutation runner names tests only from the eight files it knows. These 13d tests live in test_cb3_gate_r4.py;
# they are re-exported here so MUTATIONS.md can name them. (Cleaner fix: add "r4" to ABBR in run_mutations_cb3.py.)
from test_cb3_gate_r4 import (  # noqa: E402,F401
    test_a_broker_is_asked_again_only_once,
    test_a_broker_asked_again_is_reminded_again,
    test_booking_again_on_a_telegram_contact_makes_no_second_client,
    test_booking_the_same_broker_again_goes_the_whole_way,
    test_the_renter_is_not_told_of_her_own_cancel,
    FAR as FAR_NIGHT, close as _close_request, ticks as _ticks, says as _says,
)


def test_closing_the_request_tells_the_renter_nothing_about_her_own_visit_cancel(app, rw):
    """13d: only the broker side tells the renter of a cancel. Closing her own request cancels the future visit
    with origin renter; that must not queue notice:viewing_changed to her."""
    s = booked(app, rw, uids=(L,))
    rw.deliver()
    _close_request(rw, s.rid)
    told = rw.told(_ticks(rw, rw.bot()))
    assert not [t for t in told if _says(t, "notice_viewing_cancelled", "vi") or _says(t, "notice_viewing_changed", "vi")], told
    assert not rw.q("SELECT 1 FROM renter_message_queue WHERE request_id=? AND kind='notice:viewing_changed'", s.rid)


def test_a_night_renter_close_reaches_the_broker_at_once(app, rw):
    """13d: the cancel to the broker (renter_viewing_cancelled) is the one message that ignores 22:00-07:00."""
    s = booked(app, rw, uids=(L,), slots=FAR_NIGHT)
    rw.deliver()
    rw.tick()
    rw.at(0, 23, 30)
    _close_request(rw, s.rid)
    bot = rw.deliver(rw.bot())
    assert len([c for c in bot.calls if c["chat_id"] == L and c["method"] == "send_message"]) == 1, bot.calls
