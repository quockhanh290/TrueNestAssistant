"""OPSACT turn 4, spec-4 sections 4 and 6 (second half): the `run` result, tampered rows, recheck, action log, CLI,
SSH buttons, no message queued. Split from test_opsact_r4_actions.py to keep each file under 30 s.

RED on main (reason): account/ops_signals_system.py does not exist; then the `keep` / `run` additions to
account/ops_act.py (spec-4 section 6).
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


# ------------------------------------------------------------------ the run result

@pytest.mark.parametrize("signal,code,asks,op", RUNS)
def test_a_command_button_returns_a_whitelisted_run_and_keeps_the_alert_open(r4, signal, code, asks, op):
    aid, text, buttons = r4.ready(signal)
    res = tap(r4, aid, code, asks)
    assert (res["ok"], res["kind"]) == (True, "run"), res
    assert res["run"] == {"op": op, "target": TARGET[(signal, code)]}
    assert whitelisted(res["run"])
    assert r4.w.alert(aid)["status"] == "open"
    got = [(lab, d.rsplit(":", 1)[1]) for row in res["buttons"] for lab, d in row]
    assert got == buttons, "after a command the alert keeps its buttons"
    assert bare(res["text"]).startswith(bare(text) + "\n✓ ")   # same stamp line as turns 2-3


@pytest.mark.parametrize("signal,code,asks,op", RUNS)
def test_a_run_from_a_tampered_row_is_still_whitelisted(r4, signal, code, asks, op):
    aid, _, _ = r4.ready(signal)
    data = json.loads(r4.w.alert(aid)["data"] or "{}")
    data.update({k: POISON for k, v in data.items() if isinstance(v, str)})
    data.update({"target": POISON, "op": "shell", "unit": POISON})
    r4.w.sql("UPDATE ops_alerts SET data=? WHERE id=?", (json.dumps(data), aid))
    res = tap(r4, aid, code, asks)
    if "run" in res:
        assert whitelisted(res["run"]), res
        assert "radar" not in json.dumps(res["run"])


def test_the_condition_is_checked_again_before_a_command(r4):
    aid, _, _ = r4.ready("webapp_dev")
    assert r4.w.act(aid, "restart")["kind"] == "confirm"
    r4.mp.setenv("WEBAPP_DEV", "0")
    res = r4.w.act(aid, "restart.ok")
    assert res["kind"] == "stale" and "run" not in res
    assert r4.w.alert(aid)["status"] == "stale"


def test_every_press_is_in_the_action_log(r4):
    aid, _, _ = r4.ready("web_slow")
    r4.w.act(aid, "logs")
    r4.do(aid, "restart")
    r4.w.act(aid, "bogus")
    rows = [r for r in r4.w.log() if r["alert_id"] == aid]
    assert len(rows) >= 4
    assert {r["action"] for r in rows} >= {"logs", "restart", "restart.ok", "bogus"}


def test_the_cli_prints_the_run_as_one_json_value(r4):
    from opsact_r2_harness import json_values
    aid, _, _ = r4.ready("web_5xx")
    rc, out, err = r4.w.cli("act", aid, "logs", "--actor", ADMIN)
    assert rc == 0, err
    values = json_values(out)
    assert len(values) == 1 and set(values[0]) == {"ok", "kind", "text", "buttons", "run"}
    assert values[0]["run"] == {"op": "logs", "target": "web"}
    assert values[0]["text"].startswith("[Bản thử] ")


# ------------------------------------------------------------------ SSH buttons

def test_ssh_view_lists_the_logins_with_a_masked_ip_and_keeps_the_alert(r4):
    aid, text, buttons = r4.ready("ssh_login")
    res = r4.w.act(aid, "ssh_view")
    assert res["ok"] and "run" not in res
    assert r4.w.alert(aid)["status"] == "open"
    assert "203.0.113.x" in res["text"] and "SHA256:OddStran" in res["text"]
    assert [(lab, d.rsplit(":", 1)[1]) for row in res["buttons"] for lab, d in row] == buttons


def test_its_me_closes_the_alert_and_touches_no_ssh_setting(r4):
    import os
    aid, _, _ = r4.ready("ssh_login")
    config, known = r4.sshd.read_text(encoding="utf-8"), os.environ["OPS_SSH_KNOWN_FP"]
    calls = len(r4.sys.calls)
    res = r4.w.act(aid, "mine")
    assert (res["ok"], res["kind"]) == (True, "done") and "run" not in res
    assert r4.w.alert(aid)["status"] == "done"
    assert r4.sshd.read_text(encoding="utf-8") == config and os.environ["OPS_SSH_KNOWN_FP"] == known
    assert all(os.path.basename(c[0]) in ("journalctl", "systemctl") for c in r4.sys.calls[calls:])


def test_recheck_while_ssh_still_takes_passwords_keeps_the_alert(r4):
    aid, _, _ = r4.ready("ssh_password")
    res = r4.w.act(aid, "recheck")
    assert (res["ok"], res["kind"]) == (False, "failed")
    assert r4.w.alert(aid)["status"] == "open"


def test_recheck_after_hardening_closes_it(r4):
    aid, _, _ = r4.ready("ssh_password")
    r4.password_on(False)
    res = r4.w.act(aid, "recheck")
    assert res["kind"] == "stale"
    assert r4.w.alert(aid)["status"] == "stale"


# ------------------------------------------------------------------ nothing reaches a broker or a renter

def test_no_button_of_turn_4_queues_a_message(r4):
    seen = []
    for signal, code, asks, _ in ACTIONS:
        if signal in seen:
            continue
        seen.append(signal)
        r4.seed(signal)
    r4.w.scan()
    queued = len(r4.w.sql("SELECT id FROM outbox_notifications"))
    tapped = 0
    for signal, code, asks, _ in ACTIONS:
        rows = [r for r in r4.w.alerts(signal) if r["status"] == "open"]
        if not rows:
            continue
        tap(r4, rows[0]["id"], code, asks)
        tapped += 1
    assert tapped >= len({a[0] for a in ACTIONS}), "not an empty pass: every signal had an open alert to press"
    after = r4.w.sql("SELECT ntype, payload FROM outbox_notifications")
    assert len(after) == queued, [tuple(r) for r in after]
