"""OPSACT turn 4, spec-4 sections 4 and 6: pressing the security / reliability buttons through account.ops_act.act.

RED on main (reason): account/ops_signals_system.py does not exist (no alert to press); after it exists, the
`keep` and `run` additions to account/ops_act.py (spec-4 section 6) are what the run tests need.
"""
import json

import pytest

from opsact_r4_harness import (ACTIONS, ADMIN, LABELS, STRANGER, WHITELIST, need4, paragraphs, r4)  # noqa: F401

RUNS = [a for a in ACTIONS if a[3]]
TARGET = {("webapp_dev", "restart"): "web", ("queue_stuck", "restart"): "broker", ("queue_stuck", "logs"): "broker",
          ("web_slow", "restart"): "web", ("web_slow", "logs"): "web", ("web_5xx", "logs"): "web",
          ("web_5xx", "rollback"): None, ("restore_fail", "restore_test"): None,
          ("service_silent", "restart"): "broker", ("service_silent", "logs"): "broker"}
POISON = "radar-main;reboot"


def label_of(signal, code):
    return dict((c, lab) for lab, c in LABELS[signal])[code]


def bare(text):
    return text.removeprefix("[Bản thử] ")


def tap(r4, aid, code, asks):
    return r4.do(aid, code) if asks else r4.w.act(aid, code)


def whitelisted(run):
    return (isinstance(run, dict) and set(run) == {"op", "target"} and run["op"] in WHITELIST
            and run["target"] in WHITELIST[run["op"]])


# ------------------------------------------------------------------ the contract of the module

def test_the_module_declares_the_four_tables(r4):
    mod = need4()
    names = {rd.__name__ for rd in mod.READERS}
    signals = {a[0] for a in ACTIONS}
    assert signals <= names
    assert signals <= set(mod.TEXTS) and signals <= set(mod.LABELS)
    for signal, code, asks, _ in ACTIONS:
        entry = mod.ACTIONS.get((signal, code))
        assert entry is not None, (signal, code)
        assert bool(entry.get("confirm")) is asks, (signal, code)


@pytest.mark.parametrize("signal,code,asks,op", RUNS)
def test_a_run_never_carries_text_taken_from_data(r4, signal, code, asks, op):
    """Mutation guard: a module that copies a field of `data` into `run` fails here."""
    mod = need4()
    aid, _, _ = r4.ready(signal)
    data = json.loads(r4.w.alert(aid)["data"] or "{}")

    def poison(v):
        if isinstance(v, str):
            return POISON
        if isinstance(v, dict):
            return {k: poison(x) for k, x in v.items()}
        if isinstance(v, list):
            return [poison(x) for x in v]
        return v
    bad = {**poison(data), "op": "shell", "target": POISON, "argv": ["/bin/sh", "-c", "reboot"], "unit": POISON}
    res = mod.ACTIONS[(signal, code)]["run"](bad, ADMIN, r4.w.t, r4.w.path)
    if "run" in res:
        assert whitelisted(res["run"]), res
        assert "radar" not in json.dumps(res, ensure_ascii=False) and "reboot" not in json.dumps(res["run"])


# ------------------------------------------------------------------ who may press

@pytest.mark.parametrize("signal,code,asks,op", ACTIONS)
def test_only_the_admin_can_press_and_the_refusal_is_logged(r4, signal, code, asks, op):
    aid, _, _ = r4.ready(signal)
    before = r4.w.alert(aid)
    for c in (code, code + ".ok"):
        res = r4.w.act(aid, c, actor=STRANGER)
        assert (res["ok"], res["kind"]) == (False, "not_admin")
        assert "run" not in res
    assert r4.w.alert(aid) == before
    refused = [r for r in r4.w.log() if r["alert_id"] == aid and r["actor_id"] == STRANGER]
    assert len(refused) == 2 and not any(r["ok"] for r in refused)


# ------------------------------------------------------------------ asking first

@pytest.mark.parametrize("signal,code,asks,op", [a for a in ACTIONS if a[2]])
def test_a_command_with_consequences_asks_first_and_runs_nothing(r4, signal, code, asks, op):
    aid, text, _ = r4.ready(signal)
    res = r4.w.act(aid, code)
    assert (res["ok"], res["kind"]) == (True, "confirm"), res
    assert "run" not in res
    assert bare(res["text"]) == bare(text) + "\n\n" + f"Xác nhận «{label_of(signal, code)}»? Không hoàn tác được."
    assert [(lab, d.rsplit(":", 1)[1]) for row in res["buttons"] for lab, d in row] == [("Xác nhận", code + ".ok"),
                                                                                       ("Hủy", "back")]


@pytest.mark.parametrize("signal,code,asks,op", [a for a in ACTIONS if a[2]])
def test_ok_without_a_question_or_after_60_seconds_runs_nothing(r4, signal, code, asks, op):
    aid, _, _ = r4.ready(signal)
    res = r4.w.act(aid, code + ".ok")
    assert res["kind"] == "expired" and "run" not in res
    assert r4.w.act(aid, code)["kind"] == "confirm"
    r4.w.after(61)
    res = r4.w.act(aid, code + ".ok")
    assert res["kind"] == "expired" and "run" not in res


@pytest.mark.parametrize("signal,code,asks,op", [a for a in ACTIONS if a[2]])
def test_one_confirmation_runs_once(r4, signal, code, asks, op):
    aid, _, _ = r4.ready(signal)
    first = r4.do(aid, code)
    assert first["kind"] == "run"
    again = r4.w.act(aid, code + ".ok")
    assert "run" not in again and again["kind"] in ("expired", "already")
