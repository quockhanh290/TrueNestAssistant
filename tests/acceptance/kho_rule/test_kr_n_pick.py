"""Decision 23: B takes or leaves each home the renter asked him about. Spec 2.M, 4.5.

X: B (L) asks 12, A (T) asks 11. Y: B's other home at 9. No wording and no button label is pinned.
`listing_ids` in the confirm body are the homes B takes. Without the field he takes all of them, as today.
"""
import inspect
import json
from types import SimpleNamespace

import pytest

from khorule_ask_harness import (  # noqa: F401
    L, M, PICK, RENTER_TG, SLOTS, T, THIRD, agreements, app, confirm_at, decline, homes, no_ops_send, offered, pair,
    post_times, prod, put, refused, resave, rw, scheduled, together, view,
)
from cb3_harness import H, leaks  # after the KHO harness, which puts its folder on sys.path

X_AT, Y_AT = 11 * M, 9 * M


def two_homes(app, rw, y_needs_agreement=False):
    """The renter asked for X and Y and sent her times."""
    made = {}

    def build(rw):
        made["x"], made["x_low"] = pair(rw)
        if y_needs_agreement:
            made["y"] = put(rw, L, int(9.5 * M), ["y-1", "y-2"])
            made["y_low"] = put(rw, THIRD, Y_AT, ["y-1", "y-2"])
        else:
            made["y"] = put(rw, L, Y_AT)
        return made["x"], made["x_low"]
    s = scheduled(app, rw, build=build)
    assert kept_by_b(rw, s.rid) == sorted([made["x"], made["y"]]), "B is asked about both homes"
    return SimpleNamespace(rid=s.rid, slots=s.slots, **made)


def kept_by_b(rw, rid):
    return sorted(r["listing_id"] for r in rw.shortlist(rid) if r["broker_id"] == L)


def viewed(rw, uid=L):
    [row] = rw.viewings(uid)
    return sorted(json.loads(row["listing_ids"]))


def take_y(app, rw, s):
    status, body = confirm_at(app, s.rid, L, s.slots[0], chosen=[s.y])
    assert status == 200, body
    assert viewed(rw) == [s.y]


# ---- each home by itself

def test_n_decision_23_the_screen_lists_each_home_to_choose(app, rw):
    s = two_homes(app, rw)
    got = {h.get("listing_id"): h.get("agree_price_vnd") for h in homes(app, s.rid, L)}
    assert got == {s.x: X_AT, s.y: None}


def test_n_decision_23_leaving_x_still_takes_the_renter_to_y(app, rw):
    s = two_homes(app, rw)
    status, body = confirm_at(app, s.rid, L, s.slots[0], chosen=[s.y])
    assert status == 200 and body["ok"], body
    assert viewed(rw) == [s.y]
    intent = rw.intent(s.rid, L)
    assert intent["status"] == "booked" and intent["contact_released_at"]
    assert len(rw.clients(L)) == 1
    assert kept_by_b(rw, s.rid) == [s.y]
    assert agreements(rw, s.rid, L) == {}


def test_n_decision_23_x_alone_at_the_low_price(app, rw):
    s = two_homes(app, rw)
    assert confirm_at(app, s.rid, L, s.slots[0], {s.x: X_AT}, chosen=[s.x])[0] == 200
    assert (viewed(rw), kept_by_b(rw, s.rid)) == ([s.x], [s.x])
    assert agreements(rw, s.rid, L) == {s.x: X_AT}


@pytest.mark.parametrize("named_both", [False, True], ids=["no_field", "both_named"])
def test_n_decision_23_both_homes(app, rw, named_both):
    s = two_homes(app, rw)
    chosen = [s.x, s.y] if named_both else None
    assert confirm_at(app, s.rid, L, s.slots[0], {s.x: X_AT}, chosen=chosen)[0] == 200
    assert viewed(rw) == sorted([s.x, s.y])
    assert agreements(rw, s.rid, L) == {s.x: X_AT}


def test_n_decision_23_each_home_has_its_own_price(app, rw):
    s = two_homes(app, rw, y_needs_agreement=True)
    assert {h.get("listing_id"): h.get("agree_price_vnd") for h in homes(app, s.rid, L)} == {s.x: X_AT, s.y: Y_AT}
    refused(app, rw, s.rid, L, s.slots[0], {s.y: X_AT}, chosen=[s.y])
    refused(app, rw, s.rid, L, s.slots[0], {s.x: X_AT}, chosen=[s.y])
    assert confirm_at(app, s.rid, L, s.slots[0], {s.y: Y_AT}, chosen=[s.y])[0] == 200
    assert viewed(rw) == [s.y]
    assert agreements(rw, s.rid, L) == {s.y: Y_AT}


def test_n_decision_23_choosing_x_still_needs_its_price(app, rw):
    s = two_homes(app, rw)
    refused(app, rw, s.rid, L, s.slots[0], chosen=[s.x, s.y])
    refused(app, rw, s.rid, L, s.slots[0], chosen=[s.x])
    take_y(app, rw, s)                                       # a refusal does not use up his one answer


def test_n_decision_23_a_price_for_a_home_left_out_is_no_agreement(app, rw):
    s = two_homes(app, rw)
    before = rw.snapshot(s.rid)
    status, body = confirm_at(app, s.rid, L, s.slots[0], {s.x: X_AT}, chosen=[s.y])
    if status == 200:
        assert (viewed(rw), kept_by_b(rw, s.rid)) == ([s.y], [s.y])
    else:
        assert status in (400, 409) and rw.snapshot(s.rid) == before, body
    assert agreements(rw, s.rid, L) == {}


def test_n_decision_23_the_rule_is_in_the_shared_function(app, rw):
    s = two_homes(app, rw)
    confirm = prod("renter.renter_schedule").confirm
    assert "listing_ids" in inspect.signature(confirm).parameters
    rw.bind()
    _body, status = confirm(L, s.rid, s.slots[0], path=rw.path, listing_ids=[s.y])
    assert status == 200
    assert viewed(rw) == [s.y]


# ---- no home, or a wrong one

def test_n_decision_23_no_home_chosen_takes_no_renter(app, rw):
    s = two_homes(app, rw)
    refused(app, rw, s.rid, L, s.slots[0], chosen=[])
    assert rw.viewings(L) == rw.clients(L) == []
    assert rw.intent(s.rid, L)["contact_released_at"] is None


def test_n_decision_23_declining_everything_is_still_there(app, rw):
    s = two_homes(app, rw)
    assert decline(app, s.rid, L)[0] == 200
    assert rw.intent(s.rid, L)["status"] == "declined" and rw.viewings(L) == rw.clients(L) == []
    refused(app, rw, s.rid, L, s.slots[0], chosen=[s.y])


WRONG = ["text", "empty_text", "true", "object", "number_inside", "null_inside", "unknown", "other_brokers_copy",
         "with_a_stranger", "own_home_not_asked", "with_own_home_not_asked"]


@pytest.mark.parametrize("how", WRONG)
def test_n_decision_23_a_wrong_choice_writes_nothing(app, rw, how):
    s = two_homes(app, rw)
    spare = put(rw, L, 8 * M)                                # his own listing that this renter never asked about
    chosen = {"text": s.y, "empty_text": "", "true": True, "object": {s.y: True}, "number_inside": [7], "null_inside": [None],
              "unknown": ["tg:nothere"], "other_brokers_copy": [s.x_low], "with_a_stranger": [s.y, s.x_low],
              "own_home_not_asked": [spare], "with_own_home_not_asked": [s.y, spare]}[how]
    before = rw.snapshot(s.rid)
    status, body = confirm_at(app, s.rid, L, s.slots[0], {s.x: X_AT}, chosen=chosen)
    assert status in (400, 404, 409), (status, body)         # 404: the ownership check of every route
    assert rw.snapshot(s.rid) == before and not leaks(body), body
    take_y(app, rw, s)


@pytest.mark.parametrize("how", ["none", "text", "other_brokers_copy", "own_home_not_asked"])
def test_n_decision_23_the_shared_function_refuses_a_wrong_choice(app, rw, how):
    """The bot has no ownership check of the web server: the function itself refuses."""
    s = two_homes(app, rw)
    spare = put(rw, L, 8 * M)
    chosen = {"none": [], "text": s.y, "other_brokers_copy": [s.x_low], "own_home_not_asked": [spare]}[how]
    confirm = prod("renter.renter_schedule").confirm
    assert "listing_ids" in inspect.signature(confirm).parameters
    before = rw.snapshot(s.rid)
    rw.bind()
    _body, status = confirm(L, s.rid, s.slots[0], path=rw.path, listing_ids=chosen)
    assert status in (400, 404, 409)
    assert rw.snapshot(s.rid) == before


# ---- taps and other people

def test_n_decision_23_a_second_tap_changes_nothing(app, rw):
    s = two_homes(app, rw)
    take_y(app, rw, s)
    after = rw.snapshot(s.rid)
    confirm_at(app, s.rid, L, s.slots[0], chosen=[s.y])
    assert rw.snapshot(s.rid) == after


def test_n_decision_23_a_second_choice_does_not_add_the_home_he_left(app, rw):
    s = two_homes(app, rw)
    take_y(app, rw, s)
    after = rw.snapshot(s.rid)
    for slot in (s.slots[0], s.slots[2]):
        for chosen in ([s.x], [s.x, s.y]):
            assert confirm_at(app, s.rid, L, slot, {s.x: X_AT}, chosen=chosen)[0] == 409
    assert rw.snapshot(s.rid) == after and agreements(rw, s.rid, L) == {}


def test_n_decision_23_two_different_taps_at_once_write_one_choice(app, rw):
    s = two_homes(app, rw)
    threads, out = together(lambda: confirm_at(app, s.rid, L, s.slots[0], chosen=[s.y]),
                            lambda: confirm_at(app, s.rid, L, s.slots[0], {s.x: X_AT}, chosen=[s.x]))
    for thread in threads:
        thread.join(20)
    assert all(out), "both taps answered"
    assert sorted(status for status, _ in out) == [200, 409]
    y_won = out[0][0] == 200
    assert viewed(rw) == kept_by_b(rw, s.rid) == ([s.y] if y_won else [s.x])
    assert agreements(rw, s.rid, L) == ({} if y_won else {s.x: X_AT})


@pytest.mark.parametrize("who", ["uninvited_broker", "the_other_broker", "the_renter", "nobody"])
def test_n_decision_23_somebody_else_cannot_choose_for_b(app, rw, who):
    s = two_homes(app, rw)
    before = rw.snapshot(s.rid)
    if who in ("uninvited_broker", "the_other_broker"):
        uid = H if who == "uninvited_broker" else T
        status, body = confirm_at(app, s.rid, uid, s.slots[0], {s.x: X_AT}, chosen=[s.y])
    else:                                                    # signed by the client bot, or not signed
        uid = RENTER_TG if who == "the_renter" else None
        status, body = app.call("POST", PICK + s.rid + "/confirm", uid=uid,
                                body={"slot_at": s.slots[0], "listing_ids": [s.y]})
    assert status in (400, 401, 403, 404, 409), body
    assert rw.snapshot(s.rid) == before
    take_y(app, rw, s)                                       # and B can still answer


def test_n_decision_23_a_taken_hour_drops_no_home(app, rw):
    s = two_homes(app, rw)
    assert confirm_at(app, s.rid, T, s.slots[0])[0] == 200
    before = rw.snapshot(s.rid)
    assert confirm_at(app, s.rid, L, s.slots[0], chosen=[s.y])[0] == 409
    assert rw.snapshot(s.rid) == before
    assert confirm_at(app, s.rid, L, s.slots[2], chosen=[s.y])[0] == 200
    assert viewed(rw) == [s.y]


# ---- what the others see afterwards

def test_n_decision_23_a_still_has_x(app, rw):
    s = two_homes(app, rw)
    take_y(app, rw, s)
    assert rw.intent(s.rid, T)["status"] == "pending"
    assert confirm_at(app, s.rid, T, s.slots[2])[0] == 200
    assert viewed(rw, T) == [s.x_low]


def test_n_decision_23_the_renter_is_not_promised_x_by_b(app, rw):
    s = two_homes(app, rw)
    offered(app, s.rid)
    take_y(app, rw, s)
    rw.bind()
    schedule = prod("renter.renter_schedule")
    [code] = [r["code"] for r in rw.q("SELECT code FROM renter_offer_codes WHERE request_id=? AND kind='home'"
                                      " AND target=?", s.rid, s.y)]
    [booking] = schedule.booked_page(RENTER_TG, s.rid, path=rw.path)["bookings"]
    assert [home["key"] for home in booking["homes"]] == [code]
    [logged] = schedule.contacts_page(RENTER_TG, s.rid, path=rw.path)["items"]
    assert len(logged["homes"]) == 1


def test_n_decision_23_the_notice_to_the_renter_holds_the_homes_taken(app, rw):
    s = two_homes(app, rw)
    take_y(app, rw, s)
    found = rw.q("SELECT payload FROM renter_message_queue WHERE request_id=? AND kind='notice:booked'", s.rid)
    assert [json.loads(r["payload"])["listing_ids"] for r in found] == [[s.y]]


@pytest.mark.parametrize("step", ["times", "offers"])
def test_n_decision_23_saving_again_does_not_bring_x_back(app, rw, step):
    s = two_homes(app, rw)
    take_y(app, rw, s)
    if step == "times":
        assert post_times(app, s.rid)[0] == 200
    else:
        resave(app, s.rid)
    assert (viewed(rw), kept_by_b(rw, s.rid)) == ([s.y], [s.y])
    assert rw.intent(s.rid, L)["status"] == "booked" and rw.intent(s.rid, T)["status"] == "pending"


# ---- the save of the offers screen (renter_offers.save_shortlist)

def test_n_resave_keeps_both_homes_of_b(app, rw):
    """B has a visible card (Y) as well, so his invitation lives on: X must not fall out of it."""
    s = two_homes(app, rw)
    resave(app, s.rid)
    assert kept_by_b(rw, s.rid) == sorted([s.x, s.y])
    assert rw.intent(s.rid, L)["status"] == "pending"
