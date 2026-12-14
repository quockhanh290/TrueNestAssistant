"""OFFERBAL B6 + T8: «5 căn» is counted AFTER merging (offer_stats), and the bot and the mini app say the same thing.

Five brokers send ONE real home (chained real RID photos, rule F): the round is full (5 brokers), the renter has
1 home, so two hours later the rule of section 9 fires: next round, OB5 to the renter through the renter bot, the
offers page flags it (request.auto_more), and the page, the hub and the rule all count 1 home.
"""
from offerbal_harness import (  # noqa: F401
    H, L, M, RENTER_TG, SIXTH, T, app, chain_home, clock_start, good, live_homes, max_round, me, ob, offers,
    offers_row, real_photos, rw,
)
from cb3_harness import N1
import pytest
from db import lead_more

_REAL_MAX_RUNS = lead_more.max_runs      # read at import, before any World patches it


@pytest.fixture(autouse=True)
def _auto_more_rule_on(rw):
    """ACCEPT-REDS 08/12 (cab70f81) made the shared CB3 World switch the OFFERBAL auto-more rule off
    (lead_more.max_runs -> 0) and said the rule keeps its own scenes here; this scene IS that rule, so it is on again."""
    rw.mp.setattr(lead_more, "max_runs", _REAL_MAX_RUNS)

MIN = 60


def test_b6_five_brokers_one_home_counts_one_and_fires_the_rule_once(app, rw):
    pics = real_photos(8)
    ids = chain_home(rw, [(L, 12_000_000), (T, 10_000_000), (M, 11_000_000), (H, 11_500_000), (N1, 12_500_000)],
                     pics)
    good(rw, SIXTH, 9_800_000)                       # a matching broker who has not answered
    rid = rw.request()
    mr = rw.mr_of(rid)
    for uid, lid in zip((L, T, M, H, N1), ids):
        rw.offer(uid, mr, [lid])
    bot = rw.deliver()
    assert [h["price_vnd"] for h in live_homes(offers(app, rid))] == [10_000_000]
    assert offers_row(me(app))["count"] == 1, "B6: five copies of one home are one home"
    start = clock_start(rw, mr)
    rw.clock.t = start + 119 * MIN
    rw.plan()
    rw.tick(bot)
    assert max_round(rw, mr) == 1 and not any(ob("OB5") in t for t in rw.told(bot))
    rw.clock.t = start + 121 * MIN
    rw.plan()
    rw.tick(bot)
    rw.clock.t = start + 125 * MIN
    rw.plan()
    rw.tick(bot)
    told = [t for t in rw.told(bot) if ob("OB5") in t]
    assert len(told) == 1, ("OB5 once in the renter bot", rw.told(bot)[-3:])
    assert max_round(rw, mr) == 2
    page = offers(app, rid)
    assert page["request"].get("auto_more"), "bot = mini app: the page knows the rule ran"
    assert page["summary"]["homes"] == 1 and offers_row(me(app))["count"] == 1
