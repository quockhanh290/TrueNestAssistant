"""UX bot khách đợt 1, section 3: no dead ends (3.1 writing step, 3.2 bad kho contact, 3.3 cancelled draft).
Spec: docs/specs/ux-renter-bot-2026-11-24.md section 3. Section 3.4 (note question) is in test_uxr_note_skip.py.

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

Fixed by the gate (see uxr_harness.py): rb:back:<token> + rb:no:<token> on the last row of the writing step;
rb:kx:<token>:ch = Change channel on the reply to a bad contact; rb:new:go on the cancelled-draft message.
"""
from uxr_harness import (  # noqa: F401
    KHO_CODE, UID, Renter, confirm_card, data_with, datas, draft_of, rows, rw, seed_kho, world)


def _writing_step(world):
    renter = Renter(world, UID, "en")
    renter.start()
    q = renter.newest_with("rb:mode:")
    assert q is not None, "harness: /start offers the two modes"
    renter.tap(q, [d for d in datas(q) if d.startswith("rb:mode:") and d.endswith(":text")][0])
    assert draft_of()["step"] == "text", "harness: the writing step is open"
    return renter, q


def test_writing_step_has_back_and_cancel_on_its_last_row(world):
    _renter, q = _writing_step(world)
    token = draft_of()["token"]
    last = [d for _l, d in rows(q)[-1]] if rows(q) else []
    assert last == [f"rb:back:{token}", f"rb:no:{token}"], \
        f"the writing step ends with [↩ Back][Cancel] = rb:back / rb:no with the draft token; keyboard is {rows(q)}"


def test_cancel_on_the_writing_step_deletes_the_draft_and_offers_a_new_request(world):
    renter, q = _writing_step(world)
    token = draft_of()["token"]
    renter.tap(q, f"rb:no:{token}")
    assert draft_of() is None, "Cancel on the writing step deletes the draft"
    assert "rb:new:go" in datas(q), f"after Cancel the message offers 'New request' (rb:new:go): {rows(q)}"


def test_rewrite_screen_has_back_and_cancel_on_its_last_row(world):
    renter = Renter(world, UID, "en")
    card = confirm_card(renter)
    renter.tap(card, data_with(card, "rb:edit:"))
    token = draft_of()["token"]
    last = [d for _l, d in rows(card)[-1]] if rows(card) else []
    assert last == [f"rb:back:{token}", f"rb:no:{token}"], f"Rewrite screen ends with [↩ Back][Cancel]: {rows(card)}"


def test_bad_kho_contact_offers_change_channel_that_goes_back_to_the_channel_step(world):
    seed_kho(world)
    renter = Renter(world, UID, "en")
    renter.start(KHO_CODE)
    q = renter.newest_with("rb:kw:")
    token = draft_of()["token"]
    renter.tap(q, f"rb:kw:{token}:20261104:a")
    renter.tap(q, f"rb:kw:{token}:done")
    renter.tap(q, f"rb:kx:{token}:phone")
    assert draft_of()["step"] == "kho_contact_text", "setup: the renter chose Phone and must type it"
    renter.say("abc")
    reply = renter.out[-1]["bubble"]
    change = [d for d in datas(reply) if d == f"rb:kx:{token}:ch"]
    assert change, f"the reply to a bad contact carries [Change channel] = rb:kx:<token>:ch; keyboard is {rows(reply)}"
    renter.tap(reply, change[0])
    assert draft_of()["step"] == "kho_contact", "Change channel goes back to the channel step"
    shown = renter.newest_with(f"rb:kx:{token}:phone")
    assert shown is not None, "the channel buttons are shown again"


def test_cancel_on_the_confirm_card_offers_a_new_request(world):
    renter = Renter(world, UID, "en")
    card = confirm_card(renter)
    renter.tap(card, data_with(card, "rb:no:"))
    assert draft_of() is None, "setup: Cancel deletes the draft"
    assert "rb:new:go" in datas(card), f"the cancelled message offers 'New request' like rb:df:x: {rows(card)}"
