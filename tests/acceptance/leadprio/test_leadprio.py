"""LEADPRIO acceptance tests (02/11/2026). Spec: .coord/clientbot/spec-leadprio.md (rules L1-L8).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.
Tests check intent, not exact wording.
"""
import re
import sqlite3
from contextlib import closing

from leadprio_harness import (  # noqa: F401
    LOW_ONLY_MISSING, MIN, RENTER_TG, WINDOW, need, prod, vn_ts, w,
)

LOW, HIGH, MID, B49, B50 = 7001, 7002, 7003, 7004, 7005


def ok(result):
    body, code = result
    return code == 200 and bool(body.get("ok"))


# ---------------------------------------------------------------- L1 everyone at the same time
def test_every_matching_broker_gets_the_lead_in_the_same_send_pass(w):
    w.broker_with(LOW, 36)
    w.broker_with(HIGH, 50)
    _rid, mr, bot = w.start()
    assert w.lead_messages(bot, LOW), "a broker below 50 must still get the lead (D11)"
    assert w.lead_messages(bot, HIGH)
    sent = {r["broker_id"]: r["sent_at"] for r in w.queue_rows(mr) if r["kind"] == "renter_lead"}
    assert abs(sent[LOW] - sent[HIGH]) < 60, "the low broker's lead must not wait for the window"


# ---------------------------------------------------------------- L2 the 30-minute window
def test_in_window_broker_without_a_50_listing_cannot_send(w):
    w.broker_with(LOW, 36)
    w.broker_with(HIGH, 50)
    _rid, mr, _bot = w.start()
    body, code = w.submit(LOW, 36, mr=mr)
    assert code != 200 and not body.get("ok"), "inside the window a broker under 50 must be refused"
    assert not w.slots(mr), "a refused send takes no slot (D10)"


def test_in_window_broker_with_a_50_listing_can_send(w):
    w.broker_with(LOW, 36)
    w.broker_with(HIGH, 50)
    _rid, mr, _bot = w.start()
    assert ok(w.submit(HIGH, 50, mr=mr))


def test_window_opens_for_everyone_exactly_30_minutes_after_the_first_send(w):
    w.broker_with(LOW, 36)
    w.broker_with(HIGH, 50)
    _rid, mr, _bot = w.start()
    first = w.first_sent_at(mr)
    w.at(first + WINDOW - 1)
    assert not ok(w.submit(LOW, 36, mr=mr)), "one second before 30 minutes the window is still on"
    w.at(first + WINDOW)
    assert ok(w.submit(LOW, 36, mr=mr)), "at exactly 30 minutes the lead is open to everyone"


def test_window_counts_from_the_real_send_not_from_request_creation(w):
    w.broker_with(LOW, 36)
    w.broker_with(HIGH, 50)
    created = w.clock.t
    _rid, mr, bot = w.start(send=False)       # queued, nothing sent yet
    w.clock.advance(20 * MIN)
    w.send_ticks(bot, n=4)
    first = w.first_sent_at(mr)
    assert first >= created + 20 * MIN
    w.at(created + WINDOW + 60)               # 36 min after creation, 11 min after the send
    assert not ok(w.submit(LOW, 36, mr=mr)), "the window starts when the lead is really sent"


def test_quiet_hours_do_not_eat_the_window(w):
    w.broker_with(LOW, 36)
    w.broker_with(HIGH, 50)
    w.at(vn_ts(w.day, 23, 0))                 # 23:00 Vietnam time
    _rid, mr, bot = w.start()
    assert w.lead_messages(bot, LOW), "leads still go out at night as today (D11)"
    first = w.first_sent_at(mr)
    w.at(first + WINDOW + 5 * MIN)            # 23:35, everyone asleep
    assert not ok(w.submit(LOW, 36, mr=mr)), "the window must not run out during quiet hours"
    import datetime as dt
    morning = vn_ts(w.day + dt.timedelta(days=1), 7, 0)
    w.at(morning + WINDOW - 1)
    assert not ok(w.submit(LOW, 36, mr=mr)), "30 waking minutes are counted from 07:00"
    w.at(morning + WINDOW)
    assert ok(w.submit(LOW, 36, mr=mr))


def test_score_49_does_not_qualify_and_50_does(w):
    w.broker_with(B49, 49)
    w.broker_with(B50, 50)
    _rid, mr, _bot = w.start()
    assert not ok(w.submit(B49, 49, mr=mr)), "49 is under the bar"
    assert ok(w.submit(B50, 50, mr=mr)), "50 is on the bar"


# ---------------------------------------------------------------- L3 one score, one constant
def test_window_gate_reads_the_shared_listing_quality(w, monkeypatch):
    w.broker_with(LOW, 36)
    w.broker_with(HIGH, 50)
    _rid, mr, _bot = w.start()
    from db import listing_rules
    monkeypatch.setattr(listing_rules, "listing_quality", lambda listing: 100.0)
    assert ok(w.submit(LOW, 36, mr=mr)), "the gate must score listings through listing_rules.listing_quality"


def test_threshold_is_one_named_constant(w, monkeypatch):
    w.broker_with(LOW, 36)
    w.broker_with(HIGH, 50)
    _rid, mr, _bot = w.start()
    lp = prod("db.lead_priority")
    assert getattr(lp, "PRIORITY_MIN_QUALITY", None) == 50
    monkeypatch.setattr(lp, "PRIORITY_MIN_QUALITY", 36)
    assert ok(w.submit(LOW, 36, mr=mr)), "the gate must read PRIORITY_MIN_QUALITY at call time"


# ---------------------------------------------------------------- L4 the one sentence, improving, which listings
def _missing(w, uid, score):
    from db import listing_rules
    return listing_rules.listing_quality_missing(w.db.get_listing(w.owned[uid][score]))


def test_low_broker_lead_names_score_missing_items_and_the_30_minutes(w):
    w.broker_with(MID, 48)
    w.broker_with(HIGH, 50)
    _rid, _mr, bot = w.start()
    high = w.lead_messages(bot, HIGH)[0]["text"]
    assert not [m for m in _missing(w, HIGH, 50) if m in high], "a broker at 50 gets no priority note"
    text = w.lead_messages(bot, MID)[0]["text"]
    assert re.search(r"\b48\b", text), "the note gives the broker's current best score"
    assert [m for m in _missing(w, MID, 48) if m in text], "the note names what is missing"
    assert re.search(r"\b30\b", text), "the note says the lead opens to them after 30 minutes"


def test_broker_who_improves_to_50_inside_the_window_can_send_at_once(w):
    w.broker_with(MID, 48)
    w.broker_with(HIGH, 50)
    _rid, mr, _bot = w.start()
    assert not ok(w.submit(MID, 48, mr=mr))
    w.clock.advance(5 * MIN)
    w.improve_to_50(MID, 48)
    assert ok(w.submit(MID, 50, mr=mr)), "after filling the listing to 50 the broker may send in the window"


def test_in_window_only_listings_at_50_may_be_sent(w):
    w.broker_with(MID, 36, 50)                # one weak and one good listing
    w.broker_with(HIGH, 50)
    _rid, mr, _bot = w.start()
    assert not ok(w.submit(MID, 36, 50, mr=mr)), "a weak listing may not ride along inside the window"
    assert not w.slots(mr) or all(r["responder_broker_id"] != MID or r["listing_ids"] == "[]"
                                  for r in w.slots(mr))
    assert ok(w.submit(MID, 50, mr=mr))


def test_get_propose_preselects_only_50_listings_inside_the_window(w):
    w.broker_with(MID, 36, 50)
    w.broker_with(HIGH, 50)
    _rid, mr, _bot = w.start()
    body, code = w.get_propose(MID, mr)
    assert code == 200, "the page still opens inside the window so the broker can see what to fix"
    assert w.owned[MID][50] in body["preselect_ids"]
    assert w.owned[MID][36] not in body["preselect_ids"]


def test_after_the_window_every_matching_listing_may_be_sent(w):
    w.broker_with(MID, 36, 50)
    w.broker_with(HIGH, 50)
    _rid, mr, _bot = w.start()
    w.at(w.first_sent_at(mr) + WINDOW)
    assert ok(w.submit(MID, 36, 50, mr=mr))


# ---------------------------------------------------------------- L5 nobody at 50: no window
def test_no_broker_at_50_means_no_window(w):
    w.broker_with(LOW, 36)
    w.broker_with(MID, 48)
    _rid, mr, bot = w.start()
    assert ok(w.submit(LOW, 36, mr=mr)), "with nobody at 50 the lead is open to all at once"
    assert not [m for m in _missing(w, MID, 48) if m in w.lead_messages(bot, MID)[0]["text"]],         "no window, no priority note"


def test_debt_broker_alone_at_50_opens_no_window_and_gets_the_limited_message(w):
    w.broker_with(LOW, 36)
    w.broker_with(HIGH, 50)
    w.in_debt(HIGH)
    _rid, mr, bot = w.start()
    limited = w.other_messages(bot, HIGH) + w.lead_messages(bot, HIGH)
    assert limited and not w.lead_messages(bot, HIGH), "D13: the debt broker gets the limited message"
    assert not [m for m in _missing(w, HIGH, 50) if m in limited[0]["text"]], "D13 message carries no note"
    assert ok(w.submit(LOW, 36, mr=mr)), "a broker who cannot send does not hold a window for others"


# ---------------------------------------------------------------- L6 fixed five, full notice, no 3/5/10
SIX = [7101, 7102, 7103, 7104, 7105, 7106]


def _six_at_50(w, fields=None):
    for uid in SIX:
        w.broker_with(uid, 50)
    return w.start(fields)


def test_cap_is_five_even_when_the_request_asked_for_ten(w):
    _rid, mr, _bot = _six_at_50(w, {"max_brokers": 10})
    for uid in SIX[:5]:
        assert ok(w.submit(uid, 50, mr=mr))
    body, code = w.submit(SIX[5], 50, mr=mr)
    assert code == 410 and body.get("kind") == "full", "the sixth broker is refused: the cap is fixed at 5"
    assert len(w.slots(mr)) == 5


def test_full_notice_goes_once_to_brokers_who_got_the_lead_but_did_not_send(w):
    _rid, mr, bot = _six_at_50(w)
    for uid in SIX[:5]:
        assert ok(w.submit(uid, 50, mr=mr))
    before = {uid: len(bot.to(uid)) for uid in SIX}
    w.dispatch(bot)
    w.send_ticks(bot, n=4)
    w.dispatch(bot)
    w.send_ticks(bot, n=4)
    late = w.other_messages(bot, SIX[5])
    assert len(bot.to(SIX[5])) - before[SIX[5]] == 1, "exactly one new message to the broker left out"
    assert late and "đủ" in late[-1]["text"].lower(), "the message says the lead is full"
    for uid in SIX[:5]:
        assert len(bot.to(uid)) == before[uid], "brokers who sent get no 'full' notice"


def test_bot_offers_no_3_5_10_choice(w):
    feat = prod("renter.feat_renter")
    _body, markup = feat._saved_view("rr:x", "vi")
    datas = [b.callback_data for row in markup.inline_keyboard for b in row if b.callback_data]
    assert not [d for d in datas if d.startswith("rb:nb:")], "the bot must not ask 3/5/10"


def test_web_offers_no_3_5_10_choice(w):
    rid, _mr, _bot = w.start(send=False)
    api_renter = prod("webapp.api_renter")
    body, code = api_renter.get_request(RENTER_TG, rid)
    assert code == 200
    assert "max_brokers" not in body["options"], "the mini app must not offer 3/5/10"
    assert "max_brokers" not in body["request"]["fields"]


def test_old_3_5_10_paths_cannot_change_the_cap_on_bot_and_web_alike(w):
    rid, mr, _bot = w.start(send=False)
    w.tap_renter("rb:nb:%s:10" % rid)               # an old bot message
    bot_cap = w.cap(mr)
    api_renter = prod("webapp.api_renter")
    api_renter.put_request(RENTER_TG, rid, {"changes": {"max_brokers": 3}})
    web_cap = w.cap(mr)
    assert bot_cap == web_cap == 5, f"bot cap {bot_cap}, web cap {web_cap}: one rule, fixed 5"


# ---------------------------------------------------------------- L7 the renter asks for more
def _fill_five(w, extra=()):
    for uid in SIX[:5]:
        w.broker_with(uid, 50)
    for uid, score in extra:
        w.broker_with(uid, score)
    rid, mr, bot = w.start()
    for uid in SIX[:5]:
        assert ok(w.submit(uid, 50, mr=mr))
    w.dispatch(bot)
    w.send_ticks(bot, n=4)
    return rid, mr, bot


def test_offers_page_shows_request_more_only_when_full(w):
    for uid in SIX:
        w.broker_with(uid, 50)
    rid, mr, _bot = w.start()
    api_renter = prod("webapp.api_renter")
    body, _ = api_renter.get_offers(RENTER_TG, rid)
    assert body["request"].get("can_request_more") is False
    for uid in SIX[:5]:
        assert ok(w.submit(uid, 50, mr=mr))
    body, _ = api_renter.get_offers(RENTER_TG, rid)
    assert body["request"].get("can_request_more") is True, "a sixth matching broker is still left"


def test_request_more_is_hidden_when_no_matching_broker_is_left(w):
    # Owner answer Q3 (spec section 10): "request more" stops when no matching broker is left.
    for uid in SIX[:5]:
        w.broker_with(uid, 50)
    rid, mr, _bot = w.start()
    for uid in SIX[:5]:
        assert ok(w.submit(uid, 50, mr=mr))
    body, _ = prod("webapp.api_renter").get_offers(RENTER_TG, rid)
    assert body["request"].get("can_request_more") is False


def _more_then_late_broker_sends(w, ask):
    rid, mr, bot = _fill_five(w, extra=[(SIX[5], 50)])
    assert not ok(w.submit(SIX[5], 50, mr=mr))
    ask(rid)
    assert w.cap(mr) == 10, "one 'more' opens five more slots"
    before = len(w.lead_messages(bot, SIX[5]))
    w.dispatch(bot)
    w.send_ticks(bot, n=4)
    assert len(w.lead_messages(bot, SIX[5])) == before + 1, "the broker left out gets the lead again"
    assert ok(w.submit(SIX[5], 50, mr=mr))


def test_request_more_on_the_web_opens_five_more_slots(w):
    post_more = need("webapp.api_renter", "post_more")
    _more_then_late_broker_sends(w, lambda rid: post_more(RENTER_TG, rid))


def test_request_more_on_the_bot_opens_five_more_slots(w):
    _more_then_late_broker_sends(w, lambda rid: w.tap_renter("rb:more:%s" % rid))


def test_request_more_is_refused_before_full_and_after_close(w):
    request_more = need("renter.renter_rules", "request_more")
    for uid in SIX[:2]:
        w.broker_with(uid, 50)
    rid, mr, _bot = w.start()
    assert not request_more(RENTER_TG, rid, w.clock.t).get("ok"), "not full yet: nothing to add"
    assert w.cap(mr) == 5
    with closing(sqlite3.connect(w.path)) as conn:
        conn.execute("UPDATE renter_requests SET expires_at=? WHERE id=?", (w.clock.t - 1, rid))
        conn.commit()
    assert not request_more(RENTER_TG, rid, w.clock.t).get("ok"), "an expired request cannot reopen"
    assert not request_more(RENTER_TG + 1, rid, w.clock.t).get("ok"), "only the owner can ask"


def test_request_more_starts_a_new_window_for_brokers_who_have_not_sent(w):
    request_more = need("renter.renter_rules", "request_more")
    rid, mr, bot = _fill_five(w, extra=[(LOW, 36), (HIGH, 50)])
    w.at(w.first_sent_at(mr) + 2 * WINDOW)            # round 1 window long over
    assert request_more(RENTER_TG, rid, w.clock.t).get("ok")
    w.dispatch(bot)
    w.send_ticks(bot, n=4)
    assert not ok(w.submit(LOW, 36, mr=mr)), "round 2 has its own 30-minute window"
    assert ok(w.submit(HIGH, 50, mr=mr))


# ---------------------------------------------------------------- L8 the renter pays nothing
def test_request_more_and_round_two_touch_no_money(w):
    request_more = need("renter.renter_rules", "request_more")
    rid, mr, _bot = _fill_five(w, extra=[(SIX[5], 50)])
    trials_before = {uid: w.trial_used(uid) for uid in SIX}
    deals_before = w.q("SELECT COUNT(*) c FROM deals")[0]["c"]
    assert request_more(RENTER_TG, rid, w.clock.t).get("ok")
    assert ok(w.submit(SIX[5], 50, mr=mr))
    assert {uid: w.trial_used(uid) for uid in SIX} == trials_before, "no trial use on the renter path"
    assert w.q("SELECT COUNT(*) c FROM deals")[0]["c"] == deals_before
