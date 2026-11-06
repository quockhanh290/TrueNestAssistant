"""B6 — in the area step of a new need, an area the renter picked shows a check mark (message edited in place).

Spec: .coord/clientbot/salefix-spec.md B6. Rule: after a tap on rb:area:<token>:<key>, the edited message has the
mark "✓" on the button of that area and on no other; a second area gets its own mark while the first keeps it;
tapping a marked area again removes the mark. "Done" has no mark.
"""
from salefix_harness import *  # noqa: F401,F403
from salefix_harness import env
from cb_harness import all_buttons, datas

MARK = "✓"
NO_AREA = "Cần thuê căn 2 phòng ngủ giá dưới 15 triệu"


def area_step(env, uid):
    out = env.say(uid, NO_AREA)
    keys = [d for d in datas(out, "rb:area:") if not d.endswith(":done")]
    assert keys, "the text should leave the area question open"
    return keys


def marked(out):
    return {d for label, d in all_buttons(out) if d and d.startswith("rb:area:") and MARK in label}


def test_a_picked_area_gets_a_check_mark(env):
    uid = 88006001
    keys = area_step(env, uid)
    out = env.tap(uid, keys[0])
    assert marked(out) == {keys[0]}, f"expected only {keys[0]} marked, got {marked(out)}"


def test_two_areas_are_both_marked_and_a_second_tap_unmarks(env):
    uid = 88006002
    keys = area_step(env, uid)
    env.tap(uid, keys[0])
    out = env.tap(uid, keys[1])
    assert marked(out) == {keys[0], keys[1]}, marked(out)
    out = env.tap(uid, keys[0])
    assert marked(out) == {keys[1]}, f"tapping a marked area should unmark it: {marked(out)}"


def test_done_button_is_never_marked(env):
    uid = 88006003
    keys = area_step(env, uid)
    out = env.tap(uid, keys[0])
    done = [label for label, d in all_buttons(out) if d and d.endswith(":done")]
    assert done and all(MARK not in label for label in done)
