"""RENTERUI6 section 2a-2c: renter_followup.web_state and the web door, at function level (Opus round 0, 10/11/2026).

ACCEPTANCE FILE (R21): written by the gate before the code. Do not edit, rename, skip or xfail; make it pass by changing
product code only. Contract: _spec_renterui6.md section 2 (fixed 10/11 against S9B on main 16442a6).

- web_state(conn, request_id, listing_id, now) -> {"step": "t1"|"t2"|"t3"|None, "n": int, "progress": str|None}
- no row + latest verdict may_close -> t1; latest row from deal_check -> None; otherwise the step comes from
  renter_followup.next_step on the latest row (move_in -> t2, close -> t3, end -> None). One rule for bot and web.
- n == seen_count (the {n} of the bot callbacks).
A missing function is an AssertionError (need()), never an ImportError.
"""
from contextlib import closing

import pytest

from rui6_harness import FOLLOWUP_API, RENTER_TG, at_ask, booked_one, first_home_key, post, L
from rui6_harness import app, rw  # noqa: F401

STEP = {"move_in": "t2", "close": "t3", "end": None}


def need(name):
    from renter import renter_followup
    fn = getattr(renter_followup, name, None)
    assert fn is not None, "renter_followup.%s is missing (RENTERUI6 spec section 2)" % name
    return fn


def world(app, rw, verdict="may_close"):
    s = booked_one(app, rw)
    at_ask(s, L)
    key = first_home_key(app, s.rid)
    if verdict:
        assert post(app, s.rid, key, verdict)[0] == 200
    lid = rw.q("SELECT target FROM renter_offer_codes WHERE request_id=? AND kind='home' AND code=?", s.rid, key)
    assert lid, "harness: no home code"
    return s, key, str(lid[0]["target"])


def state(rw, s, lid):
    from db.core import connect
    web_state = need("web_state")
    with closing(connect()) as conn:
        return web_state(conn, s.rid, lid, rw.clock.t)


def answer(rw, s, key, lid, kind, value, source):
    from renter import renter_followup
    seen = renter_followup.seen_count(s.rid, lid)
    body, status = renter_followup.record(RENTER_TG, s.rid, key, kind, value, seen, source, now=rw.clock.t)
    assert status == 200, (status, body)
    rw.clock.t += 5
    return body


def bot_step(s, lid, kind, value):
    """What feat_renter's rb:f* branch draws next, computed exactly the way the bot does."""
    from renter import renter_followup
    from db import renter
    progress = (renter_followup.current(s.rid, lid).get("progress") or {}).get("value")
    status = (renter.get_request(s.rid) or {}).get("status", "open")
    return STEP[renter_followup.next_step(kind, value, progress, status)]


# ---- t1 -------------------------------------------------------------------------------------------------------------

def test_t1_after_may_close_and_exactly_three_keys(app, rw):
    s, key, lid = world(app, rw)
    assert state(rw, s, lid) == {"step": "t1", "n": 0, "progress": None}


@pytest.mark.parametrize("verdict", (None, "liked"))
def test_no_step_before_a_verdict_or_after_another_verdict(app, rw, verdict):
    s, key, lid = world(app, rw, verdict=verdict)
    assert state(rw, s, lid) == {"step": None, "n": 0, "progress": None}


# ---- t2 -------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("progress", ("deposited", "negotiating"))
def test_t2_after_deposit_or_negotiating_on_t1(app, rw, progress):
    s, key, lid = world(app, rw)
    answer(rw, s, key, lid, "progress", progress, "t1")
    assert state(rw, s, lid) == {"step": "t2", "n": 1, "progress": progress}


@pytest.mark.parametrize("progress", ("thinking",))
def test_thinking_ends_the_home(app, rw, progress):
    s, key, lid = world(app, rw)
    answer(rw, s, key, lid, "progress", progress, "t1")
    assert state(rw, s, lid) == {"step": None, "n": 1, "progress": progress}


def test_t4_negotiating_also_leads_to_t2_like_the_bot(app, rw):
    """S9B 5: a T4 answer deposited/negotiating goes on to T2 by the same rule."""
    s, key, lid = world(app, rw)
    answer(rw, s, key, lid, "progress", "thinking", "t1")
    answer(rw, s, key, lid, "progress", "negotiating", "t4")
    assert state(rw, s, lid) == {"step": "t2", "n": 2, "progress": "negotiating"}


def test_t4_dropped_gives_no_step(app, rw):
    s, key, lid = world(app, rw)
    answer(rw, s, key, lid, "progress", "negotiating", "t4")
    assert state(rw, s, lid)["step"] == "t2"
    answer(rw, s, key, lid, "move_in", "unsure", "t2")
    answer(rw, s, key, lid, "progress", "dropped", "t4")
    assert state(rw, s, lid) == {"step": None, "n": 3, "progress": "dropped"}


# ---- t3 -------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("move_in", ("this_week", "next_week", "this_month", "unsure"))
def test_t3_after_deposit_and_any_move_in_answer(app, rw, move_in):
    """S9B 5 + next_step: T3 after every T2 answer when the latest progress is deposited (unsure included).
    The round-0 draft ('T3 only with a move-in date') was wrong against S9B; see spec 2e."""
    s, key, lid = world(app, rw)
    answer(rw, s, key, lid, "progress", "deposited", "t1")
    answer(rw, s, key, lid, "move_in", move_in, "t2")
    assert state(rw, s, lid) == {"step": "t3", "n": 2, "progress": "deposited"}


@pytest.mark.parametrize("move_in", ("this_week", "unsure"))
def test_no_t3_after_negotiating(app, rw, move_in):
    s, key, lid = world(app, rw)
    answer(rw, s, key, lid, "progress", "negotiating", "t1")
    answer(rw, s, key, lid, "move_in", move_in, "t2")
    assert state(rw, s, lid) == {"step": None, "n": 2, "progress": "negotiating"}


def test_no_t3_when_the_request_is_already_closed(app, rw):
    from renter import renter_rules
    s, key, lid = world(app, rw)
    answer(rw, s, key, lid, "progress", "deposited", "t1")
    renter_rules.close_request_for(RENTER_TG, s.rid, rw.clock.t)
    rows = rw.q("SELECT status FROM renter_requests WHERE id=?", s.rid)
    assert rows[0]["status"] in ("closed", "expired"), "harness: the request did not close"
    answer(rw, s, key, lid, "move_in", "this_week", "t2")
    assert state(rw, s, lid) == {"step": None, "n": 2, "progress": "deposited"}


@pytest.mark.parametrize("close", ("yes", "no"))
def test_no_step_after_t3(app, rw, close):
    s, key, lid = world(app, rw)
    answer(rw, s, key, lid, "progress", "deposited", "t1")
    answer(rw, s, key, lid, "move_in", "unsure", "t2")
    answer(rw, s, key, lid, "close", close, "t3")
    assert state(rw, s, lid) == {"step": None, "n": 3, "progress": "deposited"}


# ---- deal_check rows ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("deal,progress", (("deposited", "deposited"), ("negotiating", "negotiating"),
                                           ("not_renting", "dropped")))
def test_a_deal_check_row_asks_nothing_on_the_web(app, rw, deal, progress):
    """S9B 9.3: the bot only thanks after a deal_check answer (no T2); the web shows no step either, even after
    may_close (the deal_check row replaces the open T1)."""
    from renter import renter_followup
    s, key, lid = world(app, rw)
    renter_followup.append_deal_check(s.rid, lid, deal, answered_at=rw.clock.t)
    assert state(rw, s, lid) == {"step": None, "n": 1, "progress": progress}


# ---- n and one rule -------------------------------------------------------------------------------------------------

def test_n_is_the_seen_count_after_every_answer(app, rw):
    from renter import renter_followup
    s, key, lid = world(app, rw)
    for kind, value, source in (("progress", "negotiating", "t1"), ("move_in", "next_week", "t2"),
                                ("progress", "deposited", "t4"), ("move_in", "this_month", "t2")):
        answer(rw, s, key, lid, kind, value, source)
        assert state(rw, s, lid)["n"] == renter_followup.seen_count(s.rid, lid)
    assert state(rw, s, lid) == {"step": "t3", "n": 4, "progress": "deposited"}


@pytest.mark.parametrize("chain", (
    (("progress", "deposited", "t1"), ("move_in", "unsure", "t2"), ("close", "no", "t3")),
    (("progress", "negotiating", "t1"), ("move_in", "this_week", "t2")),
    (("progress", "thinking", "t1"), ("progress", "deposited", "t4"), ("move_in", "next_week", "t2")),
    (("progress", "negotiating", "t4"), ("move_in", "unsure", "t2"), ("progress", "dropped", "t4")),
))
def test_bot_and_web_choose_the_same_step_after_every_answer(app, rw, chain):
    s, key, lid = world(app, rw)
    for kind, value, source in chain:
        answer(rw, s, key, lid, kind, value, source)
        assert state(rw, s, lid)["step"] == bot_step(s, lid, kind, value), (kind, value, source)


@pytest.mark.parametrize("forced,expected", (("end", None), ("close", "t3"), ("move_in", "t2")))
def test_web_state_asks_the_shared_next_step(app, rw, monkeypatch, forced, expected):
    """No second rule: whatever renter_followup.next_step says after the latest row is what the web shows."""
    from renter import renter_followup
    s, key, lid = world(app, rw)
    answer(rw, s, key, lid, "progress", "deposited", "t1")
    monkeypatch.setattr(renter_followup, "next_step", lambda *a, **k: forced)
    assert state(rw, s, lid)["step"] == expected


def test_web_state_writes_nothing(app, rw):
    s, key, lid = world(app, rw)
    answer(rw, s, key, lid, "progress", "negotiating", "t1")
    before = rw.q("SELECT COUNT(*) AS n FROM renter_home_states")[0]["n"]
    for _ in range(3):
        state(rw, s, lid)
    assert rw.q("SELECT COUNT(*) AS n FROM renter_home_states")[0]["n"] == before


# ---- the web door (section 2b/2c) -----------------------------------------------------------------------------------

def _door(app, s, body):
    return app.call("POST", FOLLOWUP_API + s.rid, uid=RENTER_TG, body=body)


@pytest.mark.parametrize("body", (
    {"kind": "progress", "code": "x", "source": "t1"},      # dropped exists only on the bot's T4
    {"kind": "progress", "code": "deposited", "source": "t1"},  # long names are not codes
    {"kind": "progress", "code": "d", "source": "t4"},
    {"kind": "progress", "code": "d", "source": "t2"},
    {"kind": "moved", "code": "y", "source": "t5"},
    {"kind": "move_in", "code": "z", "source": "t2"},
))
def test_door_refuses_codes_and_sources_the_screen_does_not_have(app, rw, body):
    s, key, lid = world(app, rw)
    status, got = _door(app, s, dict(body, home=key, seen=0))
    assert status == 400, (status, got)
    assert rw.q("SELECT * FROM renter_home_states") == []


def test_door_refuses_an_answer_for_a_step_that_is_not_on_screen(app, rw):
    s, key, lid = world(app, rw)
    status, got = _door(app, s, {"home": key, "kind": "move_in", "code": "w", "seen": 0, "source": "t2"})
    assert status == 409 and got.get("error") == "stale", (status, got)
    assert rw.q("SELECT * FROM renter_home_states") == []


def test_door_refuses_t1_when_the_verdict_is_not_may_close(app, rw):
    s, key, lid = world(app, rw, verdict="liked")
    status, got = _door(app, s, {"home": key, "kind": "progress", "code": "d", "seen": 0, "source": "t1"})
    assert status == 409 and got.get("error") == "stale", (status, got)
    assert rw.q("SELECT * FROM renter_home_states") == []


def test_door_answers_with_the_next_step_from_web_state(app, rw):
    s, key, lid = world(app, rw)
    status, got = _door(app, s, {"home": key, "kind": "progress", "code": "t", "seen": 0, "source": "t1"})
    assert status == 200, (status, got)
    assert got["value"] == "thinking" and got["home"] == {"key": key, "followup": state(rw, s, lid)}
    assert got["home"]["followup"] == {"step": None, "n": 1, "progress": "thinking"}
