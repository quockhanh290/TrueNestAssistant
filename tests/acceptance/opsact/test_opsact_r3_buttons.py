"""OPSACT turn 3, spec 2.4 applied to every new button (spec-3 sections 1, 2, 5): only the admin, ask first where
the contract says so, 60 seconds, exactly once under two taps, an undo button on the done line, every press logged.

RED on main (reason): account/ops_signals_ai.py, db/ai_budget_overrides.py, db.spam.admin_lock do not exist.
"""
import contextlib
import io
import re

import pytest

from opsact_r3_harness import (ACTIONS, ADMIN, BROKER, BROKER2, STRANGER, TOK_A, TOK_B, Calls, Race, json_values,  # noqa: F401
                               need, need3, r3)

STAMP = re.compile(r"\n✓ .+ · \d{2}:\d{2} \d{2}/\d{2}$")
UNDO_LABEL = {"ai_unlock": "Gỡ khoá AI", "share_on": "Bật lại dịch link", "unlock": "Gỡ khoá"}
IDS = [f"{s}-{c}" for s, c, _, _ in ACTIONS]


def effect(r3, signal, code, made):
    """The business state the button changes (compared before / after)."""
    ov = need3("db.ai_budget_overrides")
    if code in ("ai_lock",):
        who = BROKER2 if signal == "ai_spend" else BROKER
        return ov.ai_locked(who, now=r3.t, path=r3.path)
    if code == "cap_up":
        return ov.cap_raised(now=r3.t, path=r3.path)
    if code == "share_off":
        return (ov.share_disabled(TOK_A, now=r3.t, path=r3.path), ov.share_disabled(TOK_B, now=r3.t, path=r3.path))
    if code in ("lock", "unlock"):
        st = r3.sql("SELECT strikes, banned, muted_until FROM spam_strikes WHERE broker_id=?", (BROKER,))[0]
        return (st["strikes"], st["banned"], st["muted_until"] > r3.t)
    if code == "revoke":
        return r3.sql("SELECT revoked_at FROM report_penalties WHERE report_id=?", (made,))[0]["revoked_at"] is not None
    raise AssertionError(code)


def label_of(buttons, code):
    return next(label for label, c in buttons if c == code)


def finish(r3, aid, code, asks):
    if asks:
        first = r3.press(aid, code)
        assert first["kind"] == "confirm", first
        return r3.press(aid, code + ".ok")
    return r3.press(aid, code)


# ---------------------------------------------------------------- who

@pytest.mark.parametrize("signal,code,asks,undo", ACTIONS, ids=IDS)
def test_only_the_admin_can_press_and_the_refusal_is_logged(r3, signal, code, asks, undo):
    made, aid, _, _ = r3.ready(signal)
    before = effect(r3, signal, code, made)
    for actor in (STRANGER, BROKER):
        for c in (code, code + ".ok"):
            res = r3.act(aid, c, actor=actor)
            assert (res["ok"], res["kind"]) == (False, "not_admin")
    assert effect(r3, signal, code, made) == before
    assert r3.alert(aid)["status"] == "open"
    refused = [row for row in r3.log() if row["result"] == "not_admin"]
    assert len(refused) == 4 and all(row["ok"] == 0 for row in refused)
    assert {row["actor_id"] for row in refused} == {STRANGER, BROKER}


# ---------------------------------------------------------------- ask first / 60 seconds

@pytest.mark.parametrize("signal,code,asks,undo", [a for a in ACTIONS if a[2]], ids=[i for a, i in zip(ACTIONS, IDS) if a[2]])
def test_an_irreversible_button_asks_first_and_changes_nothing(r3, signal, code, asks, undo):
    made, aid, text, buttons = r3.ready(signal)
    before = effect(r3, signal, code, made)
    res = r3.press(aid, code)
    assert (res["ok"], res["kind"]) == (True, "confirm")
    assert res["text"] == text + "\n\n" + f"Xác nhận «{label_of(buttons, code)}»? Không hoàn tác được."
    from opsact_r3_harness import coded
    assert coded(res["buttons"], aid) == [("Xác nhận", code + ".ok"), ("Hủy", "back")]
    assert effect(r3, signal, code, made) == before
    assert r3.alert(aid)["status"] == "open"


@pytest.mark.parametrize("signal,code,asks,undo", [a for a in ACTIONS if a[2]], ids=[i for a, i in zip(ACTIONS, IDS) if a[2]])
def test_confirming_after_60_seconds_is_expired(r3, signal, code, asks, undo):
    made, aid, _, _ = r3.ready(signal)
    before = effect(r3, signal, code, made)
    assert r3.press(aid, code)["kind"] == "confirm"
    r3.after(61)
    res = r3.press(aid, code + ".ok")
    assert (res["ok"], res["kind"]) == (False, "expired")
    assert effect(r3, signal, code, made) == before
    assert r3.log()[-1]["result"] == "expired" and r3.log()[-1]["ok"] == 0


@pytest.mark.parametrize("signal,code,asks,undo", [a for a in ACTIONS if a[2]], ids=[i for a, i in zip(ACTIONS, IDS) if a[2]])
def test_ok_without_a_question_is_expired(r3, signal, code, asks, undo):
    made, aid, _, _ = r3.ready(signal)
    before = effect(r3, signal, code, made)
    assert r3.press(aid, code + ".ok")["kind"] == "expired"
    assert effect(r3, signal, code, made) == before


@pytest.mark.parametrize("signal,code,asks,undo", [a for a in ACTIONS if not a[2]], ids=[i for a, i in zip(ACTIONS, IDS) if not a[2]])
def test_a_reversible_button_acts_on_the_first_tap(r3, signal, code, asks, undo):
    made, aid, _, _ = r3.ready(signal)
    before = effect(r3, signal, code, made)
    res = r3.press(aid, code)
    assert (res["ok"], res["kind"]) == (True, "done")
    assert effect(r3, signal, code, made) != before


# ---------------------------------------------------------------- done

@pytest.mark.parametrize("signal,code,asks,undo", ACTIONS, ids=IDS)
def test_done_keeps_the_text_adds_the_result_and_offers_only_the_undo(r3, signal, code, asks, undo):
    made, aid, text, _ = r3.ready(signal)
    before = effect(r3, signal, code, made)
    res = finish(r3, aid, code, asks)
    assert (res["ok"], res["kind"]) == (True, "done"), res
    assert res["text"].startswith(text + "\n✓ ") and STAMP.search(res["text"])
    from opsact_r3_harness import coded
    assert coded(res["buttons"], aid) == ([(UNDO_LABEL[undo], undo)] if undo else [])
    assert effect(r3, signal, code, made) != before
    row = r3.alert(aid)
    assert (row["status"], row["action"], row["actor_id"]) == ("done", code, ADMIN)
    assert r3.log()[-1]["ok"] == 1 and r3.log()[-1]["action"] == code
    assert r3.notices() == [], "turn 3 sends nothing to a broker"


@pytest.mark.parametrize("signal,code,asks,undo", ACTIONS, ids=IDS)
def test_pressing_again_after_done_does_nothing(r3, signal, code, asks, undo):
    made, aid, _, _ = r3.ready(signal)
    finish(r3, aid, code, asks)
    after = effect(r3, signal, code, made)
    for c in (code, code + ".ok"):
        res = r3.press(aid, c)
        assert (res["ok"], res["kind"]) == (False, "already")
    assert effect(r3, signal, code, made) == after


# ---------------------------------------------------------------- undo

@pytest.mark.parametrize("signal,code,asks,undo", [a for a in ACTIONS if a[3]], ids=[i for a, i in zip(ACTIONS, IDS) if a[3]])
def test_undo_works_exactly_once_without_asking(r3, signal, code, asks, undo):
    made, aid, text, _ = r3.ready(signal)
    before = effect(r3, signal, code, made)
    finish(r3, aid, code, asks)
    res = r3.press(aid, undo)
    assert (res["ok"], res["kind"]) == (True, "undone"), res
    assert res["buttons"] == [] and STAMP.search(res["text"])
    restored = effect(r3, signal, code, made)
    if code == "lock":                        # the account was muted before the lock; the undo lifts every block
        assert restored[1:] == (0, False)
    else:
        assert restored == before
    again = r3.press(aid, undo)
    assert (again["ok"], again["kind"]) == (False, "already")
    rows = [row for row in r3.log() if row["action"] == undo]
    assert [row["ok"] for row in rows] == [1, 0]
    assert r3.alert(aid)["undone_at"] == pytest.approx(r3.t)


@pytest.mark.parametrize("signal,code,asks,undo", [a for a in ACTIONS if a[3]], ids=[i for a, i in zip(ACTIONS, IDS) if a[3]])
def test_undo_on_an_open_alert_is_a_bad_action(r3, signal, code, asks, undo):
    if (signal, undo) == ("spam_lock", "unlock"):
        pytest.skip("unlock is also a first-hand button of spam_lock")
    made, aid, _, _ = r3.ready(signal)
    before = effect(r3, signal, code, made)
    assert r3.press(aid, undo)["kind"] == "bad_action"
    assert effect(r3, signal, code, made) == before


def test_an_undo_code_of_another_action_is_refused(r3):
    _, aid, _, _ = r3.ready("ai_spend")
    r3.do(aid, "cap_up")
    res = r3.press(aid, "ai_unlock")
    assert res["ok"] is False and res["kind"] in ("bad_action", "already")
    need3("db.ai_budget_overrides")


# ---------------------------------------------------------------- two taps at the same time

def race_cli(r3, monkeypatch, argv_a, argv_b):
    main = need("tgkit.ops_report", "main")
    race = Race().install(monkeypatch, "ops_alerts")
    head = ["--env", r3.env]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rcs = race.run(lambda: main(head + argv_a), lambda: main(head + argv_b))
    return rcs, json_values(out.getvalue())


@pytest.mark.parametrize("signal,code,asks,undo", ACTIONS, ids=IDS)
def test_two_taps_at_the_same_time_act_once(r3, monkeypatch, signal, code, asks, undo):
    made, aid, _, _ = r3.ready(signal)
    final = code + ".ok" if asks else code
    if asks:
        assert r3.press(aid, code)["kind"] == "confirm"
    argv = ["act", str(aid), final, "--actor", str(ADMIN)]
    if code == "revoke":
        from db import share
        counter = Calls(share.revoke_report_penalty)
    else:
        counter = contextlib.nullcontext()
    with counter:
        rcs, results = race_cli(r3, monkeypatch, argv, argv)
    assert rcs == (0, 0)
    assert sorted(r["kind"] for r in results) == ["already", "done"]
    assert r3.alert(aid)["status"] == "done"
    if code == "revoke":
        assert counter.n == 1
    else:
        wins = [a for a in r3.audit() if a["action"] == code and a["ok"] == 1]
        assert len(wins) == 1, r3.audit()


def test_two_undo_taps_at_the_same_time_undo_once(r3, monkeypatch):
    _, aid, _, _ = r3.ready("ai_new_broker")
    r3.press(aid, "ai_lock")
    argv = ["act", str(aid), "ai_unlock", "--actor", str(ADMIN)]
    rcs, results = race_cli(r3, monkeypatch, argv, argv)
    assert sorted(r["kind"] for r in results) == ["already", "undone"]
    assert len([a for a in r3.audit() if a["action"] == "ai_unlock" and a["ok"] == 1]) == 1


# ---------------------------------------------------------------- revoke calls the shared function once

def test_revoke_calls_revoke_report_penalty_exactly_once(r3):
    from db import share
    rid, aid, _, _ = r3.ready("report_fake")
    with Calls(share.revoke_report_penalty) as calls:
        assert r3.press(aid, "revoke")["kind"] == "confirm"
        assert calls.n == 0
        assert r3.press(aid, "revoke.ok")["kind"] == "done"
        assert r3.press(aid, "revoke.ok")["kind"] == "already"
    assert calls.n == 1
    assert r3.sql("SELECT revoked_at FROM report_penalties WHERE report_id=?", (rid,))[0]["revoked_at"] is not None
