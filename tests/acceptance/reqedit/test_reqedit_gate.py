"""REQEDIT gate tests, written by the gate after the mutation run (31/10/2026).

They close holes the first 160 tests left: the public words route, the limit screen, the atomic save, the
unchanged-field skip and the regular tick. All must be green on correct code; each one is tied to a mutation.
"""
import json
import pathlib
import re
import sqlite3
from contextlib import closing

import pytest

from reqedit_harness import (B1, B2, B3, B4, LANGS, RENTER_PHONE, RENTER_TG, ROOT, app, bot_fields, need, prod, run, rw)
from test_reqedit_notify import _crowd

BOOTSTRAP = {"edit_loading", "edit_error_network", "edit_session_expired", "edit_empty", "edit_retry", "edit_title"}


def sql(rw, stmt, *args):
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute(stmt, args)
        conn.commit()


def dump(rw):
    with closing(sqlite3.connect(rw.path)) as conn:
        return {table: conn.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall()
                for table in ("renter_requests", "clients", "match_requests", "send_queue")}


def use_all_edits(rw, rid, mr):
    for price in (14_000_000, 13_000_000, 12_000_000):
        assert rw.edit(RENTER_TG, rid, {"max_price": price})["ok"]
        rw.window(mr)
    assert rw.status(rid)["reason"] == "limit"


# ---- the public words route (X1, X2, X3)
def test_public_words_need_no_signature_and_carry_only_the_loading_words(app):
    code, body = app.call("GET", "/api/renter/texts/vi")
    assert code == 200
    assert set(body) == {"texts"}
    # The compare screen adds exactly its own six loading words; nothing else may join them.
    assert set(body["texts"]) == BOOTSTRAP | {
        "offer_title", "offer_loading", "offer_empty", "offer_error_network",
        "offer_retry", "offer_session_expired",
        # RENTERUI2 gate r1 (09/11): generic state/grid labels, no request data
        "renter_reopen_bot", "hub_open_bot", "offer_row_bedrooms", "offer_row_bathrooms"}


@pytest.mark.parametrize("lang", LANGS)
def test_public_words_follow_the_language_asked_for(app, lang):
    text = prod("renter.renter_text")
    code, body = app.call("GET", f"/api/renter/texts/{lang}")
    assert code == 200
    assert body["texts"]["edit_title"] == text.get("edit_title", lang)


def test_public_words_for_an_unknown_language_are_english(app):
    text = prod("renter.renter_text")
    code, body = app.call("GET", "/api/renter/texts/xx")
    assert code == 200 and body["texts"]["edit_empty"] == text.get("edit_empty", "en")


# ---- the limit screen (X4, X5)
def test_after_the_limit_only_the_broker_count_can_still_be_saved_over_http(app):
    rw = app.world
    rid = rw.request()
    use_all_edits(rw, rid, rw.mr_of(rid))
    code, page = app.call("GET", f"/api/renter/request/{rid}", RENTER_TG)
    assert code == 200 and page["request"]["editable"] is False and page["request"]["reason"] == "limit"
    code, body = app.call("PUT", f"/api/renter/request/{rid}", RENTER_TG, body={"changes": {"max_price": 9_000_000}})
    assert code == 409 and body["error"] == "limit_reached" and body["text"]
    # LEADPRIO L6 (owner 2/11): the broker count is not an edit field any more, so even at the limit it is
    # an unknown field (400) and the stored value stays as it was.
    before = rw.rr(rid)["parsed_fields"].get("max_brokers")
    code, body = app.call("PUT", f"/api/renter/request/{rid}", RENTER_TG, body={"changes": {"max_brokers": 10}})
    assert code == 400, (code, body)
    assert rw.rr(rid)["parsed_fields"].get("max_brokers") == before


def test_the_page_shows_the_count_only_form_at_the_limit_and_it_sends_only_the_count():
    src = (pathlib.Path(ROOT) / "webapp" / "static" / "v2" / "pages-request.js").read_text(encoding="utf-8")
    # LEADPRIO L6 (owner 2/11): the count-only form at the limit is gone; the page never sends max_brokers.
    assert "mountLimitForm" not in src and "max_brokers" not in src


# ---- nothing stays when a step of the save fails (spec section 6; Y1, Y2)
@pytest.mark.parametrize("step", ["client_row", "count", "queue"])
def test_a_failure_at_any_step_of_the_save_leaves_nothing(rw, monkeypatch, step):
    rw.lister(B1)
    rid = rw.request()
    before = dump(rw)

    def boom(*a, **k):
        raise RuntimeError("step failed")

    if step == "client_row":
        monkeypatch.setattr(rw.renter, "sync_virtual_client", boom)
    elif step == "count":
        monkeypatch.setattr(prod("db.match"), "mark_requirement_changed", boom)
    else:
        scan = prod("db.renter_scan")
        real = scan.refresh_leads

        def only_the_apply(*a, **k):
            if k.get("planned") is not None:
                boom()
            return real(*a, **k)
        monkeypatch.setattr(scan, "refresh_leads", only_the_apply)
    with pytest.raises(RuntimeError):
        rw.edit(RENTER_TG, rid, {"max_price": 9_000_000})
    assert dump(rw) == before


# ---- leaving a field alone (X7, X9, X10)
def test_the_same_choices_in_another_order_are_no_edit(rw):
    fields = {"accepted_bedrooms": [1, 2],
              "areas": [{"name": n, "district": n, "ward": None} for n in ("Hải Châu", "Sơn Trà")]}
    rid = rw.request(fields)
    mr = rw.mr_of(rid)
    res = rw.edit(RENTER_TG, rid, {"accepted_bedrooms": [2, 1], "areas": ["Sơn Trà", "Hải Châu"]})
    assert res["ok"] is True and res["changed"] == []
    row = rw.mrow(mr)
    assert row["change_count"] == 0 and not row["pending_sync"]


def test_an_old_price_pair_left_alone_does_not_block_another_field(rw):
    rid = rw.request(bot_fields(min_price=20_000_000, max_price=15_000_000))
    res = rw.edit(RENTER_TG, rid, {"min_price": 20_000_000, "max_price": 15_000_000, "pets": "allowed"})
    assert res["ok"] is True and res["changed"] == ["pets"]


def test_an_old_overlap_left_alone_does_not_block_another_field(rw):
    rid = rw.request(bot_fields(excluded_areas=[{"district": "Hải Châu"}]))
    res = rw.edit(RENTER_TG, rid, {"areas": ["Hải Châu"], "excluded_areas": ["Hải Châu"], "pets": "allowed"})
    assert res["ok"] is True and res["changed"] == ["pets"]


def test_a_new_overlap_is_refused(rw):
    rid = rw.request()
    res = rw.edit(RENTER_TG, rid, {"excluded_areas": ["Hải Châu"]})
    assert res["ok"] is False and [e["code"] for e in res["errors"]] == ["overlap_area"]


def test_a_changed_value_of_the_wrong_type_is_never_taken_for_unchanged(rw):
    rid = rw.request()
    for changes in ({"max_brokers": "5"}, {"max_price": "15000000"}):
        res = rw.edit(RENTER_TG, rid, changes)
        assert res["ok"] is False and res["reason"] == "invalid", changes


# ---- the regular tick (Y4)
def test_the_tick_alone_rewrites_and_requeues_when_no_edit_ran(rw):
    for b in (B1, B2):
        rw.lister(b)
    rid = rw.request()
    mr = rw.mr_of(rid)
    sql(rw, "UPDATE send_queue SET status='failed', attempts=0 WHERE request_id=? AND broker_id=?", mr, B2)
    rw.dispatch()
    assert rw.lead_row(mr, B2)["status"] == "queued"


# ---- the mini app error shape (Y8, Y9)
def test_a_refused_field_comes_back_with_its_name_for_the_form(app):
    rw = app.world
    rid = rw.request()
    code, body = app.call("PUT", f"/api/renter/request/{rid}", RENTER_TG, body={"changes": {"max_price": 1}})
    assert code == 400
    assert [(f["field"], f["reason"]) for f in body["fields"]] == [("max_price", "out_of_range")]


@pytest.mark.parametrize("bad", [None, [], ["max_price"], "max_price", 5])
def test_a_body_without_a_changes_object_is_refused(app, bad):
    rw = app.world
    rid = rw.request()
    code, body = app.call("PUT", f"/api/renter/request/{rid}", RENTER_TG, body={"changes": bad})
    assert code == 400 and body["error"] == "bad_field"


# ---- a refused name and a far date (Y10, Y11), the hidden date (Y14)
def test_a_name_that_is_not_in_the_ward_list_is_refused(rw):
    rid = rw.request()
    res = rw.edit(RENTER_TG, rid, {"excluded_areas": ["Phường Không Có Thật"]})
    assert res["ok"] is False and [e["code"] for e in res["errors"]] == ["unknown_area"]


def test_a_date_more_than_a_year_ahead_is_refused_and_one_inside_is_kept_on_the_hidden_row(rw):
    from reqedit_harness import vn_date
    rid = rw.request()
    res = rw.edit(RENTER_TG, rid, {"move_in": vn_date(rw, 366)})
    assert res["ok"] is False and [e["code"] for e in res["errors"]] == ["out_of_range"]
    day = vn_date(rw, 30)
    assert rw.edit(RENTER_TG, rid, {"move_in": day})["ok"]
    assert rw.vclient(rid)["move_in_date"] == day


# ---- a requeued lead carries the new content (Y16)
def test_a_requeued_lead_shows_the_new_budget(rw):
    for b in (B1, B2):
        rw.lister(b)
    rid = rw.request()
    mr = rw.mr_of(rid)
    sql(rw, "UPDATE send_queue SET status='failed', attempts=0 WHERE request_id=? AND broker_id=?", mr, B2)
    assert rw.edit(RENTER_TG, rid, {"max_price": 13_000_000})["ok"]
    row = rw.lead_row(mr, B2)
    assert row["status"] == "queued" and re.search(r"13\s?(?:tr|triệu)", json.loads(row["payload"])["text"])


def test_no_phone_in_the_public_or_private_answers(app):
    rw = app.world
    rid = rw.request()
    _, private = app.call("GET", f"/api/renter/request/{rid}", RENTER_TG)
    _, public = app.call("GET", "/api/renter/texts/vi")
    assert RENTER_PHONE not in json.dumps(private) + json.dumps(public)


# ---- survivors of the first mutation run (M28b, M39b, M44b, M50a, M53, Y13)
def test_a_correction_inside_the_window_of_the_third_edit_is_now_refused(rw):
    # SIMFIX 5 (Khanh 28/11): was "still allowed"; every edit counts, so the fourth is refused even inside the window.
    rid = rw.request()
    mr = rw.mr_of(rid)
    for price in (14_000_000, 13_000_000):
        assert rw.edit(RENTER_TG, rid, {"max_price": price})["ok"]
        rw.window(mr)
    assert rw.edit(RENTER_TG, rid, {"max_price": 12_000_000})["ok"]
    state = rw.status(rid)
    assert state["reason"] == "limit" and state["editable"] is False and state["edits_used"] == 3
    assert not rw.edit(RENTER_TG, rid, {"max_price": 11_000_000})["ok"]
    assert rw.mrow(mr)["change_count"] == 3
    rw.window(mr)
    assert rw.status(rid)["reason"] == "limit"


def test_broker_requests_keep_their_60_minute_notice_and_renter_requests_do_not(rw):
    rw.lister(B1, price=14_000_000)
    mr = rw.real_request()
    rw.propose(B1, mr)
    rw.match.mark_requirement_changed(rw.mrow(mr)["client_id"], ["budget_max"])
    rw.clock.advance(301)
    holder = [n for n in rw.match.sync_requirement_change(mr, now=rw.clock.t) if n["kind"] == "sync_holder"]
    assert len(holder) == 1 and "60 phút" in holder[0]["text_vi"], holder


def test_a_lead_cancelled_while_the_slice_is_sending_is_not_sent(rw):
    rid, mr, _ = _crowd(rw, 3)
    send_due = need("db.send_queue", "send_due")
    sent = []

    async def sender(chat_id, payload):
        sent.append(chat_id)
        if len(sent) == 1:
            sql(rw, "UPDATE send_queue SET status='failed' WHERE request_id=? AND status='queued'", mr)

    rw.clock.advance(2)
    run(send_due(sender, now=rw.clock.t))
    assert len(sent) == 1, sent


def test_a_broker_who_already_proposed_is_not_requeued_by_a_larger_count(rw):
    for b in (B1, B2):
        rw.lister(b)
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.proposal(B2, mr)
    sql(rw, "UPDATE send_queue SET status='failed', attempts=0 WHERE request_id=? AND broker_id=?", mr, B2)
    # LEADPRIO L6 (owner 2/11): no larger count exists; a requirement edit that widens the request is the
    # nearest way to ask for a requeue, and a broker who already proposed is still not requeued.
    assert rw.edit(RENTER_TG, rid, {"max_price": 16_000_000})["ok"]
    rw.window(mr)
    rw.dispatch()
    assert rw.lead_row(mr, B2)["status"] == "failed"


def test_the_web_keeps_the_same_price_ceiling_as_the_shared_rule(app):
    rw = app.world
    rid = rw.request()
    before = rw.rr(rid)["parsed_fields"].get("max_price")
    code, body = app.call("PUT", f"/api/renter/request/{rid}", RENTER_TG, body={"changes": {"max_price": 250_000_000}})
    assert code == 400 and body["error"] == "bad_field"
    assert rw.rr(rid)["parsed_fields"].get("max_price") == before


def test_renter_sign_in_is_refused_when_the_broker_token_is_missing(app, monkeypatch):
    import webapp.server as server
    rid = app.world.request()
    monkeypatch.setattr(server, "BOT_TOKEN", "")
    code, _ = app.call("GET", f"/api/renter/request/{rid}", RENTER_TG)
    assert code != 200


# ---- round 7: holes the round 6 fixes left, each tied to a Z mutation ------------------------------------------

def _during_ranking(rw, monkeypatch, action):
    """Run the scan of one request with action() landing right after the first broker was ranked."""
    matching = prod("db.matching")
    real = matching.responder_candidates
    fired = []

    def racing(broker, criteria, now=None, **kw):
        out = real(broker, criteria, now=now, **kw)
        if not fired:
            fired.append(True)
            action()
        return out
    monkeypatch.setattr(matching, "responder_candidates", racing)
    return real, matching


def test_an_edit_during_the_scan_that_ends_the_fit_queues_no_lead(rw, monkeypatch):
    """Z1: the text is read fresh anyway; only the changed-row check stops a listing ranked on the old need."""
    rw.lister(B1, price=14_000_000)
    rid = rw.request()
    mr = rw.mr_of(rid)
    sql(rw, "DELETE FROM send_queue WHERE request_id=?", mr)
    rw.clock.advance(5)
    real, matching = _during_ranking(rw, monkeypatch, lambda: rw.edit(RENTER_TG, rid, {"max_price": 9_000_000}))
    prod("db.renter_scan").scan_request(mr, now=rw.clock.t)
    monkeypatch.setattr(matching, "responder_candidates", real)
    assert rw.rr(rid)["parsed_fields"]["max_price"] == 9_000_000, "fixture: the edit landed"
    assert [r for r in rw.lead_rows(mr) if r["status"] == "queued"] == []


def test_a_broker_who_turned_leads_off_during_the_scan_gets_no_lead(rw, monkeypatch):
    """Z7: the Off switch is read again in the step that writes the row."""
    rw.lister(B1)
    rid = rw.request()
    mr = rw.mr_of(rid)
    sql(rw, "DELETE FROM send_queue WHERE request_id=?", mr)
    real, matching = _during_ranking(
        rw, monkeypatch, lambda: sql(rw, "UPDATE brokers SET notify_match=0 WHERE user_id=?", B1))
    prod("db.renter_scan").scan_request(mr, now=rw.clock.t)
    monkeypatch.setattr(matching, "responder_candidates", real)
    assert rw.lead_rows(mr) == []


def test_a_waiting_lead_is_cancelled_when_the_broker_turns_leads_off(rw):
    """Z4: Off is respected for a row already waiting, not only for a requeue."""
    rw.lister(B1)
    rid = rw.request()
    mr = rw.mr_of(rid)
    assert rw.lead_row(mr, B1)["status"] == "queued", "fixture: the lead is waiting"
    sql(rw, "UPDATE brokers SET notify_match=0 WHERE user_id=?", B1)
    rw.clock.advance(30)
    rw.dispatch()
    assert rw.lead_row(mr, B1)["status"] == "failed"


def test_a_broker_who_paid_gets_the_full_lead_at_the_next_rewrite(rw):
    """Z2: the short form follows today's debt, it is not kept from the moment the row was queued."""
    rw.lister(B1)
    rw.in_debt(B1)
    rid = rw.request()
    mr = rw.mr_of(rid)
    assert json.loads(rw.lead_row(mr, B1)["payload"]).get("limited") == "debt", "fixture: queued in the short form"
    for deal in rw.q("SELECT id FROM deals WHERE broker_id=?", B1):
        assert rw.db.mark_deal_paid(deal["id"])
    rw.clock.advance(30)
    rw.dispatch()
    payload = json.loads(rw.lead_row(mr, B1)["payload"])
    assert not payload.get("limited"), payload
    assert "Tin phù hợp" in payload["text"], payload


# ---- final gate round 3: the two checks inside the save had no test of their own --------------------------------

def _inside_the_save(rw, monkeypatch, action):
    """Run action in the gap between the save's planning step and its write transaction."""
    scan = prod("db.renter_scan")
    real = scan.refresh_leads
    done = []

    def wrapped(*args, **kw):
        out = real(*args, **kw)
        if kw.get("plan_only") and not done:
            done.append(None)
            done[0] = action()
        return out
    monkeypatch.setattr(scan, "refresh_leads", wrapped)
    return done


def test_two_saves_that_overlap_keep_both_fields(rw, monkeypatch):
    rw.lister(B1, price=14_000_000)
    rid = rw.request()
    done = _inside_the_save(rw, monkeypatch, lambda: rw.edit(RENTER_TG, rid, {"max_price": 16_000_000}))
    outer = rw.edit(RENTER_TG, rid, {"min_price": 9_000_000})
    assert done and done[0]["ok"] and outer["ok"], "fixture: the second save landed inside the first"
    fields = rw.rr(rid)["parsed_fields"]
    assert fields.get("min_price") == 9_000_000 and fields.get("max_price") == 16_000_000, fields


def test_a_request_closed_while_the_save_was_planning_is_not_changed(rw, monkeypatch):
    rw.lister(B1, price=14_000_000)
    rid = rw.request()
    done = _inside_the_save(rw, monkeypatch, lambda: rw.rules.close_request_for(RENTER_TG, rid, rw.clock.t))
    outer = rw.edit(RENTER_TG, rid, {"max_price": 16_000_000})
    assert done, "fixture: the close landed inside the save"
    assert not outer["ok"] and outer.get("reason") == "not_editable", outer
    assert rw.rr(rid)["parsed_fields"].get("max_price") == 15_000_000
