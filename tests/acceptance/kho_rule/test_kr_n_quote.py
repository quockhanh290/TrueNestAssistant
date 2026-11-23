"""Decision 22: the price B is offered is the one the renter saw when she pressed "Xin xem". B is asked once.

Spec 2.M, 4.5. L = B (asks 12), T = A (asks 11). No wording is pinned.
"""
import pytest

from khorule_ask_harness import (  # noqa: F401
    L, M, OTHER_TG, SLOTS, T, THIRD, agreements, app, ask_all, confirm_at, homes, named, no_ops_send, pair,
    post_times, prod, put, refused, resave, rw, scheduled, sql,
)
from khorule_renter_harness import age_ask, ban, label

AT = 11 * M
NOW_COSTS = {"lower": 10.5, "rise": 11.5, "rise_above_b": 12.5, "far_below": 5, "b_raised_his_own": 12.5,
             "a_cheaper_third": 10.5}
CHANGES = [*NOW_COSTS, "rented", "deleted", "banned", "hidden"]


def change(rw, dear, cheap, how):
    if how == "a_cheaper_third":
        label(rw, cheap, put(rw, THIRD, int(NOW_COSTS[how] * M)))
    elif how in NOW_COSTS:
        lid = dear if how == "b_raised_his_own" else cheap
        sql(rw, "UPDATE tg_listings SET parsed=json_set(parsed, '$.price_vnd', ?) WHERE id=?",
            (int(NOW_COSTS[how] * M), lid))
    elif how == "banned":
        ban(rw, T)
    elif how == "hidden":
        age_ask(rw, cheap)
    else:
        rw.set_status(cheap, how)


def asked_then(app, rw, how, when):
    named(rw)
    dear, cheap = pair(rw)
    rid = rw.request()
    ask_all(app, rid)
    if when == "before_the_times":
        change(rw, dear, cheap, how)
    status, body = post_times(app, rid)
    assert status == 200, (status, body)
    if when == "after_the_times":
        change(rw, dear, cheap, how)
    return rid, dear, cheap


def invited_at(app, rid):
    return [(h.get("listing_id"), h.get("agree_price_vnd")) for h in homes(app, rid, L)]


def messages(bot, uid):
    return [c for c in bot.calls if c["method"] == "send_message" and c["chat_id"] == uid]


@pytest.mark.parametrize("when", ["before_the_times", "after_the_times"])
@pytest.mark.parametrize("how", CHANGES)
def test_n_decision_22_the_invited_price_stays_the_one_the_renter_saw(app, rw, how, when):
    rid, dear, _cheap = asked_then(app, rw, how, when)
    assert invited_at(app, rid) == [(dear, AT)]
    status, body = confirm_at(app, rid, L, SLOTS[0], {dear: AT})
    assert status == 200, body
    assert agreements(rw, rid, L) == {dear: AT}


@pytest.mark.parametrize("how", CHANGES)
def test_n_decision_22_the_price_of_now_is_not_an_agreement(app, rw, how):
    rid, dear, _cheap = asked_then(app, rw, how, "after_the_times")
    refused(app, rw, rid, L, SLOTS[0])
    refused(app, rw, rid, L, SLOTS[0], {dear: int(NOW_COSTS.get(how, 12) * M)})
    assert invited_at(app, rid) == [(dear, AT)]


def test_n_decision_22_the_price_is_written_at_the_press(app, rw):
    named(rw)
    dear, _cheap = pair(rw)
    rid = rw.request()
    ask_all(app, rid)                                        # no times yet, no broker was told
    rw.table("renter_ask_prices")
    found = rw.q("SELECT quoted_price_vnd FROM renter_ask_prices WHERE request_id=? AND broker_id=? AND listing_id=?",
                 rid, L, dear)
    assert [r["quoted_price_vnd"] for r in found] == [AT]


@pytest.mark.parametrize("how", ["lower", "rise", "rented"])
def test_n_decision_22_b_is_asked_once(app, rw, how):
    s = scheduled(app, rw)
    bot = rw.deliver()
    assert len(messages(bot, L)) == 1, "fixture: B was asked"
    change(rw, s.dear, s.cheap, how)
    rw.deliver(bot)
    assert len(messages(bot, L)) == 1
    assert invited_at(app, s.rid) == [(s.dear, AT)]


@pytest.mark.parametrize("how", ["lower", "rise"])
def test_n_decision_22_pressing_again_does_not_ask_b_again(app, rw, how):
    s = scheduled(app, rw)
    bot = rw.deliver()
    change(rw, s.dear, s.cheap, how)
    ask_all(app, s.rid)
    rw.deliver(bot)
    assert len(messages(bot, L)) == 1
    assert invited_at(app, s.rid) == [(s.dear, AT)]


@pytest.mark.parametrize("step", ["times", "offers"])
@pytest.mark.parametrize("how", ["lower", "rise"])
def test_n_decision_22_saving_again_does_not_reprice(app, rw, how, step):
    s = scheduled(app, rw)
    change(rw, s.dear, s.cheap, how)
    if step == "times":
        assert post_times(app, s.rid)[0] == 200
    else:
        resave(app, s.rid)
    assert rw.intent(s.rid, L)["status"] == "pending"
    assert invited_at(app, s.rid) == [(s.dear, AT)]


def test_n_decision_22_the_next_renter_gets_the_price_he_saw(app, rw):
    s = scheduled(app, rw)
    change(rw, s.dear, s.cheap, "lower")
    other = rw.request(tg=OTHER_TG)
    ask_all(app, other, uid=OTHER_TG)
    status, body = post_times(app, other, contact="0900000000", uid=OTHER_TG)
    assert status == 200, body
    assert invited_at(app, s.rid) == [(s.dear, AT)]
    assert invited_at(app, other) == [(s.dear, int(10.5 * M))]
