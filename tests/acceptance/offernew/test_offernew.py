"""OFFERNEW round 0 (Opus, 12/11/2026). Spec: .coord/_spec_offernew.md (this tree).

ACCEPTANCE FILES (rule R21): written before any code. Sonnet must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only. If a test looks wrong, stop and report it.

Bug (measured at RUIFIX16 round 0): a broker who sends one more home into his EXISTING proposal for the same request
does not make the renter hub /v2/me show it as "new" (Offers row dot + count, Today "new_offers"), because
renter_offers.offer_stats compares the proposal's created_at with the last look at Offers (renter_offers.py:417
"proposal_created_at", :499), not the moment each home joined the proposal.
Owner rule (2C popup 06/11): "Đề xuất mới" counts from the last time the renter opened Offers. Default of this round:
a home that joined a proposal after that look is new; a home that was already there is not counted again.

Worlds: the ME-MULTI harness (2C + two live requests for the test accounts). Sample D: brokers Hung, Mai, Tuan send one
home each, Linh sends two (d, a); five live homes. The broker adds a home the real way: he sends his proposal again
with the extra listing (webapp/api.submit_propose -> db.save_propose_response, the web Propose screen path).
"""
import json
import pathlib
import re
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_P = str(_HERE.parent / "memulti")
if _P not in sys.path:
    sys.path.insert(0, _P)

from memulti_harness import *  # noqa: E402,F401,F403
from memulti_harness import L, app, me_ok, me_pick, page_of, row, rw, today, two  # noqa: E402,F401
from cb3_harness import N1  # noqa: E402


def _sent(rw, mr, uid):
    rows = rw.q("SELECT listing_ids FROM match_responses WHERE request_id=? AND responder_broker_id=?", mr, uid)
    assert rows, f"harness: broker {uid} has no proposal on {mr}"
    return json.loads(rows[0]["listing_ids"])


def _add(rw, mr, uid, *new_ids):
    """The broker sends his proposal again with extra homes (same response row, new listing ids)."""
    before = _sent(rw, mr, uid)
    rw.offer(uid, mr, before + list(new_ids))
    after = _sent(rw, mr, uid)
    assert after[:len(before)] == before and all(lid in after for lid in new_ids), \
        ("harness: the re-send must keep the old homes and add the new ones", before, after)
    rows = rw.q("SELECT COUNT(*) c FROM match_responses WHERE request_id=? AND responder_broker_id=?", mr, uid)
    assert rows[0]["c"] == 1, "harness: the home must join the EXISTING proposal, not a new row"


def _offers(body):
    return row(body, "offers")


def _today_n(body):
    item = today(body, "new_offers")
    return None if item is None else [int(x) for x in re.findall(r"\d+", item["sub"])]


# ---- the bug: a home added to an existing proposal after the last look -------------------------------------------

def test_a_home_added_to_an_existing_proposal_is_new(app, rw):
    rid, mr, _ = rw.scene()
    page_of(app, rid)                                   # the renter opens Offers: everything seen
    assert _offers(me_ok(app))["new"] == 0, "harness: opening Offers marks them seen"
    rw.clock.advance(60)
    _add(rw, mr, L, rw.home(L, 11_800_000))             # Linh adds a third home to his proposal
    body = me_ok(app)
    got = _offers(body)
    assert got["count"] == 6, got
    assert got["new"] == 1, ("the added home is not counted as new on /me", got)
    assert _today_n(body) == [1], ("Today has no 'new offers: 1' line", body["today"])


def test_two_added_homes_count_two_and_the_old_ones_stay_seen(app, rw):
    rid, mr, _ = rw.scene()
    page_of(app, rid)
    rw.clock.advance(60)
    _add(rw, mr, L, rw.home(L, 11_800_000), rw.home(L, 11_900_000))
    got = _offers(me_ok(app))
    assert got["count"] == 7, got
    # 2, not 4: Linh's two old homes (d, a) were seen before and must not come back as new with the re-send.
    assert got["new"] == 2, ("added homes must count one each; old homes of the same proposal must not", got)


def test_the_added_home_of_another_request_does_not_leak(app, rw):
    a, b = two(rw)                                      # A: sample D (Son Tra); B: Hai Chau, nothing offered yet
    mr_b = rw.mr_of(b)
    rw.offer(L, mr_b, [rw.home(L, 11_000_000, district="Hải Châu")])
    page_of(app, a)
    page_of(app, b)                                     # both requests fully seen
    assert _offers(me_pick(app, a))["new"] == 0 and _offers(me_pick(app, b))["new"] == 0, "harness: all seen"
    rw.clock.advance(60)
    _add(rw, mr_b, L, rw.home(L, 11_500_000, district="Hải Châu"))   # Linh adds a home on B only
    got_b = _offers(me_pick(app, b))
    assert got_b["count"] == 2 and got_b["new"] == 1, ("the added home on B is not new on B", got_b)
    got_a = _offers(me_pick(app, a))
    assert got_a["new"] == 0, ("a home added on request B shows as new on request A", got_a)


# ---- guards (green on the base; they catch a fix that counts by proposal updated_at or by listing alone) ---------

def test_guard_a_resend_without_a_new_home_counts_nothing(app, rw):
    rid, mr, _ = rw.scene()
    page_of(app, rid)
    rw.clock.advance(60)
    rw.offer(L, mr, _sent(rw, mr, L))                   # Linh presses Send again with the same two homes
    got = _offers(me_ok(app))
    assert got["count"] == 5 and got["new"] == 0, ("a re-send of seen homes made them new again", got)
    assert today(me_ok(app), "new_offers") is None


def test_guard_after_looking_again_the_added_home_is_seen(app, rw):
    rid, mr, _ = rw.scene()
    page_of(app, rid)
    rw.clock.advance(60)
    _add(rw, mr, L, rw.home(L, 11_800_000))
    rw.clock.advance(60)
    page_of(app, rid)                                   # the renter looks again
    got = _offers(me_ok(app))
    assert got["count"] == 6 and got["new"] == 0, got
    assert today(me_ok(app), "new_offers") is None


def test_guard_never_opened_counts_every_live_home(app, rw):
    rid, mr, _ = rw.scene()
    rw.clock.advance(60)
    _add(rw, mr, L, rw.home(L, 11_800_000))
    got = _offers(me_ok(app))
    assert got["count"] == 6 and got["new"] == 6, ("never opened: every live home is new", got)


def test_guard_a_brand_new_proposal_after_the_look_still_counts(app, rw):
    rid, mr, _ = rw.scene()
    page_of(app, rid)
    rw.clock.advance(60)
    rw.offer(N1, mr, [rw.home(N1, 11_800_000)])         # a fifth broker sends his first proposal
    got = _offers(me_ok(app))
    assert got["count"] == 6 and got["new"] == 1, got


def test_guard_the_hub_and_the_offers_page_agree_on_the_count(app, rw):
    rid, mr, _ = rw.scene()
    page_of(app, rid)
    rw.clock.advance(60)
    _add(rw, mr, L, rw.home(L, 11_800_000))
    got = _offers(me_ok(app))
    page = page_of(app, rid)
    live = [h for h in page["homes"] if not h["gone"] and not h["skipped"]]
    assert got["count"] == len(live), (got, len(live))
