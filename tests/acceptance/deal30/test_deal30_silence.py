"""DEAL30 rule D10: broker silence. Ask, +24 h, +72 h, then a silence event (first ask + 96 h, accepted by Khanh 07/11);
a late answer is always taken and marks the event answered_late; an answer stops the nudges; >= 3 silences in 90 days
only raise a flag for Khanh, never a lock. ACCEPTANCE FILE: do not edit (R21). Owner decisions 07/11 points 9, 10.

Measured on 0ab7a90: the R2 question goes once (feat_remind_viewings.py:108-112, max_attempts=1) in the window
viewing + 2 h .. + 3 days (db/remind_viewings.py:39); there is no second ask and no silence record.
One fake clock (deal30_harness.Clock); all ticks at 12:00-12:10 Vietnam time, outside quiet hours (R12).
"""
import db
from deal30_harness import (OTHER, OWNER, at, callbacks, h, need, set_clock, tick, truenest_renter,  # noqa: F401
                            with_prefix)


def _asks_for(entries, vid):
    return [e for e in entries if any(c.startswith(("dov:", "dol:")) and vid in c for c in callbacks(e))]


def _ignore_all(h, last_day=4):
    tick(h, at(12, 5))
    for day in (1, 3, last_day):
        tick(h, at(12, 10, plus_days=day))


def test_broker_is_asked_at_0_24_72_hours_then_silence_is_recorded(h):
    lid = h.listing(building_name="Toà Im Lặng")
    tn = truenest_renter(h, [lid], viewing_at=at(10, 0))
    vid = tn["viewing_id"]
    events = need("db.deal_outcome", "silence_events")
    plan = [  # (day offset, hour, minute, expected questions for this viewing)
        (0, 12, 5, 1),     # first ask = viewing + 2 h 05
        (1, 12, 0, 0),     # 23 h 55 after the first ask: not yet
        (1, 12, 10, 1),    # + 24 h
        (2, 12, 10, 0),    # + 48 h: nothing
        (3, 12, 10, 1),    # + 72 h
        (4, 12, 0, 0),     # 95 h 55: no fourth ask
    ]
    for day, hour, minute, expected in plan:
        got = _asks_for(tick(h, at(hour, minute, plus_days=day)), vid)
        assert len(got) == expected, (day, hour, minute, [callbacks(e) for e in got])
    assert events(OWNER, 0) == [], "silence is recorded only after + 96 h"
    assert _asks_for(tick(h, at(12, 10, plus_days=4)), vid) == [], "no message when silence is recorded"
    assert [(e["viewing_id"], e["answered_late"]) for e in events(OWNER, 0)] == [(vid, 0)]
    assert _asks_for(tick(h, at(12, 10, plus_days=6)), vid) == [], "nothing after the silence"


def test_answer_stops_the_nudges(h):
    lid1, lid2 = h.listing(building_name="Toà Đáp Một"), h.listing(building_name="Toà Đáp Hai")
    tn = truenest_renter(h, [lid1, lid2], viewing_at=at(10, 0))
    vid = tn["viewing_id"]
    assert _asks_for(tick(h, at(12, 5)), vid), "no TrueNest question at the first ask (D6, D10)"
    set_clock(h, at(12, 8))
    h.tap(OWNER, "dov:y:" + vid)
    h.tap(OWNER, f"dol:considering:{vid}:0")              # one home answered, one left
    nudge = _asks_for(tick(h, at(12, 10, plus_days=1)), vid)
    assert len(nudge) == 1, "the +24 h nudge still asks the unanswered home"
    asked = {c for c in callbacks(nudge[0]) if c.startswith("dol:")}
    assert asked and all(c.endswith(":1") for c in asked), asked
    set_clock(h, at(12, 15, plus_days=1))
    h.tap(OWNER, f"dol:dropped:{vid}:1")                  # everything answered
    for day in (3, 4, 6):
        assert _asks_for(tick(h, at(12, 10, plus_days=day)), vid) == [], day
    assert need("db.deal_outcome", "silence_events")(OWNER, 0) == []


def test_late_answer_is_always_taken(h):
    lid = h.listing(building_name="Toà Trả Lời Muộn")
    tn = truenest_renter(h, [lid], viewing_at=at(10, 0))
    vid = tn["viewing_id"]
    _ignore_all(h)
    events = need("db.deal_outcome", "silence_events")
    assert [(e["viewing_id"], e["answered_late"]) for e in events(OWNER, 0)] == [(vid, 0)], "setup: silence"
    set_clock(h, at(9, 0, plus_days=9))
    per_home = with_prefix(h.tap(OWNER, "dov:y:" + vid), "dol:")   # the day-0 button still works
    assert per_home, "a late 'yes' must open the per-home question"
    h.tap(OWNER, f"dol:dropped:{vid}:0")
    assert need("db.deal_outcome", "listing_outcomes")(vid) == {lid: "dropped"}
    assert [(e["viewing_id"], e["answered_late"]) for e in events(OWNER, 0)] == [(vid, 1)]


def test_three_silences_in_90_days_only_flag(h):
    flag = need("db.deal_outcome", "silence_flag")
    for i in range(3):
        truenest_renter(h, [h.listing(building_name=f"Toà Owner {i}")], viewing_at=at(10, 0),
                        tg=88007100 + i, name=f"Renter O{i}")
    for i in range(2):
        truenest_renter(h, [h.listing(uid=OTHER, building_name=f"Toà Other {i}")], broker=OTHER,
                        viewing_at=at(10, 0), tg=88007200 + i, name=f"Renter T{i}")
    _ignore_all(h)
    now = at(12, 30, plus_days=4).timestamp()
    assert flag(OWNER, now) is True
    assert flag(OTHER, now) is False, "two silences are below the >= 3 mark"
    assert flag(OWNER, now + 91 * 86400) is False, "only the last 90 days count"
    # points 9/10: no automatic penalty - no debt, no refresh cooldown (the CB3 lock, renter_schedule.py:251)
    assert db.has_unpaid_debt(OWNER) is False
    from db import refresh
    assert not refresh.get_refresh_cooldown(OWNER)
