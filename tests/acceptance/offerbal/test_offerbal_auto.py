"""OFFERBAL decision 3: after 2 hours with < 5 homes, TrueNest finds more brokers by itself (spec 2.3, B6/B7/B9/B10,
tests T6/T7; the owner's section 9 REPLACES the recommended options of 2.3):

  trigger = offer_stats(row, now)["count"] < 5 (near homes count) two hours after lead_rounds.first_sent_at of the
  current round (else opened_at). Then, in one run: (1) remind ONCE the brokers who were told and neither sent nor
  pressed «Không có căn hợp»; (2) invite ONCE the brokers with a close home (the near_match path); (3) if the round is
  full, open the next round for the remaining matching brokers. The renter is told with OB5. Nobody left to invite:
  the renter is told the truth (wording not approved yet: not pinned here). The renter's «Yêu cầu thêm» before the
  2 hours runs the same three steps at once and RESTARTS the 2-hour clock.

World: the NEARMATCH world (LEADPRIO rounds, one fake clock, fake bot, real dispatch/send ticks). The clock is moved,
never slept. The planner is renter.renter_notify.plan (spec 2.3: the rule lives right after the round_state block);
messages to the renter go out through feat_renter_outbox.renter_tick, to brokers through dispatch/send ticks.
"""
import sqlite3
import threading
from contextlib import closing

import pytest

from offerbal_harness import call_text, clock_start, max_round, ob  # noqa: F401
from near_harness import RENTER_TG, need, ok, w  # noqa: F401

MIN = 60
EXACT = [8201, 8202, 8203, 8204, 8205]      # the five who fill round 1
LEFT = 8206                                 # told in round 1, never answered
DECLINED = 8207                             # told, pressed «Không có căn hợp»
NEAR = 8211                                 # a close home only (price +5%)


def _rented(w, lid):
    with closing(sqlite3.connect(w.path)) as conn:
        conn.execute("UPDATE tg_listings SET status='rented' WHERE id=?", (lid,))
        conn.commit()


def full_round_three_homes(w, left=True, declined=False, near=True):
    """Round 1 full (5 brokers sent), 2 of the 5 homes rented since: 3 homes on the page (< 5)."""
    for uid in EXACT:
        w.home(uid, price=9_000_000)
    if left:
        w.home(LEFT, price=9_200_000)
    if declined:
        w.home(DECLINED, price=9_300_000)
    if near:
        w.home(NEAR, price=10_500_000)
    rid, mr, bot = w.ask()
    w.flush(bot)
    for uid in EXACT:
        assert ok(w.propose(uid, mr, w.homes[uid][0])), f"harness: broker {uid} could not send"
    if declined:
        from webapp import api
        _body, code = api.decline_lead(DECLINED, mr)
        assert code == 200, "harness: the declining broker was told the lead"
    for uid in EXACT[3:]:
        _rented(w, w.homes[uid][0])
    assert w.cap(mr) == 5 and max_round(w, mr) == 1
    assert count(w, rid) == 3, f"harness: 3 homes expected on the page, got {count(w, rid)}"
    return rid, mr, bot


def count(w, rid):
    from db import renter
    from renter import renter_offers
    return renter_offers.offer_stats(renter.get_request(rid), w.clock.t)["count"]


def run_at(w, bot, ts):
    """Everything the 30-second jobs do at ts: plan, broker dispatch/send, renter outbox."""
    w.at(ts)
    need("renter.renter_notify", "plan")(ts)
    w.flush(bot)
    w.renter_tick(bot)


def renter_texts(bot):
    return [call_text(c) for c in bot.to(RENTER_TG)]


def ob5_count(bot):
    return sum(1 for t in renter_texts(bot) if ob("OB5") in t)


# ---- T6: the rule fires once ------------------------------------------------------------------------------------------

def test_t6_two_hours_with_three_homes_opens_the_next_round_and_tells_the_renter_once(w):
    rid, mr, bot = full_round_three_homes(w)
    start = clock_start(w, mr)
    run_at(w, bot, start + 119 * MIN)
    assert max_round(w, mr) == 1 and ob5_count(bot) == 0, "119 minutes: not yet"
    run_at(w, bot, start + 121 * MIN)
    assert max_round(w, mr) == 2 and w.cap(mr) == 10, "section 9 step 3: the full round gets a next round"
    assert ob5_count(bot) == 1, ("section 9: the renter is told with OB5", renter_texts(bot)[-3:])
    run_at(w, bot, start + 121 * MIN)
    run_at(w, bot, start + 8 * 60 * MIN)
    assert max_round(w, mr) == 2, "no new answer, no new round: the rule does not repeat by itself"
    assert ob5_count(bot) == 1, "OB5 exactly once"


def test_t6_the_remaining_broker_is_reminded_once_and_the_declined_one_is_not(w):
    """Section 9 step 1: the broker told in round 1 who did not answer gets one reminder; the broker who pressed
    «Không có căn hợp» and the five who sent get nothing new from this rule."""
    _rid, mr, bot = full_round_three_homes(w, declined=True)
    start = clock_start(w, mr)
    run_at(w, bot, start + 119 * MIN)
    before = {uid: bot.count_to(uid) for uid in [LEFT, DECLINED] + EXACT}
    run_at(w, bot, start + 121 * MIN)
    run_at(w, bot, start + 10 * 60 * MIN)
    after = {uid: bot.count_to(uid) for uid in before}
    assert after[LEFT] - before[LEFT] == 1, ("one reminder to the silent broker", before[LEFT], after[LEFT])
    assert after[DECLINED] == before[DECLINED], "a broker who said «Không có căn hợp» is not reminded"


def test_t6_close_brokers_are_invited_once(w):
    """Section 9 step 2: the close broker (price +5%) gets a lead only through the rule, once."""
    _rid, mr, bot = full_round_three_homes(w)
    start = clock_start(w, mr)
    run_at(w, bot, start + 119 * MIN)
    assert NEAR not in w.led(mr), "harness: a close broker is not led by itself"
    run_at(w, bot, start + 121 * MIN)
    assert NEAR in w.led(mr), "section 9 step 2: the close broker is invited"
    leads = [r for r in w.queue_rows(mr) if r["kind"] == "renter_lead" and r["broker_id"] == NEAR]
    run_at(w, bot, start + 10 * 60 * MIN)
    again = [r for r in w.queue_rows(mr) if r["kind"] == "renter_lead" and r["broker_id"] == NEAR]
    assert len(again) == len(leads) == 1, (len(leads), len(again))


def test_t6_the_page_shows_ob5_after_the_rule_and_not_before(w):
    """Bot = mini app: the offers page says the same thing as the OB5 message (mock 07). Contract chosen here:
    offers_page()["request"]["auto_more"] is truthy once the rule ran for this request, falsy before."""
    rid, mr, bot = full_round_three_homes(w)
    get_offers = need("webapp.api_renter", "get_offers")
    start = clock_start(w, mr)
    run_at(w, bot, start + 119 * MIN)
    body, code = get_offers(RENTER_TG, rid, w.clock.t)
    assert code == 200 and not body["request"].get("auto_more"), body.get("request")
    run_at(w, bot, start + 121 * MIN)
    body, code = get_offers(RENTER_TG, rid, w.clock.t)
    assert code == 200 and body["request"].get("auto_more"), body.get("request")


# ---- T6 negatives (one per test) -------------------------------------------------------------------------------------

def test_t6_five_homes_is_enough(w):
    rid, mr, bot = full_round_three_homes(w)
    for uid in EXACT[3:]:
        with closing(sqlite3.connect(w.path)) as conn:
            conn.execute("UPDATE tg_listings SET status='submitted' WHERE id=?", (w.homes[uid][0],))
            conn.commit()
    assert count(w, rid) == 5
    run_at(w, bot, clock_start(w, mr) + 121 * MIN)
    assert max_round(w, mr) == 1 and ob5_count(bot) == 0 and NEAR not in w.led(mr)


def test_t6_a_closed_request_is_left_alone(w):
    rid, mr, bot = full_round_three_homes(w)
    with closing(sqlite3.connect(w.path)) as conn:
        conn.execute("UPDATE renter_requests SET status='closed' WHERE id=?", (rid,))
        conn.commit()
    run_at(w, bot, clock_start(w, mr) + 121 * MIN)
    assert max_round(w, mr) == 1 and ob5_count(bot) == 0 and NEAR not in w.led(mr)


def test_b10_nobody_left_to_invite_tells_the_renter_the_truth_once_and_opens_nothing(w):
    """Section 9: 'no one left to invite' is said to the renter (new sentence, waiting for approval, so only: one new
    message, and it is not OB5); no round is opened for nobody."""
    _rid, mr, bot = full_round_three_homes(w, left=False, near=False)
    start = clock_start(w, mr)
    run_at(w, bot, start + 119 * MIN)
    before = len(renter_texts(bot))
    run_at(w, bot, start + 121 * MIN)
    run_at(w, bot, start + 8 * 60 * MIN)
    new = renter_texts(bot)[before:]
    assert len(new) == 1 and ob("OB5") not in new[0], new
    assert max_round(w, mr) == 1


# ---- T7: one core for the button and the rule ------------------------------------------------------------------------

def test_t7_two_planners_at_once_open_one_round(w):
    """B9. Two processes run the planner at the same second: one new round, one OB5."""
    _rid, mr, bot = full_round_three_homes(w)
    start = clock_start(w, mr)
    run_at(w, bot, start + 119 * MIN)
    ts = start + 121 * MIN
    w.at(ts)
    plan = need("renter.renter_notify", "plan")
    errors = []

    def go():
        try:
            plan(ts)
        except Exception as exc:      # a lost race may raise 'database is locked' only if nothing was written twice
            errors.append(exc)
    threads = [threading.Thread(target=go) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    w.flush(bot)
    w.renter_tick(bot)
    assert max_round(w, mr) == 2, (max_round(w, mr), errors)
    assert ob5_count(bot) == 1


def test_t7_more_before_two_hours_runs_the_three_steps_now_and_restarts_the_clock(w):
    """Section 9: «Yêu cầu thêm» at 30 minutes opens round 2, reminds the silent broker and invites the close one at
    once; the rule does NOT fire at 121 minutes after the first send (the 2 hours now count from the tap)."""
    rid, mr, bot = full_round_three_homes(w)
    start = clock_start(w, mr)
    run_at(w, bot, start + 25 * MIN)
    before_left = bot.count_to(LEFT)
    w.at(start + 30 * MIN)
    result = need("renter.renter_rules", "request_more")(RENTER_TG, rid, w.clock.t)
    assert result.get("ok"), result
    w.flush(bot)
    assert max_round(w, mr) == 2
    assert NEAR in w.led(mr), "section 9: the tap also invites the close brokers"
    assert bot.count_to(LEFT) - before_left == 1, "section 9: the tap also reminds the silent broker"
    run_at(w, bot, start + 121 * MIN)
    assert max_round(w, mr) == 2 and ob5_count(bot) == 0, "the clock restarted at the tap: nothing at 121 minutes"
