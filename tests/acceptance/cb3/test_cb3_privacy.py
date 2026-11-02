"""CB3 D2, D3: scan every answer a broker can reach before his booking, and everything a renter sees of unbooked brokers."""
import json

import pytest

from cb3_harness import (BROKER_TOKEN, CONTACT, H, L, M, N1, NAMES, ORIGINAL, OTHER_TG, PHONES, PICK, RENTER_NAME,
                         RENTER_TG, SCHED, SLOTS, T, app, booked, confirm, data_only, decline, get_times, leaks, page_of,
                         post_times, rw, stage, together, view, walk_keys)

FORBIDDEN_FIELD = ("phone", "contact", "channel", "renter", "original", "telegram", "username", "broker", "budget_max",
                   "client")


def other_broker(uid):
    """Everything that would point at another broker: names, numbers, ids."""
    return [v for other, name in NAMES.items() if other != uid for v in (name, PHONES[other], str(other))]


def test_the_view_scanned_whole_before_a_booking(app, rw):
    s = stage(app, rw)
    status, body = view(app, s.rid, L)
    assert status == 200 and body["homes"]
    assert leaks(body) == [] and leaks(body, other_broker(L)) == []
    assert "zalo" not in json.dumps(body).lower()


def test_no_field_of_the_view_is_about_a_person(app, rw):
    s = stage(app, rw)
    keys = [k.lower() for k in walk_keys(data_only(view(app, s.rid, L)[1]))]
    assert keys
    bad = [k for k in keys if any(word in k for word in FORBIDDEN_FIELD)]
    assert bad == [], bad


def test_the_view_does_not_count_other_brokers_or_show_their_homes(app, rw):
    s = stage(app, rw, uids=(L, T, M))
    body = view(app, s.rid, T)[1]
    titles = json.dumps(body["homes"], ensure_ascii=False)
    assert "Sơn Thuỷ" in titles and "Monarchy" not in titles, "only Tuan's home"
    assert len(body["homes"]) == 1


def test_a_taken_hour_does_not_say_by_whom(app, rw):
    s = booked(app, rw)
    body = view(app, s.rid, T)[1]
    assert slot_of(body, s.slot) == {"slot_at": s.slot, "state": "taken"}, "nothing but the state"
    assert leaks(body) == [] and leaks(body, other_broker(T)) == []


def slot_of(body, ts):
    from cb3_harness import walk_dicts
    found = [d for d in walk_dicts(body) if d.get("slot_at") == ts]
    assert found
    return found[0]


def test_a_booking_by_a_gives_b_nothing(app, rw):
    s = stage(app, rw)
    assert confirm(app, s.rid, L, SLOTS[0])[0] == 200
    assert rw.clients(T) == [] and rw.viewings(T) == []
    assert rw.intent(s.rid, T)["status"] == "pending"
    assert rw.q("SELECT 1 FROM send_queue WHERE broker_id=? AND kind NOT LIKE 'renter_viewing%' AND kind!='renter_lead'", T) == []


def test_the_loser_of_a_race_answer_is_clean(app, rw):
    s = stage(app, rw)
    assert confirm(app, s.rid, L, SLOTS[0])[0] == 200
    status, body = confirm(app, s.rid, T, SLOTS[0])
    assert status == 409 and body.get("error") == "slot_taken"
    assert leaks(body) == [] and leaks(body, other_broker(T)) == []


def test_every_refusal_of_confirm_is_clean(app, rw):
    s = stage(app, rw)
    answers = [confirm(app, s.rid, L, 123), confirm(app, s.rid, L, None), confirm(app, s.rid, M, SLOTS[0])]
    assert all(status >= 400 for status, _ in answers)
    assert leaks([b for _, b in answers]) == []


@pytest.mark.parametrize("route", ["view", "confirm", "decline"])
def test_no_intent_looks_exactly_like_no_such_request(app, rw, route):
    s = stage(app, rw, uids=(L,))
    call = {"view": lambda r, u: view(app, r, u), "confirm": lambda r, u: confirm(app, r, u, SLOTS[0]),
            "decline": lambda r, u: app.call("POST", PICK + r + "/decline", uid=u, token=BROKER_TOKEN, body={})}[route]
    with_request = call(s.rid, T)                  # Tuan offered but was not picked
    no_request = call("rr:doesnotexist", T)
    assert with_request == no_request and with_request[0] == 404, (with_request, no_request)
    rw.named_broker(N1)
    assert call(s.rid, N1) == no_request, "a stranger broker neither"


def test_a_broker_who_offered_gets_no_lead_detail_change(app, rw):
    s = stage(app, rw)
    leads = "\n".join(str(r["payload"]) for r in rw.queue_rows(s.mr))
    assert leads and leaks(leads, (CONTACT,)) == []


def test_the_ask_row_itself_holds_nothing_of_her(app, rw):
    s = stage(app, rw)
    rows = rw.asks()
    assert len(rows) == 2
    assert leaks([r["payload"] for r in rows]) == []


def test_the_broker_only_gets_the_details_with_the_booking(app, rw):
    s = stage(app, rw)
    assert leaks(view(app, s.rid, L)[1], (RENTER_NAME, CONTACT)) == []
    status, body = confirm(app, s.rid, L, SLOTS[0])
    assert status == 200 and len(leaks(body, (RENTER_NAME, CONTACT))) == 2


def test_after_a_booking_the_second_broker_view_still_has_no_detail(app, rw):
    s = booked(app, rw)
    assert leaks(view(app, s.rid, T)[1]) == []


# ---- what the renter sees ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("uids", [(L, T)], ids=["two brokers"])
def test_the_renter_never_sees_an_unbooked_broker(app, rw, uids):
    s = booked(app, rw, uids=uids)                 # Linh booked, Tuan waiting
    answers = [page_of(app, s.rid), get_times(app, s.rid)[1]]
    secrets = [PHONES[T], PHONES[M], PHONES[H]]
    assert leaks(answers, secrets) == []
    bot = rw.tick()
    assert leaks(" ".join(rw.told(bot)), secrets) == []


def test_before_any_booking_the_renter_sees_no_broker_contact(app, rw):
    s = stage(app, rw)
    answers = [s.body, page_of(app, s.rid), get_times(app, s.rid)[1]]
    assert leaks(answers, tuple(PHONES.values())) == []


def test_the_booked_notice_names_only_the_broker_who_booked(app, rw):
    s = booked(app, rw)
    assert confirm(app, s.rid, T, SLOTS[1])[0] == 200
    rw.at(0, 12)
    sent = rw.told(rw.tick())
    assert len(sent) == 2
    for text in sent:
        who = [u for u in (L, T) if NAMES[u] in text]
        assert len(who) == 1 and PHONES[who[0]] in text
        assert leaks(text, [PHONES[u] for u in (L, T) if u != who[0]]) == []


def test_another_renter_cannot_read_her_hours_or_contact(app, rw):
    s = stage(app, rw)
    status, body = get_times(app, s.rid, uid=OTHER_TG)
    assert status == 404 and leaks(body) == []


def test_the_renter_screen_never_returns_her_full_contact(app, rw):
    s = stage(app, rw)
    assert CONTACT not in json.dumps(page_of(app, s.rid)) and CONTACT not in json.dumps(get_times(app, s.rid)[1])
