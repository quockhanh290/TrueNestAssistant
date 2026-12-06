"""FEEBLOCK, renter offers + viewing ask (spec sections 2.1, 2.3, 4).

Rule: a broker with a platform fee unpaid MORE THAN 7 whole days after the deal closed (the DEBTGATE measure,
db.deals.overdue_fees on branch claude/debtgate-01-12) takes no NEW TrueNest renter. Premium does not change it.
A renter who already has a booked viewing or an invitation sent with this broker before the debt went overdue keeps
that flow (Khanh 01/12, Q3; spec 4.3).

Measured on main 536daeb9: save_schedule already skips a broker with ANY unpaid fee (renter_schedule.py:475), but the
offers page (renter_offers._broker_rows) has no debt check, so a renter still sees and ticks the homes of a broker
who proposed before the debt.
"""
from feeblock_harness import (
    DAY, HOUR, L, NAMES, SLOTS, T, accept_all, app, booked, confirm, offer_names, owe, page_of, pay, pick_homes,
    post_shortlist, post_times, premium, rw, stage, viewing_asks,
)


def _scene(rw, app):
    accept_all(rw)
    rid, mr, ids = rw.scene()
    before = page_of(app, rid)
    assert NAMES[L] in offer_names(before) and NAMES[T] in offer_names(before), "fixture: Linh and Tuan proposed"
    return rid, before


def test_overdue_broker_is_not_on_the_offers_page_of_a_new_renter(rw, app):
    """2.1: Linh proposed while clean, then her fee went 8 days unpaid. A renter with no booking with her no longer
    sees her homes (hidden, not greyed: nothing on the page can be tapped that would fail later)."""
    rid, _ = _scene(rw, app)
    owe(rw, L, 8)
    page = page_of(app, rid)
    assert NAMES[L] not in offer_names(page)
    assert NAMES[T] in offer_names(page), "only the overdue broker leaves the page"


def test_overdue_brokers_old_home_key_cannot_be_shortlisted(rw, app):
    """2.1: a key read before the debt (an open tab) is refused; no shortlist row is written for that broker."""
    rid, before = _scene(rw, app)
    linh = [b for b in before["brokers"] if b["name"] == NAMES[L]][0]
    owe(rw, L, 8)
    status, _body = post_shortlist(app, rid, list(linh["home_keys"]))
    assert status != 200
    assert not [r for r in rw.shortlist(rid) if r["broker_id"] == L]


def test_overdue_broker_gets_no_viewing_ask_the_other_broker_does(rw, app):
    """2.3 (guard, green today through has_unpaid_debt): ticked before the debt, times sent after it."""
    rid, _ = _scene(rw, app)
    pick_homes(app, rid, L, T)
    owe(rw, L, 8)
    status, body = post_times(app, rid)
    assert status == 200, (status, body)
    asks = viewing_asks(rw, rid)
    assert T in asks and L not in asks


def test_premium_does_not_lift_the_block(rw, app):
    """Decision: Premium is exempt from the publish gate only; it still takes no new TrueNest renter."""
    rid, _ = _scene(rw, app)
    premium(rw, L)
    owe(rw, L, 8)
    assert NAMES[L] not in offer_names(page_of(app, rid))
    pick_homes(app, rid, T)
    status, _ = post_times(app, rid)
    assert status == 200 and L not in viewing_asks(rw, rid)


def test_paying_reopens_at_once(rw, app):
    """4.1: the moment the bill is approved (deal paid) the broker is back, no waiting for a job."""
    rid, _ = _scene(rw, app)
    deal = owe(rw, L, 8)
    pay(rw, deal)
    assert NAMES[L] in offer_names(page_of(app, rid))
    pick_homes(app, rid, L)
    status, body = post_times(app, rid)
    assert status == 200, (status, body)
    assert L in viewing_asks(rw, rid)


def test_a_fee_seven_days_and_some_hours_old_does_not_block(rw, app):
    """4.2 (Khanh 01/12, Q1: same 7-day grace as DEBTGATE). overdue_fees counts WHOLE days and blocks only
    days > 7, so 7 days 23 hours is still inside the grace. Red today: save_schedule blocks ANY unpaid fee."""
    rid, _ = _scene(rw, app)
    owe(rw, L, 7 + 23 * HOUR / DAY)
    assert NAMES[L] in offer_names(page_of(app, rid))
    pick_homes(app, rid, L)
    status, body = post_times(app, rid)
    assert status == 200, (status, body)
    assert L in viewing_asks(rw, rid)


def test_a_fee_eight_days_old_blocks(rw, app):
    """4.2: the 8th whole day is the first blocked one (boundary pair with the test above)."""
    rid, _ = _scene(rw, app)
    pick_homes(app, rid, L, T)
    owe(rw, L, 8)
    post_times(app, rid)
    assert L not in viewing_asks(rw, rid)


def test_ticked_inside_the_grace_then_crossed_the_mark_is_kept(rw, app):
    """FEEPAUSE 2 (Khanh 06/12/2026, replaces Q3 of 01/12 "not yet invited = cut"): the renter ticks Linh's homes while
    her fee is 7 days 23 hours old (still allowed), Linh passes the 7-day mark 2 hours later, then the renter sends her
    times. The renter is an existing client of Linh: her homes stay on the page and the viewing ask goes to her."""
    rid, _ = _scene(rw, app)
    owe(rw, L, 7 + 23 * HOUR / DAY)
    pick_homes(app, rid, L, T)
    rw.clock.advance(2 * HOUR)
    assert NAMES[L] in offer_names(page_of(app, rid))
    status, body = post_times(app, rid)
    assert status == 200, (status, body)
    asks = viewing_asks(rw, rid)
    assert T in asks and L in asks


def test_a_booked_viewing_is_not_cut(rw, app):
    """4.3 (Khanh 01/12, Q3): the viewing was confirmed before the debt went overdue; the renter keeps seeing that broker
    and the booking stays booked."""
    accept_all(rw)
    s = booked(app, rw, uids=(L, T), uid=L)
    owe(rw, L, 8)
    assert rw.intent(s.rid, L)["status"] == "booked"
    assert NAMES[L] in offer_names(page_of(app, s.rid))


def test_an_invitation_sent_before_the_debt_can_still_be_confirmed(rw, app):
    """4.3 (Khanh 01/12, Q3): Tuan got the viewing ask while clean; his fee goes overdue before he answers; his Confirm
    still works (the renter is mid-flow)."""
    accept_all(rw)
    s = stage(app, rw, uids=(L, T))
    owe(rw, T, 8)
    status, body = confirm(app, s.rid, T, s.slots[0])
    assert status == 200, (status, body)
    assert rw.intent(s.rid, T)["status"] == "booked"
