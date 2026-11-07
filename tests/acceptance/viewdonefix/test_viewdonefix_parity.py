"""VIEWDONEFIX: bot /viewings = web /api/viewings (same viewings, same labels), in the style of
tests/test_viewing_parity.py. The bot list shows the pending + awaiting-feedback + upcoming viewings; the web
counterpart is upcoming + awaiting_feedback of the same overview, plus the viewings the renter answered that the broker
has not recorded yet (stored 'scheduled', state 'done'): owner popup 07/11, the broker still records feedback on bot
and web for those."""
from viewdonefix_harness import *  # noqa: F401,F403
from viewdonefix_harness import (DONE, L, all_scope, app, bot_key, bot_lines, ids, label_of, one, rw,  # noqa: F401
                                 three_viewings)


def _web_action_list(app):
    viewings, awaiting = all_scope(app)
    open_ids = [v.get("id") for v in viewings if v.get("status") in ("scheduled", "pending")
                and v.get("state") in ("scheduled", "pending")]
    answered = [v.get("id") for v in viewings if v.get("status") == "scheduled" and v.get("state") == "done"]
    return viewings, awaiting, set(open_ids) | set(ids(awaiting)) | set(answered)


def test_bot_and_web_list_the_same_viewings(app, rw):
    s, a, b, c = three_viewings(app, rw)
    viewings, awaiting, web_set = _web_action_list(app)
    slots = {a: s.slot, b: one(viewings, b)["scheduled_at"], c: one(viewings, c)["scheduled_at"]}
    lines = bot_lines(rw)
    bot_set = {vid for vid, ts in slots.items() if any(bot_key(ts) in x for x in lines)}
    assert bot_set == web_set, (sorted(map(str, bot_set)), sorted(map(str, web_set)), lines)
    assert a in bot_set and a in web_set, "the broker can still record the answered viewing on both"
    assert a not in ids(awaiting), "but it is not 'Chưa ghi kết quả' any more"
    assert {b, c} <= web_set, "guard: the unanswered past one and the one ahead are listed"


def test_bot_and_web_labels_match(app, rw):
    s, a, b, c = three_viewings(app, rw)
    viewings, awaiting = all_scope(app)
    lines = bot_lines(rw)
    for vid in ids(awaiting) + [a, c]:
        v = one(viewings, vid)
        mine = [x for x in lines if bot_key(v["scheduled_at"]) in x]
        assert len(mine) == 1, (vid, lines)
        if v.get("state") in ("pending", "past", "done"):
            assert v["status_label"] in mine[0], (v, mine)
        else:
            assert DONE not in mine[0] and label_of("past") not in mine[0], mine
    assert one(viewings, a)["status_label"] == DONE, "guard: the answered viewing is done on the web"
    assert one(viewings, b)["status_label"] == label_of("past")
    assert a not in ids(awaiting)


def test_control_bot_and_web_agree_without_any_answer(app, rw):
    """Nobody answered: the 09:00 viewing is past on both sides and on both action lists."""
    from viewdonefix_harness import HOUR, after, booked
    s = booked(app, rw)
    after(s, HOUR + 60)
    viewings, awaiting, web_set = _web_action_list(app)
    lines = [x for x in bot_lines(rw) if bot_key(s.slot) in x]
    assert s.viewing_id in web_set and len(lines) == 1
    assert label_of("past") in lines[0]
