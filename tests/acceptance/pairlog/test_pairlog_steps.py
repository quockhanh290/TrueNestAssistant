"""PAIRLOG: each step between one renter and one broker adds the right event(s) (spec sections 3 and 9).

ACCEPTANCE FILE: do not edit; make it pass by changing product code only.
"""
from pairlog_harness import (  # noqa: F401
    HOUR, L, SECRET_NOTE, SLOTS, T, after_visit, app, booked_pair, cancel_visit, check, deal_check, detail, do_confirm,
    events, homes, kinds, make_deal, mark_rented, need, only_pair, page_ok, pick_homes, post_times, rate_all_homes,
    rate_broker, rate_home, rebook, reschedule, rw, scene, staged, step, timeline, vn_ts)


def test_picking_homes_adds_one_home_picked_per_home_of_that_broker(app, rw):
    rid = scene(app, rw)
    _, added = step(rw, lambda: pick_homes(app, rid, L))
    mine = only_pair(added, rid, L)
    picked = sorted(r["listing_id"] for r in rw.shortlist(rid) if int(r["broker_id"]) == L)
    assert picked, "harness: the renter ticked homes of Linh"
    assert kinds(mine) == ["home_picked"] * len(picked), kinds(added)
    for row in mine:
        check(row, "home_picked", "renter", viewing_id=None)
    assert sorted(r["listing_id"] for r in mine) == picked
    assert len(added) == len(mine), "picking Linh's homes writes nothing for another pair"


def test_sending_free_hours_adds_one_times_sent_per_invited_broker(app, rw):
    rid = scene(app, rw)
    pick_homes(app, rid, L, T)
    (status, body), added = step(rw, lambda: post_times(app, rid))
    assert status == 200, (status, body)
    for uid in (L, T):
        mine = only_pair(added, rid, uid)
        assert kinds(mine) == ["times_sent"], (uid, kinds(added))
        check(mine[0], "times_sent", "renter", listing_id=None, viewing_id=None)
        assert detail(mine[0]).get("slot_count") == len(SLOTS), detail(mine[0])


def test_broker_confirm_adds_confirmed_then_contact_opened(app, rw):
    s = staged(app, rw)
    _, added = step(rw, lambda: do_confirm(app, rw, s, L))
    mine = only_pair(added, s.rid, L)
    assert kinds(mine) == ["viewing_confirmed", "contact_opened"], kinds(added)
    check(mine[0], "viewing_confirmed", "broker", listing_id=None, viewing_id=s.viewing_id)
    check(mine[1], "contact_opened", "system", viewing_id=s.viewing_id)
    assert detail(mine[0]).get("slot_at") == s.slot, detail(mine[0])
    assert mine[0]["id"] < mine[1]["id"]
    assert only_pair(added, s.rid, T) == [], "Tuan did not answer: nothing for his pair"


def test_broker_moving_the_hour_adds_one_rescheduled_with_both_hours(app, rw):
    s = booked_pair(app, rw)
    new_time = vn_ts(1, 14)
    _, added = step(rw, lambda: reschedule(rw, s, new_time))
    mine = only_pair(added, s.rid, L)
    assert kinds(mine) == ["viewing_rescheduled"], kinds(added)
    check(mine[0], "viewing_rescheduled", "broker", viewing_id=s.viewing_id)
    d = detail(mine[0])
    assert d.get("from_slot_at") == s.slot and d.get("to_slot_at") == new_time, d


def test_renter_cancelling_before_the_visit_adds_one_cancelled_by_renter(app, rw):
    s = booked_pair(app, rw)
    assert rw.clock.t < s.slot, "harness: the visit is still ahead"
    _, added = step(rw, lambda: cancel_visit(app, s))
    assert rw.intent(s.rid, L)["status"] == "cancelled", "harness: the cancel went through"
    mine = only_pair(added, s.rid, L)
    assert kinds(mine) == ["viewing_cancelled"], kinds(added)
    check(mine[0], "viewing_cancelled", "renter", viewing_id=s.viewing_id)
    d = detail(mine[0])
    assert d.get("before_visit") is True, d
    assert isinstance(d.get("contact_revoked"), bool), d


def test_sending_hours_again_after_a_cancel_reopens_once(app, rw):
    s = booked_pair(app, rw)
    cancel_visit(app, s)
    _, added = step(rw, lambda: rebook(app, s))
    assert rw.intent(s.rid, L)["status"] == "pending", "harness: the invitation reopened"
    mine = only_pair(added, s.rid, L)
    assert kinds(mine) == ["invite_reopened"], kinds(added)
    check(mine[0], "invite_reopened", "renter", viewing_id=None)
    d = detail(mine[0])
    assert d.get("reopen_count") == 1 and d.get("from_status") == "cancelled", d
    assert kinds(only_pair(added, s.rid, T)) == ["times_updated"], "Tuan was still pending: his pair is updated"


def test_an_unanswered_invitation_expiring_adds_one_expired(app, rw):
    s = staged(app, rw)
    rw.clock.t = rw.clock.t + 49 * HOUR
    rw.bind()
    _, added = step(rw, lambda: need("renter.renter_schedule", "expire_stale_invites")(rw.clock.t))
    for uid in (L, T):
        assert rw.intent(s.rid, uid)["status"] == "expired", "harness: 48 hours without an answer"
        mine = only_pair(added, s.rid, uid)
        assert kinds(mine) == ["invite_expired"], (uid, kinds(added))
        check(mine[0], "invite_expired", "system", listing_id=None, viewing_id=None)


def test_rating_a_home_adds_one_home_rated_without_the_private_note(app, rw):
    s = booked_pair(app, rw)
    after_visit(rw, s)
    _, added = step(rw, lambda: rate_home(app, s, verdict="liked", note=SECRET_NOTE))
    mine = only_pair(added, s.rid, L)
    assert kinds(mine) == ["home_rated"], kinds(added)
    check(mine[0], "home_rated", "renter", viewing_id=s.viewing_id)
    assert mine[0]["listing_id"] in s.homes[L], (mine[0]["listing_id"], s.homes[L])
    d = detail(mine[0])
    assert d.get("verdict") == "liked" and d.get("tags") == ["bright"], d
    assert SECRET_NOTE not in str(mine[0]["detail"]), "the renter's own words never go into the event"


def test_rating_the_broker_adds_one_broker_rated(app, rw):
    s = booked_pair(app, rw)
    after_visit(rw, s)
    rate_all_homes(app, s)
    _, added = step(rw, lambda: rate_broker(rw, s, stars=4))
    mine = only_pair(added, s.rid, L)
    assert kinds(mine) == ["broker_rated"], kinds(added)
    check(mine[0], "broker_rated", "renter", viewing_id=s.viewing_id)
    assert detail(mine[0]).get("stars") == 4, detail(mine[0])


def test_deposited_then_not_renting_keeps_both_answers(app, rw):
    s = booked_pair(app, rw)
    after_visit(rw, s)
    lid = s.homes[L][0]
    _, first = step(rw, lambda: deal_check(rw, s, lid, "deposited"))
    _, second = step(rw, lambda: deal_check(rw, s, lid, "not_renting"))
    a, b = only_pair(first, s.rid, L), only_pair(second, s.rid, L)
    assert kinds(a) == ["deal_check_answered"], kinds(first)
    assert kinds(b) == ["deal_check_answered"], kinds(second)
    for row, answer in ((a[0], "deposited"), (b[0], "not_renting")):
        check(row, "deal_check_answered", "renter", listing_id=lid)
        assert detail(row).get("answer") == answer, detail(row)
    kept = [r for r in events(rw, s.rid, L) if r["kind"] == "deal_check_answered"]
    assert [detail(r)["answer"] for r in kept] == ["deposited", "not_renting"], "the first answer is still there"
    assert dict(kept[0]) == dict(a[0]), "the first answer row did not change"


def test_broker_recording_a_deal_adds_one_deal_created_without_money(app, rw):
    s = booked_pair(app, rw)
    after_visit(rw, s)
    lid = s.homes[L][0]
    deal_id, added = step(rw, lambda: make_deal(rw, s, lid))
    mine = only_pair(added, s.rid, L)
    assert kinds(mine) == ["deal_created"], kinds(added)
    check(mine[0], "deal_created", "broker", listing_id=lid)
    d = detail(mine[0])
    assert d.get("deal_id") == deal_id, d
    assert "5000000" not in str(mine[0]["detail"]), "no commission amount in the event"


def test_home_marked_rented_after_the_visit_adds_one_status_change(app, rw):
    s = booked_pair(app, rw)
    after_visit(rw, s)
    lid = s.homes[L][0]
    _, added = step(rw, lambda: mark_rented(rw, lid))
    mine = only_pair(added, s.rid, L)
    assert kinds(mine) == ["listing_status_changed"], kinds(added)
    check(mine[0], "listing_status_changed", "broker", listing_id=lid)
    assert detail(mine[0]).get("to") == "rented", detail(mine[0])
    assert [r for r in added if int(r["broker_id"]) != L] == [], "only the pair that owns the home"


def test_the_whole_story_reads_in_order_for_the_pair(app, rw):
    from pairlog_harness import full_story
    s = full_story(app, rw)
    expected = (["home_picked"] * len(s.homes[L]) + ["times_sent", "viewing_confirmed", "contact_opened",
                "viewing_rescheduled"] + ["home_rated"] * s.n_homes +
                ["broker_rated", "deal_check_answered", "deal_check_answered", "listing_status_changed",
                 "deal_created"])
    rows = events(rw, s.rid, L)
    assert kinds(rows) == expected, kinds(rows)
    stamps = [(r["created_at"], r["id"]) for r in rows]
    assert stamps == sorted(stamps)
    tl = timeline(request_id=s.rid, broker_id=L)
    assert [e["kind"] for e in tl] == expected, [e["kind"] for e in tl]
    for e in tl:
        assert isinstance(e.get("label_vi"), str) and e["label_vi"].strip(), e
        assert isinstance(e.get("detail"), dict), e
