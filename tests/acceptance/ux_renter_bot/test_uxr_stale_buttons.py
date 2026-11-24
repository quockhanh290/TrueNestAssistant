"""UX bot khách đợt 1, section 2: old buttons that could still be tapped.
Spec: docs/specs/ux-renter-bot-2026-11-24.md section 2 (_stale on every card, rb:more once, rb:pq once).

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

rb:more is measured through renter_rules.request_more (the only function that opens a broker round); the tests stub
its result so the round rules of lead_priority stay out of the picture. Every tap is on ONE message (same message_id).
"""
import pytest

from uxr_harness import (  # noqa: F401
    UID, Renter, data_with, datas, labels, prod, rows, rw, sends_or_replies, spy, world)


def _stale_text(lang="en"):
    return prod("renter.renter_text").get("stale", lang)


# ---------------------------------------------------------------- 2.1 _stale drops the keyboard of any card

@pytest.mark.parametrize("data", ["rb:fp:000000000000:h1:d:0:1", "rb:close:rr:000000000000"],
                         ids=["old_followup", "old_close_of_missing_request"])
def test_stale_button_on_a_non_draft_card_removes_that_cards_keyboard(world, data):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    renter = Renter(world, UID, "en")
    q = renter.show("Old card", InlineKeyboardMarkup([[InlineKeyboardButton("Old", callback_data=data)],
                                                       [InlineKeyboardButton("Other", callback_data="rb:ds:000")]]))
    renter.tap(q, data)
    assert _stale_text() in renter.toasts(), f"setup: the old button answers stale: {renter.toasts()}"
    assert rows(q) == [], f"a stale tap must remove the buttons of the tapped card (any card): {rows(q)}"


def test_guard_stale_button_on_a_draft_card_still_removes_its_keyboard(world):          # GUARD (UXFIX 21/11)
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    renter = Renter(world, UID, "en")
    q = renter.show("Old draft", InlineKeyboardMarkup([[InlineKeyboardButton("Confirm", callback_data="rb:ok:zzzz")]]))
    renter.tap(q, "rb:ok:zzzz")
    assert rows(q) == []


# ---------------------------------------------------------------- 2.2 rb:more opens one round only

def _more_bubble(world, renter, rid):
    markup = prod("renter.feat_renter_outbox")._round_full_buttons(rid, "en")
    return renter.show("Five agents already sent offers.", markup)


def test_request_more_opens_one_round_and_leaves_one_check_button(world, monkeypatch):
    rid = world.request(tg=UID, lang="en", bridge=False)
    renter = Renter(world, UID, "en")
    opened = spy(monkeypatch, prod("renter.renter_rules"), "request_more", result={"ok": True, "round": 2, "cap": 10})
    q = _more_bubble(world, renter, rid)
    more = data_with(q, "rb:more:")
    renter.tap(q, more)
    assert len(opened) == 1, "setup: the first tap opens the next round"
    # Gate 24/11: the lock keeps link buttons (web app / url, no callback) under the ✓ row, so "Compare offers" stays.
    got = rows(q)
    assert got and len(got[0]) == 1 and got[0][0][0].startswith("✓") and "5" in got[0][0][0], \
        f"after opening, the first row is one button '✓ 5 more slots opened': {got}"
    assert all(d is None for row in got[1:] for _l, d in row), \
        f"after the ✓ row only link buttons may stay (no tappable callback): {got}"
    out = renter.tap(q, more)
    assert len(opened) == 1, "a second Request more on the same message must not open another round"
    assert out == [], f"no edit, no message on the second tap: {out}"


def test_guard_request_more_refused_keeps_the_button(world, monkeypatch):          # GUARD (refusal is not locked)
    rid = world.request(tg=UID, lang="en", bridge=False)
    renter = Renter(world, UID, "en")
    spy(monkeypatch, prod("renter.renter_rules"), "request_more", result={"ok": False, "reason": "not_full"})
    q = _more_bubble(world, renter, rid)
    renter.tap(q, data_with(q, "rb:more:"))
    assert any(d.startswith("rb:more:") for d in datas(q)), f"a refused round keeps Request more: {rows(q)}"


# ---------------------------------------------------------------- 2.3 rb:pq once per message

def test_prep_questions_second_tap_on_the_same_message_sends_nothing(world):
    rid = world.request(tg=UID, lang="en", bridge=False)
    renter = Renter(world, UID, "en")
    markup = prod("renter.feat_renter_outbox")._prep_buttons(rid, "en", questions=True)
    q = renter.show("Your viewing is tomorrow.", markup)
    pq = data_with(q, "rb:pq:")
    first = renter.tap(q, pq)
    assert len(sends_or_replies(first)) == 1, "setup: the first tap sends the question list once"
    second = renter.tap(q, pq)
    assert sends_or_replies(second) == [], f"a second tap on the same message must not send it again: {second}"
