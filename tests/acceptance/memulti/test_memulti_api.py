"""ME-MULTI data (owner popup 07/11): with two or more live requests the hub lists them newest first, shows the newest
by default, and GET /api/renter/me?request=<rid> turns the whole hub (Today, five rows, counts, page paths, privacy)
to that request. Ownership is checked on the server. Spec: .coord/memulti/spec.md sections 1-3."""
import sqlite3
from contextlib import closing

import pytest

from memulti_harness import *  # noqa: F401,F403
from memulti_harness import (LANGS, ME, OTHER_TG, RENTER_TG, app, booked, close, end_closed, jsdump,  # noqa: F401
                             live_ids, me_for, me_ok, me_pick, page_of, paths, row, rw, three, today, two)


# ---- who has a picker --------------------------------------------------------------------------------------------

def test_one_live_request_lists_only_itself(app, rw):
    rid, _, _ = rw.scene()
    body = me_ok(app)
    assert body["request"]["id"] == rid
    assert live_ids(body) == [rid], "one live request: nothing to choose (the UI shows no picker)"


def test_an_ended_request_is_not_a_choice(app, rw):
    old, _, _ = rw.scene()
    end_closed(rw, old)
    rw.tick()
    rw.clock.advance(60)
    new = rw.request()
    body = me_ok(app)
    assert body["request"]["id"] == new
    assert live_ids(body) == [new], "a request ended inside 30 days is read only and never in the picker"


def test_only_an_ended_request_gives_no_choices(app, rw):
    rid, _, _ = rw.scene()
    end_closed(rw, rid)
    rw.tick()
    body = me_ok(app)
    assert body["request"]["id"] == rid and body["request"]["ended"] is True, "control: 2C read-only hub"
    assert live_ids(body) == []


def test_no_request_lists_nothing(app, rw):
    body = me_ok(app)
    assert body["request"] is None and live_ids(body) == []


# ---- two or three live requests ------------------------------------------------------------------------------------

def test_live_requests_come_newest_first_and_the_newest_is_shown(app, rw):
    a, b, c = three(rw)
    body = me_ok(app)
    assert live_ids(body) == [c, b, a]
    assert body["request"]["id"] == c, "default = newest live request"
    for item in body["requests"]:
        assert isinstance(item["summary"], str) and item["summary"].strip(), item
        assert item["status"] in ("open", "proposed", "chosen"), item
        assert item["created_at"], item
    summaries = [item["summary"] for item in body["requests"]]
    assert len(set(summaries)) == 3, f"three different requests read as three different lines: {summaries}"


def test_choosing_an_older_request_turns_rows_counts_and_paths(app, rw):
    a, b = two(rw)
    default = me_ok(app)
    assert default["request"]["id"] == b
    assert row(default, "offers")["count"] == 0, "control: nothing offered on B yet"
    assert all(p.endswith(b) for p in paths(default)), paths(default)

    body = me_pick(app, a)
    assert body["request"]["id"] == a
    assert row(body, "offers")["count"] == 5 and row(body, "offers")["path"] == "/offers/" + a
    assert row(body, "schedule")["path"] == "/schedule/" + a
    assert row(body, "request")["path"] == "/request/" + a
    assert row(body, "privacy")["path"].startswith("/me/privacy")
    got = paths(body)
    assert got and all(p.endswith(a) for p in got), got
    assert b not in jsdump([body["today"], body["rows"], body["privacy"]]), "nothing of B leaks into A's hub"
    assert live_ids(body) == [b, a], "the list does not move when another request is shown"


def test_today_follows_the_chosen_request(app, rw):
    s = booked(app, rw)                                   # A: Linh confirmed tomorrow 09:00
    rw.clock.advance(60)
    b = rw.request()
    default = me_ok(app)
    assert default["request"]["id"] == b
    assert today(default, "viewing") is None, "B has no viewing"
    assert row(default, "schedule")["count"] == 0
    assert default["privacy"]["contacts"]["open"] is False

    body = me_pick(app, s.rid)
    assert body["today"] and body["today"][0]["kind"] == "viewing"
    assert body["today"][0]["path"] == "/schedule/" + s.rid
    assert row(body, "schedule")["count"] == 1
    assert body["privacy"]["contacts"] == {"open": True, "path": "/contacts/" + s.rid, "count": 1}
    assert body["privacy"]["kept"]["path"] == "/kept/" + s.rid
    assert body["privacy"]["history"]["path"] == "/history/" + s.rid


def test_the_chosen_hub_equals_the_hub_of_that_request_alone(app, rw):
    a, _, _ = rw.scene()
    alone = me_ok(app)                                    # A while it is the only live request
    rw.clock.advance(60)
    rw.request()
    picked = me_pick(app, a)
    for key in ("request", "today", "rows", "privacy"):
        assert picked[key] == alone[key], key


def test_looking_at_a_request_is_not_opening_its_offers(app, rw):
    a, b = two(rw)
    assert row(me_pick(app, a), "offers")["new"] == 5
    assert row(me_pick(app, a), "offers")["new"] == 5, "the hub only reads; Offers marks seen"
    page_of(app, a)
    assert row(me_pick(app, a), "offers")["new"] == 0


def test_an_empty_parameter_is_the_default(app, rw):
    a, b = two(rw)
    status, body = app.call("GET", ME + "?request=", uid=RENTER_TG)
    assert status == 200 and body["request"]["id"] == b
    assert live_ids(body) == [b, a]


# ---- the chosen request ends ---------------------------------------------------------------------------------------

def test_a_chosen_request_that_closed_falls_back_to_the_newest(app, rw):
    a, b, c = three(rw)
    assert me_pick(app, b)["request"]["id"] == b, "control"
    close(rw, b)
    body = me_pick(app, b)
    assert body["request"]["id"] == c, "own request, no longer live: 200 with the default"
    assert live_ids(body) == [c, a]


def test_closing_the_newest_leaves_one_choice_and_no_picker(app, rw):
    a, b = two(rw)
    close(rw, b)
    body = me_pick(app, b)
    assert body["request"]["id"] == a
    assert live_ids(body) == [a]


def test_an_expired_choice_falls_back_too(app, rw):
    a, b = two(rw)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_requests SET status='expired', ended_at=? WHERE id=?", (rw.clock.t, a))
        conn.commit()
    body = me_pick(app, a)
    assert body["request"]["id"] == b and live_ids(body) == [b]


# ---- ownership -----------------------------------------------------------------------------------------------------

LC = {"areas": [{"name": "Liên Chiểu", "district": "Liên Chiểu", "ward": None}], "district": "Liên Chiểu"}


def test_another_renters_request_is_404_and_shows_nothing(app, rw):
    a, b = two(rw)
    theirs = rw.request(LC, tg=OTHER_TG)
    assert me_pick(app, theirs, uid=OTHER_TG)["request"]["id"] == theirs, "control: the owner may open it"
    status, body = me_for(app, theirs)
    assert status == 404 and body.get("error") == "not_found", (status, body)
    text = jsdump(body)
    assert theirs not in text and "Liên Chiểu" not in text and "rows" not in body and "requests" not in body
    status, body = me_for(app, a, uid=OTHER_TG)
    assert status == 404, "the stranger cannot open the renter's older request either"
    assert a not in jsdump(body)


@pytest.mark.parametrize("wanted", ["rr:0123456789ab", "x' OR 1=1 --", "../me", "0"])
def test_unknown_or_junk_ids_get_the_same_404(app, rw, wanted):
    rw.scene()
    theirs = rw.request(tg=OTHER_TG)
    stranger = me_for(app, theirs)
    got = me_for(app, wanted)
    assert got[0] == stranger[0] == 404, (got[0], stranger[0])
    assert got[1] == stranger[1], "no way to tell 'not yours' from 'does not exist'"


def test_a_user_without_requests_cannot_open_any(app, rw):
    a, _, _ = rw.scene()
    status, body = me_for(app, a, uid=OTHER_TG)
    assert status == 404 and a not in jsdump(body)


def test_the_parameter_still_needs_a_session(app, rw):
    a, b = two(rw)
    assert me_for(app, a)[0] == 200, "control"
    assert me_for(app, a, uid=None)[0] == 401


# ---- texts ---------------------------------------------------------------------------------------------------------

def test_picker_texts_in_five_languages(app, rw):
    english = None
    for i, lang in enumerate(LANGS):
        tg = 91000300 + i
        rw.request(tg=tg, lang=lang)
        texts = me_ok(app, uid=tg)["texts"]
        for key in ("hub_pick_title", "hub_pick_count"):
            assert isinstance(texts.get(key), str) and texts[key].strip(), (lang, key)
        assert "{n}" in texts["hub_pick_count"], (lang, texts["hub_pick_count"])
        if lang == "en":
            english = texts
        elif english:
            assert texts["hub_pick_title"] != english["hub_pick_title"], (lang, "not translated")
