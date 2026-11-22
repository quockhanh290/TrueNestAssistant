"""OPSACT turn 2, spec 2.4: who may press, confirm / back / 60 seconds, recheck, exactly once, append-only log.

RED on main (reason): account/ops_act.py and the `act` CLI command do not exist.
"""
import contextlib
import io
import re
import sqlite3

import pytest

from opsact_r2_harness import (ACTIONS, ADMIN, BROKER, BUTTONS, DAY, HOUR, NOW, SIGNALS, STRANGER, Race, broker_row,
                               coded, deal_row, json_values, need, flat)

ASK = [("Xác nhận", "{}.ok"), ("Hủy", "back")]


def ask_buttons(code):
    return [(label, c.format(code)) for label, c in ASK]


def assert_untouched(w, aid, before):
    assert w.business() == before
    assert w.notices() == []
    assert w.alert(aid)["status"] == "open"


# ---------------------------------------------------------------- who

@pytest.mark.parametrize("actor", [STRANGER, BROKER, 0, -1, None, str(ADMIN), True])
@pytest.mark.parametrize("code", ["dismiss", "confirm", "confirm.ok", "back"])
def test_only_the_admin_can_press(w, actor, code):
    _, aid, _, _ = w.ready("bill_wait")
    w.press(aid, "confirm")                # an admin's question is waiting: still nobody else may answer it
    row, before, logged = w.alert(aid), w.business(), len(w.log())
    res = w.act(aid, code, actor)
    assert (res["ok"], res["kind"]) == (False, "not_admin")
    assert w.alert(aid) == row
    assert_untouched(w, aid, before)
    log = w.log()
    assert len(log) == logged + 1
    assert not log[-1]["ok"] and log[-1]["alert_id"] == aid


def test_no_admin_configured_means_nobody_is_admin(w, monkeypatch):
    from core import config
    _, aid, _, _ = w.ready("bill_wait")
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 0)
    assert w.act(aid, "dismiss", 0)["kind"] == "not_admin"
    assert w.act(aid, "dismiss", ADMIN)["kind"] == "not_admin"
    assert w.alert(aid)["status"] == "open"


def test_stranger_is_refused_before_anything_is_looked_up(w):
    assert w.act(424242, "dismiss", STRANGER)["kind"] == "not_admin"
    assert len(w.log()) == 1


def test_stranger_through_the_cli_gets_json_and_changes_nothing(w):
    _, aid, _, _ = w.ready("bill_wait")
    before = w.business()
    res = w.press(aid, "dismiss", actor=STRANGER)
    assert (res["ok"], res["kind"]) == (False, "not_admin")
    assert_untouched(w, aid, before)
    assert w.log()[-1]["actor_id"] == STRANGER


# ---------------------------------------------------------------- id and code

@pytest.mark.parametrize("code", ["dismiss", "confirm", "confirm.ok", "back", "zzz"])
def test_unknown_id_is_not_found(w, code):
    _, aid, _, _ = w.ready("bill_wait")
    before = w.business()
    res = w.act(987654, code)
    assert (res["ok"], res["kind"]) == (False, "not_found")
    assert_untouched(w, aid, before)


def test_unknown_id_on_a_fresh_db_is_not_found(w):
    res = w.act(1, "dismiss")
    assert (res["ok"], res["kind"]) == (False, "not_found")


BAD_CODES = [("bill_wait", "remind"), ("bill_wait", "approve"), ("bill_wait", "remind.ok"),
             ("premium_wait", "confirm"), ("premium_wait", "remind"), ("premium_wait", "confirm.ok"),
             ("premium_due", "approve"), ("premium_due", "confirm.ok"), ("fee_overdue", "reject"),
             ("fee_overdue", "confirm")] + [(s, c) for s in SIGNALS for c in ("", "zzz", "DISMISS", "remindx")]


@pytest.mark.parametrize("signal,code", BAD_CODES)
def test_a_code_of_another_signal_or_an_unknown_code_is_bad_action(w, signal, code):
    _, aid, _, _ = w.ready(signal)
    before = w.business()
    res = w.act(aid, code)
    assert (res["ok"], res["kind"]) == (False, "bad_action")
    assert_untouched(w, aid, before)


# ---------------------------------------------------------------- dismiss

@pytest.mark.parametrize("signal", SIGNALS)
def test_dismiss_is_immediate(w, signal):
    _, aid, _, _ = w.ready(signal)
    before = w.business()
    w.after(7)
    res = w.press(aid, "dismiss")
    assert (res["ok"], res["kind"]) == (True, "dismissed")
    assert not res["buttons"]
    row = w.alert(aid)
    assert (row["status"], row["actor_id"], row["action"], row["decided_at"]) == ("dismissed", ADMIN, "dismiss", w.t)
    assert w.business() == before and w.notices() == []


def test_dismiss_does_not_need_the_condition_to_still_hold(w):
    import db
    deal, aid, _, _ = w.ready("bill_wait")
    assert db.mark_deal_paid(deal, path=w.path)
    assert w.press(aid, "dismiss")["kind"] == "dismissed"
    assert w.alert(aid)["status"] == "dismissed"


def test_dismiss_while_a_question_is_waiting(w):
    _, aid, _, _ = w.ready("bill_wait")
    w.press(aid, "confirm")
    assert w.press(aid, "dismiss")["kind"] == "dismissed"
    assert w.press(aid, "confirm.ok")["kind"] == "already"
    assert w.notices() == []


# ---------------------------------------------------------------- confirm and back

@pytest.mark.parametrize("signal,code", ACTIONS)
def test_first_tap_only_asks(w, signal, code):
    _, aid, _, _ = w.ready(signal)
    before = w.business()
    w.after(11)
    res = w.press(aid, code)
    assert res["kind"] == "confirm"
    assert res["text"].strip()
    assert coded(res["buttons"], aid) == ask_buttons(code)
    row = w.alert(aid)
    assert (row["confirm_code"], row["confirm_until"]) == (code, w.t + 60)
    assert_untouched(w, aid, before)


@pytest.mark.parametrize("signal,code", ACTIONS)
def test_tapping_twice_on_the_action_still_only_asks(w, signal, code):
    _, aid, _, _ = w.ready(signal)
    before = w.business()
    w.press(aid, code)
    assert w.press(aid, code)["kind"] == "confirm"
    assert_untouched(w, aid, before)


@pytest.mark.parametrize("signal,code", ACTIONS)
def test_back_restores_the_first_message_and_buttons(w, signal, code):
    _, aid, text, _ = w.ready(signal)
    before = w.business()
    w.press(aid, code)
    res = w.press(aid, "back")
    assert res["kind"] == "back"
    assert res["text"] == text
    assert coded(res["buttons"], aid) == BUTTONS[signal]
    assert_untouched(w, aid, before)


def test_back_shows_the_message_as_it_was_sent_not_recounted(w):
    _, aid, text, _ = w.ready("bill_wait")
    w.after(2 * HOUR)
    w.press(aid, "confirm")
    assert w.press(aid, "back")["text"] == text


@pytest.mark.parametrize("signal,code", ACTIONS)
def test_back_cancels_the_question(w, signal, code):
    _, aid, _, _ = w.ready(signal)
    before = w.business()
    w.press(aid, code)
    w.press(aid, "back")
    assert w.press(aid, code + ".ok")["kind"] == "expired"
    assert_untouched(w, aid, before)


@pytest.mark.parametrize("signal,code", ACTIONS)
def test_ok_without_a_question_is_expired(w, signal, code):
    _, aid, text, _ = w.ready(signal)
    before = w.business()
    res = w.press(aid, code + ".ok")
    assert (res["ok"], res["kind"]) == (False, "expired")
    assert text in res["text"]
    assert coded(res["buttons"], aid) == BUTTONS[signal]
    assert_untouched(w, aid, before)


@pytest.mark.parametrize("signal,code", ACTIONS)
@pytest.mark.parametrize("wait,kind", [(1, "done"), (59, "done"), (60, "done"), (60.5, "expired"), (61, "expired"),
                                       (3600, "expired")])
def test_the_question_lives_60_seconds(w, signal, code, wait, kind):
    _, aid, text, _ = w.ready(signal)
    before = w.business()
    w.press(aid, code)
    w.after(wait)
    res = w.press(aid, code + ".ok")
    assert res["kind"] == kind
    if kind == "expired":
        assert res["ok"] is False
        assert text in res["text"]
        assert coded(res["buttons"], aid) == BUTTONS[signal]
        assert_untouched(w, aid, before)
    else:
        assert res["ok"] is True
        assert w.alert(aid)["status"] == "done"


def test_after_an_expired_question_the_admin_can_ask_again(w):
    _, aid, _, _ = w.ready("bill_wait")
    w.press(aid, "confirm")
    w.after(61)
    assert w.press(aid, "confirm.ok")["kind"] == "expired"
    assert w.do(aid, "confirm")["kind"] == "done"


@pytest.mark.parametrize("signal,asked,answered", [("bill_wait", "confirm", "reject"),
                                                   ("bill_wait", "reject", "confirm"),
                                                   ("premium_wait", "approve", "reject"),
                                                   ("premium_wait", "reject", "approve")])
def test_ok_for_another_action_than_the_one_asked_is_expired(w, signal, asked, answered):
    _, aid, _, _ = w.ready(signal)
    before = w.business()
    w.press(aid, asked)
    assert w.press(aid, answered + ".ok")["kind"] == "expired"
    assert_untouched(w, aid, before)


def test_only_the_last_question_can_be_confirmed(w):
    _, aid, _, _ = w.ready("bill_wait")
    before = w.business()
    w.press(aid, "confirm")
    w.press(aid, "reject")
    assert w.press(aid, "confirm.ok")["kind"] == "expired"
    assert_untouched(w, aid, before)


def test_a_scan_in_between_does_not_cancel_the_question(w):
    _, aid, _, _ = w.ready("bill_wait")
    w.press(aid, "confirm")
    w.after(20)
    w.scan()
    assert w.press(aid, "confirm.ok")["kind"] == "done"


# ---------------------------------------------------------------- done

@pytest.mark.parametrize("signal,code", ACTIONS)
def test_done_keeps_the_old_text_and_adds_result_and_vietnam_time(w, signal, code):
    _, aid, text, _ = w.ready(signal)
    w.after(2 * HOUR)
    res = w.do(aid, code)
    assert (res["ok"], res["kind"]) == (True, "done")
    assert res["text"].startswith(text + "\n")
    last = res["text"].splitlines()[-1]
    assert re.fullmatch(r"✓ .+ · 02:30 22/11", last), last
    assert "Đã gửi" not in last
    assert not res["buttons"]
    row = w.alert(aid)
    assert (row["status"], row["actor_id"], row["decided_at"]) == ("done", ADMIN, w.t)
    assert row["action"].startswith(code)
    assert len(w.notices()) == 1
    assert w.wire.calls == [], "a tap never talks to Telegram itself"


@pytest.mark.parametrize("state", ["done", "dismissed", "stale"])
@pytest.mark.parametrize("code", ["confirm", "confirm.ok", "reject", "back", "dismiss", "zzz"])
def test_a_closed_alert_answers_already_without_buttons(w, state, code):
    import db
    deal, aid, _, _ = w.ready("bill_wait")
    if state == "done":
        w.do(aid, "confirm")
    elif state == "dismissed":
        w.press(aid, "dismiss")
    else:
        assert db.mark_deal_paid(deal, path=w.path)
        w.scan()
    assert w.alert(aid)["status"] == state
    row, before = w.alert(aid), w.business()
    res = w.press(aid, code)
    assert (res["ok"], res["kind"]) == (False, "already")
    assert not res["buttons"]
    assert w.alert(aid) == row and w.business() == before


@pytest.mark.parametrize("signal,code", ACTIONS)
def test_confirming_again_tells_the_broker_once(w, signal, code):
    _, aid, _, _ = w.ready(signal)
    w.do(aid, code)
    after_first = w.business()
    for _ in range(3):
        assert w.press(aid, code + ".ok")["kind"] == "already"
    assert w.business() == after_first
    assert len(w.notices()) == 1


def test_act_uses_the_db_path_it_is_given(w, monkeypatch, tmp_path):
    import db
    from core import config
    deal, aid, _, _ = w.ready("bill_wait")
    other = str(tmp_path / "other.db")
    db.init_db(other)
    monkeypatch.setattr(config, "DB_PATH", other)
    assert w.act(aid, "confirm")["kind"] == "confirm"
    assert w.act(aid, "confirm.ok")["kind"] == "done"
    assert deal_row(w.path, deal)["paid"] == 1
    conn = sqlite3.connect(other)
    try:
        made = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "ops_alerts" not in made
        if "outbox_notifications" in made:
            assert conn.execute("SELECT COUNT(*) FROM outbox_notifications").fetchone()[0] == 0
    finally:
        conn.close()


# ---------------------------------------------------------------- recheck at the moment of the tap

def _paid(w, made):
    import db
    assert db.mark_deal_paid(made, path=w.path)


def _bill_cleared(w, made):
    import db
    assert db.clear_deal_bill_sent(made, path=w.path)


def _bill_replaced_old_enough(w, made):
    import db
    assert db.set_deal_bill_sent(made, sent_at=w.t - 25 * HOUR, path=w.path)


def _bill_replaced_same_second(w, made):
    import db
    sent = deal_row(w.path, made)["bill_sent_at"]
    assert db.set_deal_bill_sent(made, sent_at=sent + 0.5, path=w.path)


def _bill_replaced_just_now(w, made):
    import db
    assert db.set_deal_bill_sent(made, sent_at=w.t, path=w.path)


def _deal_gone(w, made):
    w.sql("DELETE FROM deals WHERE id=?", (made,))


def _rejected(w, made):
    import db
    assert db.decide_premium_request(made, False, path=w.path)["decided_now"]


def _approved(w, made):
    import db
    assert db.decide_premium_request(made, True, path=w.path)["decided_now"]


def _replaced_just_now(w, made):
    _rejected(w, made)
    w.request(BROKER, age=0)


def _replaced_old_enough(w, made):
    _rejected(w, made)
    w.request(BROKER, age=26 * HOUR)


def _renewed(w, made):
    w.premium(BROKER, left=30 * DAY)


def _renewed_still_due(w, made):
    w.premium(BROKER, left=2 * DAY + 900)


def _expired(w, made):
    w.premium(BROKER, left=-1)


def _free(w, made):
    import db
    db.update_broker(BROKER, path=w.path, tier="free", tier_expires_at=None)


def _pilot(w, made):
    w.pilot(True)


def _bill_arrived(w, made):
    import db
    assert db.set_deal_bill_sent(made, sent_at=w.t, path=w.path)


def _waived(w, made):
    w.waive(made)


def _reached_30_days(w, made):
    w.sql("UPDATE deals SET closed_at=? WHERE id=?", (w.t - 30 * DAY, made))


def _no_longer_7_days(w, made):
    w.sql("UPDATE deals SET closed_at=? WHERE id=?", (w.t - 2 * DAY, made))


CHANGES = {
    ("bill_wait", "confirm"): [_paid, _bill_cleared, _bill_replaced_old_enough, _bill_replaced_just_now,
                               _bill_replaced_same_second, _deal_gone],
    ("bill_wait", "reject"): [_paid, _bill_cleared, _bill_replaced_old_enough, _bill_replaced_just_now,
                               _bill_replaced_same_second, _deal_gone],
    ("premium_wait", "approve"): [_rejected, _approved, _replaced_just_now, _replaced_old_enough],
    ("premium_wait", "reject"): [_rejected, _approved, _replaced_just_now, _replaced_old_enough],
    ("premium_due", "remind"): [_renewed, _renewed_still_due, _expired, _free, _pilot],
    ("fee_overdue", "remind"): [_paid, _bill_arrived, _waived, _pilot, _reached_30_days, _no_longer_7_days],
}
CHANGED = [(s, c, f) for (s, c), fns in CHANGES.items() for f in fns]


@pytest.mark.parametrize("when", ["before_question", "after_question"])
@pytest.mark.parametrize("signal,code,change", CHANGED, ids=[f"{s}-{c}-{f.__name__}" for s, c, f in CHANGED])
def test_the_condition_is_rechecked_before_doing_anything(w, signal, code, change, when):
    made, aid, _, _ = w.ready(signal)
    if when == "after_question":
        assert w.press(aid, code)["kind"] == "confirm"
    change(w, made)
    before = w.business()
    if when == "before_question":
        res = w.press(aid, code)
        if res["kind"] == "confirm":
            res = w.press(aid, code + ".ok")
    else:
        res = w.press(aid, code + ".ok")
    assert (res["ok"], res["kind"]) == (False, "stale")
    assert w.alert(aid)["status"] == "stale"
    assert w.business() == before, "the replaced thing must not be decided and no broker may be told"


@pytest.mark.parametrize("code", ["approve", "reject"])
@pytest.mark.parametrize("when", ["before_question", "after_question"])
def test_the_button_of_one_request_never_decides_another_pending_request(w, code, when):
    """create_premium_request does not dedupe; spec 2.7: exactly the request of the alert is decided."""
    old, aid, _, _ = w.ready("premium_wait")
    if when == "after_question":
        assert w.press(aid, code)["kind"] == "confirm"
    newer = w.request(BROKER, age=0)
    if when == "before_question":
        res = w.press(aid, code)
        if res["kind"] == "confirm":
            res = w.press(aid, code + ".ok")
    else:
        res = w.press(aid, code + ".ok")
    status = {r["id"]: r["status"] for r in w.sql("SELECT id, status FROM premium_requests")}
    assert status[newer] == "pending", "the alert was about the older request"
    assert (res["ok"], res["kind"]) == (True, "done"), res
    assert status[old] == {"approve": "approved", "reject": "rejected"}[code]
    assert len(w.notices()) == 1


def test_premium_that_expires_during_the_60_seconds_is_stale(w):
    w.premium(left=30)
    row, _, _ = w.raised("premium_due")
    w.press(row["id"], "remind")
    w.after(31)
    assert w.press(row["id"], "remind.ok")["kind"] == "stale"
    assert w.notices() == []


# ---------------------------------------------------------------- core refuses

FAULTS = {
    ("bill_wait", "confirm"): "BEFORE UPDATE OF paid ON deals",
    ("bill_wait", "reject"): "BEFORE UPDATE OF bill_sent_at ON deals",
    ("premium_wait", "approve"): "BEFORE UPDATE OF status ON premium_requests",
    ("premium_wait", "reject"): "BEFORE UPDATE OF status ON premium_requests",
}


@pytest.mark.parametrize("signal,code", list(FAULTS))
def test_a_core_refusal_is_not_written_as_done(w, signal, code):
    _, aid, _, _ = w.ready(signal)
    w.press(aid, code)
    before = w.business()
    # RAISE(IGNORE): the core UPDATE wins zero rows, so admin_billing answers ok=False
    w.sql(f"CREATE TRIGGER core_fault {FAULTS[(signal, code)]} BEGIN SELECT RAISE(IGNORE); END")
    res = w.press(aid, code + ".ok")
    assert (res["ok"], res["kind"]) == (False, "stale"), "zero rows on a named request / bill time is `changed`"
    assert w.alert(aid)["status"] == "stale"
    assert w.business() == before
    assert not w.log()[-1]["ok"]


@pytest.mark.parametrize("signal,code", list(FAULTS))
def test_a_core_error_is_not_written_as_done(w, signal, code):
    _, aid, _, first = w.ready(signal)
    assert w.act(aid, code)["kind"] == "confirm"
    before = w.business()
    w.sql(f"CREATE TRIGGER core_fault {FAULTS[(signal, code)]} BEGIN SELECT RAISE(ABORT, 'core fault'); END")
    res = w.press(aid, code + ".ok")        # through the CLI: exit 0 and JSON, so the bot can edit the message
    assert (res["ok"], res["kind"]) == (False, "failed")
    assert flat(res["buttons"]) == flat(first), "the first buttons come back"
    assert w.alert(aid)["status"] == "open"
    assert w.business() == before
    assert not w.log()[-1]["ok"]
    w.sql("DROP TRIGGER core_fault")
    assert w.do(aid, code)["kind"] == "done", "failed can be tried again"
    assert len(w.notices()) == 1


# ---------------------------------------------------------------- two taps at the same time

def race_cli(w, monkeypatch, table, argv_a, argv_b):
    main = need("tgkit.ops_report", "main")
    race = Race().install(monkeypatch, table)
    head = ["--env", w.env]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rcs = race.run(lambda: main(head + argv_a), lambda: main(head + argv_b))
    return rcs, json_values(out.getvalue())


TABLES = {"bill_wait": ("ops_alerts", "deals"), "premium_wait": ("ops_alerts", "premium_requests"),
          "premium_due": ("ops_alerts", "brokers"), "fee_overdue": ("ops_alerts", "deals")}
RACES = [(s, c, t) for s, c in ACTIONS for t in TABLES[s]]


@pytest.mark.parametrize("signal,code,table", RACES)
def test_two_confirmations_at_the_same_time_make_one_broker_message(w, monkeypatch, signal, code, table):
    _, aid, _, _ = w.ready(signal)
    w.press(aid, code)
    argv = ["act", str(aid), code + ".ok", "--actor", str(ADMIN)]
    rcs, results = race_cli(w, monkeypatch, table, argv, argv)
    assert rcs == (0, 0)
    assert sorted(r["kind"] for r in results) == ["already", "done"]
    assert w.alert(aid)["status"] == "done"
    assert len(w.notices()) == 1
    if code == "confirm":
        assert w.sql("SELECT COUNT(*) AS n FROM deals WHERE paid=1")[0]["n"] == 1
    if code == "approve":
        assert broker_row(w.path, BROKER)["tier_expires_at"] == pytest.approx(w.t + 30 * DAY, abs=5)


def test_confirm_and_dismiss_at_the_same_time_have_one_winner(w, monkeypatch):
    deal, aid, _, _ = w.ready("bill_wait")
    w.press(aid, "confirm")
    rcs, results = race_cli(w, monkeypatch, "ops_alerts", ["act", str(aid), "confirm.ok", "--actor", str(ADMIN)],
                            ["act", str(aid), "dismiss", "--actor", str(ADMIN)])
    assert rcs == (0, 0)
    status = w.alert(aid)["status"]
    kinds = sorted(r["kind"] for r in results)
    if status == "done":
        assert kinds == ["already", "done"]
        assert deal_row(w.path, deal)["paid"] == 1 and len(w.notices()) == 1
    else:
        assert status == "dismissed" and kinds == ["already", "dismissed"]
        assert deal_row(w.path, deal)["paid"] == 0 and w.notices() == []


def test_alert_button_and_old_bill_button_at_the_same_time_tell_the_broker_once(w, monkeypatch):
    deal, aid, _, _ = w.ready("bill_wait")
    w.press(aid, "confirm")
    from account import admin_billing
    token = admin_billing.bill_token(deal_row(w.path, deal)["bill_sent_at"])  # OPSACT 2b
    rcs, _ = race_cli(w, monkeypatch, "deals", ["act", str(aid), "confirm.ok", "--actor", str(ADMIN)],
                      ["bill-confirm", deal, token])
    assert rcs == (0, 0)
    assert deal_row(w.path, deal)["paid"] == 1
    assert len(w.notices()) == 1


# ---------------------------------------------------------------- action log

def test_every_tap_is_logged_once_and_old_lines_never_change(w):
    deal, aid, _, _ = w.ready("bill_wait")
    steps = [("confirm", ADMIN, None), ("confirm.ok", STRANGER, False), ("zzz", ADMIN, False),
             ("back", ADMIN, None), ("confirm.ok", ADMIN, False), ("confirm", ADMIN, None),
             ("confirm.ok", ADMIN, True), ("confirm.ok", ADMIN, False), ("dismiss", ADMIN, False)]
    history = []
    for code, actor, ok in steps:
        w.after(3)
        w.act(aid, code, actor)
        log = w.log()
        assert log[:len(history)] == history, "ops_action_log is append-only"
        assert len(log) == len(history) + 1, f"{code}: exactly one line for one tap"
        line = log[-1]
        assert (line["alert_id"], line["actor_id"], line["at"]) == (aid, actor, w.t)
        assert line["action"].split(".")[0] == code.split(".")[0]
        if actor == ADMIN:
            assert line["signal"] == "bill_wait"
        if ok is not None:
            assert bool(line["ok"]) is ok, line
            assert str(line["result"] or "").strip(), line
        history = log
    w.scan()
    assert w.log() == history
    assert deal_row(w.path, deal)["paid"] == 1


def test_the_refusal_of_a_stranger_is_in_the_log_with_its_result(w):
    _, aid, _, _ = w.ready("premium_due")
    w.act(aid, "remind", STRANGER)
    line = w.log()[-1]
    assert (line["actor_id"], bool(line["ok"])) == (STRANGER, False)
    assert "not_admin" in str(line["result"])


def test_dismiss_stale_and_not_found_are_logged(w):
    import db
    deal, aid, _, _ = w.ready("bill_wait")
    w.press(999999, "dismiss")
    assert (w.log()[-1]["alert_id"], bool(w.log()[-1]["ok"])) == (999999, False)
    w.press(aid, "confirm")
    assert db.mark_deal_paid(deal, path=w.path)
    n = len(w.log())
    w.press(aid, "confirm.ok")
    assert len(w.log()) == n + 1 and not w.log()[-1]["ok"]
    _, other, _, _ = w.ready("premium_due")
    w.press(other, "dismiss")
    line = w.log()[-1]
    assert (line["alert_id"], line["action"], bool(line["ok"]), line["at"]) == (other, "dismiss", True, NOW)


# ---------------------------------------------------------------- act queues by itself (spec 2.4-9)

@pytest.mark.parametrize("signal,code", ACTIONS)
def test_a_direct_act_queues_exactly_one_message_and_returns_no_notice(w, signal, code):
    _, aid, _, _ = w.ready(signal)
    asked = w.act(aid, code)
    assert asked["kind"] == "confirm" and w.notices() == []
    done = w.act(aid, code + ".ok")
    assert set(done) == {"ok", "kind", "text", "buttons"}
    assert done["kind"] == "done"
    assert len(w.notices()) == 1
    assert w.act(aid, code + ".ok")["kind"] == "already"
    assert len(w.notices()) == 1


@pytest.mark.parametrize("code", ["confirm", "reject"])
def test_a_bill_time_with_a_fraction_still_matches(w, code):
    """key keeps whole seconds; the UPDATE must compare with the exact time stored in data."""
    w.bill(age=30 * HOUR + 0.25)
    row, _, _ = w.raised("bill_wait")
    assert w.do(row["id"], code)["kind"] == "done"
