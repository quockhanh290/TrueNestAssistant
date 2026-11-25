"""CB3 D3, D4, D5, spec section 6: the renter states her free hours and her contact, once for the whole request."""
import datetime as dt
import sqlite3
import types
from contextlib import closing

import pytest

from cb3_harness import (BROKER_TOKEN, CONTACT, H, HOUR, L, M, N1, NAMES, OTHER_TG, RENTER_TG, SCHED, SLOTS, T, T0, VN,
                         app, booked, buttons, confirm, decline, get_times, home_keys, leaks, need, page_of,
                         pick_homes, post_shortlist, post_times, prod, run, rw, slot_states, stage, vn_ts)

HOURS = [9, 10, 11, 13, 14, 15, 16, 18, 19]


def ready(app, rw, *uids):
    rid, mr, ids = rw.scene()
    pick_homes(app, rid, *(uids or (L, T)))
    return rid


# ---- reading the screen ----------------------------------------------------------------------------------------

def test_the_grid_is_seven_days_of_the_agreed_hours_in_vietnam_time(app, rw):
    rid = ready(app, rw)
    status, body = get_times(app, rid)
    assert status == 200
    slots = slot_states(body)
    days = {dt.datetime.fromtimestamp(ts, VN).date() for ts in slots}
    assert len(days) == 7 and min(days) == dt.date(2026, 11, 3) and max(days) == dt.date(2026, 11, 9)
    assert len(slots) == 7 * len(HOURS)
    assert all(dt.datetime.fromtimestamp(ts, VN).hour in HOURS and ts % 3600 == 0 for ts in slots)


def test_today_shows_only_what_is_four_hours_away(app, rw):
    rid = ready(app, rw)
    rw.at(0, 9)                                    # 13:00 is exactly 4 hours away
    states = slot_states(get_times(app, rid)[1])
    assert states[vn_ts(0, 13)] == "free"
    assert states[vn_ts(0, 11)] == "too_soon"
    rw.at(0, 9, 0, 1)
    assert slot_states(get_times(app, rid)[1])[vn_ts(0, 13)] == "too_soon"


def test_the_summary_counts_homes_and_brokers(app, rw):
    rid = ready(app, rw, L, T)
    summary = get_times(app, rid)[1]["summary"]
    assert summary["homes"] == 3 and summary["brokers"] == 2


def test_no_shortlist_is_the_empty_case_not_an_error(app, rw):
    rid, _, _ = rw.scene()
    status, body = get_times(app, rid)
    assert status == 200 and body["summary"]["homes"] == 0


def test_another_renter_sees_nothing(app, rw):
    rid = ready(app, rw)
    s1, b1 = get_times(app, rid, uid=OTHER_TG)
    s2, b2 = get_times(app, "rr:doesnotexist", uid=OTHER_TG)
    assert s1 == s2 == 404 and b1 == b2


def test_after_sending_the_contact_is_masked(app, rw):
    s = stage(app, rw)
    body = get_times(app, s.rid)[1]
    assert body["contact"] and CONTACT not in str(body) and CONTACT[-3:] in body["contact"]


def test_a_booked_hour_is_marked_for_the_renter(app, rw):
    s = booked(app, rw)
    assert slot_states(get_times(app, s.rid)[1])[s.slot] == "booked"


@pytest.mark.parametrize("final", ["closed", "expired"])
def test_a_finished_request_shows_the_locked_state(app, rw, final):
    s = stage(app, rw)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_requests SET status=? WHERE id=?", (final, s.rid))
        conn.commit()
    assert get_times(app, s.rid)[1]["locked"]


# ---- sending -----------------------------------------------------------------------------------------------------

def test_sending_writes_everything_for_the_chosen_brokers_only(app, rw):
    rid = ready(app, rw, L, T)
    status, _ = post_times(app, rid)
    assert status == 200
    row = rw.rr(rid)
    assert row["status"] == "chosen" and row["chosen_broker_id"] is None
    assert row["phone"] == CONTACT and row["contact_channel"] == "phone" and row["availability_sent_at"] == rw.clock.t
    assert rw.availability(rid) == sorted(SLOTS)
    intents = {r["broker_id"]: r for r in rw.intents(rid)}
    assert set(intents) == {L, T}
    assert all(r["status"] == "pending" for r in intents.values())
    assert intents[L]["listing_count"] == 2 and intents[T]["listing_count"] == 1
    assert sorted(r["broker_id"] for r in rw.asks()) == sorted([L, T])


def test_the_old_one_broker_functions_are_never_called(app, rw, monkeypatch):
    rid = ready(app, rw)
    renter = prod("db.renter")

    def boom(*a, **k):
        raise AssertionError("choose_broker or set_phone was called")
    monkeypatch.setattr(renter, "choose_broker", boom)
    monkeypatch.setattr(renter, "set_phone", boom)
    assert post_times(app, rid)[0] == 200


def test_the_broker_message_opens_the_pick_screen_and_says_nothing_of_her(app, rw):
    s = stage(app, rw)
    bot = rw.deliver()
    assert rw.asks(L)[0]["status"] == "sent"
    calls = rw.told_calls(bot, L)
    assert len(calls) == 1
    urls = [b.web_app.url for b in buttons(calls[0]) if getattr(b, "web_app", None)]
    # v3 pending viewings (docs/design/v3-pending-viewings-spec-2026-11-23.md section 4, Khanh OK 25/11): the main
    # button opens the "pending" tab of /viewings; the "see each home" button keeps /pick/<id>?step=homes.
    assert len(urls) == 2, urls
    homes = [u for u in urls if "/pick/" in u]
    pending = [u for u in urls if "/viewings" in u]
    assert len(homes) == 1 and s.rid in homes[0] and "step=homes" in homes[0], urls
    assert len(pending) == 1 and "tab=pending" in pending[0], urls
    assert all("/xbroker/" not in u for u in urls), urls
    assert not leaks(calls[0]["text"])
    assert [c for c in bot.calls if c["chat_id"] == M] == [], "a broker with no home picked hears nothing"


def _no_shortlist(app, rw):
    rid, _, _ = rw.scene()
    return rid, {}


def _case(**over):
    return {"slots": list(SLOTS), "channel": "phone", "contact": CONTACT, **over}


REFUSED = {
    "no slot": _case(slots=[]),
    "slot in the eighth day": _case(slots=[vn_ts(7, 9)]),
    "slot under four hours": _case(slots=[vn_ts(0, 10)]),
    "slot that passed": _case(slots=[T0 - HOUR]),
    "slot off the hour": _case(slots=[vn_ts(1, 9, 30)]),
    "slot outside the bands": _case(slots=[vn_ts(1, 12)]),
    "one bad slot among good ones": _case(slots=[vn_ts(1, 9), vn_ts(1, 12)]),
    "slot not a number": _case(slots=["soon"]),
    "unknown channel": _case(channel="viber"),
    "empty contact": _case(contact=""),
    "bad number": _case(contact="0905"),
}


@pytest.mark.parametrize("body", list(REFUSED.values()), ids=list(REFUSED))
def test_a_bad_send_changes_no_row(app, rw, body):
    rid = ready(app, rw)
    before = rw.snapshot(rid)
    status, data = app.call("POST", SCHED + rid, uid=RENTER_TG, body=body)
    assert 400 <= status < 500, (status, data)
    assert rw.snapshot(rid) == before


def test_no_shortlist_is_refused(app, rw):
    rid, _, _ = rw.scene()
    before = rw.snapshot(rid)
    status, _ = post_times(app, rid)
    assert 400 <= status < 500 and rw.snapshot(rid) == before


def test_a_closed_request_is_refused(app, rw):
    rid = ready(app, rw)
    rw.rules.close_request_for(RENTER_TG, rid, rw.clock.t)
    before = rw.snapshot(rid)
    status, _ = post_times(app, rid)
    assert status == 409 and rw.snapshot(rid) == before


def test_another_renter_writes_nothing(app, rw):
    rid = ready(app, rw)
    before = rw.snapshot(rid)
    status, body = post_times(app, rid, uid=OTHER_TG)
    assert status == 404 and body == {"error": "not_found"} and rw.snapshot(rid) == before


@pytest.mark.parametrize("table", ["renter_contact_intents", "send_queue"])
def test_a_failure_half_way_leaves_nothing_behind(app, rw, table):
    """A real SQLite failure inside the write, wherever it falls. One transaction or nothing."""
    rid = ready(app, rw)
    before = rw.snapshot(rid)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute(f"CREATE TRIGGER cb3_boom BEFORE INSERT ON {table} BEGIN SELECT RAISE(ABORT, 'boom'); END")
        conn.commit()
    status, _ = post_times(app, rid)
    assert status >= 400
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("DROP TRIGGER cb3_boom")
        conn.commit()
    assert rw.snapshot(rid) == before


# ---- a locked broker -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("lock", ["ban", "in_debt"])
def test_a_locked_broker_gets_no_intent_the_others_still_do(app, rw, lock):
    rid = ready(app, rw, L, T)
    getattr(rw, lock)(T)
    assert post_times(app, rid)[0] == 200
    assert [r["broker_id"] for r in rw.intents(rid)] == [L]
    assert [r["broker_id"] for r in rw.asks()] == [L]


# ---- sending again ----------------------------------------------------------------------------------------------

def test_a_second_send_moves_the_hours_and_tells_nobody_old(app, rw):
    s = stage(app, rw)
    rw.deliver()
    asks = rw.asks()
    assert post_times(app, s.rid, [vn_ts(3, 9)])[0] == 200
    assert rw.availability(s.rid) == [vn_ts(3, 9)]
    assert rw.asks() == asks and len(asks) == 2, "an old broker was told again"


def test_a_booked_hour_survives_a_second_send(app, rw):
    s = booked(app, rw, slot=SLOTS[0])
    assert post_times(app, s.rid, [vn_ts(3, 9)])[0] == 200
    assert rw.availability(s.rid) == sorted([SLOTS[0], vn_ts(3, 9)])
    assert rw.intent(s.rid, L)["status"] == "booked" and rw.intent(s.rid, L)["slot_at"] == SLOTS[0]


def test_a_new_brokers_home_tells_only_that_broker(app, rw):
    s = stage(app, rw)
    page = page_of(app, s.rid)
    keys = home_keys(page, L) + home_keys(page, T) + home_keys(page, M)
    assert post_shortlist(app, s.rid, keys)[0] == 200
    assert rw.asks(M) == [], "the shortlist alone tells nobody"
    assert post_times(app, s.rid)[0] == 200
    assert len(rw.asks(M)) == 1 and rw.intent(s.rid, M)["status"] == "pending"
    assert len(rw.asks(L)) == 1 and len(rw.asks(T)) == 1


def test_a_declined_broker_is_not_asked_again(app, rw):
    s = stage(app, rw)
    assert decline(app, s.rid, T)[0] == 200
    assert post_times(app, s.rid)[0] == 200
    assert rw.intent(s.rid, T)["status"] == "declined" and len(rw.asks(T)) == 1


def test_a_second_send_after_a_booking_keeps_the_booking_and_the_new_broker_comes_in(app, rw):
    s = booked(app, rw)
    page = page_of(app, s.rid)
    assert post_shortlist(app, s.rid, home_keys(page, L) + home_keys(page, T) + home_keys(page, H))[0] == 200
    assert post_times(app, s.rid, [vn_ts(3, 9)])[0] == 200
    assert {r["broker_id"]: r["status"] for r in rw.intents(s.rid)} == {L: "booked", T: "pending", H: "pending"}


# ---- every broker locked ------------------------------------------------------------------------------------------

def test_when_every_picked_broker_is_locked_nothing_changes_and_the_answer_says_no_broker(app, rw):
    rid = ready(app, rw, L, T)
    rw.ban(L)
    rw.in_debt(T)
    before = rw.snapshot(rid)
    status, body = post_times(app, rid)
    assert 400 <= status < 500 and body.get("error") == "no_broker", (status, body)
    assert rw.snapshot(rid) == before


# ---- sending again: the contact ------------------------------------------------------------------------------------

def test_a_first_send_without_a_contact_is_refused(app, rw):
    rid = ready(app, rw)
    before = rw.snapshot(rid)
    status, _ = app.call("POST", SCHED + rid, uid=RENTER_TG, body={"slots": list(SLOTS)})
    assert 400 <= status < 500 and rw.snapshot(rid) == before


def test_a_second_send_without_a_contact_keeps_the_stored_one(app, rw):
    s = stage(app, rw, channel="zalo")
    status, body = app.call("POST", SCHED + s.rid, uid=RENTER_TG, body={"slots": [vn_ts(3, 9)]})
    assert status == 200, body
    row = rw.rr(s.rid)
    assert row["phone"] == CONTACT and row["contact_channel"] == "zalo"
    assert vn_ts(3, 9) in rw.availability(s.rid)


def test_a_second_send_with_a_contact_replaces_it(app, rw):
    s = stage(app, rw)
    assert post_times(app, s.rid, [vn_ts(3, 9)], channel="whatsapp", contact="+79991234567")[0] == 200
    row = rw.rr(s.rid)
    assert row["phone"] == "+79991234567" and row["contact_channel"] == "whatsapp"


def test_a_second_send_with_a_bad_contact_changes_nothing(app, rw):
    s = stage(app, rw)
    before = rw.snapshot(s.rid)
    status, body = post_times(app, s.rid, [vn_ts(3, 9)], contact="0905")
    assert status == 400 and body.get("error") == "bad_field"
    assert rw.snapshot(s.rid) == before


# ---- contact --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("typed", ["0905123499", "090 512 3499", "0905.123.499", "+84905123499", "84905123499",
                                   "+84 905 123 499"])
def test_every_vietnamese_form_is_stored_the_same_way(app, rw, typed):
    rid = ready(app, rw)
    assert post_times(app, rid, contact=typed)[0] == 200
    assert rw.rr(rid)["phone"] == "0905123499"


@pytest.mark.parametrize("channel", ["phone", "zalo", "whatsapp"])
@pytest.mark.parametrize("typed", ["+79991234567", "+821012345678", "+8613812345678", "+12345678", "+123456789012345"],
                         ids=["ru", "ko", "zh", "8 digits", "15 digits"])
def test_an_international_number_is_accepted(app, rw, channel, typed):
    rid = ready(app, rw)
    status, body = post_times(app, rid, channel=channel, contact=typed)
    assert status == 200, body
    assert rw.rr(rid)["phone"] == typed and rw.rr(rid)["contact_channel"] == channel


@pytest.mark.parametrize("typed", ["+1234567", "+1234567890123456", "12345678", "+84123", "0123", "abc", "++84905123499",
                                   "0905123456789"],
                         ids=["7 digits", "16 digits", "no plus", "short +84", "short", "letters", "two plus", "too long"])
def test_a_wrong_number_is_a_field_error(app, rw, typed):
    rid = ready(app, rw)
    before = rw.snapshot(rid)
    status, body = post_times(app, rid, contact=typed)
    assert status == 400 and body.get("error") == "bad_field", (status, body)
    assert rw.snapshot(rid) == before


@pytest.mark.parametrize("typed", ["@hoa_thue"])
def test_a_telegram_name_is_accepted(app, rw, typed):
    rid = ready(app, rw)
    assert post_times(app, rid, channel="telegram", contact=typed)[0] == 200
    assert rw.rr(rid)["phone"] == typed and rw.rr(rid)["contact_channel"] == "telegram"


@pytest.mark.parametrize("typed", ["@", "hoa thue"], ids=["bare at", "with a space"])
def test_a_bad_telegram_name_is_a_field_error(app, rw, typed):
    rid = ready(app, rw)
    status, body = post_times(app, rid, channel="telegram", contact=typed)
    assert status == 400 and body.get("error") == "bad_field" and rw.rr(rid)["status"] != "chosen"


def test_web_and_bot_share_one_contact_rule(app, rw, monkeypatch):
    rules = prod("renter.renter_rules")
    real = need("renter.renter_rules", "clean_contact")
    seen = []

    def spy(channel, value, *a, **k):
        seen.append((channel, value))
        return real(channel, value, *a, **k)
    monkeypatch.setattr(rules, "clean_contact", spy)
    rid = ready(app, rw)
    assert post_times(app, rid)[0] == 200
    assert seen == [("phone", CONTACT)] or ("phone", CONTACT) in seen


# ---- the share-my-number button -------------------------------------------------------------------------------------

def contact_update(sender, owner, number="84905111999", chat="private"):
    """The minimum the sale bot handler reads, plus a recorder for any reply."""
    sent = []

    async def reply(*a, **k):
        sent.append(a)
    contact = types.SimpleNamespace(user_id=owner, phone_number=number)
    msg = types.SimpleNamespace(contact=contact, text=None, reply_text=reply, from_user=types.SimpleNamespace(id=sender))
    upd = types.SimpleNamespace(effective_chat=types.SimpleNamespace(type=chat), effective_message=msg, message=msg,
                                effective_user=types.SimpleNamespace(id=sender, language_code="vi"))
    return upd, sent


def real_contact_update():
    from telegram import Chat, Contact, Message, Update, User
    user = User(id=RENTER_TG, first_name="H", is_bot=False)
    msg = Message(message_id=1, date=dt.datetime(2026, 11, 3, tzinfo=dt.timezone.utc), chat=Chat(id=RENTER_TG, type="private"),
                  from_user=user, contact=Contact(phone_number="84905111999", first_name="H", user_id=RENTER_TG))
    return Update(update_id=1, message=msg)


def contact_handler():
    feat = prod("renter.feat_renter")
    app_ = feat.build_application("123456:TESTTOKEN")
    update = real_contact_update()
    # A TypeHandler takes every update (e.g. a group=-1 hook that logs or gates updates) and is not the contact
    # handler; skip it so the first real handler that takes a contact is found.
    from telegram.ext import TypeHandler
    matched = [h for group in sorted(app_.handlers) for h in app_.handlers[group]
               if not isinstance(h, TypeHandler) and h.check_update(update)]
    assert matched, "no handler takes a contact"
    return matched[0]


def test_the_contact_handler_comes_before_on_media():
    feat = prod("renter.feat_renter")
    assert contact_handler().callback is not feat.on_media, "on_media swallowed the contact"


def test_a_contact_of_your_own_is_stored_silently(rw):
    rw.table("renter_contact_share")
    upd, sent = contact_update(RENTER_TG, RENTER_TG)
    run(contact_handler().callback(upd, types.SimpleNamespace(user_data={}, bot=None)))
    rows = rw.q("SELECT * FROM renter_contact_share WHERE renter_telegram_id=?", RENTER_TG)
    assert len(rows) == 1 and rows[0]["created_at"] == rw.clock.t and "905111999" in rows[0]["phone"]
    # PRODFIX 19/11 viec 4 (Khanh 19/11, RB-09): was "no answer in the chat"; now one short confirmation.
    assert len(sent) == 1, sent


def test_a_contact_of_someone_else_is_refused(rw):
    rw.table("renter_contact_share")
    upd, sent = contact_update(RENTER_TG, OTHER_TG)
    run(contact_handler().callback(upd, types.SimpleNamespace(user_data={}, bot=None)))
    assert rw.q("SELECT * FROM renter_contact_share") == []


def _share(rw, tg=RENTER_TG):
    upd, _ = contact_update(tg, tg)
    run(contact_handler().callback(upd, types.SimpleNamespace(user_data={}, bot=None)))


def test_the_shared_number_reaches_only_its_owner(app, rw):
    rid = ready(app, rw)
    _share(rw)
    body = get_times(app, rid)[1]
    assert "905111999" in str(body["shared_phone"])
    other = rw.request(tg=OTHER_TG)
    assert get_times(app, other, uid=OTHER_TG)[1]["shared_phone"] is None


def test_the_shared_number_lasts_one_hour(app, rw):
    rid = ready(app, rw)
    _share(rw)
    rw.clock.advance(HOUR - 1)
    assert get_times(app, rid)[1]["shared_phone"]
    rw.clock.advance(2)
    assert get_times(app, rid)[1]["shared_phone"] is None


def test_an_old_shared_number_is_deleted(rw):
    rw.table("renter_contact_share")
    _share(rw)
    rw.clock.advance(HOUR + 1)
    rw.plan()
    assert rw.q("SELECT * FROM renter_contact_share") == []


def test_using_the_shared_number_marks_it_verified(app, rw):
    rid = ready(app, rw)
    _share(rw)
    assert post_times(app, rid, contact="0905111999")[0] == 200
    assert rw.rr(rid)["phone_verified"] == 1


def test_a_typed_number_is_not_verified(app, rw):
    rid = ready(app, rw)
    _share(rw)
    assert post_times(app, rid)[0] == 200
    assert rw.rr(rid)["phone_verified"] == 0


def test_the_routes_of_this_screen_exist_for_the_renter_role():
    server = prod("webapp.server")
    table = {(r.method, r.pattern): r.role for r in server.ROUTES}
    for key in (("GET", "/api/renter/schedule/{request}"), ("POST", "/api/renter/schedule/{request}"),
                ("POST", "/api/renter/schedule/{request}/cancel")):
        assert table.get(key) == "renter", key


def test_the_broker_token_cannot_read_this_screen(app, rw):
    rid = ready(app, rw)
    status, _ = app.call("GET", SCHED + rid, uid=RENTER_TG, token=BROKER_TOKEN)
    assert status in (401, 403)


def test_a_failed_second_send_keeps_the_old_hours(app, rw):
    """The old hours are deleted and rewritten in one transaction: a failure on the rewrite loses nothing."""
    s = stage(app, rw)
    before = rw.snapshot(s.rid)
    assert before["slots"]
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("CREATE TRIGGER cb3_boom BEFORE INSERT ON renter_availability BEGIN SELECT RAISE(ABORT, 'boom'); END")
        conn.commit()
    status, _ = post_times(app, s.rid, [vn_ts(3, 9)])
    assert status >= 400
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("DROP TRIGGER cb3_boom")
        conn.commit()
    assert rw.snapshot(s.rid) == before
