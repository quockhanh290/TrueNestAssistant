"""Decisions 14 + 18: every broker of the home is asked; one who asks more than the main price takes this renter only at that price.

Spec 2.M, 4.5. No wording is pinned: only who is asked, the number, what is written and what is refused.
"""
import json

import pytest

from khorule_ask_harness import (  # noqa: F401
    INCOMPLETE, L, M, OFFERS, OTHER_TG, RENTER_TG, SLOTS, T, THIRD, agreements, app, ask_all, confirm_at, decline,
    homes, named, no_ops_send, of_other_broker, pair, post_times, prod, put, refused, resave, rw, scheduled, sql,
    together, view, walk_dicts,
)
from khorule_renter_harness import kho, responses

AT = 11 * M


# ---- decision 14: who is asked

@pytest.mark.parametrize("save", [False, True], ids=["ask_then_times", "ask_then_offers_save"])
def test_n_every_broker_of_the_home_is_asked(app, rw, save):
    s = scheduled(app, rw, save=save)
    assert sorted(r["broker_id"] for r in rw.asks()) == sorted([L, T])
    assert {r["broker_id"] for r in rw.shortlist(s.rid)} == {L, T}
    for uid in (L, T):
        assert rw.intent(s.rid, uid)["status"] == "pending", uid


def test_n_saving_again_after_the_times_does_not_cancel_the_dearer_broker(app, rw):
    s = scheduled(app, rw)
    resave(app, s.rid)
    assert rw.intent(s.rid, L)["status"] == "pending"


def test_n_dropping_the_home_drops_every_broker_of_it(app, rw):
    """Guard for the fix above: keeping the hidden copy must not survive the renter unticking the home."""
    named(rw)
    pair(rw)
    rid = rw.request()
    ask_all(app, rid)
    assert rw.shortlist(rid)
    assert app.call("POST", OFFERS + rid + "/shortlist", uid=RENTER_TG, body={"keys": []})[0] == 200
    assert rw.shortlist(rid) == []


@pytest.mark.parametrize("case", ["over_budget", "fails_the_filter", "incomplete"])
def test_n_a_dearer_copy_that_does_not_match_by_itself_is_asked(app, rw, case):
    low, high, over = 11 * M, 12 * M, None
    if case == "over_budget":
        low, high = 14 * M, 16 * M                           # the budget is 15M, the gap 12.5%
    elif case == "fails_the_filter":
        over = {"district": "Sơn Trà", "ward": None}                      # another area than the renter's (74: not empty rooms)
    else:
        over = INCOMPLETE
    s = scheduled(app, rw, low=low, high=high, high_over=over)
    if case == "fails_the_filter":
        from khorule_renter_harness import one_home_that_fails_the_filter
        one_home_that_fails_the_filter(rw, s.rid, s.cheap, s.dear)
    assert responses(rw, rw.mr_of(s.rid)).get(L) == [s.dear]
    assert sorted(r["broker_id"] for r in rw.asks()) == sorted([L, T])


# ---- what the broker's screen gets

def test_n_the_dearer_broker_sees_his_price_and_the_price_to_agree(app, rw):
    s = scheduled(app, rw)
    [home] = homes(app, s.rid, L)
    assert (home["price_vnd"], home.get("agree_price_vnd"), home.get("listing_id")) == (12 * M, AT, s.dear)


def test_n_the_lowest_broker_is_asked_for_no_agreement(app, rw):
    s = scheduled(app, rw)
    [home] = homes(app, s.rid, T)
    assert home["price_vnd"] == AT and home.get("agree_price_vnd") is None


def test_n_three_brokers_agree_to_the_lowest_one(app, rw):
    def build(rw):
        dear = put(rw, L, 12 * M, ["t-1", "t-2"])
        cheap = put(rw, T, AT, ["t-1", "t-2", "t-3", "t-4"])
        put(rw, THIRD, int(11.5 * M), ["t-3", "t-4"])
        return dear, cheap
    s = scheduled(app, rw, build=build)
    assert [h.get("agree_price_vnd") for h in homes(app, s.rid, L)] == [AT]
    assert [h.get("agree_price_vnd") for h in homes(app, s.rid, THIRD)] == [AT]
    refused(app, rw, s.rid, THIRD, s.slots[0])


def test_n_the_screen_never_tells_who_asks_less(app, rw):
    s = scheduled(app, rw)
    status, body = view(app, s.rid, L)
    assert status == 200 and [h.get("agree_price_vnd") for h in body["homes"]] == [AT]
    raw = json.dumps(body, ensure_ascii=False)
    for secret in of_other_broker(T, s.cheap):
        assert secret not in raw, secret


# ---- no door opens the contact without the agreement

BAD = {"own_price": 12 * M, "lower": 10 * M, "higher": int(11.5 * M), "never_seen": 9 * M, "text": "11000000",
       "bool": True, "list": [AT], "null": None}


@pytest.mark.parametrize("how", ["no_field", "empty", "wrong_listing", *BAD])
def test_n_no_confirm_without_the_exact_agreement(app, rw, how):
    s = scheduled(app, rw)
    if how == "no_field":
        agreed = None
    elif how == "empty":
        agreed = {}
    elif how == "wrong_listing":
        agreed = {s.cheap: AT}
    else:
        agreed = {s.dear: BAD[how]}
    refused(app, rw, s.rid, L, s.slots[0], agreed)


@pytest.mark.parametrize("body", [True, AT, "yes", ["x"]], ids=["true", "number", "text", "list"])
def test_n_an_agreement_of_the_wrong_shape_is_refused_not_a_crash(app, rw, body):
    s = scheduled(app, rw)
    refused(app, rw, s.rid, L, s.slots[0], body)


def test_n_the_missing_agreement_has_its_own_error(app, rw):
    s = scheduled(app, rw)
    status, body = refused(app, rw, s.rid, L, s.slots[0])
    assert status == 409 and body["error"] == "price_agreement"


def test_n_the_rule_is_in_the_shared_function_not_in_the_route(app, rw):
    s = scheduled(app, rw)
    rw.bind()
    before = rw.snapshot(s.rid)
    got = prod("renter.renter_schedule").confirm(L, s.rid, s.slots[0], path=rw.path)
    assert got is not None
    assert rw.snapshot(s.rid) == before, got


def test_n_offering_the_home_himself_after_the_ask_is_no_way_round(app, rw):
    s = scheduled(app, rw)
    rw.offer(L, rw.mr_of(s.rid), [s.dear])
    refused(app, rw, s.rid, L, s.slots[0])


def test_n_sending_the_times_again_is_no_way_round(app, rw):
    s = scheduled(app, rw)
    assert post_times(app, s.rid)[0] == 200
    refused(app, rw, s.rid, L, s.slots[0])


def test_n_saving_the_offers_is_no_way_round(app, rw):
    s = scheduled(app, rw, save=True)
    refused(app, rw, s.rid, L, s.slots[0])


def test_n_the_match_consent_never_opens_the_contact(app, rw):
    """Guard: the brokers' "connect" needs both sides and the virtual owner of a renter request never presses."""
    s = scheduled(app, rw)
    rw.bind()
    row, opened = prod("db.match").set_match_consent(rw.mr_of(s.rid), L, responder_consent=True, path=rw.path)
    assert row and not opened
    assert rw.intent(s.rid, L)["contact_released_at"] is None


def test_n_the_other_broker_confirming_does_not_agree_for_him(app, rw):
    s = scheduled(app, rw)
    assert confirm_at(app, s.rid, T, s.slots[0])[0] == 200
    assert rw.intent(s.rid, L)["contact_released_at"] is None
    refused(app, rw, s.rid, L, s.slots[2])


def test_n_the_low_broker_declining_does_not_agree_for_the_others(app, rw):
    s = scheduled(app, rw)
    assert decline(app, s.rid, T)[0] == 200
    assert rw.intent(s.rid, T)["contact_released_at"] is None
    refused(app, rw, s.rid, L, s.slots[0])
    assert confirm_at(app, s.rid, L, s.slots[0], {s.dear: AT})[0] == 200
    assert agreements(rw, s.rid, L) == {s.dear: AT}


def test_n_declining_gives_no_renter_and_no_contact(app, rw):
    s = scheduled(app, rw)
    assert decline(app, s.rid, L)[0] == 200
    got = rw.intent(s.rid, L)
    assert (got["status"], got["contact_released_at"]) == ("declined", None)
    assert rw.clients(L) == [] and rw.viewings(L) == []
    refused(app, rw, s.rid, L, s.slots[0], {s.dear: AT})
    assert confirm_at(app, s.rid, T, s.slots[0])[0] == 200
    assert agreements(rw, s.rid, L) == {}


# ---- decision 18: agreeing

def test_n_agreeing_takes_the_renter_and_stores_the_price(app, rw):
    s = scheduled(app, rw)
    status, body = confirm_at(app, s.rid, L, s.slots[0], {s.dear: AT})
    assert status == 200 and body["ok"], body
    assert agreements(rw, s.rid, L) == {s.dear: AT}
    assert rw.intent(s.rid, L)["contact_released_at"]
    assert len(rw.viewings(L)) == len(rw.clients(L)) == 1
    assert rw.intent(s.rid, T)["contact_released_at"] is None


def test_n_agreeing_does_not_change_his_listing_or_the_kho(app, rw):
    s = scheduled(app, rw)

    def stored():
        return rw.q("SELECT parsed, updated_at, confirmed_at FROM tg_listings WHERE id=?", s.dear)

    def shelf():
        return [(e["id"], e["price_vnd"], e.get("other_prices")) for e in kho(rw)]

    before, cards = stored(), shelf()
    assert before and cards
    assert confirm_at(app, s.rid, L, s.slots[0], {s.dear: AT})[0] == 200
    assert agreements(rw, s.rid, L) == {s.dear: AT}
    assert stored() == before
    assert shelf() == cards


def test_n_the_agreement_is_for_this_renter_only(app, rw):
    s = scheduled(app, rw)
    assert confirm_at(app, s.rid, L, s.slots[0], {s.dear: AT})[0] == 200
    other = rw.request(tg=OTHER_TG)
    ask_all(app, other, uid=OTHER_TG)
    status, body = post_times(app, other, contact="0900000000", uid=OTHER_TG)
    assert status == 200, body
    assert [h.get("agree_price_vnd") for h in homes(app, other, L)] == [AT]
    refused(app, rw, other, L, s.slots[2])
    assert agreements(rw, other, L) == {}


def test_n_a_taken_hour_writes_no_agreement(app, rw):
    s = scheduled(app, rw)
    assert confirm_at(app, s.rid, T, s.slots[0])[0] == 200
    before = rw.snapshot(s.rid)
    status, body = confirm_at(app, s.rid, L, s.slots[0], {s.dear: AT})
    assert status == 409 and rw.snapshot(s.rid) == before, body
    assert agreements(rw, s.rid, L) == {}


def test_n_a_second_tap_changes_nothing(app, rw):
    s = scheduled(app, rw)
    assert confirm_at(app, s.rid, L, s.slots[0], {s.dear: AT})[0] == 200
    after, kept = rw.snapshot(s.rid), agreements(rw, s.rid, L)
    confirm_at(app, s.rid, L, s.slots[0], {s.dear: AT})
    assert rw.snapshot(s.rid) == after
    assert agreements(rw, s.rid, L) == kept == {s.dear: AT}


def test_n_two_taps_at_once_book_once(app, rw):
    s = scheduled(app, rw)

    def tap():
        return confirm_at(app, s.rid, L, s.slots[0], {s.dear: AT})

    threads, out = together(tap, tap)
    for thread in threads:
        thread.join(20)
    assert all(out), "both taps answered"
    assert sorted(status for status, _ in out) == [200, 409]
    assert len(rw.viewings(L)) == len(rw.clients(L)) == 1
    assert agreements(rw, s.rid, L) == {s.dear: AT}


@pytest.mark.parametrize("change", ["lower", "rise", "rented", "deleted"])
def test_n_the_low_price_moves_between_the_question_and_the_tap(app, rw, change):
    """Decision 22: the price the renter saw stays (all cases: test_kr_n_quote.py)."""
    s = scheduled(app, rw)
    [home] = homes(app, s.rid, L)
    seen = home.get("agree_price_vnd")
    assert seen == AT
    if change in ("lower", "rise"):
        new = int((10.5 if change == "lower" else 11.5) * M)
        sql(rw, "UPDATE tg_listings SET parsed=json_set(parsed, '$.price_vnd', ?) WHERE id=?", (new, s.cheap))
    else:
        sql(rw, "UPDATE tg_listings SET status=? WHERE id=?", (change, s.cheap))
    status, body = confirm_at(app, s.rid, L, s.slots[0], {s.dear: seen})
    assert status == 200, body
    assert agreements(rw, s.rid, L) == {s.dear: seen}


@pytest.mark.parametrize("new", [10.5, 11.5], ids=["lower", "rise"])
def test_n_a_moved_price_still_needs_an_agreement(app, rw, new):
    s = scheduled(app, rw)
    sql(rw, "UPDATE tg_listings SET parsed=json_set(parsed, '$.price_vnd', ?) WHERE id=?", (int(new * M), s.cheap))
    refused(app, rw, s.rid, L, s.slots[0])


# ---- what must not change

def test_n_unchanged_equal_prices_need_no_agreement(app, rw):
    s = scheduled(app, rw, low=12 * M, high=12 * M)
    for uid in (L, T):
        assert homes(app, s.rid, uid)[0].get("agree_price_vnd") is None, uid
    assert confirm_at(app, s.rid, L, s.slots[0])[0] == 200
    # Khanh 23/11 CB3 cách (a): once L booked this home, T's invitation for the same home is closed, so T gets 409
    # (spec .coord/kho-a1/cb3-close-spec.md). Before that rule both brokers could book the same home.
    assert confirm_at(app, s.rid, T, s.slots[2])[0] == 409


def test_n_unchanged_a_home_of_one_broker(app, rw):
    s = scheduled(app, rw, build=lambda rw: (put(rw, L, 12 * M), None))
    assert homes(app, s.rid, L)[0].get("agree_price_vnd") is None
    assert confirm_at(app, s.rid, L, s.slots[0])[0] == 200


def test_n_unchanged_a_broker_who_proposed_by_himself(app, rw):
    named(rw)
    dear, _cheap = pair(rw)
    rid = rw.request()
    rw.offer(L, rw.mr_of(rid), [dear])                       # nobody asked for the kho home, T is not proposed
    status, body = app.call("GET", OFFERS + rid, uid=RENTER_TG)
    assert status == 200
    keys = list({d["key"] for d in walk_dicts(body) if "key" in d and "price_vnd" in d})
    assert keys, "fixture: the proposal is on the offers screen"
    assert app.call("POST", OFFERS + rid + "/shortlist", uid=RENTER_TG, body={"keys": keys})[0] == 200
    assert post_times(app, rid)[0] == 200
    assert homes(app, rid, L)[0].get("agree_price_vnd") is None
    assert confirm_at(app, rid, L, SLOTS[0])[0] == 200


# ---- storage

def test_n_the_migration_runs_again_without_losing_an_agreement(app, rw):
    s = scheduled(app, rw)
    assert confirm_at(app, s.rid, L, s.slots[0], {s.dear: AT})[0] == 200
    kept = agreements(rw, s.rid, L)
    prod("db.renter").migrate(rw.path)
    prod("db.renter").migrate(rw.path)
    assert agreements(rw, s.rid, L) == kept == {s.dear: AT}


def test_n_erasing_the_renter_erases_the_asked_prices(app, rw):
    s = scheduled(app, rw)
    rw.table("renter_ask_prices")

    def rows():
        return rw.q("SELECT * FROM renter_ask_prices WHERE request_id=?", s.rid)

    assert rows(), "the ask writes the price the renter was shown"
    rw.bind()
    prod("renter.renter_profile").delete(RENTER_TG, path=rw.path)
    assert rows() == []
