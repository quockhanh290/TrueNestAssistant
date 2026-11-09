"""S8 (owner decisions 04/11, English wording approved 05/11): the renter gets one message at 20:00 Vietnam time the
evening before with tomorrow's viewings and 7 questions to ask, and one message 30 minutes before each viewing with 4
checks. Spec: .coord/clientbot/s8-spec.md. Written by the coordinator before any code exists."""
import pathlib
import re
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "s9"))

from s9_harness import (L, NAMES, RENTER_TG, T, Tapper, app, booked_at, callbacks, confirm, phone,  # noqa: E402,F401
                        rw, web_urls)
from contactlog_harness import cancel_visit  # noqa: E402
from cb_harness import lang_ok  # noqa: E402

DAY1 = "04/11"          # BASE_DAY 03/11 + 1: the default booked viewing is day 1 at 09:00


def evening(rw, bot):
    return [c for c in rw.told_calls(bot) if "EVN" in c["text"]]


def soon(rw, bot):
    return [c for c in rw.told_calls(bot) if c["text"].count("✅") >= 1]


def numbered(text):
    return [n for n in range(1, 8) if re.search(r"(^|\n)\s*%d\." % n, text)]


# ---- message 1: the evening before ----------------------------------------------------------------------------------

def test_nothing_before_eight_pm(app, rw):
    booked_at(app, rw)
    rw.at(0, 19, 59)
    assert evening(rw, rw.tick()) == []


def test_one_evening_message_at_eight_pm(app, rw):
    s = booked_at(app, rw)
    rw.at(0, 20)
    calls = evening(rw, rw.tick())
    assert len(calls) == 1
    text = calls[0]["text"]
    assert NAMES[L] in text and "09:00" in text and DAY1 in text
    assert numbered(text) == [1, 2, 3, 4, 5, 6, 7], "the 7 questions, numbered"
    assert "trung vị" not in text.lower() and "median" not in text.lower(), "no price section"
    assert any("/v2/schedule/" + s.rid in u for u in web_urls(calls[0])), "a button opens the schedule"
    assert len(callbacks(calls[0])) == 1, "one button shows the questions again"
    rw.at(0, 21)
    assert evening(rw, rw.tick()) == [], "never twice"
    assert len(rw.log(s.rid, "notice:prep_evening")) == 1


def test_english_request_gets_english(app, rw):
    booked_at(app, rw, lang="en")
    rw.at(0, 20)
    calls = evening(rw, rw.tick())
    assert len(calls) == 1
    text = calls[0]["text"]
    assert "Tomorrow" in text and lang_ok(text, "en"), text[:300]


def test_two_viewings_same_day_one_message(app, rw):
    s = booked_at(app, rw, uids=(L, T))
    assert confirm(app, s.rid, T, s.slots[2])[0] == 200          # Tuan at 14:00 the same day
    rw.at(0, 20)
    calls = evening(rw, rw.tick())
    assert len(calls) == 1
    assert NAMES[L] in calls[0]["text"] and NAMES[T] in calls[0]["text"]
    assert "09:00" in calls[0]["text"] and "14:00" in calls[0]["text"]


def test_viewings_on_two_days_two_evenings(app, rw):
    s = booked_at(app, rw, uids=(L, T))
    assert confirm(app, s.rid, T, s.slots[3])[0] == 200          # Tuan on day 2
    rw.at(0, 20)
    first = evening(rw, rw.tick())
    assert len(first) == 1 and NAMES[L] in first[0]["text"] and NAMES[T] not in first[0]["text"]
    rw.at(1, 20)
    second = evening(rw, rw.tick())
    assert len(second) == 1 and NAMES[T] in second[0]["text"] and NAMES[L] not in second[0]["text"]


def test_booked_after_eight_pm_sent_at_once(app, rw):
    rw.at(0, 21)
    booked_at(app, rw)
    assert len(evening(rw, rw.tick())) == 1


def test_booked_in_quiet_hours_waits_until_seven(app, rw):
    rw.at(0, 23)
    booked_at(app, rw)
    assert evening(rw, rw.tick()) == []
    rw.at(1, 6, 59)
    assert evening(rw, rw.tick()) == []
    rw.at(1, 7)
    assert len(evening(rw, rw.tick())) == 1


def test_show_questions_again_button(app, rw):
    booked_at(app, rw)
    rw.at(0, 20)
    call = evening(rw, rw.tick())[0]
    out = Tapper(rw).tap(callbacks(call)[0])
    texts = " ".join(str(e.get("text") or "") for e in out if isinstance(e, dict))
    assert "EVN" in texts and numbered(texts) == [1, 2, 3, 4, 5, 6, 7], f"the questions again: {texts[:300]!r}"


def test_cancelled_before_evening_gets_nothing(app, rw):
    s = booked_at(app, rw)
    rw.tick()
    cancel_visit(app, s)
    for day, hour, minute in ((0, 20, 0), (1, 8, 30)):
        rw.at(day, hour, minute)
        bot = rw.tick()
        assert evening(rw, bot) == [] and soon(rw, bot) == []


# ---- message 2: thirty minutes before -------------------------------------------------------------------------------

def test_nothing_before_thirty_minutes(app, rw):
    booked_at(app, rw)
    rw.at(1, 8, 29)
    assert soon(rw, rw.tick()) == []


def test_one_message_thirty_minutes_before(app, rw):
    s = booked_at(app, rw)
    rw.at(1, 8, 30)
    calls = soon(rw, rw.tick())
    assert len(calls) == 1
    text = calls[0]["text"]
    assert text.count("✅") == 4 and NAMES[L] in text and "09:00" in text
    assert any("/v2/schedule/" + s.rid in u for u in web_urls(calls[0]))
    rw.at(1, 8, 45)
    assert soon(rw, rw.tick()) == [], "never twice"
    assert [r["ref"] for r in rw.log(s.rid, "notice:prep_soon")] == [rw.intent(s.rid, L)["viewing_id"]]


def test_cancelled_after_evening_no_thirty_minute_message(app, rw):
    s = booked_at(app, rw)
    rw.at(0, 20)
    assert len(evening(rw, rw.tick())) == 1
    cancel_visit(app, s)
    rw.at(1, 8, 30)
    assert soon(rw, rw.tick()) == []


def test_english_thirty_minute_message(app, rw):
    booked_at(app, rw, lang="en")
    rw.at(1, 8, 30)
    calls = soon(rw, rw.tick())
    assert len(calls) == 1 and lang_ok(calls[0]["text"], "en"), calls[0]["text"] if calls else None


# ---- the schedule card --------------------------------------------------------------------------------------------

@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="RENTERUI4: the S8 lists moved to the booking card on /v2/booked (owner 08/11)")
def test_schedule_card_opens_the_tips(app, rw, phone):
    """RENTERUI4 (owner 08/11/2026): the two S8 lists sit open on the booking card of "Booked viewings"
    (/v2/booked/<rid>); the 7 questions show 3 first and a "see all 7" control. Same content as before."""
    s = booked_at(app, rw)
    p = phone()
    p.go("/v2/booked/" + s.rid, "[data-booked-page]")
    p.wait("[data-booking] [data-pack]", timeout=8000)
    assert "nên hỏi" in p.page.inner_text("[data-pack]")
    assert p.page.inner_text("[data-pack]").count("✅") == 4, "the 30-minute checks are open"
    p.tap("[data-pack-more]")
    panel = p.page.inner_text("[data-pack]")
    assert "EVN" in panel and panel.count("✅") == 4 and numbered(panel) == [1, 2, 3, 4, 5, 6, 7]
