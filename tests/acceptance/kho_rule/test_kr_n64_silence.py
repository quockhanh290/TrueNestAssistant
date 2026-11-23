"""Decisions 64, 65: who takes the renter under the price asked never sees the price asked. No exception.

Everything built from that moment: messages, reminders, button labels, links, callbacks, /pick, every API body.
A message of decision 34 sent before he lowered his price is not counted.
Each case first shows that he takes the renter under the price asked, so none is green for want of content.
"""
import pytest

from khorule_min_harness import (  # noqa: F401
    ABOVE, BETWEEN, BROKER_TOKEN, LOWER, LOWEST, OWN, OWN_BETA, QUOTE, QUOTE_BETA, T, alone, app, asked,
    cancelled_by_renter, confirm_at, dearer, decline, homes, no_ops_send, nudged, post_times, reprice, row, rw, said,
    shows, silent, taken_at, texts, to, twins_under, two_homes, under, view, whole,
)

#          the home     edited to   he takes it at
STATES = {"under":     (under, None, OWN),
          "raised":    (under, BETWEEN, OWN),
          "raised_above": (under, ABOVE, OWN),
          "lowered":   (under, LOWER, LOWER),
          "two_listings": (twins_under, None, OWN),
          "two_listings_raised": (twins_under, ABOVE, OWN),
          "was_dearer": (dearer, OWN, OWN),
          "was_at_it": (alone, OWN, OWN)}
states = pytest.mark.parametrize("state", list(STATES))


def in_state(app, rw, state, delivered=False):
    """`delivered`: the invitation went out before the edit."""
    build, new, due = STATES[state]
    s = asked(app, rw, build)
    bot = rw.deliver() if delivered else None
    if new is not None:
        reprice(rw, s.cheap, new)
    return s, taken_at(app, s.rid, due), bot, due


def test_n64_control_the_scan_sees_every_usual_form():
    """CONTROL of the scanner itself."""
    for leak in (13370000, 13370000.0, 13.37, 13370, "13370000", "13.370.000đ", "13,370,000", "13 370 000", "13,37 triệu",
                 "13.37M", "1337万", "13,370", "?p=13370000", "x=13.37"):
        assert shows({"a": [{"b": leak}]}), leak
    assert shows({"13370000": True}), "a key"
    for fine in (1793670000, 5300000, "5,3 triệu", "13 triệu", "tg:a1337b", "13:37", "113,37", 13000000):
        assert not shows({"a": [fine]}), fine
    assert shows("12 triệu", 12_000_000) and not shows("12:00 12/11, 12", 12_000_000)


@states
def test_n64_the_pick_page_is_silent(app, rw, state):
    s, _, _, due = in_state(app, rw, state)
    status, body = view(app, s.rid, T)
    assert status == 200 and body["homes"][0].get("agree_price_vnd") == due
    silent(body, where="/pick")


@states
def test_n64_the_invitation_is_silent(app, rw, state):
    s, _, _, due = in_state(app, rw, state)
    sent = to(rw.deliver().calls)
    assert any(said(due) in c["text"] for c in sent), "fixture: his own price is said"
    for call in sent:
        silent(whole(call), where="invitation")


@states
def test_n64_the_reminder_is_silent(app, rw, state):
    s, _, bot, due = in_state(app, rw, state, delivered=True)
    sent = to(nudged(rw, bot))
    assert sent, "fixture: he is reminded"
    for call in sent:
        silent(whole(call), where="reminder")


@states
@pytest.mark.parametrize("answer", ["no_agreement", "wrong_price", "bad_slot"])
def test_n64_a_refusal_is_silent(app, rw, state, answer):
    s, agreed, _, _ = in_state(app, rw, state)
    sent = {"no_agreement": None, "wrong_price": {lid: 1 for lid in agreed}, "bad_slot": agreed}[answer]
    slot = 12345 if answer == "bad_slot" else s.slots[0]
    status, body = confirm_at(app, s.rid, T, slot, sent)
    assert status in (400, 409), (status, body)
    silent(body, where="refusal")


@states
def test_n64_the_answer_to_the_confirm_and_all_after_it_are_silent(app, rw, state):
    s, agreed, _, _ = in_state(app, rw, state)
    status, body = confirm_at(app, s.rid, T, s.slots[0], agreed)
    assert status == 200, body
    silent(body, where="confirm")
    silent(view(app, s.rid, T)[1], where="/pick after the confirm")
    silent(confirm_at(app, s.rid, T, s.slots[1], agreed)[1], where="a second tap")
    for path in ("/api/viewings", "/api/clients", "/api/today", "/api/listings"):
        status, body = app.call("GET", path, uid=T, token=BROKER_TOKEN)
        assert status == 200, path
        silent(body, where=path)
    for call in to(rw.deliver().calls):
        silent(whole(call), where="after the confirm")


@states
def test_n64_the_answer_to_the_decline_is_silent(app, rw, state):
    s, _, _, _ = in_state(app, rw, state)
    status, body = decline(app, s.rid, T)
    assert status == 200, body
    silent(body, where="decline")
    silent(view(app, s.rid, T)[1], where="/pick after the decline")


@pytest.mark.parametrize("state", ["under", "lowered", "was_dearer", "was_at_it"])
def test_n64_invited_again_is_silent(app, rw, state):
    build, new, due = STATES[state]
    s = asked(app, rw, build)
    home = row(app, s.rid)
    first = home.get("agree_price_vnd")
    agreed = {home["listing_id"]: first} if first is not None else None
    assert confirm_at(app, s.rid, T, s.slots[0], agreed)[0] == 200
    cancelled_by_renter(app, rw, s.rid)
    if new is not None:
        reprice(rw, s.cheap, new)
    assert post_times(app, s.rid)[0] == 200
    taken_at(app, s.rid, due)
    silent(view(app, s.rid, T)[1], where="/pick")
    for call in to(rw.deliver().calls):
        silent(whole(call), where="invited again")


@pytest.mark.parametrize("road", ["pick", "invitation", "reminder"])
def test_n64_several_homes_are_silent(app, rw, road):
    s = asked(app, rw, two_homes)
    assert sorted(h.get("agree_price_vnd") or 0 for h in homes(app, s.rid, T)) == [OWN, OWN_BETA]
    if road == "pick":
        seen = [view(app, s.rid, T)[1]]
    else:
        bot = rw.deliver()
        seen = [whole(c) for c in to(nudged(rw, bot) if road == "reminder" else bot.calls)]
    assert seen, "fixture: something to read"
    for value in seen:
        for amount in (QUOTE, QUOTE_BETA):
            silent(value, amount, road)
