"""REQEDIT gate findings of 31/10/2026, written by the gate. Each test is RED on the code handed in and states the
behaviour the spec or the owner asks for. Codex must not edit, skip or xfail them; they turn green when the bug is
fixed. Findings are numbered as in the gate report.
"""
import json
import re
import sqlite3
from contextlib import closing

import pytest

from reqedit_harness import (B1, B2, B3, B4, LANGS, RENTER_TG, app, need, prod, run, rw)
from test_reqedit_notify import _posted


def sql(rw, stmt, *args):
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute(stmt, args)
        conn.commit()


# N1 the board post keeps its only button after an edit
def test_a_board_edit_keeps_the_view_request_button(rw):
    rid, bot, _message_id = _posted(rw)
    assert bot.posts()[0]["kw"].get("reply_markup") is not None, "fixture: the post has the button"
    assert rw.edit(RENTER_TG, rid, {"max_price": 9_000_000})["ok"]
    rw.dispatch(bot)
    edits = bot.edits()
    assert len(edits) == 1
    assert edits[0]["kw"].get("reply_markup") is not None, "Telegram drops the button when none is passed"


# N2 an edit that lands while the scan is ranking must not let the old content out
def test_an_edit_during_the_scan_cannot_send_the_old_budget(rw, monkeypatch):
    rw.lister(B1, price=14_000_000)
    rid = rw.request()
    mr = rw.mr_of(rid)
    sql(rw, "DELETE FROM send_queue WHERE request_id=?", mr)
    matching = prod("db.matching")
    real = matching.responder_candidates
    edited = []

    def racing(broker, criteria, now=None):
        out = real(broker, criteria, now=now)
        if not edited:
            edited.append(rw.edit(RENTER_TG, rid, {"max_price": 16_000_000}))
        return out
    monkeypatch.setattr(matching, "responder_candidates", racing)
    prod("db.renter_scan").scan_request(mr, now=rw.clock.t)
    monkeypatch.setattr(matching, "responder_candidates", real)
    assert edited[0]["ok"]
    bot = rw.bot()
    rw.send_ticks(bot, n=2)
    sent = "\n".join(rw.texts_to(bot, B1))
    assert not re.search(r"15\s?(?:tr|triệu)", sent), sent


# N3 the tick must not wipe a retry time
def test_the_tick_keeps_the_retry_time_of_a_lead_telegram_asked_to_hold(rw):
    rw.lister(B1)
    rid = rw.request()
    mr = rw.mr_of(rid)
    row = rw.lead_row(mr, B1)
    later = rw.clock.t + 3600
    sql(rw, "UPDATE send_queue SET attempts=2, next_try_at=? WHERE id=?", later, row["id"])
    rw.clock.advance(30)
    rw.dispatch()
    assert rw.lead_row(mr, B1)["next_try_at"] == later


# N4 a broker who pressed Off is not messaged again
def test_a_broker_who_turned_leads_off_is_not_requeued(rw):
    for b in (B1, B2):
        rw.lister(b)
    rid = rw.request()
    mr = rw.mr_of(rid)
    sql(rw, "UPDATE send_queue SET status='failed', attempts=0 WHERE request_id=? AND broker_id=?", mr, B2)
    sql(rw, "UPDATE brokers SET notify_match=0 WHERE user_id=?", B2)
    # LEADPRIO L6 (owner 2/11): no broker count to edit; a price edit is the requeue trigger now.
    assert rw.edit(RENTER_TG, rid, {"max_price": 13_000_000})["ok"]
    assert rw.lead_row(mr, B2)["status"] == "failed"


# N5 debt or ban decided after the first queueing still holds the details back
@pytest.mark.parametrize("kind", ["debt", "banned"])
def test_a_requeued_lead_shows_no_details_to_a_broker_now_in_debt_or_banned(rw, kind):
    rw.lister(B1)
    rid = rw.request()
    mr = rw.mr_of(rid)
    sql(rw, "UPDATE send_queue SET status='failed', attempts=0 WHERE request_id=? AND broker_id=?", mr, B1)
    (rw.in_debt if kind == "debt" else rw.ban)(B1)
    # LEADPRIO L6 (owner 2/11): no broker count to edit; a price edit is the requeue trigger now.
    assert rw.edit(RENTER_TG, rid, {"max_price": 13_000_000})["ok"]
    payload = json.loads(rw.lead_row(mr, B1)["payload"])
    assert payload.get("limited") == kind, payload


# N6 the bot button says why, like the page does
def test_the_count_button_tells_the_renter_the_smallest_allowed_number(rw, monkeypatch):
    for b in (B1, B2, B3, B4):
        rw.lister(b)
    # LEADPRIO L6 (owner 2/11): the count button is gone; a tap on an old rb:nb button changes nothing.
    rid = rw.request()
    mr = rw.mr_of(rid)
    for b in (B1, B2, B3, B4):
        rw.proposal(b, mr)
    from cb2a_harness import callback_update, make_ctx
    update = callback_update(f"rb:nb:{rid}:3", RENTER_TG)
    seen = []

    async def answer(*a, **k):
        seen.append(a[0] if a else k.get("text"))
    update.callback_query.answer = answer
    feat = prod("renter.feat_renter")
    run(feat.on_callback(update, make_ctx(rw.bot())))
    assert len(seen) == 1, seen
    assert need("db.renter_owner", "request_cap")(rw.match.get_match_request(mr)) == 5
    assert rw.rr(rid)["parsed_fields"].get("max_brokers") == 5, "the stale button must not change the count"


# N7 the excluded areas list shows each name once
def test_the_excluded_areas_list_has_no_repeated_name(app):
    rid = app.world.request()
    _, page = app.call("GET", f"/api/renter/request/{rid}", RENTER_TG)
    options = page["options"]["excluded_areas"]
    assert len(options) == len(set(options)), sorted(x for x in set(options) if options.count(x) > 1)


# N8 spec 7.1 and 7.2: the notice carries the summary, and says when a proposed listing no longer fits
def test_the_no_longer_fits_notice_also_carries_the_new_need(rw):
    rw.lister(B1, price=14_000_000)
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.proposal(B1, mr)
    assert rw.edit(RENTER_TG, rid, {"max_price": 13_000_000})["ok"]
    notice = [n for n in rw.window(mr) if n["kind"] == "sync_holder"]
    assert len(notice) == 1
    assert rw.mrow(mr)["requirements_summary"] in notice[0]["text_vi"]


def test_a_proposer_is_told_when_the_proposed_listing_stopped_fitting_though_another_fits(rw):
    rw.lister(B1, price=14_000_000)
    proposed = rw.listings[B1]
    rw.db.create_listing(B1, status="submitted", raw_text="y" * 80, photo_file_ids=["1", "2", "3"],
                         parsed={"price_vnd": 9_000_000, "bedrooms": 2, "district": "Hải Châu"})
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.proposal(B1, mr)
    assert rw.edit(RENTER_TG, rid, {"max_price": 10_000_000})["ok"]
    notices = rw.window(mr)
    struck = json.loads(rw.q("SELECT struck_listing_ids s FROM match_responses WHERE request_id=?", mr)[0]["s"] or "[]")
    assert proposed in struck or "14" in notices[0]["text_vi"], (notices, struck)


# N9 a request whose market side is closed answers a sentence, not a server error
def test_an_edit_when_the_market_side_is_closed_is_not_a_crash(rw):
    rw.lister(B1)
    rid = rw.request()
    sql(rw, "UPDATE match_requests SET status='closed' WHERE id=?", rw.mr_of(rid))
    res = rw.edit(RENTER_TG, rid, {"pets": "allowed"})
    assert isinstance(res, dict) and "ok" in res


# N10 bad shapes are a 400, a list is one choice per name, a date is YYYY-MM-DD
@pytest.mark.parametrize("changes", [{"areas": [["x"]]}, {"property_type": []}, {"property_type": {}}])
def test_a_nested_value_is_a_refusal_not_a_server_error(app, changes):
    rid = app.world.request()
    code, body = app.call("PUT", f"/api/renter/request/{rid}", RENTER_TG, body={"changes": changes})
    assert code == 400, body


def test_a_repeated_excluded_name_is_stored_once(rw):
    rid = rw.request()
    assert rw.edit(RENTER_TG, rid, {"excluded_areas": ["Sơn Trà", "Sơn Trà"]})["ok"]
    assert rw.rr(rid)["parsed_fields"]["excluded_areas"] == [{"district": "Sơn Trà"}]


def test_a_date_without_dashes_is_refused(rw):
    rid = rw.request()
    res = rw.edit(RENTER_TG, rid, {"move_in": "20270101"})
    assert res["ok"] is False and [e["code"] for e in res["errors"]] == ["bad_date"]


# N11 a pets-only edit keeps the budget in the summary of an older shaped row (spec 5.3)
def test_an_older_shaped_request_keeps_its_budget_in_the_summary_after_a_pets_edit(rw):
    raw = {"budget_max": 10_000_000, "bedroom_options": [2], "max_brokers": 5,
           "areas": [{"name": "Hải Châu", "district": "Hải Châu", "ward": None}]}
    rid = rw.request(raw_fields=raw)
    mr = rw.mr_of(rid)
    before = rw.mrow(mr)["requirements_summary"]
    assert rw.edit(RENTER_TG, rid, {"pets": "allowed"})["ok"]
    assert rw.mrow(mr)["requirements_summary"] == before


# ---- round 7 gate findings: red on the round 6 code, same rules as above ---------------------------------------

# R1 the 30-second refresh read the request before the edit and must not write that old text over the saved one
def test_the_tick_cannot_write_the_old_budget_back_over_a_saved_edit(rw, monkeypatch):
    rw.lister(B1, price=14_000_000)
    rid = rw.request()
    mr = rw.mr_of(rid)
    assert rw.lead_row(mr, B1)["status"] == "queued", "fixture: the lead is still waiting"
    matching = prod("db.matching")
    real = matching.responder_candidates
    edited = []

    def racing(broker, criteria, now=None, **kw):
        out = real(broker, criteria, now=now, **kw)
        if not edited:
            edited.append(None)
            edited[0] = rw.edit(RENTER_TG, rid, {"max_price": 16_000_000})
        return out
    monkeypatch.setattr(matching, "responder_candidates", racing)
    rw.clock.advance(30)
    prod("db.renter_scan").refresh_leads(mr, now=rw.clock.t)
    monkeypatch.setattr(matching, "responder_candidates", real)
    assert edited[0]["ok"]
    bot = rw.bot()
    rw.send_ticks(bot, n=2)
    sent = "\n".join(rw.texts_to(bot, B1))
    assert not re.search(r"15\s?(?:tr|triệu)", sent), sent


# R2 a lead the scan queues after the edit planned its rewrite, before the edit committed, is rewritten too
def test_a_lead_queued_while_the_edit_was_planning_does_not_go_out_old(rw, monkeypatch):
    rw.lister(B1, price=14_000_000)
    rid = rw.request()
    mr = rw.mr_of(rid)
    sql(rw, "DELETE FROM send_queue WHERE request_id=?", mr)
    scan = prod("db.renter_scan")
    real = scan.refresh_leads
    planned = []

    def wrapped(*args, **kw):
        out = real(*args, **kw)
        if kw.get("plan_only") and not planned:
            planned.append(scan.scan_request(mr, now=rw.clock.t))
        return out
    monkeypatch.setattr(scan, "refresh_leads", wrapped)
    assert rw.edit(RENTER_TG, rid, {"max_price": 16_000_000})["ok"]
    monkeypatch.setattr(scan, "refresh_leads", real)
    assert planned and planned[0]["enqueued"] == 1, "fixture: the scan landed inside the gap"
    bot = rw.bot()
    rw.send_ticks(bot, n=2)
    sent = "\n".join(rw.texts_to(bot, B1))
    assert not re.search(r"15\s?(?:tr|triệu)", sent), sent


def _broker_flow(rw, budget):
    """A broker-to-broker request with one holder who proposed a 12tr and a 30tr listing."""
    from webapp import api
    mr = rw.real_request()
    rw.broker(B1)
    first = rw.listings[B1]
    second = rw.db.create_listing(B1, status="submitted", raw_text="y" * 80, photo_file_ids=["1", "2", "3"],
                                  parsed={"price_vnd": 30_000_000, "bedrooms": 2, "district": "Hải Châu"})
    assert api.hold_xbroker_slot(B1, mr)[1] == 200
    assert api.submit_propose(B1, mr, [first, second])[1] == 200
    client_id = rw.mrow(mr)["client_id"]
    sql(rw, "UPDATE clients SET budget_max=? WHERE id=?", budget, client_id)
    rw.match.mark_requirement_changed(client_id, ["budget_max"])
    rw.clock.advance(301)
    notes = [n for n in rw.match.sync_requirement_change(mr, now=rw.clock.t) if n["kind"] == "sync_holder"]
    assert len(notes) == 1
    struck = json.loads(rw.q("SELECT struck_listing_ids s FROM match_responses WHERE request_id=?", mr)[0]["s"] or "[]")
    return notes[0]["text_vi"], struck


# R3 R25: the broker-to-broker messages are the ones main sends, word for word
def test_broker_to_broker_sixty_minute_message_is_word_for_word_the_one_on_main(rw):
    text, _struck = _broker_flow(rw, 20_000_000)
    assert text.startswith("Khách vừa đổi nhu cầu; em cập nhật căn phù hợp, đặt lại đủ 60 phút nhé.\n"), text
    assert "Một căn đã đề xuất" not in text, text


def test_broker_to_broker_no_fit_message_is_word_for_word_the_one_on_main(rw):
    text, _struck = _broker_flow(rw, 5_000_000)
    assert text == "Khách vừa đổi nhu cầu; hiện không còn căn phù hợp với nhu cầu mới.", text


# R4 R25: on main a broker-to-broker owner keeps seeing a proposal while any of the holder's listings still fits
def test_broker_to_broker_keeps_listings_visible_while_another_still_fits(rw):
    _text, struck = _broker_flow(rw, 20_000_000)
    assert struck == [], struck


# R5 a listing already reported as no longer fitting is not reported again in the next window
def test_a_listing_already_reported_as_stopped_is_not_reported_again(rw):
    rw.lister(B1, price=14_000_000)
    rw.db.create_listing(B1, status="submitted", raw_text="y" * 80, photo_file_ids=["1", "2", "3"],
                         parsed={"price_vnd": 9_000_000, "bedrooms": 2, "district": "Hải Châu"})
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.proposal(B1, mr)
    assert rw.edit(RENTER_TG, rid, {"max_price": 10_000_000})["ok"]
    assert "không còn phù hợp" in rw.window(mr)[0]["text_vi"]
    assert rw.edit(RENTER_TG, rid, {"max_price": 11_000_000})["ok"]
    assert "không còn phù hợp" not in rw.window(mr)[0]["text_vi"]


# ---- final gate round 3 findings: red on the round 7 code, same rules as above ----------------------------------

def _all_text_to(bot, rw, broker):
    return "\n".join(rw.texts_to(bot, broker))


# G1 a dropped lead the tick requeues inside the gap of the save must not keep the old text after the save
def test_a_dropped_lead_the_tick_requeues_during_the_save_does_not_go_out_old(rw, monkeypatch):
    rw.lister(B1, price=14_000_000)
    rid = rw.request()
    mr = rw.mr_of(rid)
    sql(rw, "UPDATE send_queue SET status='failed' WHERE request_id=?", mr)
    scan = prod("db.renter_scan")
    real = scan.refresh_leads
    hit = []

    def wrapped(*args, **kw):
        out = real(*args, **kw)
        if kw.get("plan_only") and not hit:
            hit.append(real(mr, now=rw.clock.t))
        return out
    monkeypatch.setattr(scan, "refresh_leads", wrapped)
    assert rw.edit(RENTER_TG, rid, {"max_price": 16_000_000})["ok"]
    monkeypatch.setattr(scan, "refresh_leads", real)
    assert hit == [1], "fixture: the tick requeued the row inside the gap"
    bot = rw.bot()
    rw.send_ticks(bot, n=2)
    assert not re.search(r"15\s?(?:tr|triệu)", _all_text_to(bot, rw, B1)), _all_text_to(bot, rw, B1)


# G2 an edit landing while the five-minute sync runs must survive it: brokers and the proposer end on the new budget
def test_an_edit_during_the_five_minute_sync_is_not_overwritten(rw, monkeypatch):
    rw.lister(B1, price=14_000_000)
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.proposal(B1, mr)
    assert rw.edit(RENTER_TG, rid, {"max_price": 16_000_000})["ok"]
    rw.clock.advance(301)
    match = prod("db.match")
    real = match.request_summary_line
    done = []

    def racing(*args, **kw):
        out = real(*args, **kw)
        if not done:
            done.append(rw.edit(RENTER_TG, rid, {"max_price": 18_000_000}))
        return out
    monkeypatch.setattr(match, "request_summary_line", racing)
    first = match.sync_requirement_change(mr, now=rw.clock.t)
    monkeypatch.setattr(match, "request_summary_line", real)
    assert done and done[0]["ok"], "fixture: the edit landed inside the sync"
    rw.clock.advance(400)
    later = match.sync_requirement_change(mr, now=rw.clock.t)
    told = "\n".join(n["text_vi"] for n in first + later if n["kind"] == "sync_holder")
    assert re.search(r"18\s?(?:tr|triệu)", told), told
    rw.lister(B2, price=17_000_000)
    rw.clock.advance(30)
    prod("db.renter_scan").dispatch_once(now=rw.clock.t)
    bot = rw.bot()
    rw.send_ticks(bot, n=2)
    sent = _all_text_to(bot, rw, B2)
    assert re.search(r"18\s?(?:tr|triệu)", sent) and not re.search(r"16\s?(?:tr|triệu)", sent), sent


# G3 an edit landing while the bridge creates the market side must reach that side
def test_an_edit_during_the_bridge_reaches_the_lead(rw, monkeypatch):
    rw.lister(B1, price=14_000_000)
    rid = rw.request(bridge=False)
    renter = prod("db.renter")
    real = renter.add_match_request
    done = []

    def racing(*args, **kw):
        if not done:
            done.append(rw.edit(RENTER_TG, rid, {"max_price": 16_000_000}))
        return real(*args, **kw)
    monkeypatch.setattr(renter, "add_match_request", racing)
    rw.dispatch(None)
    monkeypatch.setattr(renter, "add_match_request", real)
    assert done and done[0]["ok"], "fixture: the edit landed inside the bridge"
    rw.clock.advance(30)
    prod("db.renter_scan").dispatch_once(now=rw.clock.t)
    bot = rw.bot()
    rw.send_ticks(bot, n=2)
    sent = _all_text_to(bot, rw, B1)
    assert re.search(r"16\s?(?:tr|triệu)", sent) and not re.search(r"15\s?(?:tr|triệu)", sent), sent


# G4 the last check before sending: a lead built from content the request no longer has is held back, whatever
# road the stale row came by. The change is written straight to the row, through no save path.
def _change_content(rw, rid, change):
    fields = dict(rw.rr(rid)["parsed_fields"])
    fields.update(change)
    sql(rw, "UPDATE renter_requests SET parsed_fields=? WHERE id=?", json.dumps(fields, ensure_ascii=False), rid)


@pytest.mark.parametrize("change,gone,shown", [
    ({"pets": "allowed"}, None, r"Có thú cưng"),
    ({"max_price": 16_000_000}, r"15\s?(?:tr|triệu)", r"16\s?(?:tr|triệu)"),
], ids=["line_built_from_the_fields", "budget"])
def test_a_lead_with_old_content_is_held_back_then_goes_out_once_with_the_new(rw, change, gone, shown):
    rw.lister(B1, price=14_000_000)
    rid = rw.request()
    mr = rw.mr_of(rid)
    assert rw.lead_row(mr, B1)["status"] == "queued", "fixture: the lead is still waiting"
    _change_content(rw, rid, change)
    bot = rw.bot()
    rw.send_ticks(bot, n=2)
    assert rw.texts_to(bot, B1) == [], "the old lead went out"
    row = rw.lead_row(mr, B1)
    assert (row["status"], row["attempts"]) == ("failed", 0), (row["status"], row["attempts"])
    rw.clock.advance(30)
    prod("db.renter_scan").dispatch_once(now=rw.clock.t)
    rw.send_ticks(bot, n=4)
    sent = rw.texts_to(bot, B1)
    assert len(sent) == 1, sent
    assert re.search(shown, sent[0]), sent[0]
    assert gone is None or not re.search(gone, sent[0]), sent[0]


# Controls: these pass today and must keep passing once the check above exists
def test_a_lead_whose_content_did_not_change_goes_out_normally(rw):
    rw.lister(B1, price=14_000_000)
    rid = rw.request()
    mr = rw.mr_of(rid)
    bot = rw.bot()
    rw.send_ticks(bot, n=2)
    assert len(rw.texts_to(bot, B1)) == 1
    assert rw.lead_row(mr, B1)["status"] == "sent"


def test_a_lead_queued_before_the_check_existed_goes_out_as_before(rw):
    rw.lister(B1, price=14_000_000)
    rid = rw.request()
    mr = rw.mr_of(rid)
    row = rw.lead_row(mr, B1)
    payload = json.loads(row["payload"])
    sql(rw, "UPDATE send_queue SET payload=? WHERE id=?",
        json.dumps({"request_id": payload["request_id"], "text": payload["text"]}, ensure_ascii=False), row["id"])
    _change_content(rw, rid, {"pets": "allowed"})
    bot = rw.bot()
    rw.send_ticks(bot, n=2)
    assert rw.texts_to(bot, B1) == [payload["text"]]


def test_a_broker_to_broker_row_does_not_go_through_the_check(rw):
    rw.lister(B1, price=14_000_000)
    rid = rw.request()
    payload = json.loads(rw.lead_row(rw.mr_of(rid), B1)["payload"])
    sql(rw, "DELETE FROM send_queue")
    mr = rw.real_request()
    rw.db.get_or_create_broker(B2, f"u{B2}", f"B{B2}")
    prod("db.send_queue").enqueue("renter_lead", mr, B2, dict(payload, request_id=mr), now=rw.clock.t)
    client_id = rw.mrow(mr)["client_id"]
    sql(rw, "UPDATE clients SET budget_max=? WHERE id=?", 20_000_000, client_id)
    rw.match.mark_requirement_changed(client_id, ["budget_max"])
    bot = rw.bot()
    rw.send_ticks(bot, n=2)
    assert rw.texts_to(bot, B2) == [payload["text"]]
