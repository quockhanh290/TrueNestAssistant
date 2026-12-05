"""LEADFIRST (Khanh 05/12/2026): Premium benefit "Được báo khách mới trước (vài giây)".

Benefit text: db/brokers.py plan_cards (premium benefits_vi) and db/bridge_tier.py C6.
Rule: when a new renter request matches several brokers and at least one of them is Premium, the Premium
brokers get the lead at once and the Free brokers N seconds later. N = settings LEAD_PRIORITY_DELAY_SECONDS
(default 5, 0 = off). PILOT_MODE counts everybody as Premium (db/gate.py effective_tier), so nobody waits.
A broker who is the only match is never slowed. The existing responder cap still applies: a Free lead that
is still waiting when the round is full is dropped by renter_scan.lead_still_due, as before.

Real path: renter request -> renter.feat_renter_dispatch.dispatch_tick (renter_scan.scan_request) ->
send_tick (send_queue.send_due) with the fake bot; one fake clock (reqedit/cb2b harness).
"""
import datetime as dt
import pathlib
import sys
from zoneinfo import ZoneInfo

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "acceptance" / "reqedit"))
from reqedit_harness import ADMIN, B1, B2, B3, rw  # noqa: E402,F401

VN = ZoneInfo("Asia/Ho_Chi_Minh")
KEY = "LEAD_PRIORITY_DELAY_SECONDS"


def _daytime(rw):
    # 10:00 Vietnam time: no renter/broker quiet hours move any row.
    rw.clock.t = dt.datetime(2026, 12, 10, 10, 0, tzinfo=VN).timestamp()


def _premium(rw, uid):
    rw.db.set_tier(uid, "premium", days=30)


def _setting(rw, value):
    from db import settings
    settings.set(KEY, value, ADMIN, source="test")


def _lead_sent_at(rw, mr, uid):
    row = rw.lead_row(mr, uid)
    assert row is not None, f"no renter_lead row for {uid}"
    return row["sent_at"] if row["status"] == "sent" else None


def _world(rw, premium=(), free=()):
    _daytime(rw)
    for uid in (*premium, *free):
        rw.lister(uid)
    for uid in premium:
        _premium(rw, uid)
    rid = rw.request()
    return rid, rw.mr_of(rid)


def test_setting_is_registered_money_group_default_5_range_0_60():
    from db import settings
    spec = settings.REGISTRY[KEY]
    assert (spec.type, spec.default, spec.group, spec.min, spec.max) == ("int", 5, "money", 0, 60)
    assert settings.get(KEY) == 5


def test_premium_gets_the_lead_at_once_and_free_n_seconds_later(rw):
    _rid, mr = _world(rw, premium=(B1,), free=(B2,))
    t0 = rw.clock.t
    bot = rw.bot()
    rw.send_ticks(bot, n=1)                       # t0 + 1.1 s
    assert len(rw.texts_to(bot, B1)) == 1
    assert rw.texts_to(bot, B2) == []
    rw.send_ticks(bot, n=3)                       # t0 + 4.4 s: still inside the 5 s head start
    assert rw.texts_to(bot, B2) == [], "Free got the lead before the Premium head start ended"
    rw.send_ticks(bot, n=2)                       # t0 + 6.6 s
    assert len(rw.texts_to(bot, B2)) == 1
    assert len(rw.texts_to(bot, B1)) == 1
    assert _lead_sent_at(rw, mr, B2) - t0 >= 5
    assert _lead_sent_at(rw, mr, B1) - t0 < 2


def test_delay_follows_the_setting(rw):
    _setting(rw, 20)
    _rid, mr = _world(rw, premium=(B1,), free=(B2,))
    t0 = rw.clock.t
    bot = rw.bot()
    rw.send_ticks(bot, n=10)                      # t0 + 11 s
    assert len(rw.texts_to(bot, B1)) == 1 and rw.texts_to(bot, B2) == []
    rw.send_ticks(bot, n=10)                      # t0 + 22 s
    assert len(rw.texts_to(bot, B2)) == 1
    assert _lead_sent_at(rw, mr, B2) - t0 >= 20


def test_zero_turns_the_head_start_off(rw):
    _setting(rw, 0)
    _rid, mr = _world(rw, premium=(B1,), free=(B2,))
    bot = rw.bot()
    rw.send_ticks(bot, n=1)
    assert len(rw.texts_to(bot, B1)) == 1
    assert len(rw.texts_to(bot, B2)) == 1


def test_pilot_mode_means_nobody_waits(rw):
    rw.pilot(True)
    _rid, mr = _world(rw, premium=(B1,), free=(B2,))
    bot = rw.bot()
    rw.send_ticks(bot, n=1)
    assert len(rw.texts_to(bot, B1)) == 1
    assert len(rw.texts_to(bot, B2)) == 1


def test_a_lone_free_broker_is_not_slowed(rw):
    _rid, mr = _world(rw, free=(B2,))
    bot = rw.bot()
    rw.send_ticks(bot, n=1)
    assert len(rw.texts_to(bot, B2)) == 1


def test_only_free_brokers_are_not_slowed(rw):
    # nobody has a head start to give, so nobody waits (unchanged behaviour for all-Free crowds)
    _rid, mr = _world(rw, free=(B2, B3))
    bot = rw.bot()
    rw.send_ticks(bot, n=1)
    assert len(rw.texts_to(bot, B2)) == 1
    assert len(rw.texts_to(bot, B3)) == 1


def test_two_premium_and_one_free(rw):
    _rid, mr = _world(rw, premium=(B1, B3), free=(B2,))
    bot = rw.bot()
    rw.send_ticks(bot, n=1)
    assert len(rw.texts_to(bot, B1)) == 1 and len(rw.texts_to(bot, B3)) == 1
    assert rw.texts_to(bot, B2) == []
    rw.send_ticks(bot, n=5)
    assert len(rw.texts_to(bot, B2)) == 1


def test_a_full_round_drops_the_waiting_free_lead_by_the_existing_cap_rule(rw):
    from db import settings
    settings.set("LEAD_BROKERS_PER_ROUND", 1, ADMIN, source="test")
    _rid, mr = _world(rw, premium=(B1,), free=(B2,))
    bot = rw.bot()
    rw.send_ticks(bot, n=1)
    assert len(rw.texts_to(bot, B1)) == 1
    rw.proposal(B1, mr)                            # the one slot of this round is taken
    rw.send_ticks(bot, n=6)
    assert rw.texts_to(bot, B2) == []
    assert rw.lead_row(mr, B2)["status"] == "failed"   # renter_scan.lead_still_due: held >= cap


def test_free_lead_is_not_dropped_when_the_round_still_has_room(rw):
    _rid, mr = _world(rw, premium=(B1,), free=(B2,))
    bot = rw.bot()
    rw.send_ticks(bot, n=1)
    rw.proposal(B1, mr)                            # 1 of 5 slots taken
    rw.send_ticks(bot, n=5)
    assert len(rw.texts_to(bot, B2)) == 1
