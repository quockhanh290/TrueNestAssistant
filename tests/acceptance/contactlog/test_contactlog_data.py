"""CONTACTLOG C1, C2, C3: when a number is released, and the list the renter reads (spec sections 2, 6)."""
import json
import sqlite3
from contextlib import closing

import pytest

from contactlog_harness import (BROKER_TOKEN, CONTACT, H, L, M, NAMES, OTHER_TG, PHONES, RENTER_TG, SALE_TOKEN, SCHED,
                                T, app, booked, broker_key, cancel_visit, confirm, contacts_ok, decline, get_contacts,
                                page_of, pick_homes, rebook, row_of, rows, rw, sign_init_data, stage, vn_ts)

AT = vn_ts(0, 9, 5)          # the instant the broker confirms in most tests


def released(rw, rid, uid):
    return rw.intent(rid, uid)["contact_released_at"]


# ---- C1 the moment the number is released -----------------------------------------------------------------------

def test_the_intent_table_has_the_release_column(rw):
    rw.renter.migrate(rw.path)
    assert "contact_released_at" in rw.columns("renter_contact_intents")


def test_confirm_stamps_the_release_time_together_with_the_booking(app, rw):
    s = stage(app, rw)
    rw.at(0, 9, 5)
    assert confirm(app, s.rid, L, s.slots[0])[0] == 200
    row = rw.intent(s.rid, L)
    assert row["status"] == "booked"
    assert abs(row["contact_released_at"] - AT) <= 1, "stamped with the clock of the confirm"


def test_a_broker_who_has_not_confirmed_or_said_no_has_no_release_time(app, rw):
    s = stage(app, rw)
    rw.at(0, 9, 5)
    assert confirm(app, s.rid, L, s.slots[0])[0] == 200
    assert released(rw, s.rid, T) is None
    rw.at(0, 9, 10)
    assert decline(app, s.rid, T)[0] == 200
    assert released(rw, s.rid, T) is None, "a broker who said no never gets the number"


def test_a_confirm_that_fails_in_the_transaction_leaves_no_release_time(app, rw, monkeypatch):
    """Same transaction as the booking: when the viewing cannot be made, the confirm rolls back, stamp included."""
    s = stage(app, rw)
    from listings import write_core
    monkeypatch.setattr(write_core, "schedule_viewing", lambda *a, **k: {"ok": False})
    status, _ = confirm(app, s.rid, L, s.slots[0])
    assert status >= 400
    row = rw.intent(s.rid, L)
    assert row["status"] == "pending" and row["contact_released_at"] is None


def test_a_refused_confirm_stamps_nothing(app, rw):
    s = stage(app, rw)
    assert confirm(app, s.rid, L, vn_ts(1, 11, 30))[0] == 400          # not one of her hours
    assert released(rw, s.rid, L) is None


def test_cancel_keeps_the_release_time(app, rw):
    s = booked(app, rw)
    before = released(rw, s.rid, L)
    assert before is not None
    rw.at(0, 12)
    cancel_visit(app, s)
    row = rw.intent(s.rid, L)
    assert row["status"] == "cancelled" and row["contact_released_at"] == before


def test_reopen_and_a_second_confirm_keep_the_first_release_time(app, rw):
    s = stage(app, rw)
    rw.at(0, 9, 5)
    assert confirm(app, s.rid, L, s.slots[0])[0] == 200
    first = released(rw, s.rid, L)
    assert first is not None
    rw.at(0, 12)
    cancel_visit(app, s)
    rw.at(0, 13)
    rebook(app, s)
    mid = rw.intent(s.rid, L)
    assert mid["status"] == "pending" and mid["reopen_count"] == 1 and mid["contact_released_at"] == first
    rw.at(0, 15)
    assert confirm(app, s.rid, L, s.slots[1])[0] == 200
    last = rw.intent(s.rid, L)
    assert last["status"] == "booked" and last["contact_released_at"] == first, "written once, never overwritten"


# ---- C2 the list ------------------------------------------------------------------------------------------------------

def test_only_brokers_who_confirmed_are_listed(app, rw):
    s = booked(app, rw)                                    # L confirmed, T is still pending
    body = contacts_ok(app, s.rid)
    assert [r["broker_name"] for r in rows(body)] == [NAMES[L]]
    assert body["count"] == 1 and body["request"] == s.rid


def test_nobody_confirmed_is_an_empty_list_not_an_error(app, rw):
    s = stage(app, rw)
    body = contacts_ok(app, s.rid)
    assert rows(body) == [] and body["count"] == 0


def test_a_row_carries_name_homes_hour_release_time_channel_and_state(app, rw):
    s = booked(app, rw)
    item = row_of(contacts_ok(app, s.rid), NAMES[L])
    shortlisted = [r for r in rw.shortlist(s.rid) if r["broker_id"] == L]
    assert len(shortlisted) == 2
    assert len(item["homes"]) == 2 and all(h["title"] for h in item["homes"])
    assert item["slot_at"] == s.slot
    assert abs(item["released_at"] - rw.intent(s.rid, L)["contact_released_at"]) < 1
    assert item["channel"] == "phone"
    assert item["state"] == "active" and item["reopen_count"] == 0
    assert item["key"] == broker_key(page_of(app, s.rid), NAMES[L])


def test_the_homes_of_a_row_are_only_that_brokers_shortlisted_homes(app, rw):
    s = stage(app, rw)
    assert confirm(app, s.rid, T, s.slots[0])[0] == 200
    item = row_of(contacts_ok(app, s.rid), NAMES[T])
    assert len(item["homes"]) == len([r for r in rw.shortlist(s.rid) if r["broker_id"] == T]) == 1


def test_a_cancelled_visit_stays_listed_and_says_so(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    cancel_visit(app, s)
    item = row_of(contacts_ok(app, s.rid), NAMES[L])
    assert item["state"] == "cancelled"
    assert item["released_at"] is not None and item["released_at"] == rw.intent(s.rid, L)["contact_released_at"]
    assert item["slot_at"] == s.slot, "the hour that was agreed is still shown (read from the viewing)"


def test_a_reopened_visit_is_one_row_with_the_reopen_count(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    cancel_visit(app, s)
    rw.at(0, 13)
    rebook(app, s)
    body = contacts_ok(app, s.rid)
    assert [r["broker_name"] for r in rows(body)].count(NAMES[L]) == 1
    item = row_of(body, NAMES[L])
    assert item["reopen_count"] == 1 and item["state"] == "pending", "contact kept, waiting for a new hour"
    rw.at(0, 15)
    assert confirm(app, s.rid, L, s.slots[1])[0] == 200
    body = contacts_ok(app, s.rid)
    item = row_of(body, NAMES[L])
    assert item["state"] == "active" and item["reopen_count"] == 1 and item["slot_at"] == s.slots[1]
    assert body["count"] == 1


def test_newest_release_comes_first(app, rw):
    s = stage(app, rw)
    rw.at(0, 9)
    assert confirm(app, s.rid, L, s.slots[0])[0] == 200
    rw.at(0, 11)
    assert confirm(app, s.rid, T, s.slots[2])[0] == 200
    assert [r["broker_name"] for r in rows(contacts_ok(app, s.rid))] == [NAMES[T], NAMES[L]]


def test_an_old_row_with_no_release_time_is_listed_with_null(app, rw):
    """Rows made before CONTACTLOG have a confirmed_contact but no contact_released_at."""
    s = booked(app, rw)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_contact_intents SET contact_released_at=NULL WHERE request_id=? AND broker_id=?",
                     (s.rid, L))
        conn.commit()
    item = row_of(contacts_ok(app, s.rid), NAMES[L])
    assert item["released_at"] is None and item["state"] == "active"


def test_a_row_that_never_got_the_number_is_not_listed(app, rw):
    s = stage(app, rw)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_contact_intents SET contact_released_at=NULL, confirmed_contact=NULL"
                     " WHERE request_id=?", (s.rid,))
        conn.commit()
    assert rows(contacts_ok(app, s.rid)) == []


def test_the_list_gives_no_broker_phone_or_id(app, rw):
    s = booked(app, rw)
    assert confirm(app, s.rid, T, s.slots[2])[0] == 200
    body = contacts_ok(app, s.rid)
    text = json.dumps(body, ensure_ascii=False)
    for secret in list(PHONES.values()) + [str(L), str(T), str(M), str(H)]:
        assert secret not in text, secret
    allowed = {"key", "broker_name", "homes", "slot_at", "released_at", "channel", "state", "reopen_count",
               "held", "liked"}  # VIEWDONE section 4 adds held (bool); RENTERUI5 C2 adds liked (int count)
    assert rows(body), "control: there are rows to scan"
    for item in rows(body):
        assert set(item) <= allowed, set(item) - allowed
        assert type(item.get("liked", 0)) is int and item.get("liked", 0) >= 0, item.get("liked")  # a count, not an id/phone


def test_a_broker_the_renter_never_picked_is_not_in_the_answer(app, rw):
    s = booked(app, rw)
    text = json.dumps(contacts_ok(app, s.rid), ensure_ascii=False)
    assert NAMES[L] in text, "control"
    assert NAMES[M] not in text and NAMES[H] not in text


def test_the_list_is_read_only(app, rw):
    s = booked(app, rw)
    before = rw.snapshot(s.rid)
    contacts_ok(app, s.rid)
    contacts_ok(app, s.rid)
    assert rw.snapshot(s.rid) == before


# ---- C2 who may read it ------------------------------------------------------------------------------------------------

def test_another_renter_cannot_read_the_list(app, rw):
    s = booked(app, rw)
    assert contacts_ok(app, s.rid)["count"] == 1, "control: the owner reads it"
    status, body = get_contacts(app, s.rid, uid=OTHER_TG)
    assert status in (403, 404)
    assert NAMES[L] not in json.dumps(body, ensure_ascii=False)


def test_an_unknown_request_is_not_found(app, rw):
    s = booked(app, rw)
    assert contacts_ok(app, s.rid)["count"] == 1, "control: the route exists"
    assert get_contacts(app, "rr:000000000000")[0] in (403, 404)


def test_a_broker_token_cannot_read_a_renters_list(app, rw):
    s = booked(app, rw)
    assert contacts_ok(app, s.rid)["count"] == 1, "control: the route exists"
    status, _ = get_contacts(app, s.rid, uid=L, token=BROKER_TOKEN)
    assert status in (401, 403, 404)


@pytest.mark.parametrize("how", ["no header", "forged signature", "wrong bot"])
def test_no_valid_session_is_401(app, rw, how):
    s = booked(app, rw)
    assert contacts_ok(app, s.rid)["count"] == 1, "control: the route exists"
    if how == "no header":
        status, _ = get_contacts(app, s.rid, uid=None)
    elif how == "forged signature":
        status, _ = get_contacts(app, s.rid, init=sign_init_data(SALE_TOKEN, RENTER_TG, tamper=True))
    else:
        status, _ = get_contacts(app, s.rid, init=sign_init_data("1:not-the-token", RENTER_TG))
    assert status == 401


# ---- C3 her own number -------------------------------------------------------------------------------------------------

def test_her_own_contact_is_shown_in_full(app, rw):
    s = booked(app, rw)
    body = contacts_ok(app, s.rid)
    assert body["contact"] == CONTACT and body["channel"] == "phone"


def test_her_own_contact_is_null_before_she_sends_hours(app, rw):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L)
    body = contacts_ok(app, rid)
    assert body["contact"] is None and body["count"] == 0


def test_the_schedule_screen_still_masks_the_number(app, rw):
    """Guard (green today): only the new list shows the full number; the schedule answer keeps its mask."""
    s = stage(app, rw)
    status, body = app.call("GET", SCHED + s.rid, uid=RENTER_TG)
    assert status == 200 and body["contact"] != CONTACT and CONTACT not in json.dumps(body, ensure_ascii=False)
