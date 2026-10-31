"""A field the renter did not touch cannot block a save. The mini app form sends all eight fields, and a
request lives seven days, so a stored move-in date can pass while the request is still open."""
import pytest

from reqedit_harness import OTHER_TG, RENTER_TG, app, bot_fields, rw, vn_date

PATH = "/api/renter/request/"


def _stale(rw):
    return rw.request(fields={"move_in": vn_date(rw, -2)}, bridge=False)


def _full_form(app, rid):
    """What the page holds after GET: every field as the server gave it."""
    status, body = app.call("GET", PATH + rid, uid=RENTER_TG)
    assert status == 200, body
    return dict(body["request"]["fields"])


def test_stale_move_in_left_alone_does_not_block_a_budget_change(rw):
    rid = _stale(rw)
    stale = vn_date(rw, -2)
    res = rw.edit(RENTER_TG, rid, {"move_in": stale, "max_price": 9_000_000})
    assert res["ok"] is True, res
    assert res["changed"] == ["max_price"]
    fields = rw.rr(rid)["parsed_fields"]
    assert fields["max_price"] == 9_000_000
    assert fields.get("move_in", fields.get("move_in_date")) == stale


def test_full_form_from_get_saves_when_only_one_field_changed(app, rw):
    rid = _stale(rw)
    form = _full_form(app, rid)
    assert form["move_in"] == vn_date(rw, -2), "the fixture must really hold a past date"
    form["max_price"] = 9_000_000
    status, body = app.call("PUT", PATH + rid, uid=RENTER_TG, body={"changes": form})
    assert status == 200, body
    assert body["changed"] == ["max_price"]


def test_stale_date_left_alone_is_no_change_and_counts_nothing(app, rw):
    rid = _stale(rw)
    before = rw.status(rid)["edits_used"]
    status, body = app.call("PUT", PATH + rid, uid=RENTER_TG, body={"changes": _full_form(app, rid)})
    assert status == 200, body
    assert body["changed"] == []
    assert rw.status(rid)["edits_used"] == before


def test_moving_a_stale_date_to_another_past_date_is_still_refused(rw):
    """Control: skipping unchanged fields must not switch the past-date rule off."""
    rid = _stale(rw)
    res = rw.edit(RENTER_TG, rid, {"move_in": vn_date(rw, -1)})
    assert res["ok"] is False and res["reason"] == "invalid"
    assert [e["field"] for e in res["errors"]] == ["move_in"]


def test_a_new_past_date_on_a_request_without_one_is_still_refused(rw):
    rid = rw.request(bridge=False)
    res = rw.edit(RENTER_TG, rid, {"move_in": vn_date(rw, -1)})
    assert res["ok"] is False and res["reason"] == "invalid"


def test_stored_area_outside_the_list_left_alone_does_not_block(app, rw):
    rid = rw.request(fields={"areas": [{"name": "Atlantis", "district": "Atlantis", "ward": None}]}, bridge=False)
    form = _full_form(app, rid)
    assert form["areas"] == ["Atlantis"], "the fixture must really hold an out-of-list area"
    form["max_price"] = 9_000_000
    status, body = app.call("PUT", PATH + rid, uid=RENTER_TG, body={"changes": form})
    assert status == 200, body
    assert body["changed"] == ["max_price"]


def test_ownership_still_comes_first_for_a_full_form(app, rw):
    rid = _stale(rw)
    status, body = app.call("PUT", PATH + rid, uid=OTHER_TG, body={"changes": _full_form(app, rid)})
    assert status == 404 and body == {"error": "not_found"}
