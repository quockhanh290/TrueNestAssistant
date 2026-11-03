"""REQEDIT sections 6, 7, 8: who is told after an edit, queue rewrite, cap changes, board post edit."""
import json
import re
import sqlite3
from contextlib import closing

import pytest

from reqedit_harness import (B1, B2, B3, B4, B5, B6, B7, B8, CHANNEL, DAY, OTHER_TG, RENTER_PHONE, RENTER_TG,
                             BoardBot, digits, need, prod, run, rw, vn_date)

OLD = r"(?<![\d.,])15\s?(?:tr|triệu)"       # the first budget as brokers read it
NEW = r"(?<![\d.,])9\s?(?:tr|triệu)"        # the budget after the edit


def _crowd(rw, n=3, **req):
    uids = [B1, B2, B3, B4, B5, B6][:n]
    for uid in uids:
        rw.lister(uid)
    rid = rw.request(**req)
    return rid, rw.mr_of(rid), uids


def _lead_text(rw, mr, b):
    return rw.lead_text(mr, b)


def test_fixture_first_budget_is_visible_to_brokers(rw):
    rid, mr, _ = _crowd(rw)
    assert re.search(OLD, _lead_text(rw, mr, B1)), _lead_text(rw, mr, B1)


# ---- the people who proposed ------------------------------------------------------------------------------------

def test_a_proposer_gets_one_change_notice_five_minutes_after_the_last_edit_and_no_reset_sentence(rw):
    rid, mr, _ = _crowd(rw, 3)
    rw.proposal(B1, mr)
    rw.clock.advance(600)                                    # the request is old: batching must still hold
    assert rw.edit(RENTER_TG, rid, {"move_in": vn_date(rw, 30)})["ok"]
    bot = rw.bot()
    rw.clock.advance(60)
    rw.tick(bot)
    assert rw.texts_to(bot, B1) == [], "the notice went out before the five-minute batching ended"
    assert rw.edit(RENTER_TG, rid, {"areas": ["Hải Châu", "Sơn Trà"]})["ok"]      # second edit, same window
    rw.clock.advance(200)
    rw.tick(bot)
    assert rw.texts_to(bot, B1) == [], "the window must restart from the last edit"
    rw.clock.advance(120)
    rw.tick(bot)
    sent = rw.texts_to(bot, B1)
    assert len(sent) == 1, sent
    assert not re.search(r"60\s*(phút|phut|min)", sent[0], re.I), "renter requests have no 60-minute hold"
    summary = rw.mrow(mr)["requirements_summary"]
    assert summary and summary in sent[0], "the notice must carry the updated need"
    rw.clock.advance(400)
    rw.tick(bot)
    assert len(rw.texts_to(bot, B1)) == 1, "the notice repeated"
    assert not bot.bad_chat_ids() and not any(c < 0 for c in bot.chat_ids() if c != CHANNEL)
    assert digits(rw.all_sent_text(bot)).find(RENTER_PHONE) == -1


def test_brokers_who_only_received_the_lead_get_no_change_notice(rw):
    rid, mr, _ = _crowd(rw, 3)
    rw.sent_to_all()                                          # B1..B3 got the lead
    rw.proposal(B1, mr)
    assert rw.edit(RENTER_TG, rid, {"areas": ["Hải Châu", "Sơn Trà"]})["ok"]
    bot = rw.bot()
    rw.clock.advance(301)
    rw.tick(bot)
    assert len(rw.texts_to(bot, B1)) == 1
    assert rw.texts_to(bot, B2) == [] and rw.texts_to(bot, B3) == []


def test_a_proposer_whose_listing_no_longer_fits_is_told_so_once(rw):
    rid, mr, _ = _crowd(rw, 2)
    rw.proposal(B1, mr)
    assert rw.edit(RENTER_TG, rid, {"max_price": 9_000_000})["ok"]          # 12tr listing is now too dear
    bot = rw.bot()
    rw.clock.advance(301)
    rw.tick(bot)
    assert len(rw.texts_to(bot, B1)) == 1


def test_no_op_edit_tells_nobody(rw):
    rid, mr, _ = _crowd(rw, 2)
    rw.proposal(B1, mr)
    assert rw.edit(RENTER_TG, rid, {"max_price": 15_000_000})["changed"] == []
    bot = rw.bot()
    rw.clock.advance(900)
    rw.tick(bot)
    assert bot.calls == [] or all(c["chat_id"] != B1 for c in bot.calls)


# ---- new matches, people already told ---------------------------------------------------------------------------

def test_new_match_gets_the_first_lead_with_the_new_content_only(rw):
    rid, mr, _ = _crowd(rw, 1)
    rw.lister(B4, price=8_000_000, bedrooms=0, district="Liên Chiểu")
    assert rw.edit(RENTER_TG, rid, {"max_price": 9_000_000, "accepted_bedrooms": ["studio"],
                                    "areas": ["Liên Chiểu"]})["ok"]
    rw.dispatch()
    text = _lead_text(rw, mr, B4)
    assert re.search(NEW, text) and not re.search(OLD, text), text
    bot = rw.sent_to_all()
    assert len(rw.texts_to(bot, B4)) == 1


def test_a_broker_who_already_got_the_lead_is_not_told_again_and_has_one_row(rw):
    rid, mr, _ = _crowd(rw, 2)
    first = rw.sent_to_all()
    assert len(rw.texts_to(first, B2)) == 1
    assert rw.edit(RENTER_TG, rid, {"areas": ["Hải Châu", "Sơn Trà"], "max_price": 16_000_000})["ok"]
    rw.dispatch()
    rw.dispatch()
    second = rw.sent_to_all()
    assert second.calls == [] or all(c["chat_id"] not in (B1, B2) for c in second.calls)
    assert len([r for r in rw.lead_rows(mr) if r["broker_id"] == B2]) == 1


def test_unsent_leads_are_rewritten_so_the_old_content_is_never_sent(rw):
    rid, mr, _ = _crowd(rw, 3)
    assert all(r["status"] == "queued" for r in rw.lead_rows(mr))
    assert rw.edit(RENTER_TG, rid, {"max_price": 13_000_000, "accepted_bedrooms": [2, 3]})["ok"]
    for b in (B1, B2, B3):
        row = rw.lead_row(mr, b)
        assert row["status"] == "queued"
        assert not re.search(OLD, json.loads(row["payload"])["text"]), "queued lead still carries the old budget"
    bot = rw.sent_to_all()
    assert len(rw.texts_to(bot, B1)) == 1
    assert not re.search(OLD, rw.all_sent_text(bot))


def test_an_unsent_lead_is_cancelled_when_the_broker_no_longer_matches(rw):
    rid, mr, _ = _crowd(rw, 2)
    rw.lister(B3, price=14_000_000)
    rw.dispatch()
    assert rw.lead_row(mr, B3)["status"] == "queued"
    assert rw.edit(RENTER_TG, rid, {"max_price": 13_000_000})["ok"]
    assert rw.lead_row(mr, B3)["status"] == "failed"
    bot = rw.sent_to_all()
    assert bot.to(B3) == [] and len(rw.texts_to(bot, B1)) == 1


def test_an_edit_made_while_the_queue_is_sending_cannot_leak_old_content_to_the_next_broker(rw):
    rid, mr, _ = _crowd(rw, 3)
    send_due = need("db.send_queue", "send_due")
    sent, problems = [], []

    async def sender(chat_id, payload):
        sent.append((chat_id, payload.get("text", "")))
        if len(sent) == 1:                    # the edit lands while this slice is half done
            try:                              # send_due swallows exceptions of the sender: keep them here
                res = rw.edit(RENTER_TG, rid, {"max_price": 13_000_000, "accepted_bedrooms": [2, 3]})
                if not res["ok"]:
                    problems.append(res)
            except BaseException as exc:      # noqa: BLE001
                problems.append(repr(exc))

    rw.clock.advance(2)
    run(send_due(sender, now=rw.clock.t))
    assert not problems, f"the edit inside the slice failed: {problems}"
    assert len(sent) >= 2, "fixture: two brokers must be due in the same slice"
    for chat_id, text in sent[1:]:
        assert not re.search(OLD, text), f"broker {chat_id} received the content from before the edit"


def test_limited_leads_keep_their_short_form_after_an_edit(rw):
    rw.lister(B1)
    rw.lister(B2)
    rw.in_debt(B1)
    rw.lister(B3)
    rw.ban(B3)
    rid = rw.request()
    mr = rw.mr_of(rid)
    assert json.loads(rw.lead_row(mr, B1)["payload"]).get("limited") == "debt"
    assert json.loads(rw.lead_row(mr, B3)["payload"]).get("limited") == "banned"
    assert rw.edit(RENTER_TG, rid, {"max_price": 16_000_000, "areas": ["Hải Châu", "Sơn Trà"]})["ok"]
    for b, kind in ((B1, "debt"), (B3, "banned")):
        row = rw.lead_row(mr, b)
        assert row["status"] == "queued"
        payload = json.loads(row["payload"])
        assert payload.get("limited") == kind
        assert not re.search(r"16\s?(?:tr|triệu)", payload["text"]), "a limited message must not show the details"


def test_no_text_to_any_broker_after_edits_contains_the_renter_phone_or_raw_note(rw):
    rid, mr, _ = _crowd(rw, 3)
    rw.proposal(B1, mr)
    assert rw.edit(RENTER_TG, rid, {"areas": ["Hải Châu", "Sơn Trà"], "pets": "allowed"})["ok"]
    bot = rw.bot()
    rw.send_ticks(bot, n=4)
    rw.clock.advance(400)
    rw.tick(bot)
    text = rw.all_sent_text(bot)
    assert text, "fixture: something must have been sent"
    assert RENTER_PHONE not in digits(text) and "hoa.thue" not in text
    for row in rw.lead_rows(mr):
        assert RENTER_PHONE not in digits(row["payload"]) and "hoa.thue" not in row["payload"]


# ---- broker count ----------------------------------------------------------------------------------------------

def _cap_world(rw, brokers, cap=5):
    for b in brokers:
        rw.lister(b)
    rid = rw.request()
    return rid, rw.mr_of(rid)


def _cap_of(rw, mr):
    return need("db.renter_owner", "request_cap")(rw.match.get_match_request(mr))


def test_lowering_the_count_below_the_number_who_proposed_is_refused_with_the_minimum(rw):
    # LEADPRIO L6 (owner 2/11): the cap is fixed at 5 and the broker count is no longer editable.
    rid, mr = _cap_world(rw, [B1, B2, B3, B4])
    for b in (B1, B2, B3, B4):
        rw.proposal(b, mr)
    before = rw.rr(rid)["parsed_fields"].get("max_brokers")
    for n in (3, 5, 10):
        res = rw.edit(RENTER_TG, rid, {"max_brokers": n})
        assert res["ok"] is False and res["reason"] == "invalid", res
        assert res.get("reason") != "below_proposed" and "min_allowed" not in res
    assert rw.rr(rid)["parsed_fields"].get("max_brokers") == before
    assert "min_brokers" not in rw.status(rid) and _cap_of(rw, mr) == 5


def test_the_bot_buttons_for_the_count_obey_the_same_floor(rw):
    # LEADPRIO L6 (owner 2/11): the cap is fixed at 5 and the broker count is no longer editable. set_max_brokers (the bot button helper) is gone.
    rid, mr = _cap_world(rw, [B1, B2, B3, B4])
    for b in (B1, B2, B3, B4):
        rw.proposal(b, mr)
    assert not hasattr(rw.rules, "set_max_brokers")
    assert _cap_of(rw, mr) == 5


def test_raise_lower_raise_keeps_every_rule(rw):
    # LEADPRIO L6 (owner 2/11): the cap is fixed at 5 and the broker count is no longer editable. Whatever count is asked, in any order, the cap stays 5.
    rid, mr = _cap_world(rw, [B1, B2, B3])
    for b in (B1, B2, B3):
        rw.proposal(b, mr)
    assert rw.edit(RENTER_TG, rid, {"max_brokers": 10})["ok"] is False
    for b in (B4, B5):
        rw.lister(b)
    rw.dispatch()
    for b in (B4, B5):
        rw.proposal(b, mr)
    for n in (3, 5, 10):
        assert rw.edit(RENTER_TG, rid, {"max_brokers": n})["reason"] == "invalid"
        assert _cap_of(rw, mr) == 5


def test_raising_the_count_after_it_was_full_requeues_the_brokers_dropped_for_lack_of_room(rw):
    # LEADPRIO L6 (owner 2/11): the cap is fixed at 5 and the broker count is no longer editable.
    # Room can no longer be made by editing the count (only by "request more", tested in tests/acceptance/leadprio),
    # so a full request stays full after the attempt and the dropped brokers stay dropped.
    rid, mr = _cap_world(rw, [B1, B2, B3, B4, B5, B6])
    rw.lister(B7)
    rw.dispatch()
    for b in (B1, B2, B3, B4, B5):
        rw.proposal(b, mr)
    bot = rw.bot()
    rw.send_ticks(bot, n=6)                  # B6, B7 are dropped: the request is full
    for b in (B6, B7):
        row = rw.lead_row(mr, b)
        assert row["status"] == "failed" and row["attempts"] == 0, "fixture: dropped for lack of room"
    assert rw.match.take_slot_on_submit(mr, B6, now=rw.clock.t)["kind"] == "full"
    assert rw.edit(RENTER_TG, rid, {"max_brokers": 10})["ok"] is False
    for b in (B6, B7):
        assert rw.lead_row(mr, b)["status"] == "failed", "a broker who lost the lead for lack of room was requeued"
    assert rw.match.take_slot_on_submit(mr, B6, now=rw.clock.t)["kind"] == "full"


def test_a_broker_who_blocked_the_bot_is_not_requeued_by_a_larger_count(rw):
    from telegram.error import Forbidden
    # LEADPRIO L6 (owner 2/11): the cap is fixed at 5 and the broker count is no longer editable. A price edit is the requeue trigger now.
    rid, mr = _cap_world(rw, [B1, B2, B3, B4])
    bot = rw.bot()
    bot.fail_for[B4] = Forbidden("bot was blocked by the user")
    rw.send_ticks(bot, n=4)
    assert rw.lead_row(mr, B4)["status"] == "failed" and rw.lead_row(mr, B4)["attempts"] >= 1
    assert rw.edit(RENTER_TG, rid, {"max_price": 13_000_000})["ok"]
    assert rw.lead_row(mr, B4)["status"] == "failed"


def test_requeue_does_not_flap_while_the_request_is_still_full(rw):
    # LEADPRIO L6 (owner 2/11): the cap is fixed at 5 and the broker count is no longer editable.
    rid, mr = _cap_world(rw, [B1, B2, B3, B4, B5, B6])
    for b in (B1, B2, B3, B4, B5):
        rw.proposal(b, mr)
    rw.send_ticks(rw.bot(), n=4)
    assert rw.lead_row(mr, B6)["status"] == "failed"
    for _ in range(3):
        rw.dispatch()
    assert rw.lead_row(mr, B6)["status"] == "failed", "a dropped lead was revived although there is still no room"


def test_the_unique_row_per_broker_and_request_survives_every_requeue(rw):
    # LEADPRIO L6 (owner 2/11): the cap is fixed at 5 and the broker count is no longer editable. A price edit is the requeue trigger now.
    rid, mr = _cap_world(rw, [B1, B2, B3, B4, B5, B6])
    for b in (B1, B2, B3, B4, B5):
        rw.proposal(b, mr)
    rw.send_ticks(rw.bot(), n=4)
    assert rw.edit(RENTER_TG, rid, {"max_price": 13_000_000})["ok"]
    rw.dispatch()
    rows = rw.lead_rows(mr)
    assert len(rows) == len({r["broker_id"] for r in rows})


# ---- the channel post -----------------------------------------------------------------------------------------

def _posted(rw, fields=None):
    rw.board()
    rw.lister(B1)
    bot = rw.bot()
    rid = rw.request(fields=fields, bot=bot)
    row = rw.board_row(rid)
    assert row["board_message_id"], "fixture: the request must be on the board"
    return rid, bot, row["board_message_id"]


def test_board_post_is_edited_once_with_the_new_content_and_no_phone(rw):
    rid, bot, message_id = _posted(rw)
    first_text = bot.posts()[0]["text"]
    assert re.search(OLD, first_text), first_text
    assert rw.edit(RENTER_TG, rid, {"max_price": 9_000_000})["ok"]
    for _ in range(3):
        rw.dispatch(bot)
    edits = bot.edits()
    assert len(edits) == 1, edits
    assert edits[0]["kw"]["message_id"] == message_id
    assert re.search(NEW, edits[0]["text"]) and not re.search(OLD, edits[0]["text"])
    assert RENTER_PHONE not in digits(edits[0]["text"]) and "hoa.thue" not in edits[0]["text"]
    assert "đã đóng" not in edits[0]["text"].lower()


def test_a_failed_board_edit_does_not_break_the_save_and_is_retried(rw):
    rid, bot, message_id = _posted(rw)
    bot.fail_edit = RuntimeError("telegram is down")
    res = rw.edit(RENTER_TG, rid, {"max_price": 9_000_000})
    assert res["ok"] is True
    rw.dispatch(bot)                                         # must not raise
    assert rw.rr(rid)["parsed_fields"]["max_price"] == 9_000_000
    bot.fail_edit = None
    rw.dispatch(bot)
    rw.dispatch(bot)
    ok_edits = [c for c in bot.edits()]
    assert len(ok_edits) == 2, "one failed attempt and one successful retry, no more"
    assert re.search(NEW, ok_edits[-1]["text"])


def test_two_edits_before_one_tick_make_one_edit_with_the_last_content(rw):
    rid, bot, _ = _posted(rw)
    assert rw.edit(RENTER_TG, rid, {"max_price": 12_000_000})["ok"]
    assert rw.edit(RENTER_TG, rid, {"max_price": 9_000_000})["ok"]
    rw.dispatch(bot)
    edits = bot.edits()
    assert len(edits) == 1 and re.search(NEW, edits[0]["text"])


def test_a_no_op_edit_does_not_touch_the_board(rw):
    rid, bot, _ = _posted(rw)
    assert rw.edit(RENTER_TG, rid, {"max_price": 15_000_000})["changed"] == []
    rw.dispatch(bot)
    assert bot.edits() == []


def test_edit_before_the_board_post_exists_is_just_part_of_the_first_post(rw):
    rw.board()
    rw.lister(B1)
    rid = rw.request(bridge=False)
    assert rw.edit(RENTER_TG, rid, {"max_price": 9_000_000})["ok"]
    bot = rw.bot()
    rw.dispatch(bot)
    assert len(bot.posts()) == 1 and bot.edits() == []
    assert re.search(NEW, bot.posts()[0]["text"])


def test_an_unrelated_board_edit_flag_does_not_resend_closed_requests(rw):
    """Protection: closing still edits the post once with the closed line."""
    rid, bot, _ = _posted(rw)
    rw.renter.close_request(rid, now=rw.clock.t)
    need("db.renter_owner", "sync_closed")(now=rw.clock.t)
    rw.dispatch(bot)
    rw.dispatch(bot)
    closing_edits = [c for c in bot.edits() if "đóng" in c["text"].lower()]
    assert len(closing_edits) == 1
