"""One home listed by several brokers: after one broker books the renter, the others must not book her too.

Khanh 23/11: đo lỗ CB3 nhiều MG.
Road walked (the real one): the renter asks "Xin xem" from the stock -> sends free times 15:00 and 18:00 the next
day -> every broker of the card gets an invitation -> broker A confirms 15:00 -> broker B tries 18:00.
ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.
"""
import json
import pathlib
import sys

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("kho_rule", "kho", "khoreview", "cb3", "contactlog", "clientbot", "compare", "reqedit", "cb2b"):
    _p = str(_ACC / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from khorule_ask_harness import (  # noqa: E402,F401
    L, M, T, THIRD, app, ask_all, confirm_at, named, no_ops_send, post_times, put, rw,
)
from cb3_harness import vn_ts  # noqa: E402

A, B, C = T, L, THIRD                       # T holds the cheap copy, so he is the first to answer
SLOT_A, SLOT_B = vn_ts(1, 15), vn_ts(1, 18)      # 17:00 is not on the grid (VIEW_HOURS)


def invited(app, rw):
    """One home of three brokers; the renter asked for it and sent 15:00 and 18:00 tomorrow."""
    named(rw)
    put(rw, B, 12 * M, ["pair-1", "pair-2"])
    put(rw, A, 11 * M, ["pair-1", "pair-2"])
    put(rw, C, 12 * M, ["pair-1", "pair-2"])
    rid = rw.request()
    ask_all(app, rid)
    status, body = post_times(app, rid, slots=[SLOT_A, SLOT_B])
    assert status == 200, (status, body)
    states = {r["broker_id"]: r["status"] for r in rw.intents(rid)}
    assert set(states) == {A, B, C} and set(states.values()) == {"pending"}, \
        "fixture: every broker of the card is invited, got %s" % states
    return rid


def first_booked(app, rw):
    rid = invited(app, rw)
    status, body = confirm_at(app, rid, A, SLOT_A)
    assert status == 200, ("fixture: broker A books 15:00", status, body)
    return rid


def states(rw, rid):
    return {r["broker_id"]: r["status"] for r in rw.intents(rid)}


def test_second_broker_cannot_book_the_same_home_after_the_first_booked(app, rw):
    """Khanh 23/11: đo lỗ CB3 nhiều MG. B confirming 18:00 after A booked 15:00 must be refused."""
    rid = first_booked(app, rw)
    status, body = confirm_at(app, rid, B, SLOT_B)
    after = states(rw, rid)
    assert status in (400, 409), (
        "broker B booked the same home for the same renter at 18:00 after A booked 15:00: HTTP %s error=%s; intents %s"
        % (status, (body or {}).get("error"), after))
    assert after[B] != "booked", after


def test_renter_gets_one_booked_message_per_home(app, rw):
    """Khanh 23/11: đo lỗ CB3 nhiều MG. One home, one 'booked' message to the renter."""
    rid = first_booked(app, rw)
    second = confirm_at(app, rid, B, SLOT_B)
    third = confirm_at(app, rid, C, SLOT_B)
    booked = rw.notices(rid, "notice:booked")
    who = [json.loads(r["payload"] or "{}").get("broker_id") for r in booked]
    count = len(booked)
    assert count == 1, (
        "renter has %d notice:booked rows for one home (brokers %s); B got HTTP %s, C got HTTP %s; intents %s"
        % (count, who, second[0], third[0], states(rw, rid)))


def test_other_brokers_are_told_the_home_is_taken(app, rw):
    """Khanh 23/11: đo lỗ CB3 nhiều MG. After A books, B and C are no longer left with an open invitation."""
    rid = invited(app, rw)
    before = {r["id"] for r in rw.q("SELECT id FROM send_queue")}
    status, body = confirm_at(app, rid, A, SLOT_A)
    assert status == 200, ("fixture: broker A books 15:00", status, body)
    rw.deliver()
    new = [r for r in rw.q("SELECT id, broker_id, kind FROM send_queue") if r["id"] not in before]
    told = {uid: [r["kind"] for r in new if r["broker_id"] == uid] for uid in (B, C)}
    after = states(rw, rid)
    still_open = [uid for uid in (B, C) if after[uid] == "pending"]
    assert not still_open, (
        "after A booked, the invitations of B/C stay open: intents %s; new broker-bot rows for B/C %s"
        % ({k: after[k] for k in (B, C)}, told))
