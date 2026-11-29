"""SIMFIX 1: one broker cannot be booked twice within an hour by two different renters (sim yard, 3 renters at 09:00)."""
from types import SimpleNamespace

from cb3_harness import (CONTACT, L, RENTER_TG, SLOTS, app, booked, confirm, home_keys, page_of, post_shortlist,
                         post_times, rw, view, slot_states)


def second_renter(app, rw, tg):
    rid, mr, ids = rw.scene(tg=tg)
    page = page_of(app, rid, uid=tg)
    assert post_shortlist(app, rid, home_keys(page, L), uid=tg)[0] == 200
    assert post_times(app, rid, uid=tg)[0] == 200
    return SimpleNamespace(rid=rid)


def test_a_second_renter_cannot_take_the_hour_a_broker_already_holds(app, rw):
    first = booked(app, rw, uids=(L,))
    second = second_renter(app, rw, RENTER_TG + 1)
    assert second.rid != first.rid
    states = slot_states(view(app, second.rid, L)[1])
    assert states[first.slot] == "taken"
    status, body = confirm(app, second.rid, L, first.slot)
    assert status == 409 and body.get("error") == "slot_taken", (status, body)
    assert len(rw.viewings(L)) == 1


def test_a_second_renter_can_take_a_different_hour(app, rw):
    first = booked(app, rw, uids=(L,))
    second = second_renter(app, rw, RENTER_TG + 1)
    other = next(s for s in SLOTS if abs(s - first.slot) >= 3600)
    assert confirm(app, second.rid, L, other)[0] == 200
