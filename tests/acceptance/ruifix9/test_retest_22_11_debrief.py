"""Retest 22/11 (E): hub row "Buổi xem thế nào?" vs the debrief page. NOT a fix: a guard that records the designed rule.
Rule (renter_debrief.needs_answer): the hub row stays while a home of an open viewing has no verdict (or a broker review is
due) and goes once every home is answered.  The "bạn đang tới đâu rồi?" T1 step on the page is the S9b progress question
(.coord/s9b/spec.md section 4: T1 replaces the tag step after "Có thể chốt"; skipping it with [Xong] is allowed)."""
import rf9_harness  # noqa: F401
from rui6_harness import RENTER_TG, booked_two  # noqa: F401
from rui6_harness import app, rw  # noqa: F401
from s9one_harness import Session, post


def test_hub_debrief_row_stays_only_while_a_home_is_unanswered(app, rw):
    from renter import renter_debrief
    s = booked_two(app, rw)
    Session(app, rw, s).open_ask()
    now = rw.clock.t
    page = renter_debrief.page(RENTER_TG, s.rid, now)
    keys = [h["key"] for v in page["viewings"] for h in v["homes"]]
    assert len(keys) == 2 and renter_debrief.needs_answer(RENTER_TG, s.rid, now)
    assert post(app, s.rid, keys[0], "may_close")[0] == 200
    assert renter_debrief.needs_answer(RENTER_TG, s.rid, now), "second home still waits"
    assert post(app, s.rid, keys[1], "may_close")[0] == 200
    assert not renter_debrief.needs_answer(RENTER_TG, s.rid, now), "every home answered: the hub row must go"
