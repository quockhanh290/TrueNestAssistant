"""NEARMATCH invite flow (spec sections 0 decisions 2-3, 4, 5.3, 8).

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here.
Brokers are numbered by what they hold: P1x = price +5% (tier 1), Ax = next district (tier 2), P3x = price +15% (tier 3).
"""
import sqlite3
from contextlib import closing

from near_harness import NEXT_TO, RENTER_TG, need, ok, prod, walk, w  # noqa: F401

EXACT = 8100
P1 = [8111, 8112]
A2 = [8121, 8122]
P3 = [8131, 8132, 8133]


def _near_seven(w):
    for uid in P1:
        w.home(uid, price=10_500_000)
    for uid in A2:
        w.home(uid, price=9_000_000, district=NEXT_TO)
    for uid in P3:
        w.home(uid, price=11_500_000)


# ---------------------------------------------------------------- nothing changes for exact matches
def test_close_brokers_get_no_lead_by_themselves(w):
    _near_seven(w)
    w.home(EXACT, price=9_500_000)
    _rid, mr, bot = w.ask()
    w.flush(bot)
    assert w.led(mr) == {EXACT}, f"decision 2: only the renter's tap invites close brokers: {w.led(mr)}"


# ---------------------------------------------------------------- can_invite reasons
def test_can_invite_when_no_exact_broker_exists(w):
    _near_seven(w)
    rid, _mr, _bot = w.ask()
    got = w.can_invite(rid)
    assert got.get("ok") is True and got.get("count") == 7, f"seven close brokers, no exact one: {got}"


def test_can_invite_refuses_a_stranger_and_a_closed_request(w):
    _near_seven(w)
    rid, _mr, _bot = w.ask()
    assert w.can_invite(rid, tg=RENTER_TG + 1).get("reason") == "not_found"
    with closing(sqlite3.connect(w.path)) as conn:
        conn.execute("UPDATE renter_requests SET expires_at=? WHERE id=?", (w.clock.t - 1, rid))
        conn.commit()
    assert w.can_invite(rid).get("reason") == "closed"


def test_can_invite_says_no_near_when_nothing_is_close(w):
    w.home(8199, price=9_000_000, district="Liên Chiểu")
    rid, _mr, _bot = w.ask()
    assert w.can_invite(rid).get("reason") == "no_near"


def test_an_exact_broker_not_yet_led_blocks_close_invites(w):
    _near_seven(w)
    rid, _mr, _bot = w.ask()
    w.home(EXACT, price=9_500_000)                 # arrives after the scan, before the next dispatch
    assert w.can_invite(rid).get("reason") == "exact_left", "an exact broker can still be invited first"


def test_find_more_wins_over_close_invite(w):
    six = [8141, 8142, 8143, 8144, 8145, 8146]
    for uid in six:
        w.home(uid, price=9_500_000)
    _near_seven(w)
    rid, mr, bot = w.ask()
    for uid in six[:5]:
        assert ok(w.propose(uid, mr, w.homes[uid][0]))
    assert prod("db.lead_priority").can_request_more(RENTER_TG, rid, w.clock.t).get("ok"), "harness: round full"
    assert w.can_invite(rid).get("reason") == "find_more", "never both buttons: Find more first"
    body, _ = prod("webapp.api_renter").get_offers(RENTER_TG, rid)
    assert body["request"].get("can_request_more") is True
    assert body["request"].get("can_invite_near") is False, "offers page never offers both"


# ---------------------------------------------------------------- invite: who, how many, in which order
def test_invite_leads_the_five_best_close_brokers_in_tier_order(w):
    _near_seven(w)
    rid, mr, bot = w.ask()
    got = w.invite(rid)
    assert got.get("ok") and got.get("invited") == 5, f"decision 3: five per tap: {got}"
    w.flush(bot)
    expected = set(P1) | set(A2) | {P3[0], P3[1], P3[2]}
    assert w.led(mr) <= expected and len(w.led(mr)) == 5, f"five leads: {w.led(mr)}"
    assert set(P1) | set(A2) <= w.led(mr), f"tier 1 (price <=10%) and tier 2 (next district) before tier 3: {w.led(mr)}"
    for uid in w.led(mr):
        assert w.lead_messages(bot, uid), f"broker {uid} really got the close lead (not cancelled by refresh)"


def test_second_tap_invites_the_rest_and_a_third_is_refused(w):
    _near_seven(w)
    for uid in range(8151, 8156):                  # five more tier-3 brokers, so a third use would have candidates
        w.home(uid, price=11_800_000)
    rid, mr, bot = w.ask()
    assert w.invite(rid).get("invited") == 5
    w.flush(bot)
    second = w.invite(rid)
    assert second.get("ok") and second.get("invited") == 5, f"second use: five more: {second}"
    w.flush(bot)
    assert len(w.led(mr)) == 10, "no broker is invited twice"
    third = w.can_invite(rid)
    assert third.get("ok") is False and third.get("reason") == "limit", f"decision 3: two uses per request: {third}"
    assert not w.invite(rid).get("ok")


def test_invite_opens_room_for_the_close_brokers(w):
    _near_seven(w)
    rid, mr, bot = w.ask()
    cap_before = w.cap(mr)
    assert w.invite(rid).get("ok")
    assert w.cap(mr) == cap_before + 5, "the invite opens one more five-slot round (shared round counter)"


# ---------------------------------------------------------------- the broker side
def test_close_lead_says_close_and_where_it_differs(w):
    _near_seven(w)
    rid, mr, bot = w.ask()
    assert w.invite(rid).get("ok")
    w.flush(bot)
    price_text = w.lead_messages(bot, P1[0])[0]["text"]
    area_text = w.lead_messages(bot, A2[0])[0]["text"]
    for text in (price_text, area_text):
        assert "gần hợp" in text.lower(), f"5.3: the lead says it is a close match: {text!r}"
    assert "+5%" in price_text, f"price lead names the percent over budget: {price_text!r}"
    assert NEXT_TO in area_text and "Sơn Trà" in area_text, f"area lead names both districts: {area_text!r}"


def test_exact_lead_text_is_unchanged(w):
    w.home(EXACT, price=9_500_000)
    _rid, _mr, bot = w.ask()
    text = w.lead_messages(bot, EXACT)[0]["text"]
    assert "gần hợp" not in text.lower(), f"an exact lead never says close: {text!r}"


def test_invited_close_broker_can_send_the_close_home_others_cannot(w):
    _near_seven(w)
    rid, mr, bot = w.ask()
    assert w.invite(rid).get("ok")
    w.flush(bot)
    invited = sorted(w.led(mr))[0]
    outsider = 8160
    w.home(outsider, price=10_400_000)              # also close, but created after the invite: not invited
    assert ok(w.propose(invited, mr, w.homes[invited][0])), "an invited close broker can send the close home"
    assert not ok(w.propose(outsider, mr, w.homes[outsider][0])), "a broker who was not invited cannot"


# ---------------------------------------------------------------- the renter's offers page
def test_offers_page_labels_the_close_home(w):
    w.home(EXACT, price=9_500_000)
    _near_seven(w)
    rid, mr, bot = w.ask()
    assert ok(w.propose(EXACT, mr, w.homes[EXACT][0]))     # the only exact broker has sent: none left to invite
    got = w.invite(rid)
    assert got.get("ok"), f"no exact broker left, so the invite is allowed: {got}"
    w.flush(bot)
    assert ok(w.propose(P1[0], mr, w.homes[P1[0]][0]))
    body, code = prod("webapp.api_renter").get_offers(RENTER_TG, rid)
    assert code == 200
    homes = [d for d in walk(body) if "near" in d]
    close = [d for d in homes if d["near"]]
    assert len(close) == 1 and close[0]["near"].get("axis") == "price", f"one close home, on price: {close}"
    assert "5%" in str(close[0]["near"].get("label") or ""), f"the label says how far over: {close[0]['near']}"
    assert any(d["near"] is None for d in homes), "the exact home carries near = None"
