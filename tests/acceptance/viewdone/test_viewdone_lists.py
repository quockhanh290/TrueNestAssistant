"""VIEWDONE, the broker's viewing list (/viewings on bot and web) and Today (owner popup 07/11, decision c): the same
worked-out state and label as the client card, from the one shared function. Spec: .coord/viewdone/spec.md 2.5, 4."""
from viewdone_harness import *  # noqa: F401,F403
from viewdone_harness import (HOUR, L, SLOTS, VIEWING_STATES, after, answer, app, booked, bot_hub_text,  # noqa: F401
                              bot_viewings_text, broker_viewing, label_of, rw, today_items, web_list_item, web_today)

BOOKED = "Đã hẹn"
DONE = "Đã xem"


def bot_line(text, vid_time):
    """The /viewings line of the viewing at this clock time (HH:MM)."""
    found = [x for x in text.splitlines() if vid_time in x]
    assert len(found) == 1, f"one bot line at {vid_time}: {text!r}"
    return found[0]


def hhmm(ts):
    return prod("db.vntime").fmt(ts, "%H:%M")


def today_viewing(rw, s):
    got = [i for i in today_items(rw) if i.get("kind") == "viewing"]
    return got


# ---- the shared label --------------------------------------------------------------------------------------------------------

def test_the_shared_label_knows_past(app, rw):
    assert label_of("scheduled") == BOOKED and label_of("done") == DONE, "guard"
    assert "qua" in label_of("past").lower() and label_of("past") not in (BOOKED, DONE)


# ---- /api/viewings -----------------------------------------------------------------------------------------------------------

def test_web_list_before_the_hour(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    v = web_list_item(app, s.viewing_id)
    assert v["status_label"] == BOOKED, "guard"
    assert v.get("state") == "scheduled"


def test_web_list_answered_is_done(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", None])
    v = web_list_item(app, s.viewing_id)
    assert v.get("state") == "done" and v["status_label"] == DONE
    assert v["status"] == "scheduled", "stored status untouched"


def test_web_list_past_without_answer(app, rw):
    s = booked(app, rw)
    after(s, HOUR + 60)
    v = web_list_item(app, s.viewing_id)
    assert v.get("state") == "past" and v["status_label"] == label_of("past")


def test_web_list_every_home_not_viewed_is_past(app, rw):
    s = booked(app, rw)
    answer(app, s, ["not_viewed", "not_viewed"])
    assert web_list_item(app, s.viewing_id).get("state") == "past"


# ---- bot /viewings = web -----------------------------------------------------------------------------------------------------

def _compare(app, rw, s):
    web = web_list_item(app, s.viewing_id)
    line = bot_line(bot_viewings_text(rw), hhmm(s.slot))
    return web, line


def test_bot_list_matches_web_label_through_the_states(app, rw):
    s = booked(app, rw)
    seen = []
    # 1. before the hour: booked, the bot line carries no state label
    rw.at(1, 8)
    web, line = _compare(app, rw, s)
    assert web.get("state") == "scheduled", web
    assert DONE not in line and label_of("past") not in line
    seen.append(web["state"])
    # 2. one hour after, no answer: past on both
    after(s, HOUR + 60)
    web, line = _compare(app, rw, s)
    assert web.get("state") == "past" and web["status_label"] in line, (web, line)
    seen.append(web["state"])
    # 3. answered: done on both
    answer(app, s, ["may_close", "liked"])
    web, line = _compare(app, rw, s)
    assert web.get("state") == "done" and web["status_label"] in line, (web, line)
    assert label_of("past") not in line
    seen.append(web["state"])
    assert seen == ["scheduled", "past", "done"]


def test_bot_list_past_line_for_a_viewing_booked_by_hand(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    b = broker_viewing(rw, s, SLOTS[2])
    rw.clock.t = SLOTS[2] + HOUR + 60
    web = web_list_item(app, b)
    line = bot_line(bot_viewings_text(rw), hhmm(SLOTS[2]))
    assert web.get("state") == "past" and web["status_label"] in line, (web, line)


# ---- Today -------------------------------------------------------------------------------------------------------------------

def test_today_before_the_hour_lists_the_viewing(app, rw):
    s = booked(app, rw)
    rw.at(1, 8)
    items = today_viewing(rw, s)
    assert len(items) == 1, "guard: today's viewing is on Today"
    assert items[0].get("state") == "scheduled"
    day = [v for v in web_today(app).get("viewings") or [] if v.get("id") == s.viewing_id]
    assert len(day) == 1 and day[0].get("state") == "scheduled" and day[0]["status_label"] == BOOKED


def test_today_past_without_answer_says_so_on_bot_and_web(app, rw):
    s = booked(app, rw)
    after(s, HOUR + 60)
    items = today_viewing(rw, s)
    assert len(items) == 1 and items[0].get("state") == "past"
    assert label_of("past") in items[0]["sub"], items[0]
    assert label_of("past") in bot_hub_text(rw), "the bot hub renders the same item"
    day = [v for v in web_today(app).get("viewings") or [] if v.get("id") == s.viewing_id]
    assert len(day) == 1 and day[0].get("state") == "past" and day[0]["status_label"] == label_of("past")


def test_today_answered_viewing_leaves_today(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    assert today_viewing(rw, s) == [], "Tự áp 9: worked-out done leaves Today like a stored done"
    hub = bot_hub_text(rw)
    assert BOOKED not in hub and label_of("past") not in hub
    day = [v for v in web_today(app).get("viewings") or [] if v.get("id") == s.viewing_id]
    assert len(day) == 1 and day[0].get("state") == "done" and day[0]["status_label"] == DONE


def test_today_web_items_equal_the_shared_items(app, rw):
    s = booked(app, rw)
    after(s, HOUR + 60)
    web = web_today(app).get("today_items")
    shared = today_items(rw)
    assert [(i.get("kind"), i.get("state"), i.get("sub")) for i in web] == \
           [(i.get("kind"), i.get("state"), i.get("sub")) for i in shared]
    assert any(i.get("state") == "past" for i in web)
