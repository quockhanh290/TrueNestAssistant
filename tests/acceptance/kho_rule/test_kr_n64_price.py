"""Decisions 55, 58, 64, 67: the price a broker takes a renter at. Spec 2.M, 4.5.

Taken = min(the price asked, his lowest in the card when asked, his lowest in the card now).
Every listing of his removed, an old screen, invited again: test_kr_n64_gone.py (round 3D).
"""
import sqlite3
import threading

import pytest

from khorule_min_harness import (  # noqa: F401
    ABOVE, ALPHA, BETWEEN, L, LOWER, M, OWN, OWN_BETA, QUOTE, QUOTE_BETA, RAISES, RENTER_TG, SLOTS, T, THIRD,
    agreements, alone, app, ask_all, asked, bridged, cancelled_by_renter, confirm_at, dearer, decline, homes,
    no_ops_send, post_times, prod, put, refused, remove, reprice, resave, row, rw, sql, taken_at, together, twins,
    twins_under, two_homes, under, view,
)
from khorule_ask_harness import OTHER_TG
from khorule_renter_harness import label

FAKE_PHONE = "0900000000"                                    # plainly made up, unlike every phone of the harness
raised = pytest.mark.parametrize("to_price", list(RAISES.values()), ids=list(RAISES))
card = pytest.mark.parametrize("build", [twins, bridged], ids=["two_photos", "through_another_broker"])


def booked_at(app, rw, s, agreed, amount):
    status, body = confirm_at(app, s.rid, T, s.slots[0], agreed)
    assert status == 200, (status, body)
    assert list(agreements(rw, s.rid, T).values()) == [amount]


def test_n55_who_is_under_the_price_asked_takes_the_renter_at_his_own(app, rw):
    s = asked(app, rw)
    home = row(app, s.rid)
    assert (home["listing_id"], home["price_vnd"]) == (s.cheap, OWN)
    booked_at(app, rw, s, taken_at(app, s.rid, OWN), OWN)


@pytest.mark.parametrize("agreed", [None, {}, "asked", "more", "less", "zero", "word"])
def test_n55_another_price_or_no_agreement_is_refused(app, rw, agreed):
    s = asked(app, rw)
    [lid] = taken_at(app, s.rid, OWN)
    other = {"asked": QUOTE, "more": OWN + 1, "less": OWN - 1, "zero": 0, "word": "năm"}
    sent = {lid: other[agreed]} if isinstance(agreed, str) else agreed
    status, body = refused(app, rw, s.rid, T, s.slots[0], sent)
    if agreed != "word":
        assert (status, body.get("error")) == (409, "price_agreement"), body


@raised
def test_n64_a_raise_before_the_page_opens_changes_nothing(app, rw, to_price):
    s = asked(app, rw)
    reprice(rw, s.cheap, to_price)
    assert row(app, s.rid)["price_vnd"] == to_price, "his listing says what it says"
    booked_at(app, rw, s, taken_at(app, s.rid, OWN), OWN)


@raised
def test_n64_a_raise_after_the_page_opened_is_no_refusal(app, rw, to_price):
    s = asked(app, rw)
    agreed = taken_at(app, s.rid, OWN)
    reprice(rw, s.cheap, to_price)
    booked_at(app, rw, s, agreed, OWN)


@raised
def test_n64_after_a_raise_the_new_price_is_not_an_agreement(app, rw, to_price):
    s = asked(app, rw)
    [lid] = taken_at(app, s.rid, OWN)
    reprice(rw, s.cheap, to_price)
    status, body = refused(app, rw, s.rid, T, s.slots[0], {lid: to_price})
    assert (status, body.get("error")) == (409, "price_agreement"), body


def test_n64_a_lower_price_before_the_page_opens_is_the_price(app, rw):
    s = asked(app, rw)
    reprice(rw, s.cheap, LOWER)
    booked_at(app, rw, s, taken_at(app, s.rid, LOWER), LOWER)


def test_n64_lowered_after_the_page_opened_the_page_loads_again(app, rw):
    s = asked(app, rw)
    stale = taken_at(app, s.rid, OWN)
    reprice(rw, s.cheap, LOWER)
    status, body = refused(app, rw, s.rid, T, s.slots[0], stale)
    assert (status, body.get("error")) == (409, "price_agreement"), body
    assert agreements(rw, s.rid, T) == {}
    booked_at(app, rw, s, taken_at(app, s.rid, LOWER), LOWER)


@pytest.mark.parametrize("build,first", [(alone, None), (dearer, QUOTE)], ids=["one_listing_alone", "was_dearer"])
def test_n64_who_was_at_or_over_the_price_asked_and_lowers_takes_the_lower(app, rw, build, first):
    s = asked(app, rw, build)
    home = row(app, s.rid)
    assert home.get("agree_price_vnd") == first, home
    stale = {home["listing_id"]: first} if first else None
    reprice(rw, s.cheap, OWN)
    status, body = refused(app, rw, s.rid, T, s.slots[0], stale)
    assert (status, body.get("error")) == (409, "price_agreement"), body
    booked_at(app, rw, s, taken_at(app, s.rid, OWN), OWN)


def test_n64_one_listing_alone_is_locked_too(app, rw):
    s = asked(app, rw, alone)
    assert row(app, s.rid).get("agree_price_vnd") is None
    reprice(rw, s.cheap, ABOVE)
    booked_at(app, rw, s, taken_at(app, s.rid, QUOTE), QUOTE)


# ---- 58 + 64 + 67: several listings of one broker in one card


@card
def test_n58_two_listings_are_one_invitation_at_the_lowest(app, rw, build):
    s = asked(app, rw, build)
    booked_line = taken_at(app, s.rid, OWN)
    assert len([i for i in rw.q("SELECT broker_id FROM renter_contact_intents WHERE request_id=?", s.rid)
                if i["broker_id"] == T]) == 1
    assert len(rw.asks(T)) == 1, "one invitation"
    body = view(app, s.rid, T)[1]
    assert body["title"] == prod("renter.renter_text").pick_title_text(1, "vi"), "the page counts one home"
    booked_at(app, rw, s, booked_line, OWN)


@card
def test_n58_removing_the_cheap_listing_does_not_raise_the_price(app, rw, build):
    s = asked(app, rw, build)
    taken_at(app, s.rid, OWN)
    remove(rw, s.cheap)
    booked_at(app, rw, s, taken_at(app, s.rid, OWN), OWN)


@card
def test_n58_raising_the_cheap_listing_does_not_raise_the_price(app, rw, build):
    s = asked(app, rw, build)
    agreed = taken_at(app, s.rid, OWN)
    reprice(rw, s.cheap, ABOVE)
    taken_at(app, s.rid, OWN)
    booked_at(app, rw, s, agreed, OWN)


@card
@pytest.mark.parametrize("which", ["cheap", "dear"])
def test_n58_lowering_either_listing_lowers_the_price(app, rw, build, which):
    s = asked(app, rw, build)
    stale = taken_at(app, s.rid, OWN)
    reprice(rw, getattr(s, which), LOWER)
    status, body = refused(app, rw, s.rid, T, s.slots[0], stale)
    assert (status, body.get("error")) == (409, "price_agreement"), body
    booked_at(app, rw, s, taken_at(app, s.rid, LOWER), LOWER)


def test_n64_a_new_cheaper_listing_in_the_card_is_his_lowest_now(app, rw):
    s = asked(app, rw, twins)
    stale = taken_at(app, s.rid, OWN)
    put(rw, T, LOWER, ["w-1", "w-2"])
    status, body = refused(app, rw, s.rid, T, s.slots[0], stale)
    assert (status, body.get("error")) == (409, "price_agreement"), body
    booked_at(app, rw, s, taken_at(app, s.rid, LOWER), LOWER)


def test_n64_his_other_home_is_not_his_lowest_in_this_card(app, rw):
    s = asked(app, rw)
    put(rw, T, LOWER)
    booked_at(app, rw, s, taken_at(app, s.rid, OWN), OWN)


@card
@pytest.mark.parametrize("which", ["cheap", "dear"])
def test_n67_who_reported_his_own_duplicate_rented_cannot_take_the_time(app, rw, build, which):
    s = asked(app, rw, build)
    agreed = taken_at(app, s.rid, OWN)
    remove(rw, getattr(s, which), "rented")
    refused(app, rw, s.rid, T, s.slots[0], agreed)
    assert agreements(rw, s.rid, T) == {}


def test_n67_his_report_does_not_stop_another_broker(app, rw):
    s = asked(app, rw, twins_under)
    agreed = taken_at(app, s.rid, OWN)
    remove(rw, s.cheap, "rented")
    refused(app, rw, s.rid, T, s.slots[0], agreed)
    assert confirm_at(app, s.rid, L, s.slots[1])[0] == 200


# ---- several homes, what is written, once


def lines(app, rid):
    found = homes(app, rid, T)
    assert len(found) == 2 and all(h.get("listing_id") for h in found), found
    return {h["listing_id"]: h.get("agree_price_vnd") for h in found}


def test_n64_each_home_has_its_own_minimum(app, rw):
    s = asked(app, rw, two_homes)
    assert lines(app, s.rid) == {s.cheap: OWN, s.dear: OWN_BETA}
    reprice(rw, s.cheap, ABOVE)
    reprice(rw, s.dear, LOWER)
    agreed = lines(app, s.rid)
    assert agreed == {s.cheap: OWN, s.dear: LOWER}
    assert confirm_at(app, s.rid, T, s.slots[0], agreed)[0] == 200
    assert agreements(rw, s.rid, T) == agreed


@pytest.mark.parametrize("which", ["cheap", "dear"])
def test_n64_a_home_not_taken_gets_no_price(app, rw, which):
    s = asked(app, rw, two_homes)
    lid = getattr(s, which)
    due = lines(app, s.rid)[lid]
    assert confirm_at(app, s.rid, T, s.slots[0], {lid: due}, [lid])[0] == 200
    assert agreements(rw, s.rid, T) == {lid: due}


def test_n64_a_lower_price_in_one_home_refuses_the_whole_answer(app, rw):
    s = asked(app, rw, two_homes)
    stale = lines(app, s.rid)
    reprice(rw, s.dear, LOWER)
    status, body = refused(app, rw, s.rid, T, s.slots[0], stale)
    assert (status, body.get("error")) == (409, "price_agreement"), body
    assert agreements(rw, s.rid, T) == {}


def test_n64_declining_writes_no_price(app, rw):
    s = asked(app, rw)
    taken_at(app, s.rid, OWN)
    assert decline(app, s.rid, T)[0] == 200
    assert agreements(rw, s.rid, T) == {}


def locked(rw, rid):
    rw.table("renter_ask_prices")
    found = rw.q("SELECT broker_id, listing_id, quoted_price_vnd, own_price_vnd FROM renter_ask_prices"
                 " WHERE request_id=?", rid)
    return sorted((r["broker_id"], r["listing_id"], r["quoted_price_vnd"], r["own_price_vnd"]) for r in found)


def test_n64_both_prices_are_written_when_the_renter_asks(app, rw):
    s = asked(app, rw)
    assert locked(rw, s.rid) == sorted([(L, s.dear, QUOTE, QUOTE), (T, s.cheap, QUOTE, OWN)])


@card
def test_n64_the_lowest_of_his_listings_is_what_is_locked(app, rw, build):
    s = asked(app, rw, build)
    mine = [r for r in locked(rw, s.rid) if r[0] == T]
    assert mine and {r[2:] for r in mine} == {(QUOTE, OWN)}, mine


@pytest.mark.parametrize("again", ["ask", "resave", "times", "other_times", "label_same", "label_different"])
def test_n64_both_prices_are_written_once(app, rw, again):
    s = asked(app, rw)
    before = [r for r in locked(rw, s.rid) if r[0] == T]
    assert [r[2:] for r in before] == [(QUOTE, OWN)]
    reprice(rw, s.cheap, BETWEEN)
    reprice(rw, s.dear, QUOTE + 500_000)
    if again == "ask":
        ask_all(app, s.rid)
    elif again == "resave":
        resave(app, s.rid)
    elif again in ("times", "other_times"):
        times = SLOTS if again == "times" else SLOTS[1:]
        assert post_times(app, s.rid, slots=times)[0] == 200
    else:
        label(rw, s.dear, s.cheap, again.split("_")[1])
    assert [r for r in locked(rw, s.rid) if r[0] == T] == before
    taken_at(app, s.rid, OWN)


def test_n55_taking_lower_does_not_change_the_price_asked(app, rw):
    s = asked(app, rw)
    before = locked(rw, s.rid)
    booked_at(app, rw, s, taken_at(app, s.rid, OWN), OWN)
    assert locked(rw, s.rid) == before
    assert QUOTE in {r[2] for r in before}


def test_n64_the_next_renter_gets_the_price_of_now(app, rw):
    s = asked(app, rw)
    reprice(rw, s.cheap, BETWEEN)
    other = rw.request(tg=OTHER_TG)
    ask_all(app, other, uid=OTHER_TG)
    assert post_times(app, other, contact=FAKE_PHONE, uid=OTHER_TG)[0] == 200
    taken_at(app, s.rid, OWN)
    taken_at(app, other, BETWEEN)


def test_n64_invited_again_after_the_renter_cancelled_the_lock_stays(app, rw):
    s = asked(app, rw)
    booked_at(app, rw, s, taken_at(app, s.rid, OWN), OWN)
    cancelled_by_renter(app, rw, s.rid)
    reprice(rw, s.cheap, BETWEEN)
    assert post_times(app, s.rid)[0] == 200
    taken_at(app, s.rid, OWN)


def test_n64_lowered_then_raised_again_is_the_locked_price(app, rw):
    """Locked 5, lowered 4, raised 6: he takes 5. No history of prices is kept."""
    s = asked(app, rw)
    reprice(rw, s.cheap, LOWER)
    taken_at(app, s.rid, LOWER)
    reprice(rw, s.cheap, ABOVE)
    booked_at(app, rw, s, taken_at(app, s.rid, OWN), OWN)


# ---- one function, computed inside the transaction of the confirm


def test_n64_the_shared_function_decides_like_the_route(app, rw):
    s = asked(app, rw)
    stale = taken_at(app, s.rid, OWN)
    reprice(rw, s.cheap, LOWER)
    now = taken_at(app, s.rid, LOWER)
    before = rw.snapshot(s.rid)
    rw.bind()
    confirm = prod("renter.renter_schedule").confirm
    for sent in (None, stale):
        body, status = confirm(T, s.rid, s.slots[0], agreed_prices=sent)
        assert (status, body.get("error")) == (409, "price_agreement"), body
    assert rw.snapshot(s.rid) == before
    assert confirm(T, s.rid, s.slots[0], agreed_prices=now)[1] == 200
    assert agreements(rw, s.rid, T) == now


def test_n64_the_price_is_computed_inside_the_transaction(app, rw):
    """Another write lowers the price while the confirm waits for the lock: the confirm sees the new price."""
    s = asked(app, rw)
    agreed = taken_at(app, s.rid, OWN)
    out = []
    writer = sqlite3.connect(rw.path, isolation_level=None)
    tap = threading.Thread(target=lambda: out.append(confirm_at(app, s.rid, T, s.slots[0], agreed)))
    try:
        writer.execute("BEGIN IMMEDIATE")
        writer.execute("UPDATE tg_listings SET parsed=json_set(parsed, '$.price_vnd', ?) WHERE id=?", (LOWER, s.cheap))
        tap.start()
        tap.join(0.5)
        assert tap.is_alive(), "fixture: the confirm waits for the lock"
        writer.execute("COMMIT")
    finally:
        writer.close()
        tap.join(15)
    status, body = out[0]
    assert (status, body.get("error")) == (409, "price_agreement"), body
    assert agreements(rw, s.rid, T) == {}


@pytest.mark.parametrize("taps", ["same", "stale_and_new"])
def test_n64_two_taps_at_once_write_one_price(app, rw, taps):
    s = asked(app, rw)
    first = second = taken_at(app, s.rid, OWN)
    amount = OWN
    if taps == "stale_and_new":
        reprice(rw, s.cheap, LOWER)
        second, amount = taken_at(app, s.rid, LOWER), LOWER
    threads, answers = together(lambda: confirm_at(app, s.rid, T, s.slots[0], first),
                                lambda: confirm_at(app, s.rid, T, s.slots[1], second))
    for thread in threads:
        thread.join(30)
    assert sorted(a[0] for a in answers) == [200, 409], answers
    assert list(agreements(rw, s.rid, T).values()) == [amount]
