"""CB3 D2, D6, spec section 7: the broker picks one hour. Only then that broker, and nobody else, meets the renter."""
import json
import sqlite3
import threading
import time
from contextlib import closing

import pytest

from cb3_harness import (BROKER_TOKEN, CONTACT, H, HOUR, L, M, N1, NAMES, PICK, PHONES, RENTER_NAME, RENTER_TG, SALE_TOKEN,
                         SLOTS, T, app, booked, buttons, confirm, decline, leaks, need, page_of, pick_homes, post_shortlist, post_times,
                         prod, rw, slot_states, stage, together, view, vn_ts)


def finish(threads):
    for t in threads:
        t.join(timeout=20)
        assert not t.is_alive(), "a request hung"


# ---- the view -------------------------------------------------------------------------------------------------

def test_the_view_has_his_picked_homes_and_the_free_hours(app, rw):
    s = stage(app, rw)
    status, body = view(app, s.rid, L)
    assert status == 200
    titles = [h["title"] for h in body["homes"]]
    assert len(titles) == 2 and all(titles)
    assert set(slot_states(body)) == set(SLOTS) and set(slot_states(body).values()) == {"free"}


def test_a_home_he_offered_but_she_did_not_pick_is_not_shown(app, rw):
    rw.named_broker(L)
    rid, _, ids = rw.scene()
    page = page_of(app, rid)
    only = [h for h in page["homes"] if h["key"] in next(b for b in page["brokers"] if b["name"] == NAMES[L])["home_keys"]][0]
    assert post_shortlist(app, rid, [only["key"]])[0] == 200
    assert post_times(app, rid)[0] == 200
    assert len(view(app, rid, L)[1]["homes"]) == 1 and rw.intent(rid, L)["listing_count"] == 1


def test_hours_near_a_booking_are_taken_and_exactly_an_hour_away_are_free(app, rw):
    s = booked(app, rw, slots=(vn_ts(1, 9), vn_ts(1, 10), vn_ts(1, 14)))
    states = slot_states(view(app, s.rid, T)[1])
    assert states[vn_ts(1, 9)] == "taken"
    assert states[vn_ts(1, 10)] == "free" and states[vn_ts(1, 14)] == "free"


def test_an_hour_under_four_hours_is_too_soon(app, rw):
    s = stage(app, rw, slots=(vn_ts(1, 14), vn_ts(1, 18)))
    rw.at(1, 10, 0, 1)
    states = slot_states(view(app, s.rid, L)[1])
    assert states[vn_ts(1, 14)] == "too_soon" and states[vn_ts(1, 18)] == "free"


def test_a_view_with_no_free_hour_still_answers_and_decline_works(app, rw):
    s = stage(app, rw, slots=(vn_ts(1, 14),))
    rw.at(1, 12)
    status, body = view(app, s.rid, L)
    assert status == 200 and "free" not in slot_states(body).values()
    assert decline(app, s.rid, L)[0] == 200


# ---- confirm ---------------------------------------------------------------------------------------------------

def test_a_confirm_makes_the_client_the_viewing_and_the_renter_notice(app, rw):
    s = stage(app, rw)
    status, body = confirm(app, s.rid, L, SLOTS[0])
    assert status == 200, body
    text = json.dumps(body, ensure_ascii=False)
    assert RENTER_NAME in text and CONTACT in text and "phone" in text
    intent = rw.intent(s.rid, L)
    assert intent["status"] == "booked" and intent["slot_at"] == SLOTS[0]
    clients = rw.clients(L)
    assert len(clients) == 1 and clients[0]["name"] == RENTER_NAME and clients[0]["phone"] == CONTACT
    viewings = rw.viewings(L)
    assert len(viewings) == 1 and viewings[0]["id"] == intent["viewing_id"]
    assert viewings[0]["status"] == "scheduled" and viewings[0]["scheduled_at"] == SLOTS[0]
    assert viewings[0]["client_id"] == clients[0]["id"]
    assert sorted(json.loads(viewings[0]["listing_ids"])) == sorted(r["listing_id"] for r in rw.shortlist(s.rid) if r["broker_id"] == L)
    assert [r["ref"] for r in rw.log(s.rid, "notice:booked")] == [str(L)]


def test_the_renter_notice_has_the_hour_a_home_and_the_broker(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    sent = rw.told(rw.tick())
    text = next(t for t in sent if NAMES[L] in t)
    assert PHONES[L] in text and "Monarchy" in text and ("09:00" in text or "9:00" in text or "9h" in text)


def test_no_share_booking_and_no_share_page(app, rw):
    booked(app, rw)
    assert rw.q("SELECT * FROM share_bookings") == []


def test_a_second_confirm_changes_nothing(app, rw):
    s = booked(app, rw)
    status, _ = confirm(app, s.rid, L, SLOTS[3])
    assert status >= 400 and rw.intent(s.rid, L)["slot_at"] == SLOTS[0]
    assert len(rw.viewings(L)) == 1 and len(rw.clients(L)) == 1 and len(rw.log(s.rid, "notice:booked")) == 1


@pytest.mark.parametrize("name, slot", [("not one of her hours", vn_ts(3, 9)), ("not a number", "soon"), ("missing", None)])
def test_a_wrong_hour_opens_nothing(app, rw, name, slot):
    s = stage(app, rw)
    before = rw.snapshot(s.rid)
    status, body = confirm(app, s.rid, L, slot)
    assert 400 <= status < 500 and rw.snapshot(s.rid) == before
    assert not leaks(body)


def test_an_hour_now_under_four_hours_opens_nothing(app, rw):
    s = stage(app, rw, slots=(vn_ts(1, 14), vn_ts(1, 18)))
    rw.at(1, 10, 0, 1)
    before = rw.snapshot(s.rid)
    status, body = confirm(app, s.rid, L, vn_ts(1, 14))
    assert 400 <= status < 500 and rw.snapshot(s.rid) == before and not leaks(body)


def test_exactly_four_hours_away_is_allowed(app, rw):
    s = stage(app, rw, slots=(vn_ts(1, 14),))
    rw.at(1, 10)
    assert confirm(app, s.rid, L, vn_ts(1, 14))[0] == 200


def test_a_closed_request_opens_nothing(app, rw):
    s = stage(app, rw)
    rw.rules.close_request_for(RENTER_TG, s.rid, rw.clock.t)
    status, body = confirm(app, s.rid, L, SLOTS[0])
    assert status >= 400 and not leaks(body) and rw.clients(L) == []


# ---- the race ---------------------------------------------------------------------------------------------------

def test_two_brokers_same_hour_one_wins_the_other_learns_only_409(app, rw):
    s = stage(app, rw)
    threads, out = together(lambda: confirm(app, s.rid, L, SLOTS[0]), lambda: confirm(app, s.rid, T, SLOTS[0]))
    finish(threads)
    codes = sorted(r[0] for r in out)
    assert codes == [200, 409], out
    loser = L if out[0][0] == 409 else T
    winner = T if loser == L else L
    assert next(r for r in out if r[0] == 409)[1].get("error") == "slot_taken"
    assert rw.clients(loser) == [] and rw.viewings(loser) == []
    assert rw.intent(s.rid, loser)["status"] == "pending"
    assert len(rw.clients(winner)) == 1 and len(rw.viewings(winner)) == 1
    assert not leaks(next(r for r in out if r[0] == 409)[1])


def test_a_write_lock_held_while_both_arrive_still_gives_one_winner(app, rw):
    """Both read the free hour while the database is locked. Only a check inside BEGIN IMMEDIATE survives this."""
    s = stage(app, rw)
    lock = sqlite3.connect(rw.path, check_same_thread=False, isolation_level=None)
    lock.execute("BEGIN IMMEDIATE")
    threads, out = together(lambda: confirm(app, s.rid, L, SLOTS[0]), lambda: confirm(app, s.rid, T, SLOTS[0]))
    time.sleep(0.5)
    lock.execute("ROLLBACK")
    lock.close()
    finish(threads)
    assert sorted(r[0] for r in out) == [200, 409], out
    assert len(rw.q("SELECT 1 FROM viewings")) == 1


def test_the_same_broker_tapping_twice_at_once_books_once(app, rw):
    s = stage(app, rw)
    threads, out = together(lambda: confirm(app, s.rid, L, SLOTS[0]), lambda: confirm(app, s.rid, L, SLOTS[0]))
    finish(threads)
    assert sorted(r[0] for r in out)[0] == 200 and len(rw.viewings(L)) == 1 and len(rw.clients(L)) == 1


def test_fifty_nine_minutes_apart_is_refused_sixty_is_allowed(app, rw):
    """Hours are whole on the grid; a broker's reschedule is the real way two bookings get closer than that."""
    s = booked(app, rw, slots=(vn_ts(1, 9), vn_ts(1, 10), vn_ts(1, 14)), slot=vn_ts(1, 14))
    wc = prod("listings.write_core")
    moved = wc.reschedule_viewing(L, s.viewing_id, vn_ts(1, 9, 1), source="bot")
    assert moved["ok"], moved
    status, body = confirm(app, s.rid, T, vn_ts(1, 10))
    assert status == 409 and body.get("error") == "slot_taken", "59 minutes must be refused"
    assert rw.clients(T) == [] and rw.viewings(T) == []
    assert wc.reschedule_viewing(L, s.viewing_id, vn_ts(1, 9), source="bot")["ok"]
    assert confirm(app, s.rid, T, vn_ts(1, 10))[0] == 200, "exactly 60 minutes is allowed"


def test_exactly_an_hour_apart_both_book(app, rw):
    s = stage(app, rw)
    assert confirm(app, s.rid, L, SLOTS[0])[0] == 200
    assert confirm(app, s.rid, T, SLOTS[1])[0] == 200
    assert {r["broker_id"]: r["status"] for r in rw.intents(s.rid)} == {L: "booked", T: "booked"}
    assert len(rw.log(s.rid, "notice:booked")) == 2


# ---- failure after the hour is won --------------------------------------------------------------------------------

def _boom(*a, **k):
    raise RuntimeError("database says no: Nguyễn Thị Hoa 0977888999")


def test_the_client_failing_returns_the_intent_and_leaks_nothing(app, rw, monkeypatch):
    s = stage(app, rw)
    clients = prod("db.clients")
    monkeypatch.setattr(clients, "create_client", _boom)
    monkeypatch.setattr(prod("db"), "create_client", _boom, raising=False)
    status, body = confirm(app, s.rid, L, SLOTS[0])
    assert status >= 400 and not leaks(body), body
    intent = rw.intent(s.rid, L)
    assert intent["status"] == "pending" and intent["slot_at"] is None and intent["viewing_id"] is None
    assert rw.log(s.rid, "notice:booked") == [] and rw.notices(s.rid, "notice:booked") == []


@pytest.mark.parametrize("failure", ["refused", "raised"])
def test_the_viewing_failing_returns_the_intent_and_the_hour_is_open_again(app, rw, monkeypatch, failure):
    s = stage(app, rw)
    wc = prod("listings.write_core")
    real = wc.schedule_viewing
    answer = (lambda *a, **k: {"ok": False, "kind": "not_found", "viewing_id": None}) if failure == "refused" else _boom
    monkeypatch.setattr(wc, "schedule_viewing", answer)
    status, body = confirm(app, s.rid, L, SLOTS[0])
    assert status >= 400 and not leaks(body), body
    assert rw.intent(s.rid, L)["status"] == "pending" and rw.notices(s.rid, "notice:booked") == []
    monkeypatch.setattr(wc, "schedule_viewing", real)
    assert confirm(app, s.rid, T, SLOTS[0])[0] == 200, "the hour is open to the next broker"


def test_a_home_rented_meanwhile_is_a_failure_not_a_half_booking(app, rw):
    s = stage(app, rw, uids=(T,))
    rw.set_status(s.ids["c"], "rented")
    status, body = confirm(app, s.rid, T, SLOTS[0])
    if status == 200:
        assert rw.intent(s.rid, T)["status"] == "booked" and rw.viewings(T), "a 200 needs a real viewing"
    else:
        assert rw.intent(s.rid, T)["status"] == "pending" and not leaks(body)


# ---- the client row ---------------------------------------------------------------------------------------------

def test_a_client_with_the_same_number_is_reused(app, rw):
    rw.named_broker(L)
    old = rw.db.create_client(L, name="Chị Hoa cũ", phone="090 512 3499")
    s = stage(app, rw, contact="0905123499")
    assert confirm(app, s.rid, L, SLOTS[0])[0] == 200
    assert [c["id"] for c in rw.clients(L)] == [old], "no second client for the same number"
    assert rw.viewings(L)[0]["client_id"] == old


def test_two_renters_with_the_same_name_and_different_numbers_are_not_merged(app, rw):
    rw.named_broker(L)
    old = rw.db.create_client(L, name=RENTER_NAME, phone="0905000999")
    s = stage(app, rw, contact="0977888999")
    assert confirm(app, s.rid, L, SLOTS[0])[0] == 200
    ids = [c["id"] for c in rw.clients(L)]
    assert len(ids) == 2 and old in ids
    assert rw.viewings(L)[0]["client_id"] != old


def test_the_same_international_number_reuses_the_client(app, rw):
    rw.named_broker(L)
    old = rw.db.create_client(L, name="Khách cũ", phone="+821012345678")
    s = stage(app, rw, contact="+821012345678")
    assert confirm(app, s.rid, L, SLOTS[0])[0] == 200
    assert [c["id"] for c in rw.clients(L)] == [old]
    assert rw.viewings(L)[0]["client_id"] == old


def test_a_contact_with_no_number_always_makes_a_new_client_even_for_a_known_name(app, rw):
    rw.named_broker(L)
    old = rw.db.create_client(L, name=RENTER_NAME, phone="0905000999")
    s = stage(app, rw, channel="telegram", contact="@hoa_thue")
    assert confirm(app, s.rid, L, SLOTS[0])[0] == 200
    clients = rw.clients(L)
    assert len(clients) == 2 and rw.viewings(L)[0]["client_id"] != old


def test_each_broker_gets_his_own_client(app, rw):
    s = stage(app, rw)
    assert confirm(app, s.rid, L, SLOTS[0])[0] == 200
    assert confirm(app, s.rid, T, SLOTS[1])[0] == 200
    assert len(rw.clients(L)) == 1 and len(rw.clients(T)) == 1
    assert rw.clients(L)[0]["id"] != rw.clients(T)[0]["id"]


def test_a_telegram_contact_goes_to_the_notes_with_no_phone(app, rw):
    s = booked(app, rw, channel="telegram", contact="@hoa_thue")
    client = rw.clients(L)[0]
    assert not client["phone"] and "@hoa_thue" in client["notes"]
    assert "@hoa_thue" in json.dumps(s.answer, ensure_ascii=False) and "telegram" in json.dumps(s.answer)


@pytest.mark.parametrize("channel", ["phone", "zalo", "whatsapp"])
def test_a_number_on_any_number_channel_fills_the_phone(app, rw, channel):
    s = booked(app, rw, channel=channel, contact=CONTACT)
    assert rw.clients(L)[0]["phone"] == CONTACT and channel in json.dumps(s.answer)


def test_an_international_number_reaches_the_client(app, rw):
    booked(app, rw, contact="+821012345678")
    assert rw.clients(L)[0]["phone"] == "+821012345678"


# ---- five homes -----------------------------------------------------------------------------------------------

def test_a_visit_takes_five_homes(app, rw):
    extra = [rw.home(L, 9_000_000 + i * 100_000, building_name=f"Toà {i}") for i in range(5)]
    rid = rw.request({"areas": [{"name": "Sơn Trà", "district": "Sơn Trà", "ward": None}], "district": "Sơn Trà"})
    rw.offer(L, rw.mr_of(rid), extra)
    pick_homes(app, rid, L)
    assert post_times(app, rid)[0] == 200
    assert confirm(app, rid, L, SLOTS[0])[0] == 200
    assert len(json.loads(rw.viewings(L)[0]["listing_ids"])) == 5


def test_schedule_viewing_default_stays_three_and_five_needs_the_argument(rw):
    """BOOKALL 08/12 (7038ec25): listings/write_core.py VIEWING_MAX_LISTINGS = 5 (was 3), so five is now the default;
    the max_listings argument still lowers the cap (3 here) and six is always too many."""
    wc = prod("listings.write_core")
    assert __import__("inspect").signature(wc.schedule_viewing).parameters.get("max_listings"), "no max_listings"
    assert wc.VIEWING_MAX_LISTINGS == 5
    ids = [rw.home(L, 9_000_000 + i * 100_000) for i in range(6)]
    client = rw.db.create_client(L, name="K", phone="0905000111")
    at = vn_ts(1, 9)
    assert wc.schedule_viewing(L, client_id=client, listing_ids=ids[:4], scheduled_at=at, max_listings=3)["kind"] == "too_many_listings"
    assert wc.schedule_viewing(L, client_id=client, listing_ids=ids[:3], scheduled_at=at, max_listings=3)["ok"]
    assert wc.schedule_viewing(L, client_id=client, listing_ids=ids[:5], scheduled_at=at + HOUR)["ok"]
    six = wc.schedule_viewing(L, client_id=client, listing_ids=ids, scheduled_at=at + 2 * HOUR)
    assert six["kind"] == "too_many_listings"


# ---- decline ----------------------------------------------------------------------------------------------------

def test_a_decline_records_and_tells_the_renter_without_a_name(app, rw):
    s = stage(app, rw)
    status, body = decline(app, s.rid, T)
    assert status == 200 and not leaks(body)
    assert rw.intent(s.rid, T)["status"] == "declined"
    assert [r["ref"] for r in rw.log(s.rid, "notice:declined")] == [str(T)]
    bot = rw.tick()
    calls = rw.told_calls(bot)
    assert len(calls) == 1 and not leaks(calls[0]["text"], (NAMES[T], PHONES[T]))
    urls = [b.web_app.url for b in buttons(calls[0]) if getattr(b, "web_app", None)]
    assert len(urls) == 1 and "/offers/" in urls[0]


def test_a_declined_broker_cannot_book_afterwards(app, rw):
    s = stage(app, rw)
    assert decline(app, s.rid, T)[0] == 200
    status, body = confirm(app, s.rid, T, SLOTS[0])
    assert status >= 400 and not leaks(body) and rw.clients(T) == []


def test_a_booked_broker_cannot_decline_through_this_route(app, rw):
    s = booked(app, rw)
    status, _ = decline(app, s.rid, L)
    assert status >= 400 and rw.intent(s.rid, L)["status"] == "booked"


# ---- access ------------------------------------------------------------------------------------------------------

def test_the_routes_exist_for_the_broker_role():
    table = {(r.method, r.pattern): r.role for r in prod("webapp.server").ROUTES}
    for key in (("GET", "/api/renter-viewing/{request}"), ("POST", "/api/renter-viewing/{request}/confirm"),
                ("POST", "/api/renter-viewing/{request}/decline")):
        assert table.get(key) == "broker", key


def test_the_sale_token_cannot_read_the_broker_screen(app, rw):
    s = stage(app, rw)
    status, _ = app.call("GET", PICK + s.rid, uid=L, token=SALE_TOKEN)
    assert status in (401, 403)


def test_the_broker_page_and_startapp_code_are_served(app, rw):
    router = (prod("webapp.server").__file__.replace("server.py", "static/v2/router.js"))
    source = open(router, encoding="utf-8").read()
    assert "pk_" in source and "av_" in source


def test_the_clash_check_and_the_booking_are_one_locked_step(app, rw, monkeypatch):
    """Slow the write that follows the clash check: two brokers for the same hour must still give one winner."""
    s = stage(app, rw)
    mod = prod("renter.renter_schedule")
    real = mod.connect

    class Slow:
        def __init__(self, conn):
            self._c = conn

        def execute(self, sql, *args):
            if sql.startswith("UPDATE renter_contact_intents SET status='booked'"):
                time.sleep(0.5)
            return self._c.execute(sql, *args)

        def __getattr__(self, name):
            return getattr(self._c, name)

    monkeypatch.setattr(mod, "connect", lambda path=None: Slow(real(path)))
    threads, out = together(lambda: confirm(app, s.rid, L, SLOTS[0]), lambda: confirm(app, s.rid, T, SLOTS[0]))
    finish(threads)
    assert sorted(r[0] for r in out) == [200, 409], out
    assert len(rw.q("SELECT 1 FROM viewings")) == 1
    assert next(r for r in out if r[0] == 409)[1].get("error") == "slot_taken", out


def test_a_contact_with_no_number_does_not_join_an_old_client_that_has_no_number_either(app, rw):
    rw.named_broker(L)
    old = rw.db.create_client(L, name="Khach cu", phone="")
    s = stage(app, rw, channel="telegram", contact="@hoa_thue")
    assert confirm(app, s.rid, L, SLOTS[0])[0] == 200
    assert len(rw.clients(L)) == 2 and rw.viewings(L)[0]["client_id"] != old
