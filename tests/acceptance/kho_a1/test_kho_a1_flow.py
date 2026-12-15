"""ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

KHO-A1 (Khanh 23/11/2026): a draft opened from /kho ("Xin xem" -> /start k_<code>) asks the free times and the contact
BEFORE Post, and Post sends the viewing ask to every broker of the home at once (CB3 rules kept). Spec .coord/kho-a1/spec.md.
"""
from kho_a1_harness import (  # noqa: F401
    CONTACT, L, T, UID, USERNAME, Chat, afternoon_slots, app, ask_prices, band_data, code_of, datas, day,
    go_to_confirm_by_telegram, no_ops_send, pair, pick_times, post, prod, rw, viewing_asks, vn_ts,
)

M = 1_000_000


def _t():
    return prod("renter.renter_text")


# ---- edge first: the two new steps exist only for a /kho draft ---------------------------------------------------

def test_kho_draft_asks_times_before_any_post_button(rw):
    dear, _cheap = pair(rw)
    chat = Chat(rw)
    out = chat.start(code_of(dear))
    assert chat.draft()["step"] == "kho_when", "a /kho draft goes to the times step, not straight to Post"
    assert not any(d.startswith("rb:ok:") for d in datas(out)), "no Post button before times + contact"
    assert any(d.startswith(f"rb:kw:{chat.token()}:{day(1)}:") for d in datas(out)), "tomorrow's bands are offered"
    assert not chat.requests()


def test_a_normal_draft_has_no_times_or_contact_step_and_sends_nothing(rw):
    pair(rw)
    rw.bind()
    rules = prod("renter.renter_rules")
    key = next(k for k, label in rules.AREA_KEYS.items() if label == "Hải Châu")
    fields = rules.apply_answer(rules.apply_answer({}, "bedrooms", 2), "area", key)
    prod("db.renter").save_draft(UID, "abcd1234", "budget", fields, "", "en", rw.clock.t)
    chat = Chat(rw)
    out = chat.tap("rb:bud:abcd1234:12")
    # REDFIX 15/12 (EMBERSTEPS 15/12): the home-type question now follows the budget; "any type" reaches the confirm card
    assert chat.draft()["step"] == "ptype"
    out = chat.tap("rb:pt:abcd1234:any")
    # the typed road also asks the move-in date (RENTERCOPY 07/12) and "anything else?" (RBOTFREE 14/12); answer both neutrally
    assert chat.draft()["step"] == "move_in"
    out = chat.tap("rb:mi:abcd1234:unsure")
    assert chat.draft()["step"] == "free"
    out = chat.tap("rb:fr:abcd1234:skip")
    assert chat.draft()["step"] == "confirm"
    found = datas(out)
    assert "rb:ok:abcd1234" in found
    assert not any(d.startswith(("rb:kw:", "rb:kx:")) for d in found)
    post(chat)
    rid = chat.active()["id"]
    assert viewing_asks(rw, rid) == [] and rw.intents(rid) == [], "a normal request still waits for the renter"


# ---- new request from /kho: one Post reaches every broker of the home -----------------------------------------

def test_post_creates_the_request_and_sends_to_both_brokers_of_the_home(rw):
    dear, cheap = pair(rw)
    chat = Chat(rw)
    chat.start(code_of(dear))
    out = go_to_confirm_by_telegram(chat)
    assert any(d.startswith("rb:ok:") for d in datas(out)), "the confirm card has the Post button"
    assert not chat.requests(), "nothing is created before Post"
    post(chat)
    request = chat.active()
    assert request, "Post made the request"
    rid = request["id"]
    assert not any(str(k).startswith("kho_") for k in request["parsed_fields"]), request["parsed_fields"]
    assert rw.q("SELECT 1 FROM renter_offer_codes WHERE request_id=? AND target=?", rid, "kho:" + dear) or \
        rw.q("SELECT 1 FROM renter_offer_codes WHERE request_id=? AND target=?", rid, "kho:" + cheap), "home pinned"
    assert sorted((r["broker_id"], r["status"]) for r in viewing_asks(rw, rid)) == [(L, "queued"), (T, "queued")]
    assert sorted((r["broker_id"], r["status"]) for r in rw.intents(rid)) == [(L, "pending"), (T, "pending")]
    assert sorted((r["broker_id"], r["listing_id"]) for r in rw.shortlist(rid)) == sorted([(L, dear), (T, cheap)])
    assert {(r["broker_id"], r["quoted_price_vnd"]) for r in ask_prices(rw, rid)} == {(L, 11 * M), (T, 11 * M)}
    assert rw.availability(rid) == afternoon_slots(1)
    row = rw.q("SELECT status, phone, contact_channel FROM renter_requests WHERE id=?", rid)[0]
    assert (row["status"], row["phone"], row["contact_channel"]) == ("chosen", "@" + USERNAME, "telegram")
    assert _t().get("kho_a1_sent", "en", n=2) in chat.texts()


def test_a_second_post_tap_makes_nothing_more(rw):
    dear, _ = pair(rw)
    chat = Chat(rw)
    chat.start(code_of(dear))
    go_to_confirm_by_telegram(chat)
    token = chat.token()
    chat.tap(f"rb:ok:{token}")
    rid = chat.active()["id"]
    before = (len(viewing_asks(rw, rid)), len(rw.intents(rid)), len(rw.shortlist(rid)))
    chat.tap(f"rb:ok:{token}")
    assert len(chat.requests()) == 1
    assert (len(viewing_asks(rw, rid)), len(rw.intents(rid)), len(rw.shortlist(rid))) == before == (2, 2, 2)


def test_several_bands_on_several_days_are_all_sent(rw):
    dear, _ = pair(rw)
    chat = Chat(rw)
    chat.start(code_of(dear))
    go_to_confirm_by_telegram(chat, picks=((1, "a"), (2, "m"), (2, "e")))
    post(chat)
    rid = chat.active()["id"]
    expected = afternoon_slots(1) + [vn_ts(2, h) for h in (9, 10, 11, 18, 19)]
    assert rw.availability(rid) == sorted(expected)


# ---- the times step ---------------------------------------------------------------------------------------------

def test_done_without_a_time_is_refused(rw):
    dear, _ = pair(rw)
    chat = Chat(rw)
    chat.start(code_of(dear))
    chat.tap(f"rb:kw:{chat.token()}:done")
    assert chat.draft()["step"] == "kho_when"
    assert _t().get("kho_a1_when_none", "en") in chat.texts()


def test_a_band_inside_the_notice_is_not_offered_and_a_forged_tap_changes_nothing(rw):
    """Tue 08:00: this morning (09-11) is under the 4-hour notice; this afternoon (13:00+) is fine."""
    dear, _ = pair(rw)
    chat = Chat(rw)
    out = chat.start(code_of(dear))
    found = datas(out)
    assert band_data(chat, 0, "m") not in found, "this morning is too soon"
    assert band_data(chat, 0, "a") in found, "this afternoon is still open"
    for forged in (band_data(chat, 0, "m"), band_data(chat, 7, "a"), band_data(chat, -1, "a"),
                   f"rb:kw:{chat.token()}:{day(1)}:x", f"rb:kw:{chat.token()}:2026-11-04:a"):
        chat.tap(forged)
    assert _t().get("kho_a1_when_too_soon", "en") in chat.texts()
    chat.tap(f"rb:kw:{chat.token()}:done")
    assert chat.draft()["step"] == "kho_when", "no forged band was kept"
    assert not chat.requests()


def test_times_that_passed_before_post_send_the_renter_back_and_create_nothing(rw):
    dear, _ = pair(rw)
    chat = Chat(rw)
    chat.start(code_of(dear))
    go_to_confirm_by_telegram(chat, picks=((0, "a"),))      # this afternoon, chosen at 08:00
    rw.at(0, 12, 30)                                         # 16:00 is now under 4 hours away
    post(chat)
    assert not chat.requests(), "nothing is created with no valid time"
    assert chat.draft()["step"] == "kho_when"
    assert _t().get("kho_a1_when_expired", "en") in chat.texts()


# ---- the contact step --------------------------------------------------------------------------------------------

def test_telegram_is_one_tap_when_the_renter_has_a_username(rw):
    dear, _ = pair(rw)
    chat = Chat(rw)
    chat.start(code_of(dear))
    out = pick_times(chat, (1, "a"))
    assert chat.draft()["step"] == "kho_contact"
    assert f"rb:kx:{chat.token()}:tg" in datas(out)
    assert "@" + USERNAME in " ".join(b.text for e in out for row in (e["markup"].inline_keyboard if e.get("markup")
                                                                       else []) for b in row)
    chat.tap(f"rb:kx:{chat.token()}:tg")
    assert chat.draft()["step"] == "confirm"


def test_no_username_means_no_telegram_button_and_a_bad_phone_is_asked_again(rw):
    dear, _ = pair(rw)
    chat = Chat(rw, username=None)
    chat.start(code_of(dear))
    out = pick_times(chat, (1, "a"))
    token = chat.token()
    assert f"rb:kx:{token}:tg" not in datas(out)
    assert {f"rb:kx:{token}:{c}" for c in ("phone", "zalo", "whatsapp")} <= set(datas(out))
    chat.tap(f"rb:kx:{token}:tg")                     # a forged Telegram tap without a username
    assert chat.draft()["step"] in ("kho_contact", "kho_contact_text")
    chat.tap(f"rb:kx:{token}:phone")
    assert chat.draft()["step"] == "kho_contact_text"
    chat.say("12345")
    assert _t().get("kho_a1_contact_bad", "en") in chat.texts()
    assert chat.draft()["step"] == "kho_contact_text" and not chat.requests()
    chat.say(CONTACT)
    assert chat.draft()["step"] == "confirm"
    post(chat)
    rid = chat.active()["id"]
    row = rw.q("SELECT phone, contact_channel FROM renter_requests WHERE id=?", rid)[0]
    assert (row["phone"], row["contact_channel"]) == (prod("renter.renter_rules").clean_contact("phone", CONTACT), "phone")
    assert len(viewing_asks(rw, rid)) == 2


# ---- attach to the open request ---------------------------------------------------------------------------------

def test_attach_to_the_old_request_also_sends_with_times_and_contact(rw):
    dear, cheap = pair(rw)
    rw.request(tg=UID, lang="en", bridge=False)
    old = Chat(rw).active()["id"]
    chat = Chat(rw)
    chat.start(code_of(dear))
    out = chat.tap("rb:kp:" + code_of(dear))
    # UX bot khách 1.2 (gate 24/11, coordinator approved): the attach tap pins nothing; the pin is written at Post.
    assert not rw.q("SELECT 1 FROM renter_offer_codes WHERE request_id=? AND target LIKE 'kho:%'", old), \
        "nothing pinned before Post"
    assert any(d.startswith(f"rb:kw:{chat.token()}:") for d in datas(out)), "the times step follows the attach"
    assert viewing_asks(rw, old) == [], "nothing sent before times + contact"
    go_to_confirm_by_telegram(chat)
    post(chat)
    assert len(chat.requests()) == 1 and chat.active()["id"] == old
    assert rw.q("SELECT 1 FROM renter_offer_codes WHERE request_id=? AND target LIKE 'kho:%'", old), "pinned at Post"
    assert sorted(r["broker_id"] for r in viewing_asks(rw, old)) == [L, T]
    assert sorted((r["broker_id"], r["listing_id"]) for r in rw.shortlist(old)) == sorted([(L, dear), (T, cheap)])
    assert rw.availability(old) == afternoon_slots(1)


# ---- brokers who cannot take it ---------------------------------------------------------------------------------

def test_a_broker_in_debt_gets_nothing_the_other_does(rw):
    dear, cheap = pair(rw)
    rw.in_debt(L)
    chat = Chat(rw)
    chat.start(code_of(cheap))
    go_to_confirm_by_telegram(chat)
    post(chat)
    rid = chat.active()["id"]
    assert [r["broker_id"] for r in viewing_asks(rw, rid)] == [T]
    assert [r["broker_id"] for r in rw.intents(rid)] == [T]
    assert _t().get("kho_a1_sent", "en", n=1) in chat.texts()


def test_no_broker_can_take_it_the_request_is_kept_and_the_renter_is_told(rw):
    dear, cheap = pair(rw)
    rw.in_debt(L)
    rw.in_debt(T)
    from db import public_stock
    rw.bind()
    assert public_stock.entry_from_start_code(code_of(cheap)), "fixture: the home is still on /kho"
    chat = Chat(rw)
    chat.start(code_of(cheap))
    go_to_confirm_by_telegram(chat)
    post(chat)
    request = chat.active()
    assert request, "the request is still created"
    assert viewing_asks(rw, request["id"]) == [] and rw.intents(request["id"]) == []
    assert rw.q("SELECT 1 FROM renter_offer_codes WHERE request_id=? AND target LIKE 'kho:%'", request["id"])
    assert _t().get("kho_a1_no_broker", "en") in chat.texts()


def test_the_one_open_request_rule_still_holds(rw):
    """start_gate: a renter who got an open request meanwhile cannot post a second one from the old draft."""
    dear, _ = pair(rw)
    chat = Chat(rw)
    chat.start(code_of(dear))
    go_to_confirm_by_telegram(chat)
    rw.request(tg=UID, lang="en", bridge=False)
    post(chat)
    assert len(chat.requests()) == 1
    assert rw.q("SELECT 1 FROM send_queue WHERE kind='renter_viewing_ask'") == []
