"""OPSACT turn 2, spec 2.5: `python -m tgkit.ops_report --env E act-scan` and `... act <id> <code> --actor <id>`.

RED on main (reason): the two commands do not exist (argparse exit 2).
main() runs inside pytest. Two tests also start real processes (temp DB, fake clock, network blocked in the child).
"""
import json
import os
import subprocess
import sys
import textwrap
import time

import pytest

from opsact_r2_harness import ADMIN, BROKER, BROKER_TOKEN, DAY, NOW, OPS_TOKEN, ROOT, coded, json_values


def scan_cli(w):
    rc, out, err = w.cli("act-scan")
    assert out, f"OPSACT r2: `act-scan` CLI exit {rc}, no JSON: {err}"
    values = json_values(out)
    assert len(values) == 1, out
    return rc, values[0]


def test_act_scan_prints_the_scan_result_and_sends_through_the_ops_bot(w):
    w.bill()
    w.request()
    rc, res = scan_cli(w)
    assert rc == 0
    assert res == {"created": 2, "sent": 2, "failed": 0, "stale": 0}
    assert [t for t, _, _ in w.wire.calls] == [OPS_TOKEN, OPS_TOKEN]
    assert all(p["text"].startswith("[Bản thử] ") for _, _, p in w.wire.calls)
    assert scan_cli(w) == (0, {"created": 0, "sent": 0, "failed": 0, "stale": 0})
    assert len(w.wire.calls) == 2


def test_act_scan_with_nothing_to_report_exits_0(w):
    assert scan_cli(w) == (0, {"created": 0, "sent": 0, "failed": 0, "stale": 0})
    assert w.wire.calls == []


def test_act_scan_exits_1_when_a_send_failed(w):
    w.bill()
    w.wire.fail = True
    assert scan_cli(w) == (1, {"created": 1, "sent": 0, "failed": 1, "stale": 0})
    assert [t for t, _, _ in w.wire.calls] == [OPS_TOKEN], "no fallback to the broker bot"
    w.wire.fail = False
    assert scan_cli(w) == (0, {"created": 0, "sent": 1, "failed": 0, "stale": 0})


def test_act_scan_without_ops_token_exits_1_and_never_uses_the_broker_bot(w, monkeypatch):
    monkeypatch.delenv("OPS_BOT_TOKEN")
    w.bill()
    rc, res = scan_cli(w)
    assert (rc, res["sent"], res["failed"]) == (1, 0, 1)
    assert w.wire.calls == []
    assert BROKER_TOKEN not in json.dumps(res)


@pytest.mark.parametrize("env", ["prod", "staging", "a" * 21])
def test_buttons_carry_the_environment(w, env):
    w.use_env(env)
    w.bill()
    assert scan_cli(w)[0] == 0
    aid = w.alerts()[0]["id"]
    markup = w.wire.calls[0][2]["reply_markup"]["inline_keyboard"]
    data = [b["callback_data"] for row in markup for b in row]
    assert data == [f"act:{env}:{aid}:{c}" for c in ("confirm", "reject", "dismiss")]
    assert coded(w.press(aid, "confirm")["buttons"], aid, env) == [("Xác nhận", "confirm.ok"), ("Hủy", "back")]


def test_act_prints_json_and_queues_the_notice_once(w):
    _, aid, _, _ = w.ready("bill_wait")
    asked = w.press(aid, "confirm")
    assert asked["kind"] == "confirm" and w.notices() == []
    done = w.press(aid, "confirm.ok")
    assert (done["ok"], done["kind"]) == (True, "done")
    assert "notice" not in done
    assert [n["broker_id"] for n in w.notices()] == [BROKER]
    assert w.press(aid, "confirm.ok")["kind"] == "already"
    assert len(w.notices()) == 1
    assert w.wire.calls == []


def test_refusals_are_json_with_exit_0_so_the_bot_can_edit_the_message(w):
    _, aid, _, _ = w.ready("bill_wait")
    # w.press itself asserts exit 0 and the JSON shape
    assert w.press(999999, "dismiss")["kind"] == "not_found"
    assert w.press(aid, "zzz")["kind"] == "bad_action"
    assert w.press(aid, "confirm.ok")["kind"] == "expired"
    assert w.press(aid, "dismiss", actor=4242)["kind"] == "not_admin"


@pytest.mark.parametrize("argv", [["act"], ["act", "1"], ["act", "{id}", "dismiss"],
                                  ["act", "{id}", "dismiss", "--actor"], ["act", "{id}", "dismiss", "--actor", "x"],
                                  ["act", "{id};id", "dismiss", "--actor", str(ADMIN)],
                                  ["act", "x", "dismiss", "--actor", str(ADMIN)]])
def test_bad_arguments_exit_2_and_change_nothing(w, argv):
    _, aid, _, _ = w.ready("bill_wait")
    before = (w.alert(aid), w.business())
    rc, out, _ = w.cli(*[a.replace("{id}", str(aid)) for a in argv])
    assert (rc, out) == (2, "")
    assert (w.alert(aid), w.business()) == before
    assert w.press(aid, "dismiss")["kind"] == "dismissed"      # the good form does work


# ---------------------------------------------------------------- real processes

CHILD = textwrap.dedent("""
    import os, socket, sqlite3, sys, time
    root, go, ready, stamp, db_dir = sys.argv[1:6]
    real_connect = sqlite3.connect
    def temp_db_only(database, *a, **kw):
        # this process may open the test DB and nothing else, whatever the app's config says
        name = os.fspath(database)
        if name.startswith("file:"):
            name = name[5:].split("?")[0]
        if os.path.normcase(os.path.dirname(os.path.abspath(name))) != os.path.normcase(os.path.abspath(db_dir)):
            raise AssertionError("child tried to open a DB outside the test folder: " + name)
        return real_connect(database, *a, **kw)
    sqlite3.connect = temp_db_only
    sys.path.insert(0, root)
    def refuse(*a, **kw):
        raise AssertionError("child tried the network")
    socket.socket.connect = refuse
    from tgkit import ops_report
    if go != "-":
        from account import ops_act  # both children import before the start signal
        open(ready, "w").close()
        until = time.monotonic() + 15
        while not os.path.exists(go):
            if time.monotonic() > until:
                sys.exit(9)
            time.sleep(0.005)
    time.time = lambda: float(stamp)
    ops_report._now = lambda: float(stamp)
    sys.exit(ops_report.main(sys.argv[6:]))
""")


def child(w, tmp_path, go, name, argv, environ):
    return subprocess.Popen([sys.executable, "-c", CHILD, str(ROOT), str(go), str(tmp_path / name), repr(float(w.t)),
                             os.path.dirname(w.path), *argv],
                            cwd=str(tmp_path), env=environ, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, encoding="utf-8")


def child_environ(w, **extra):
    out = {k: v for k, v in os.environ.items()
           if k not in ("BOT_DB_PATH", "ADMIN_TELEGRAM_ID", "OPS_BOT_TOKEN", "TELEGRAM_BOT_TOKEN", "BOT_TOKEN")}
    out.update(PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", TRUENEST_ENV="staging",
               OPS_BOT_TOKEN="", TELEGRAM_BOT_TOKEN="", BOT_TOKEN="")
    out.update(extra)
    return out


def test_two_processes_confirming_at_once_make_one_broker_message(w, tmp_path):
    _, aid, _, _ = w.ready("bill_wait")
    assert w.press(aid, "confirm")["kind"] == "confirm"
    w.after(5)
    environ = child_environ(w, BOT_DB_PATH=w.path, ADMIN_TELEGRAM_ID=str(ADMIN))
    go = tmp_path / "go"
    argv = ["--env", "staging", "act", str(aid), "confirm.ok", "--actor", str(ADMIN)]
    procs = [child(w, tmp_path, go, f"ready{i}", argv, environ) for i in range(2)]
    try:
        until = time.monotonic() + 15
        while not all((tmp_path / f"ready{i}").exists() for i in range(2)):
            assert time.monotonic() < until, "the child processes did not start"
            assert all(p.poll() is None for p in procs), "a child died before the start"
            time.sleep(0.02)
        go.write_text("go")
        results = [p.communicate(timeout=10) for p in procs]
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
                p.communicate()
    assert [p.returncode for p in procs] == [0, 0], results
    assert sorted(json.loads(out)["kind"] for out, _ in results) == ["already", "done"]
    assert len(w.notices()) == 1


def test_act_reads_the_env_file_before_the_app_config(w, tmp_path):
    """A question asked in one process is answered in another: nothing lives in RAM."""
    _, aid, _, _ = w.ready("premium_due")
    env_file = tmp_path / "staging.env"
    env_file.write_text(f"BOT_DB_PATH={w.path}\nADMIN_TELEGRAM_ID={ADMIN}\n", encoding="utf-8")
    argv = ["--env-file", str(env_file), "--env", "staging", "act", str(aid), "remind", "--actor", str(ADMIN)]
    proc = child(w, tmp_path, "-", "unused", argv, child_environ(w))
    try:
        out, err = proc.communicate(timeout=20)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.communicate()
    assert proc.returncode == 0, err
    assert json.loads(out)["kind"] == "confirm"
    w.at(NOW + 59)
    assert w.press(aid, "remind.ok")["kind"] == "done"
    assert len(w.notices()) == 1
    assert w.alert(aid)["decided_at"] < NOW + DAY


def test_warnings_go_to_stderr_and_stdout_stays_json(w, tmp_path):
    w.bill()
    w.sql("ALTER TABLE premium_requests RENAME TO premium_requests_broken")      # one signal cannot be read
    proc = child(w, tmp_path, "-", "unused", ["--env", "staging", "act-scan"],
                 child_environ(w, BOT_DB_PATH=w.path, ADMIN_TELEGRAM_ID=str(ADMIN)))
    try:
        out, err = proc.communicate(timeout=20)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.communicate()
    values = json_values(out) if out.strip() else []
    assert len(values) == 1, (out, err)
    assert set(values[0]) == {"created", "sent", "failed", "stale"}
    assert proc.returncode == 1 and values[0]["failed"] == 1
