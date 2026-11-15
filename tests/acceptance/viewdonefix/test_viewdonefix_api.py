"""VIEWDONEFIX: /api/viewings groups follow the shared state (spec .coord/viewdonefix/spec.md 2.1-2.2).
A viewing the renter answered (some home other than "Không xem được") is done: it leaves awaiting_feedback."""
from viewdonefix_harness import *  # noqa: F401,F403
from viewdonefix_harness import (DONE, HOUR, L, after, answer, app, booked, ids, label_of, one, past_scope,  # noqa: F401
                                 prod, rw)


def test_answered_viewing_leaves_awaiting_feedback(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "not_viewed"])
    viewings, awaiting = past_scope(app)
    v = one(viewings, s.viewing_id)
    assert v.get("state") == "done" and v["status_label"] == DONE, "guard: VIEWDONE state"
    assert v["status"] == "scheduled", "guard: stored column untouched"
    assert s.viewing_id not in ids(awaiting), "the renter answered: nothing left to record"


def test_answered_viewing_is_listed_once_in_the_past_scope(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    viewings, awaiting = past_scope(app)
    assert ids(viewings).count(s.viewing_id) == 1
    assert s.viewing_id not in ids(awaiting)


def test_shared_overview_puts_the_answered_viewing_in_past(app, rw):
    s = booked(app, rw)
    answer(app, s, ["may_close", None])
    rw.bind()
    ov = prod("db.viewings").viewings_overview(L)
    assert s.viewing_id not in ids(ov["awaiting_feedback"])
    assert s.viewing_id in ids(ov["past"])
    assert s.viewing_id not in ids(ov["upcoming"])


# ---- controls: unchanged cases (green before and after) ------------------------------------------------------------------

def test_control_past_without_answer_stays_awaiting(app, rw):
    s = booked(app, rw)
    after(s, HOUR + 60)
    viewings, awaiting = past_scope(app)
    assert s.viewing_id in ids(awaiting)
    v = one(awaiting, s.viewing_id)
    assert v.get("state") == "past" and v["status_label"] == label_of("past") == "Đã qua giờ hẹn"


def test_control_every_home_not_viewed_stays_awaiting(app, rw):
    s = booked(app, rw)
    answer(app, s, ["not_viewed", "not_viewed"])
    viewings, awaiting = past_scope(app)
    assert s.viewing_id in ids(awaiting), "no home seen: still waiting for the broker"
    assert one(awaiting, s.viewing_id).get("state") == "past"


def test_control_broker_marked_done_is_unchanged(app, rw):
    s = booked(app, rw)
    after(s, HOUR + 60)
    rw.bind()
    assert prod("listings.write_core").close_viewing(L, s.viewing_id, "done")["ok"]
    viewings, awaiting = past_scope(app)
    assert s.viewing_id not in ids(awaiting)
    v = one(viewings, s.viewing_id)
    assert v["status"] == "done" and v.get("state") == "done" and v["status_label"] == DONE


def test_control_broker_can_still_mark_an_answered_viewing_done(app, rw):
    """Spec VIEWDONE 7.5: the broker's "Đã xem" still runs on a viewing the renter answered."""
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    rw.bind()
    assert prod("listings.write_core").close_viewing(L, s.viewing_id, "done")["ok"]
    viewings, awaiting = past_scope(app)
    v = one(viewings, s.viewing_id)
    assert v["status"] == "done" and v["status_label"] == DONE
    assert s.viewing_id not in ids(awaiting)
