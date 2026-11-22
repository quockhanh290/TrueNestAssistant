"""OPSACT turn 2, what the admin sees after a tap: defects found reading the second implementation (950 green).

ACCEPTANCE FILE: written by the gate. Spec 2.2-6, 2.5.
One ops bot serves prod and staging, so an edited alert must keep its environment label.
"""
import json
from types import SimpleNamespace

import pytest

from opsact_r2_harness import ACTIONS, ADMIN, SIGNALS, flat, need, on_entry, ops_cb, run
from test_opsact_r2_opsbot import act_handler, ob  # noqa: F401

SAID = {
    "failed": "Chưa làm được, việc vẫn còn. Thử lại sau.",
    "stale": "Việc này không còn đúng nữa, chưa làm gì.",
    "already": "Việc này đã hoặc đang được xử lý.",
    "expired": "Quá 60 giây, chưa làm gì. Bấm lại.",
    "bad_action": "Nút không hợp lệ.",
    "not_found": "Việc này không còn nữa.",
    "not_admin": "Chỉ quản trị mới dùng được nút này.",
}


def shown(w, aid, code):
    rc, out, _ = w.cli("act", aid, code, "--actor", ADMIN)
    assert rc == 0
    return json.loads(out)["text"]


@pytest.mark.parametrize("env,label", [("staging", "[Bản thử] "), ("prod", ""), ("demo2", "[demo2] ")])
@pytest.mark.parametrize("signal,code", ACTIONS)
def test_every_edit_keeps_the_environment_label(w, env, label, signal, code):
    w.use_env(env)
    _, aid, text, _ = w.ready(signal)
    for step in (code, "back", code, code + ".ok"):
        assert shown(w, aid, step).startswith(label + text), step


class Died(BaseException):
    pass


def die(*a, **kw):
    raise Died()


@pytest.mark.parametrize("signal", ["bill_wait", "premium_wait"])
def test_killed_then_tapped_again_is_sent_again_with_buttons(w, signal):
    _, aid, text, first = w.ready(signal)
    code = {"bill_wait": "confirm", "premium_wait": "approve"}[signal]
    core = {"bill_wait": "confirm_bill", "premium_wait": "approve_premium"}[signal]
    w.act(aid, code)
    with pytest.raises(Died), on_entry(getattr(need("account.admin_billing"), core), die):
        w.act(aid, code + ".ok")
    w.after(10)
    assert w.act(aid, code + ".ok")["buttons"] == [], "this edit takes the buttons off the only message"
    before = len(w.sink.delivered)
    w.after(301)
    assert w.scan()["sent"] == 1
    assert flat(w.sink.delivered[before][1]) == flat(first)
    assert w.scan()["sent"] == 0


def test_killed_after_the_money_moved_is_not_sent_again(w):
    from db import notify
    _, aid, _, _ = w.ready("bill_wait")
    w.act(aid, "confirm")
    with pytest.raises(Died), on_entry(notify.queue_notification, die):
        w.act(aid, "confirm.ok")
    w.after(301)
    assert w.scan()["sent"] == 0


def tap_with(ob, kind, ok, edit_error=None):  # noqa: F811
    ob.fake.out = json.dumps({"ok": ok, "kind": kind, "text": "x", "buttons": []}, ensure_ascii=False)
    update, q = ops_cb(ADMIN, "act:staging:7:confirm")
    if edit_error:
        async def edit(*a, **kw):
            raise edit_error
        q.edit_message_text = edit
    run(act_handler(ob)(update, SimpleNamespace(args=[], bot=None, user_data={}, bot_data={})))
    return q


@pytest.mark.parametrize("kind", sorted(SAID))
def test_a_tap_that_did_nothing_says_so(ob, kind):  # noqa: F811
    q = tap_with(ob, kind, False)
    assert [a for a, _ in q.answers] == [SAID[kind]]
    assert q.answers[0][1].get("show_alert") is True


@pytest.mark.parametrize("kind", ["confirm", "back", "done", "dismissed"])
def test_a_tap_that_worked_has_no_popup(ob, kind):  # noqa: F811
    q = tap_with(ob, kind, True)
    assert len(q.answers) == 1 and not q.answers[0][0]


def test_an_unchanged_message_is_not_a_crash(ob):  # noqa: F811
    from telegram.error import BadRequest
    q = tap_with(ob, "failed", False, BadRequest("Message is not modified"))
    assert [a for a, _ in q.answers] == [SAID["failed"]]
