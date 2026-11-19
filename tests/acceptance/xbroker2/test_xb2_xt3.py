"""XT3 (Khanh 18/11 popup): a listing that becomes live AFTER a cross-broker request was posted
still gets its owner the "Có lead mới phù hợp" DM, once.

Ca thật: B had a draft when A posted; B completed it later and the bot said nothing.
One shared rule (db.xbroker.lead_recipients / responder_candidates, 5 DMs a day, once per
(request, broker)); the trigger is db.set_listing_status, the one place every publish path
(bot, mini app, reopen) goes through. Real paths: db functions + the outbox poller.
Fresh temporary SQLite per test (gb_harness). Run through pytest only.
"""
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "groupb"))
from gb_harness import OWNER, Harness  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402

B, C = 7851, 7852
LEAD = "Có lead mới phù hợp"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    monkeypatch.setattr(config, "BROKER_GROUP_ID", "")
    real = db.match.settings.get

    def relaxed(key, path=None):
        if key == "BROADCAST_COOLDOWN_HOURS":
            return 0
        if key in ("BROADCAST_DAILY_LIMIT", "BROADCAST_WEEKLY_LIMIT"):
            return 99
        return real(key, path)
    monkeypatch.setattr(db.match.settings, "get", relaxed)
    harness.broker(B)
    harness.broker(C)
    yield harness
    harness.close()


def dms(sent, uid):
    return [e for e in sent if e.get("chat_id") == uid and LEAD in str(e.get("text") or "")]


def post(h, uid=OWNER):
    res = db.post_xbroker_request(uid, h.client(uid), "web")
    assert res["ok"], res
    return res["request_id"]


def test_draft_completed_later_gets_exactly_one_lead_dm(h):
    lid = h.listing(uid=B, status="draft")
    rid = post(h)
    assert dms(h.flush_outbox(), B) == []                       # the draft fits nothing yet
    db.set_listing_status(lid, "submitted")                     # B completes it
    got = dms(h.flush_outbox(), B)
    assert len(got) == 1
    assert rid in str(got[0])                                   # deep link to the request
    assert "Đề xuất ngay" in str(got[0])
    assert dms(h.flush_outbox(), B) == []                       # a later tick repeats nothing
    db.set_listing_status(lid, "negotiating")
    db.set_listing_status(lid, "submitted")                     # toggling back: still nothing new
    assert dms(h.flush_outbox(), B) == []


def test_already_told_about_the_request_gets_nothing_more(h):
    h.listing(uid=B)                                            # live at posting time
    post(h)
    assert len(dms(h.flush_outbox(), B)) == 1
    second = h.listing(uid=B, status="draft")
    db.set_listing_status(second, "submitted")
    assert dms(h.flush_outbox(), B) == []


def test_closed_request_is_not_announced(h):
    lid = h.listing(uid=B, status="draft")
    rid = post(h)
    h.flush_outbox()
    assert h.web("POST", f"/api/xbroker/{rid}/close", {}, uid=OWNER)[0] == 200
    h.flush_outbox()
    db.set_listing_status(lid, "submitted")
    assert dms(h.flush_outbox(), B) == []


def test_the_posters_own_listing_is_not_announced_to_the_poster(h):
    mine = h.listing(uid=OWNER, status="draft")
    post(h)
    h.flush_outbox()
    db.set_listing_status(mine, "submitted")
    assert dms(h.flush_outbox(), OWNER) == []


def test_a_listing_that_does_not_fit_is_not_announced(h):
    far = h.listing(uid=B, status="draft", bedrooms=4, price_vnd=40_000_000,
                    district="Hải Châu", area_m2=200.0, property_type="villa")
    post(h)
    h.flush_outbox()
    db.set_listing_status(far, "submitted")
    assert dms(h.flush_outbox(), B) == []


def test_the_daily_cap_still_holds(h):
    h.listing(uid=B)
    for i in range(db.XBROKER_DM_PER_DAY):                      # five posters use up B's five DMs
        uid = 7860 + i
        h.broker(uid)
        post(h, uid)
        assert len(dms(h.flush_outbox(), B)) == 1
    late = h.listing(uid=B, status="draft")
    sixth = 7870
    h.broker(sixth)
    post(h, sixth)                                              # no DM left: the request waits
    assert dms(h.flush_outbox(), B) == []
    db.set_listing_status(late, "submitted")
    assert dms(h.flush_outbox(), B) == []


def test_only_the_owner_of_the_new_listing_is_told(h):
    h.listing(uid=C, status="draft")
    lid = h.listing(uid=B, status="draft")
    post(h)
    h.flush_outbox()
    db.set_listing_status(lid, "submitted")
    sent = h.flush_outbox()
    assert len(dms(sent, B)) == 1 and dms(sent, C) == []        # C's draft is still a draft


def test_lead_recipients_can_be_limited_to_one_broker(h):
    h.listing(uid=B)
    h.listing(uid=C)
    rid = post(h)
    both = {r["broker_id"] for r in db.lead_recipients(rid)}
    assert both == {B, C}
    assert [r["broker_id"] for r in db.lead_recipients(rid, only_broker=B)] == [B]


def test_the_common_submission_path_also_tells_the_owner(h):
    """Web and bot share the function: listings.write_core.submit_listing (the path both
    entrances call) reaches the same DM through db.set_listing_status."""
    from listings import write_core
    lid = h.listing(uid=B, status="draft")
    rid = post(h)
    h.flush_outbox()
    res = write_core.submit_listing(B, lid, source="web", duplicate_action="new")
    assert res["ok"] and res["kind"] == "submitted", res
    got = dms(h.flush_outbox(), B)
    assert len(got) == 1 and rid in str(got[0])
