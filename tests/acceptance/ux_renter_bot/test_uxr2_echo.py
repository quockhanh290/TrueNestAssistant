"""UX bot khách đợt 2, section 6.3: the next message starts with "✓ <what you just chose>".
Spec: docs/specs/ux-renter-bot-2026-11-24.md "## 6. Thừa bước" 6.3.

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

The chosen value is the label of the very button that was tapped (read from the keyboard before the tap); several
choices are joined by ", " (any order is accepted); then one empty line. Deal-check: "✓ <answer label>", an empty line,
deal_check_thanks; the round-1 type-A lock still works and Choose again brings the question back without the ✓ line.
"""
from uxr_harness import (  # noqa: F401
    UID, Renter, data_with, dc_answer, deal_check_bubble, draft_of, prod, rows, rw, world)


def _label_of(bubble, data):
    found = [label for row in rows(bubble) for label, d in row if d == data]
    assert found, f"harness: no button {data!r} on {rows(bubble)}"
    return found[0].removeprefix("✓ ")


def _echo_parts(text):
    """('✓ a, b' line -> {'a', 'b'}, the rest after the empty line)."""
    first, _sep, rest = (text or "").partition("\n\n")
    assert first.startswith("✓ "), f"the next question must start with '✓ <chosen>' then an empty line: {text!r}"
    return set(first[2:].split(", ")), rest


def _guided(world, lang="en"):
    renter = Renter(world, UID, lang)
    renter.start()
    q = renter.newest_with("rb:mode:")
    assert q is not None, "harness: /start offers the two ways to write a request"
    renter.tap(q, data_with(q, "rb:mode:") .rsplit(":", 1)[0] + ":ask")
    assert draft_of()["step"] == "budget", "harness: 'answer questions' starts at the budget step"
    return renter, q


def test_budget_choice_is_echoed_on_top_of_the_bedrooms_question(world):
    # EMBERSTEPS 15/12: the home-type question now sits between the budget and the bedrooms; the echo tops it
    renter, q = _guided(world)
    token = draft_of()["token"]
    data = f"rb:bud:{token}:15"
    label = _label_of(q, data)
    renter.tap(q, data)
    assert draft_of()["step"] == "ptype", "setup: the budget answer moves to the home-type step"
    chosen, rest = _echo_parts(q.text)
    assert chosen == {label}, f"echo line must be '✓ {label}': {q.text!r}"
    assert rest == prod("renter.renter_text").get("ask_ptype", "en"), f"then the home-type question: {q.text!r}"


def test_bedroom_choices_are_echoed_on_top_of_the_next_question(world):
    renter, q = _guided(world)
    token = draft_of()["token"]
    renter.tap(q, f"rb:bud:{token}:15")
    renter.tap(q, f"rb:pt:{token}:any")
    picked = [_label_of(q, f"rb:bed:{token}:2"), _label_of(q, f"rb:bed:{token}:3")]
    renter.tap(q, f"rb:bed:{token}:2")
    renter.tap(q, f"rb:bed:{token}:3")
    renter.tap(q, f"rb:bed:{token}:done")
    assert draft_of()["step"] != "bedrooms", "setup: Done leaves the bedrooms step"
    chosen, _rest = _echo_parts(q.text)
    assert chosen == set(picked), f"echo line must list the bedroom buttons tapped {picked}: {q.text!r}"


def test_area_choices_are_echoed_on_top_of_the_next_message(world):
    renter, q = _guided(world)
    token = draft_of()["token"]
    renter.tap(q, f"rb:bud:{token}:15")
    renter.tap(q, f"rb:pt:{token}:any")
    renter.tap(q, f"rb:bed:{token}:2")
    renter.tap(q, f"rb:bed:{token}:done")
    assert draft_of()["step"] == "area", "setup: the area step comes after bedrooms for a request without an area"
    picked = [_label_of(q, f"rb:area:{token}:sontra"), _label_of(q, f"rb:area:{token}:haichau")]
    renter.tap(q, f"rb:area:{token}:sontra")
    renter.tap(q, f"rb:area:{token}:haichau")
    renter.tap(q, f"rb:area:{token}:done")
    assert draft_of()["step"] != "area", "setup: Done leaves the area step"
    chosen, _rest = _echo_parts(q.text)
    assert chosen == set(picked), f"echo line must list the areas tapped {picked}: {q.text!r}"


# ---------------------------------------------------------------- deal-check

def _dc(world, lang="en"):
    rid = world.request(tg=UID, lang=lang, bridge=False)
    renter = Renter(world, UID, lang)
    return rid, renter, deal_check_bubble(renter, rid)


def test_deal_check_answer_becomes_check_line_then_thanks(world):
    rid, renter, q = _dc(world)
    pick = data_with(q, f"rb:dc:{rid[3:]}:n:")
    label = _label_of(q, pick)
    renter.tap(q, pick)
    assert dc_answer(world, rid) == "negotiating", "setup: the answer is stored"
    want = "✓ " + label + "\n\n" + prod("renter.renter_text").get("deal_check_thanks", "en")
    assert q.text == want, f"deal-check text after the answer must be {want!r}: {q.text!r}"


def test_deal_check_choose_again_brings_the_question_back_without_the_check_line(world):
    rid, renter, q = _dc(world)
    text0 = q.text
    renter.tap(q, data_with(q, f"rb:dc:{rid[3:]}:d:"))
    assert q.text.startswith("✓ "), f"the answer must start with the ✓ line (6.3): {q.text!r}"
    assert len(rows(q)) == 2, f"setup: type A lock, two rows: {rows(q)}"
    world.clock.t += 60
    renter.tap(q, rows(q)[1][0][1])
    assert q.text == text0 and not q.text.startswith("✓ "), f"Choose again restores the question exactly: {q.text!r}"
