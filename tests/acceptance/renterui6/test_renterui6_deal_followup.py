"""RENTERUI6 lane 1b (deal_check screen, works on main) and section 2 (T1/T2/T3, waits for branch s9b).

Meaning only (G10). The xfail(strict) marks named RUI6-WAIT-S9B come off when branch s9b is on main and the hook
renter_followup.web_state exists (spec section 2).
"""
import json

import pytest

from rui6_harness import (DEAL_API, FOLLOWUP_API, GUTTER, RENTER_TG, back_visible, bar_count, booked_one, booked_two,
                          first_home_key, framed, open_debrief, page_ok, rect, text_of, texts, watch_posts, at_ask, L)
from rui6_harness import app, phone, rw  # noqa: F401

WAIT = pytest.mark.xfail(strict=True, reason="RUI6-WAIT-S9B")
OTHER = 777000111


def _deal(app, rw, uid=RENTER_TG):
    s = booked_one(app, rw)
    at_ask(s, L)
    key = first_home_key(app, s.rid)
    return s, key


# ---- deal_check API ------------------------------------------------------------------------------------------------

def test_get_deal_check_gives_the_home_the_answer_and_the_neutral_texts(app, rw):
    s, key = _deal(app, rw)
    status, body = app.call("GET", DEAL_API + s.rid + "/" + key, uid=RENTER_TG)
    assert status == 200, (status, body)
    assert body["home"]["key"] == key and body["home"]["title"] and body["answer"] is None
    for k in ("deal_check_ask", "deal_check_deposited", "deal_check_negotiating", "deal_check_not_renting",
              "deal_check_thanks"):
        assert body["texts"].get(k), k
    assert "môi giới" not in body["texts"]["deal_check_ask"].lower()


def test_post_deal_check_uses_the_shared_record_and_overwrites(app, rw):
    s, key = _deal(app, rw)
    status, body = app.call("POST", DEAL_API + s.rid + "/" + key, uid=RENTER_TG, body={"answer": "negotiating"})
    assert status == 200, (status, body)
    assert [r["answer"] for r in rw.q("SELECT answer FROM renter_deal_checks WHERE request_id=?", s.rid)] == ["negotiating"]
    assert app.call("POST", DEAL_API + s.rid + "/" + key, uid=RENTER_TG, body={"answer": "deposited"})[0] == 200
    rows = rw.q("SELECT answer FROM renter_deal_checks WHERE request_id=?", s.rid)
    assert [r["answer"] for r in rows] == ["deposited"], "one row per (request, home), like the bot"
    assert app.call("GET", DEAL_API + s.rid + "/" + key, uid=RENTER_TG)[1]["answer"] == "deposited"


def test_post_deal_check_changes_no_deal_and_no_fee(app, rw):
    s, key = _deal(app, rw)
    tables = [r["name"] for r in rw.q("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%deal%'")]
    before = {t: rw.q("SELECT COUNT(*) AS n FROM " + t)[0]["n"] for t in tables if t != "renter_deal_checks"}
    assert app.call("POST", DEAL_API + s.rid + "/" + key, uid=RENTER_TG, body={"answer": "deposited"})[0] == 200
    after = {t: rw.q("SELECT COUNT(*) AS n FROM " + t)[0]["n"] for t in before}
    assert before == after


def test_deal_check_refuses_other_people_bad_answers_and_unknown_homes(app, rw):
    s, key = _deal(app, rw)
    assert app.call("GET", DEAL_API + s.rid + "/" + key, uid=OTHER)[0] in (403, 404)
    assert app.call("POST", DEAL_API + s.rid + "/" + key, uid=OTHER, body={"answer": "deposited"})[0] in (403, 404)
    assert app.call("POST", DEAL_API + s.rid + "/" + key, uid=RENTER_TG, body={"answer": "maybe"})[0] == 400
    assert app.call("POST", DEAL_API + s.rid + "/" + key, uid=RENTER_TG, body=None)[0] == 400
    assert app.call("GET", DEAL_API + s.rid + "/zzzzzzzzzzzz", uid=RENTER_TG)[0] == 404
    assert rw.q("SELECT * FROM renter_deal_checks") == []


# ---- deal_check screen ---------------------------------------------------------------------------------------------

def _open_deal(p, rid, key, state="ready"):
    p.go("/v2/deal/%s/%s" % (rid, key), "[data-deal-page]")
    p.wait('[data-deal-state="%s"]' % state)


def test_deal_screen_is_one_tap_and_thanks_without_a_bottom_button(app, rw, phone):
    s, key = _deal(app, rw)
    p = phone()
    _open_deal(p, s.rid, key)
    assert back_visible(p) and bar_count(p) == 0
    assert p.count("[data-deal-answer]") == 3
    framed(p, "[data-deal-card]")
    assert rect(p, '[data-deal-answer="not_renting"]')["bottom"] <= 844
    sent = watch_posts(p)
    p.tap('[data-deal-answer="deposited"]')
    p.wait('[data-deal-state="done"]')
    assert len([u for u in sent if DEAL_API in u]) == 1
    assert [r["answer"] for r in rw.q("SELECT answer FROM renter_deal_checks")] == ["deposited"]
    assert p.count("[data-deal-answer]") == 0 and bar_count(p) == 0


def test_deal_screen_asks_in_the_neutral_words_of_the_bot(app, rw, phone):
    s, key = _deal(app, rw)
    p = phone()
    _open_deal(p, s.rid, key)
    status, body = app.call("GET", DEAL_API + s.rid + "/" + key, uid=RENTER_TG)
    ask = body["texts"]["deal_check_ask"].replace("{home}", body["home"]["title"])
    assert ask in text_of(p) or body["texts"]["deal_check_ask"].split("{home}")[0].strip() in text_of(p)
    assert "chốt" not in text_of(p, "[data-deal-page] h1").lower()


@pytest.mark.parametrize("status,state,retry", ((500, "error", 1), (401, "session", 0), (404, "empty", 0)))
def test_deal_screen_states_error_session_empty(app, rw, phone, status, state, retry):
    s, key = _deal(app, rw)

    def hook(route):
        if DEAL_API in route.request.url and route.request.method == "GET":
            route.fulfill(status=status, content_type="application/json", body=json.dumps({"error": "x"}))
            return True
        return False
    p = phone(hook=hook)
    p.go("/v2/deal/%s/%s" % (s.rid, key), "[data-deal-page]")
    p.wait('[data-deal-state="%s"]' % state)
    assert p.count("[data-retry]") == retry


def test_startapp_dc_opens_the_deal_screen(app, rw, phone):
    s, key = _deal(app, rw)
    p = phone(start="dc_%s_%s" % (s.rid[3:], key))
    p.open_root()
    p.wait('[data-deal-state="ready"]')


# ---- waits for s9b -------------------------------------------------------------------------------------------------

def test_deal_check_answer_also_adds_the_s9b_progress_row(app, rw):
    s, key = _deal(app, rw)
    assert app.call("POST", DEAL_API + s.rid + "/" + key, uid=RENTER_TG, body={"answer": "not_renting"})[0] == 200
    got = rw.q("SELECT kind, value, source FROM renter_home_states WHERE request_id=?", s.rid)
    assert [(r["kind"], r["value"], r["source"]) for r in got] == [("progress", "dropped", "deal_check")]


def test_page_tells_the_step_after_may_close(app, rw):
    s = booked_one(app, rw)
    at_ask(s, L)
    key = first_home_key(app, s.rid)
    from rui6_harness import post
    assert post(app, s.rid, key, "may_close")[0] == 200
    home = page_ok(app, s.rid)["viewings"][0]["homes"][0]
    assert home["followup"]["step"] == "t1" and isinstance(home["followup"]["n"], int)


def test_followup_post_records_and_moves_t1_to_t2_to_t3(app, rw):
    s = booked_one(app, rw)
    at_ask(s, L)
    key = first_home_key(app, s.rid)
    from rui6_harness import post
    assert post(app, s.rid, key, "may_close")[0] == 200
    f = page_ok(app, s.rid)["viewings"][0]["homes"][0]["followup"]
    body = {"home": key, "kind": "progress", "code": "d", "seen": f["n"], "source": "t1"}
    status, got = app.call("POST", FOLLOWUP_API + s.rid, uid=RENTER_TG, body=body)
    assert status == 200 and got["home"]["followup"]["step"] == "t2", (status, got)
    assert got["home"]["key"] == key and got["home"]["followup"]["progress"] == "deposited"
    assert got["home"]["followup"]["n"] == f["n"] + 1 and got["value"] == "deposited", "code d -> value deposited"
    body = {"home": key, "kind": "move_in", "code": "w", "seen": got["home"]["followup"]["n"], "source": "t2"}
    status, got = app.call("POST", FOLLOWUP_API + s.rid, uid=RENTER_TG, body=body)
    assert status == 200 and got["home"]["followup"]["step"] == "t3"
    stale = app.call("POST", FOLLOWUP_API + s.rid, uid=RENTER_TG, body=dict(body, seen=0))
    assert stale[0] == 409, "an old tap is refused like the bot's _stale"


def test_followup_belongs_to_the_owner_only(app, rw):
    s = booked_one(app, rw)
    at_ask(s, L)
    key = first_home_key(app, s.rid)
    body = {"home": key, "kind": "progress", "code": "t", "seen": 0, "source": "t1"}
    assert app.call("POST", FOLLOWUP_API + s.rid, uid=OTHER, body=body)[0] in (403, 404)
    assert rw.q("SELECT * FROM renter_home_states") == []


def test_t1_screen_has_three_rows_no_tags_and_one_tap_to_t2(app, rw, phone):
    """T1 -> T2 -> end on the screen, one POST per tap.

    Changed 10/11 (contract section 2a/2e): the round-0 draft said "unsure: no T3". S9B on main asks T3 after ANY T2
    answer when the latest progress is deposited (spec s9b 5, next_step, test_s9b_chain uses deposit+unsure -> T3).
    So the no-T3 path is now negotiating -> T2 -> end, which is the S9B rule; deposit -> T3 is the next test and
    test_renterui6_web_state.py (deposit + unsure -> t3).
    """
    s, p = open_debrief(app, rw, phone, booked_one)
    p.tap('[data-verdict="may_close"]')
    p.wait('[data-followup="t1"]')
    assert p.count('[data-followup="t1"] [data-answer]') == 3 and p.count("[data-tag]") == 0
    assert p.count("[data-note]") <= 1
    sent = watch_posts(p)
    p.tap('[data-followup="t1"] [data-answer="negotiating"]')
    p.wait('[data-followup="t2"]')
    assert len([u for u in sent if FOLLOWUP_API in u]) == 1
    assert p.count('[data-followup="t2"] [data-answer]') == 4
    p.tap('[data-followup="t2"] [data-answer="unsure"]')
    p.wait('[data-followup="end"]')         # negotiating: no T3 whatever the T2 answer (S9B spec 5)
    assert p.count('[data-followup="t3"]') == 0
    assert len([u for u in sent if FOLLOWUP_API in u]) == 2
    got = rw.q("SELECT kind, value, source FROM renter_home_states WHERE request_id=? ORDER BY id", s.rid)
    assert [(r["kind"], r["value"], r["source"]) for r in got] == [
        ("progress", "negotiating", "t1"), ("move_in", "unsure", "t2")]
    assert p.main_button().strip() == "Xong", "the S9ONE bottom button stays"


def test_t3_asks_to_stop_only_after_deposit_and_move_in(app, rw, phone):
    s, p = open_debrief(app, rw, phone, booked_one)
    p.tap('[data-verdict="may_close"]')
    p.wait('[data-followup="t1"]')
    p.tap('[data-followup="t1"] [data-answer="deposited"]')
    p.wait('[data-followup="t2"]')
    p.tap('[data-followup="t2"] [data-answer="this_week"]')
    p.wait('[data-followup="t3"]')
    assert p.count('[data-followup="t3"] [data-answer]') == 2
