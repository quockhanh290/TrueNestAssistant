"""Decision 64 when his listings are gone, 49 beside it, and an old screen. Spec 2.M.

Removed all, or bedrooms emptied after he was asked (n): he still takes at the locked price.
Only who reported it rented is refused (49).
An old screen (i): same price taken, then taken; another price, then price_agreement, the page loads again.
Invited again (k): the old agreement is not used.
Not pinned: the words of A2b, whether a step is shown when his price is the price asked.
"""
import inspect
import json
import re

import pytest

from khorule_min_harness import (  # noqa: F401
    BOOKED_LOWER, BROKER_TOKEN, L, LOWER, LOWEST, NAMES, OWN, OWN_BETA, PICK, QUOTE, REMINDER, SLOTS, T, agreements,
    alone, app, asked, booked_text,
    bridged, cancelled_by_renter, confirm_at, dearer, homes, no_ops_send, nudged, post_times, remove, reprice, row,
    rw, said, silent, taken_at, texts, to, twins, twins_under, two_homes, under, whole, words,
)
from khorule_ask_harness import RENTER_TG, leaks, named, prod, put, refused, sql

BUILDS = {"under": (under, OWN), "twins": (twins, OWN), "bridged": (bridged, OWN),
          "twins_under": (twins_under, OWN), "dearer": (dearer, QUOTE)}
builds = pytest.mark.parametrize("build,due", list(BUILDS.values()), ids=list(BUILDS))
GONE = pytest.mark.parametrize("how", ["deleted", "bedrooms_emptied"])
DOORS = pytest.mark.parametrize("door", ["pick", "shared_function"])


def his(rw, s):
    found = [r["id"] for r in rw.q("SELECT id, broker_id FROM tg_listings") if r["broker_id"] == T]
    assert found, "fixture"
    return found


def take_away(rw, s, how):
    for lid in his(rw, s):
        if how == "deleted":
            remove(rw, lid)
        else:
            sql(rw, "UPDATE tg_listings SET parsed=json_set(parsed, '$.bedrooms', NULL) WHERE id=?", (lid,))


def press(app, rw, s, door, agreed, chosen=None):
    if door == "pick":
        return confirm_at(app, s.rid, T, s.slots[0], agreed, chosen)
    rw.bind()
    body, status = prod("renter.renter_schedule").confirm(T, s.rid, s.slots[0], agreed_prices=agreed,
                                                          listing_ids=chosen)
    return status, body


@builds
@GONE
@DOORS
def test_n64_gone_he_still_takes_at_the_locked_price(app, rw, build, due, how, door):
    s = asked(app, rw, build)
    take_away(rw, s, how)
    agreed = taken_at(app, s.rid, due)
    status, body = press(app, rw, s, door, agreed)
    assert status == 200, (status, body)
    assert list(agreements(rw, s.rid, T).values()) == [due]


@GONE
def test_n64_gone_one_listing_alone_still_takes(app, rw, how):
    s = asked(app, rw, alone)
    take_away(rw, s, how)
    home = row(app, s.rid)
    due = home.get("agree_price_vnd")
    assert due in (None, QUOTE), home
    assert confirm_at(app, s.rid, T, s.slots[0], {home["listing_id"]: due} if due else None)[0] == 200


def test_n64_gone_one_home_of_two_is_still_in_the_invitation(app, rw):
    s = asked(app, rw, two_homes)
    found = homes(app, s.rid, T)
    assert all(h.get("listing_id") for h in found), "each line names its listing"
    before = {h["listing_id"]: h.get("agree_price_vnd") for h in found}
    assert len(before) == 2 and all(before.values()), before
    remove(rw, s.cheap)
    now = {h["listing_id"]: h.get("agree_price_vnd") for h in homes(app, s.rid, T)}
    assert now == before
    assert confirm_at(app, s.rid, T, s.slots[0], now)[0] == 200


@GONE
def test_n64_gone_the_invitation_and_the_reminder_still_go_out(app, rw, how):
    """65, 62: the same price, the button, and no price asked."""
    s = asked(app, rw)
    take_away(rw, s, how)
    bot = rw.deliver()
    [call] = to(bot.calls)
    assert re.search(words(LOWEST, own=said(OWN)), call["text"]), call["text"]
    # the button is now a web_app link to the pending-viewings page (renter_text.BROKER_VIEWING_TEXT "button")
    assert "/v2/viewings?tab=pending" in str(whole(call)), "the button to take the time"
    silent(whole(call))
    [text] = texts(nudged(rw, bot))
    assert re.fullmatch(words(REMINDER, n=1), text.strip()), text


@GONE
def test_n64_gone_the_renter_is_booked_and_hears_the_lower_price(app, rw, how):
    """57, and the renter's screen of times does not fail."""
    s = asked(app, rw)
    take_away(rw, s, how)
    assert app.call("GET", "/api/renter/schedule/" + s.rid, uid=RENTER_TG)[0] == 200
    assert confirm_at(app, s.rid, T, s.slots[0], taken_at(app, s.rid, OWN))[0] == 200
    text = booked_text(rw)
    parts = BOOKED_LOWER.format(broker=NAMES[T], home="\x00", price=said(OWN), quoted=said(QUOTE)).split("\x00")
    assert re.search("[^\\n]*?".join(re.escape(p) for p in parts), text), text
    assert app.call("GET", "/api/renter/schedule/" + s.rid, uid=RENTER_TG)[0] == 200


@GONE
def test_n64_gone_he_can_still_pass(app, rw, how):
    """CONTROL, green before and after: passing needs no listing."""
    from khorule_ask_harness import decline
    s = asked(app, rw)
    take_away(rw, s, how)
    assert decline(app, s.rid, T)[0] == 200
    assert rw.intent(s.rid, T)["status"] != "pending"


@pytest.mark.parametrize("case", ["bedrooms_emptied_then_rented", "one_deleted_one_rented"])
@DOORS
def test_n49_gone_who_reported_it_rented_is_still_refused(app, rw, case, door):
    s = asked(app, rw, under if case.startswith("bedrooms") else twins)
    agreed = taken_at(app, s.rid, OWN)
    if case.startswith("bedrooms"):
        take_away(rw, s, "bedrooms_emptied")
        remove(rw, s.cheap, "rented")
    else:
        remove(rw, s.cheap)
        remove(rw, s.dear, "rented")
    before = rw.snapshot(s.rid)
    status, body = press(app, rw, s, door, agreed)
    assert status in (400, 409), (status, body)
    assert body.get("error") != "price_agreement", "not a question of price"
    assert rw.snapshot(s.rid) == before


# ---- i: an old screen

@builds
@DOORS
@pytest.mark.parametrize("sends_ids", [False, True], ids=["prices", "prices_and_ids"])
def test_n64_old_screen_the_shown_listing_gone_same_price_is_taken(app, rw, build, due, door, sends_ids):
    s = asked(app, rw, build)
    old = taken_at(app, s.rid, due)
    [shown] = old
    remove(rw, shown)
    status, body = press(app, rw, s, door, old, [shown] if sends_ids else None)
    assert status == 200, (status, body)
    assert list(agreements(rw, s.rid, T).values()) == [due]


@pytest.mark.parametrize("build", [twins, twins_under, bridged], ids=["twins", "twins_under", "bridged"])
@DOORS
def test_n64_old_screen_the_other_listing_lowered_the_page_loads_again(app, rw, build, door):
    s = asked(app, rw, build)
    old = taken_at(app, s.rid, OWN)
    [shown] = old
    rest = [lid for lid in his(rw, s) if lid != shown]
    assert rest, "fixture"
    reprice(rw, rest[0], LOWER)
    remove(rw, shown)
    before = rw.snapshot(s.rid)
    status, body = press(app, rw, s, door, old, [shown])
    assert (status, body.get("error")) == (409, "price_agreement"), body
    assert rw.snapshot(s.rid) == before and agreements(rw, s.rid, T) == {}
    assert confirm_at(app, s.rid, T, s.slots[0], taken_at(app, s.rid, LOWER))[0] == 200


@DOORS
def test_n64_old_screen_the_lowered_listing_gone_is_the_locked_price_again(app, rw, door):
    s = asked(app, rw)
    reprice(rw, s.cheap, LOWER)
    old = taken_at(app, s.rid, LOWER)
    remove(rw, s.cheap)
    before = rw.snapshot(s.rid)
    status, body = press(app, rw, s, door, old)
    assert (status, body.get("error")) == (409, "price_agreement"), body
    assert rw.snapshot(s.rid) == before
    assert confirm_at(app, s.rid, T, s.slots[0], taken_at(app, s.rid, OWN))[0] == 200


# ---- k: invited again

@pytest.mark.parametrize("build,due", [(under, OWN), (dearer, QUOTE)], ids=["under", "dearer"])
@DOORS
def test_n64_invited_again_the_old_agreement_is_not_used(app, rw, build, due, door):
    s = asked(app, rw, build)
    assert confirm_at(app, s.rid, T, s.slots[0], taken_at(app, s.rid, due))[0] == 200
    cancelled_by_renter(app, rw, s.rid)
    assert post_times(app, s.rid)[0] == 200
    agreed = taken_at(app, s.rid, due)
    before = rw.snapshot(s.rid)
    status, body = press(app, rw, s, door, None)
    assert (status, body.get("error")) == (409, "price_agreement"), body
    assert rw.snapshot(s.rid) == before
    assert press(app, rw, s, door, agreed)[0] == 200


# ---- what is booked when his listing is gone. The ids and prices come from the fixture, not from /pick, so a
# booking bug cannot hide behind a screen that is not built yet.

BOOK = {"alone": (alone, {"cheap": QUOTE}, ["cheap"], None),
        "under": (under, {"cheap": OWN}, ["cheap"], None),
        "two_all_gone": (two_homes, {"cheap": OWN, "dear": OWN_BETA}, ["cheap", "dear"], None),
        "two_one_gone": (two_homes, {"cheap": OWN, "dear": OWN_BETA}, ["cheap"], None),
        "two_takes_the_gone": (two_homes, {"cheap": OWN, "dear": OWN_BETA}, ["cheap"], ["cheap"])}
books = pytest.mark.parametrize("case", list(BOOK))


def booked_gone(app, rw, case, door="pick"):
    build, due, gone, takes = BOOK[case]
    s = asked(app, rw, build)
    for name in gone:
        remove(rw, getattr(s, name))
    chosen = [getattr(s, name) for name in takes or due]
    agreed = {getattr(s, name): due[name] for name in takes or due}
    status, body = press(app, rw, s, door, agreed, chosen)
    assert status == 200, (status, body)
    return s, chosen


def saved(rw, s):
    vid = rw.intent(s.rid, T)["viewing_id"]
    assert vid, "a viewing is linked to the invitation"
    [found] = rw.q("SELECT listing_ids FROM viewings WHERE id=?", vid)
    return vid, json.loads(found["listing_ids"] or "[]")


def price_rows(rw, s):
    if not rw.q("SELECT 1 FROM sqlite_master WHERE type='table' AND name='renter_ask_prices'"):
        return []
    return rw.q("SELECT * FROM renter_ask_prices WHERE request_id=?", s.rid)


@books
@DOORS
def test_n64_book_the_viewing_stores_exactly_the_homes_taken(app, rw, case, door):
    """The stored row itself: the reminder falls back to the shortlist, so its words cannot show an empty list."""
    s, chosen = booked_gone(app, rw, case, door)
    assert sorted(saved(rw, s)[1]) == sorted(chosen)


@books
def test_n64_book_both_messages_before_the_viewing_still_go_out(app, rw, case):
    s, chosen = booked_gone(app, rw, case)
    titles = []
    for lid in chosen:
        [found] = rw.q("SELECT parsed FROM tg_listings WHERE id=?", lid)
        titles.append(prod("renter.renter_offers").safe_title(json.loads(found["parsed"]), "vi"))
    get = prod("renter.renter_text").get
    rw.at(0, 12)
    rw.tick()
    rw.at(0, 20, 5)
    found = [t for t in rw.told(rw.tick()) if get("prep_questions_head", "vi") in t]
    assert len(found) == 1, ("the evening message", found)
    assert NAMES[T] in found[0]
    for title in set(titles):
        assert found[0].count(title) == titles.count(title), (title, found[0])
    rw.at(1, 8, 35)
    check = get(prod("renter.renter_prep").CHECK_KEYS[0], "vi")
    found = [t for t in rw.told(rw.tick()) if check in t]
    assert len(found) == 1 and NAMES[T] in found[0], ("the message 30 minutes before", found)


@books
def test_n64_book_the_renters_home_button_still_names_a_home_taken(app, rw, case):
    s, chosen = booked_gone(app, rw, case)
    vid = saved(rw, s)[0]
    rw.at(0, 12)
    rw.tick()
    rw.bind()
    assert prod("listings.write_core").close_viewing(T, vid, "cancelled")["ok"], "fixture: he cancels"
    bot = rw.bot()
    for _ in range(4):
        rw.clock.t += 31
        rw.tick(bot)
    sent = [str(whole(c)) for c in to(bot.calls, RENTER_TG)]
    code = prod("db.renter").offer_code
    paths = ["/schedule/%s/%s" % (s.rid, code(s.rid, "home", lid)) for lid in chosen]
    assert any(path in text for path in paths for text in sent), ("the button opens the home", sent)


@pytest.mark.parametrize("stray", ["his_other_home", "his_copy_after_the_ask", "another_brokers"])
@pytest.mark.parametrize("where", ["ids", "price_keys", "both", "instead"])
@DOORS
def test_n64_book_a_gone_listing_outside_the_invitation_is_refused(app, rw, stray, where, door):
    """Then the same button with his own gone listing is taken: refusing every gone listing does not pass."""
    s = asked(app, rw)
    if stray == "his_other_home":
        other = put(rw, T, OWN, ["z-1", "z-2"], building_name="Gamma House")
    elif stray == "his_copy_after_the_ask":
        other = put(rw, T, OWN, ["u-1", "u-2"])
    else:
        other = s.dear
    remove(rw, other)
    remove(rw, s.cheap)
    ids, agreed = [s.cheap], {s.cheap: OWN}
    if where in ("ids", "both"):
        ids.append(other)
    if where in ("price_keys", "both"):
        agreed[other] = OWN
    if where == "instead":
        ids, agreed = [other], {other: OWN}
    if where == "price_keys":
        ids = None                              # no id for the ownership layer to look at
    before = rw.snapshot(s.rid), price_rows(rw, s)
    status, body = press(app, rw, s, door, agreed, ids)
    assert status in (400, 404, 409), (status, body)         # 404: the ownership layer, another broker's id
    assert not leaks(body), body
    assert (rw.snapshot(s.rid), price_rows(rw, s)) == before
    status, body = press(app, rw, s, door, {s.cheap: OWN}, [s.cheap])
    assert status == 200, (status, body)
    assert saved(rw, s)[1] == [s.cheap]


def his_client(rw):
    rw.bind()
    return prod("db.clients").create_client(T, name="Khach", status="new")


def schedule(rw, ids, **more):
    rw.bind()
    return prod("listings.write_core").schedule_viewing(
        T, client_id=his_client(rw), listing_ids=ids, scheduled_at=SLOTS[3], **more)


def own_and_others(rw):
    named(rw)
    made = {name: put(rw, uid, OWN, [name + "-1", name + "-2"])
            for name, uid in (("live", T), ("gone", T), ("foreign_live", L), ("foreign_gone", L))}
    remove(rw, made["gone"])
    remove(rw, made["foreign_gone"])
    return made


@pytest.mark.parametrize("names", [["gone"], ["live", "gone"]], ids="+".join)
def test_n64_book_control_schedule_viewing_by_default_refuses_a_gone_listing(app, rw, names):
    """CONTROL, green before and after."""
    made = own_and_others(rw)
    assert not schedule(rw, [made[n] for n in names]).get("ok")
    assert rw.q("SELECT * FROM viewings") == []
    assert schedule(rw, [made["live"]]).get("ok"), "a live one is still taken"


@pytest.mark.parametrize("names,ok", [(["gone"], True), (["live", "gone"], True), (["foreign_gone"], False),
                                      (["foreign_live"], False), (["gone", "foreign_gone"], False),
                                      (["no_such"], False)],
                         ids=lambda v: "+".join(v) if isinstance(v, list) else str(v))
def test_n64_book_schedule_viewing_switched_on_takes_only_his_own_gone(app, rw, names, ok):
    made = own_and_others(rw)
    made["no_such"] = "no-such-listing"
    rw.bind()
    params = inspect.signature(prod("listings.write_core").schedule_viewing).parameters
    assert "own_deleted_listing_ok" in params, "the named switch, spec 6"
    assert params["own_deleted_listing_ok"].default is False
    assert bool(schedule(rw, [made[n] for n in names], own_deleted_listing_ok=True).get("ok")) is ok
    assert len(rw.q("SELECT * FROM viewings")) == int(ok)


@pytest.mark.parametrize("route", ["new_viewing", "decline"])
def test_n64_book_control_other_routes_still_refuse_a_gone_listing(app, rw, route):
    """CONTROL, green before and after: only confirm of this invitation is let through."""
    s = asked(app, rw)
    live = put(rw, T, OWN, ["z-1", "z-2"], building_name="Gamma House")
    remove(rw, s.cheap)
    client = his_client(rw)

    def call(lid):
        if route == "decline":
            path, body = PICK + s.rid + "/decline", {"listing_ids": [lid]}
        else:
            path, body = "/api/viewings", {"client_id": client, "listing_ids": [lid], "scheduled_at": SLOTS[3]}
        return app.call("POST", path, uid=T, token=BROKER_TOKEN, body=body)
    before = rw.snapshot(s.rid)
    assert call(s.cheap)[0] == 404
    assert rw.snapshot(s.rid) == before
    assert call(live)[0] in (200, 201), "the same route takes a live one"
