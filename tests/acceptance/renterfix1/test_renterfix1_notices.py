"""RENTERFIX1 (walk 17/11) K1, K2, K4: renter notices. Behaviour only, no wording pinned."""
import pathlib
import sys

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("cb3", "contactlog", "clientbot", "compare", "s9"):
    sys.path.insert(0, str(_ACC / _sub))

import pytest  # noqa: E402

from cb3_harness import (DAY, L, PHONES, RENTER_TG, SLOTS, T, app, confirm, prod, rw, stage, vn_ts)  # noqa: E402,F401
from contactlog_harness import cancel_visit, rebook  # noqa: E402
from s9_harness import booked_at  # noqa: E402


def _silent_at(app, rw, **kw):
    s = stage(app, rw, **kw)
    rw.deliver()
    return s, max(r["notified_at"] for r in rw.intents(s.rid))


# ---- K1 -------------------------------------------------------------------------------------------------------------

def test_k1_two_silent_agents_are_one_message(app, rw):
    s, at = _silent_at(app, rw)
    rw.clock.t = at + DAY
    bot = rw.tick()
    rw.clock.advance(hours=4)
    rw.tick(bot)
    assert len(rw.told(bot)) == 1, rw.told(bot)
    assert len(rw.log(s.rid, "notice:broker_silent")) == 2


def test_k1_one_silent_agent_is_still_told(app, rw):
    s, at = _silent_at(app, rw)
    assert confirm(app, s.rid, L, s.slots[3])[0] == 200
    rw.clock.t = at + DAY
    bot = rw.tick()
    assert len(rw.told(bot)) >= 1


def test_k1_not_told_while_a_confirmed_viewing_is_on(app, rw):
    s, at = _silent_at(app, rw)
    assert confirm(app, s.rid, L, s.slots[0])[0] == 200          # Wed 09:00
    rw.clock.t = vn_ts(1, 9, 59)
    rw.plan()
    assert rw.log(s.rid, "notice:broker_silent") == []
    rw.clock.t = vn_ts(1, 12)
    rw.plan()
    assert [r["ref"] for r in rw.log(s.rid, "notice:broker_silent")] == [str(T)], "told once the viewing is over"


# ---- K2 -------------------------------------------------------------------------------------------------------------

def test_k2_no_pick_new_times_after_all_times_passed_and_a_viewing_happened(app, rw):
    s = stage(app, rw)
    assert confirm(app, s.rid, L, s.slots[0])[0] == 200
    rw.clock.t = vn_ts(4, 10)                                     # Saturday: every time is long gone
    for _ in range(4):                                            # the debrief notices go first, then the rest
        rw.tick()
        rw.clock.advance(hours=3)
    assert [r for r in rw.notices(s.rid, "notice:slots_gone") if r["sent_at"]] == []


def test_k2_times_gone_before_any_viewing_says_passed_not_too_soon(app, rw):
    s = stage(app, rw, uids=(L,), slots=(vn_ts(1, 14),), lang="en")
    rw.at(2, 10)                                                  # a day after the only time
    bot = rw.tick()
    texts = rw.told(bot)
    t = prod("renter.renter_text")
    assert len(texts) == 1
    assert texts[0] == t.get("notice_slots_passed", "en")
    assert texts[0] != t.get("notice_slots_gone", "en")


def test_k2_time_still_ahead_but_too_soon_keeps_the_too_soon_text(app, rw):
    s = stage(app, rw, uids=(L,), slots=(vn_ts(1, 14),), lang="en")
    rw.at(1, 10, 0, 1)
    bot = rw.tick()
    assert rw.told(bot) == [prod("renter.renter_text").get("notice_slots_gone", "en")]


# ---- K4 -------------------------------------------------------------------------------------------------------------

def test_k4_reconfirmed_viewing_names_the_old_time(app, rw):
    s = booked_at(app, rw, uids=(L, T), lang="en")
    first = rw.intent(s.rid, L)["slot_at"]
    rw.tick()
    cancel_visit(app, s, L)
    rw.deliver()
    rebook(app, s)
    rw.deliver()
    assert confirm(app, s.rid, L, s.slots[2])[0] == 200
    bot = rw.tick()
    texts = rw.told(bot)
    outbox = prod("renter.feat_renter_outbox")
    assert len(texts) == 1
    assert outbox._at(first, "en") in texts[0], texts[0]
    assert outbox._at(s.slots[2], "en") in texts[0]


def test_k4_first_booking_message_has_no_old_time(app, rw):
    s = booked_at(app, rw, uids=(L, T), lang="en")
    bot = rw.tick()
    texts = rw.told(bot)
    assert len(texts) == 1
    assert "confirmed your viewing" in texts[0].split("\n")[0]      # RENTERCOPY 07/12 B3: the new booked message
