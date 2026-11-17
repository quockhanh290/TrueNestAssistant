"""VIEWDONEFIX, bot side (owner popup 07/11): a viewing the renter answered reads "Đã xem" on the bot /viewings list,
keeps the feedback button ("Nhập feedback", vw:fb:<id>) that opens the usual feedback flow, and offers no
"Khách không đến" / "Đổi giờ" / "Hủy lịch". Reminders (decision b 07/11) keep counting it until the broker records it.
Spec .coord/viewdonefix/spec.md."""
import asyncio
import pathlib
import sys

from viewdonefix_harness import *  # noqa: F401,F403
from viewdonefix_harness import (DONE, HOUR, L, after, answer, app, booked, bot_key, ids, prod,  # noqa: F401
                                 rw, three_viewings)

_TESTS = str(pathlib.Path(__file__).resolve().parents[2])
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)


def _list(rw):
    rw.bind()
    text, kb = prod("broker_clients.feat_viewings")._viewings_list(L)
    calls = [b.callback_data for row in kb.inline_keyboard for b in row if getattr(b, "callback_data", None)]
    return text, calls


def _tap(rw, data, user_data):
    from parity_helpers import bot_call
    rw.bind()
    bot = prod("bot")

    def handler(update, ctx):
        ctx.user_data = user_data
        return bot.on_callback(update, ctx)
    return asyncio.run(bot_call(handler, L, callback=data))


def test_bot_list_answered_viewing_reads_done_with_the_feedback_button(app, rw):
    s, a, b, c = three_viewings(app, rw)
    text, calls = _list(rw)
    line = [x for x in text.splitlines() if bot_key(s.slot) in x]
    assert len(line) == 1, text
    assert DONE in line[0], line
    mine = [x for x in calls if x.endswith(":" + a)]
    assert "vw:fb:" + a in mine, f"feedback button for the answered viewing: {calls}"
    assert set(mine) <= {"vw:fb:" + a, "vw:card:" + a}, f"no cancel / no-show / reschedule: {mine}"


def test_bot_feedback_button_opens_the_usual_flow(app, rw):
    s, a, b, c = three_viewings(app, rw)
    _list(rw)
    user_data = {}
    out = _tap(rw, "vw:fb:" + a, user_data)
    assert out, "the bot answered"
    last = out[-1]["text"]
    assert last != prod("listings.write_core").VIEWING_CLOSED_TEXT and "không còn" not in last, last
    assert (user_data.get("viewing_feedback") or {}).get("viewing_id") == a, user_data
    assert "Khách nói sao" in last, last


# ---- reminders: unchanged (controls, green before the fix) ---------------------------------------------------------------

def test_control_due_feedback_still_counts_the_answered_viewing(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    rw.bind()
    due = prod("db.viewings").due_feedback_viewings(hours_after=0, hours_before=24)
    assert s.viewing_id in ids(due)


def test_control_unfeedbacked_still_counts_the_answered_viewing(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "not_viewed"])
    after(s, 25 * HOUR)
    rw.bind()
    nag = prod("db.viewings").unfeedbacked_viewings(L)
    assert s.viewing_id in ids(nag)


def test_control_reminders_stop_once_the_broker_records_it(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    rw.bind()
    assert prod("listings.write_core").close_viewing(L, s.viewing_id, "done")["ok"]
    vr = prod("db.viewings")
    assert s.viewing_id not in ids(vr.due_feedback_viewings(hours_after=0, hours_before=24))
    after(s, 25 * HOUR)
    assert s.viewing_id not in ids(vr.unfeedbacked_viewings(L))
