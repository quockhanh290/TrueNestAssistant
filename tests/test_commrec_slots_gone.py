"""COMMREC 29/11 (Khanh): after a home of the request is closed, the renter is not told "your times are too soon,
pick new ones" for the other agent who never answered.

Sandbox r11 (rounds4.py R11): the renter picked homes of two agents and sent times on one day; agent A confirmed the
first time, agent B stayed silent; after the viewing every other time was under 4 hours ahead but not all passed, so
the planner queued notice:slots_gone ("too soon to book"), also after A recorded the deal.
"""
import pathlib
import sys

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
for _sub in ("cb3", "contactlog", "clientbot", "compare", "s9"):
    sys.path.insert(0, str(_ACC / _sub))

from cb3_harness import L, T, app, confirm, rw, stage, vn_ts  # noqa: E402,F401

SAME_DAY = (vn_ts(1, 9), vn_ts(1, 10), vn_ts(1, 14))     # cb3 SLOTS[:3]: one day, like the sandbox


def _after_viewing(app, rw):
    s = stage(app, rw, uids=(L, T), slots=SAME_DAY, lang="en")
    assert confirm(app, s.rid, L, SAME_DAY[0])[0] == 200
    assert [r["status"] for r in rw.intents(s.rid) if r["broker_id"] == T] == ["pending"]
    return s


def _record_deal(rw, rid):
    import db
    rw.bind()
    cid = rw.intent(rid, L)["client_id"]
    deal_id = db.create_deal(L, client_id=cid, commission_vnd=5_000_000)
    assert (db.get_deal(deal_id) or {}).get("renter_request_id") == rid, db.get_deal(deal_id)


def test_too_soon_is_still_told_before_any_deal(app, rw):
    """Control: the existing RENTERFIX1 K2 behaviour - a time still ahead but too soon keeps the notice."""
    s = _after_viewing(app, rw)
    rw.clock.t = vn_ts(1, 10, 30)
    rw.plan()
    assert len(rw.notices(s.rid, "notice:slots_gone")) == 1


def test_no_pick_new_times_once_a_deal_is_recorded(app, rw):
    s = _after_viewing(app, rw)
    _record_deal(rw, s.rid)
    rw.clock.t = vn_ts(1, 10, 30)
    rw.plan()
    assert rw.notices(s.rid, "notice:slots_gone") == []


def test_a_notice_queued_before_the_deal_is_dropped_at_send_time(app, rw):
    s = _after_viewing(app, rw)
    rw.clock.t = vn_ts(1, 10, 30)
    rw.plan()
    assert len(rw.notices(s.rid, "notice:slots_gone")) == 1
    _record_deal(rw, s.rid)
    bot = rw.bot()
    for _ in range(3):                    # the debrief notices go first; stay before 14:00 (still "too soon")
        rw.tick(bot)
        rw.clock.advance(hours=1)
    assert [r for r in rw.notices(s.rid, "notice:slots_gone") if r["sent_at"]] == []
    from renter import renter_text
    assert renter_text.get("notice_slots_gone", "en") not in rw.told(bot)
