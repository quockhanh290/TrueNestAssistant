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


# ---- LOI 3 (Khanh 22/11, "Doi cau rieng"): hub row when only the agent rating is left -------------------------------
import pathlib  # noqa: E402
import sys  # noqa: E402

import pytest  # noqa: E402

_B8 = str(pathlib.Path(__file__).resolve().parent.parent / "b8")
if _B8 not in sys.path:
    sys.path.insert(0, _B8)
from b8_harness import DAY, auto_closed, record_stars  # noqa: E402

REVIEW_ROW = {
    "en": ("Rate your agent", "Optional, only TrueNest sees it"),
    "vi": ("Đánh giá môi giới", "Không bắt buộc, chỉ TrueNest xem"),
}
OLD_ROW = {
    "en": ("How was the viewing?", "Add a quick note for each home"),
    "vi": ("Buổi xem thế nào?", "Ghi nhanh cảm nhận từng căn"),
}


def _debrief_row(rid, now, lang):
    from renter import renter_hub, renter_rules
    renter_rules.set_app_language(lang)
    try:
        state = renter_hub.hub_state(RENTER_TG, now, request_id=rid)
    finally:
        renter_rules.set_app_language(None)
    rows = [r for r in state["today"] if r["kind"] == "debrief"]
    assert len(rows) <= 1
    return rows[0] if rows else None


@pytest.mark.parametrize("lang", ["en", "vi", "ru", "zh", "ko"])
def test_only_review_left_shows_the_review_sentence_in_every_language(app, rw, lang):
    from renter import renter_text
    sess, _calls = auto_closed(app, rw)
    now = rw.clock.t
    row = _debrief_row(sess.s.rid, now, lang)
    assert row is not None and row["path"] == "/debrief/" + sess.s.rid
    assert row["title"] == renter_text.get("hub_today_review", lang)
    assert row["sub"] == renter_text.get("hub_today_review_sub", lang)
    if lang in REVIEW_ROW:
        assert (row["title"], row["sub"]) == REVIEW_ROW[lang]
    assert row["title"] != renter_text.get("hub_today_debrief", lang)


def test_unrated_home_keeps_the_old_sentence_even_with_a_review_due(app, rw):
    s = booked_two(app, rw)
    Session(app, rw, s).open_ask()
    now = rw.clock.t
    row = _debrief_row(s.rid, now, "vi")
    assert (row["title"], row["sub"]) == OLD_ROW["vi"]


def test_rule_lives_in_one_place_homes_left_elsewhere_plus_review_due_keeps_old():
    from renter import renter_debrief
    pick = renter_debrief.row_kind
    home_open = {"viewings": [{"closed": False, "homes": [{"verdict": None}]},
                              {"closed": True, "homes": [{"verdict": "liked"}]}], "review_due": [{"viewing": "v2"}]}
    assert pick(home_open) == "debrief"
    only_review = {"viewings": [{"closed": True, "homes": [{"verdict": None}]}], "review_due": [{"viewing": "v1"}]}
    assert pick(only_review) == "review"
    assert pick({"viewings": [{"closed": True, "homes": [{"verdict": "liked"}]}], "review_due": []}) is None
    assert pick(None) is None


def test_rated_or_skipped_removes_the_row(app, rw):
    sess, _calls = auto_closed(app, rw)
    now = rw.clock.t
    assert _debrief_row(sess.s.rid, now, "en") is not None
    assert record_stars(rw, sess.s, 4, source="web")[1] == 200
    assert _debrief_row(sess.s.rid, now, "en") is None


def test_skipped_removes_the_row(app, rw):
    sess, _calls = auto_closed(app, rw)
    now = rw.clock.t
    assert record_stars(rw, sess.s, None, source="web")[1] == 200
    assert _debrief_row(sess.s.rid, now, "en") is None


def test_after_seven_days_the_row_goes(app, rw):
    sess, _calls = auto_closed(app, rw)
    assert _debrief_row(sess.s.rid, rw.clock.t, "en") is not None
    assert _debrief_row(sess.s.rid, rw.clock.t + 8 * DAY, "en") is None
