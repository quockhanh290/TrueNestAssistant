"""OPSACT turn 4, spec-4 sections 5 and 7: the ops bot runs a whitelisted command that `act` names, and the
ops-act unit can read the journal.

RED on main (reason): on_act_callback refuses any result with a key besides ok/kind/text/buttons ("Không chạy được")
and has no `run` step, so no opsctl/restore/deploy command is ever started; the unit has no SupplementaryGroups.
subprocess.run is the fake (argv list only), so the real run_act / run_cmd are what runs.
"""
import json
import logging
import re
from types import SimpleNamespace

import pytest

from opsact_r2_harness import ADMIN, ROOT, STRANGER, load_ops_bot, ops_cb, run

TOOL = "/x/opsreport"
OPSCTL = "/x/bin/opsctl"
DEPLOY = "/x/bin/deploy.sh"
RESTORE = "/x/bin/restore_r2.sh"
FAKE_TOKEN = "123456789:TEST_TOKEN_opsact_r4_aaaaaaaaaaaaaaaaaaaa"
SECRET = "987654321:AAHsecretsecretsecretsecretsecret12345"
TEXT = "🐢 Web chậm: p95 3.500 ms trên 20 yêu cầu.\n\nNếu bỏ mặc: mini app treo, người dùng bỏ.\n\nNên làm: xem log."
REGISTRY = "".join(f"{k}-{e:<10} {k:<8} truenest-{u}@{e}.service env={e}\n"
                   for e in ("prod", "staging") for k, u in (("web", "web"), ("broker", "bot"), ("renter", "renter")))
COMMANDS = (OPSCTL, DEPLOY, RESTORE)


class Host:
    def __init__(self):
        self.calls, self.kw = [], []
        self.result = {}
        self.rc = {"restart": 0, "logs": 0, "deploy": 0, "restore": 0}

    def __call__(self, argv, *a, **kw):
        if isinstance(argv, (str, bytes)) or kw.get("shell"):
            raise AssertionError(f"OPSACT r4: subprocess with a shell or a string: {argv!r}")
        argv = [str(x) for x in argv]
        self.calls.append(argv)
        self.kw.append(kw)
        rc, out = 1, ""
        if argv[0] == TOOL:
            rc, out = 0, json.dumps(self.result, ensure_ascii=False)
        elif argv[:2] == [OPSCTL, "list"]:
            rc, out = 0, REGISTRY
        elif argv[:2] == [OPSCTL, "restart"]:
            rc, out = self.rc["restart"], "da restart"
        elif argv[:2] == [OPSCTL, "logs"]:
            rc, out = self.rc["logs"], f"log line one\ntoken {SECRET} leaked\nlog line three"
        elif argv[0] == DEPLOY:
            rc, out = self.rc["deploy"], "deploy ok"
        elif argv[0] == RESTORE:
            rc, out = self.rc["restore"], "restore verify ok"
        text = kw.get("text") or kw.get("universal_newlines") or kw.get("encoding") or kw.get("errors")
        return SimpleNamespace(returncode=rc, stdout=out if text else out.encode(), stderr="" if text else b"")

    def commands(self):
        return [c for c in self.calls if c[0] in COMMANDS and c[1:2] != ["list"]]


@pytest.fixture
def ob(no_network, monkeypatch):
    import subprocess
    mod = load_ops_bot("ops_bot_opsact_r4_acc")
    mod.CFG = mod.load_config({"ADMIN_TELEGRAM_ID": str(ADMIN), "OPSREPORT_PATH": TOOL, "OPSCTL_PATH": OPSCTL,
                               "OPS_BIN_DIR": "/x/bin", "OPS_DEFAULT_ENV": "staging"})
    mod.host = Host()
    monkeypatch.setattr(subprocess, "run", mod.host)
    monkeypatch.setattr(mod, "previous_release", lambda env: "aaaaaaa1")
    return mod


def result(run_value, kind="run", ok=True):
    out = {"ok": ok, "kind": kind, "text": TEXT + "\n\n✓ Đã gửi lệnh · 00:30 22/11",
           "buttons": [[["Khởi động lại web", "act:staging:7:restart"], ["Xem log", "act:staging:7:logs"]],
                       [["Bỏ qua", "act:staging:7:dismiss"]]]}
    if run_value is not ...:
        out["run"] = run_value
    return out


def handler(ob, data):
    from telegram.ext import CallbackQueryHandler
    app = ob.build_app(FAKE_TOKEN)
    for group in sorted(app.handlers):
        for h in app.handlers[group]:
            if isinstance(h, CallbackQueryHandler) and h.pattern is not None and h.pattern.match(data):
                return h.callback
    pytest.fail("no act: handler")


def tap(ob, data, uid=ADMIN):
    update, q = ops_cb(uid, data)
    q.message.text = TEXT
    run(handler(ob, data)(update, SimpleNamespace(args=[], bot=None, user_data={}, bot_data={})))
    return q


def said(q):
    return [a or "" for a, _ in q.answers] + [t or "" for t, _ in q.message.replies] + [t or "" for t, _ in q.edits]


# ------------------------------------------------------------------ the whitelisted commands

@pytest.mark.parametrize("env,data,run_value,argv", [
    ("staging", "act:staging:7:restart.ok", {"op": "restart", "target": "web"}, [OPSCTL, "restart", "web-staging"]),
    ("prod", "act:prod:7:restart.ok", {"op": "restart", "target": "broker"}, [OPSCTL, "restart", "broker-prod"]),
    ("staging", "act:staging:7:logs", {"op": "logs", "target": "renter"}, [OPSCTL, "logs", "renter-staging", "50"]),
    ("staging", "act:staging:7:rollback.ok", {"op": "rollback", "target": None}, [DEPLOY, "aaaaaaa1", "staging"]),
    ("prod", "act:prod:7:restore_test.ok", {"op": "restore_test", "target": None}, [RESTORE, "prod", "--latest"]),
])
def test_a_run_result_starts_exactly_that_command_as_an_argument_list(ob, env, data, run_value, argv):
    ob.host.result = result(run_value)
    tap(ob, data)
    assert ob.host.calls[0][0] == TOOL
    assert ob.host.commands() == [argv]
    for kw in ob.host.kw:
        assert not kw.get("shell")
        assert kw.get("timeout"), "every command needs a timeout"


def test_the_message_shows_the_act_text_and_buttons(ob):
    ob.host.result = result({"op": "restart", "target": "web"})
    q = tap(ob, "act:staging:7:restart.ok")
    assert q.edits, "the alert message must be edited"
    first_text, kw = q.edits[0]
    assert TEXT in first_text
    board = kw.get("reply_markup").to_dict()["inline_keyboard"]
    assert [b["callback_data"] for row in board for b in row] == ["act:staging:7:restart", "act:staging:7:logs",
                                                                  "act:staging:7:dismiss"]


def test_the_command_and_its_exit_code_are_audited(ob, caplog):
    ob.host.result = result({"op": "restart", "target": "web"})
    with caplog.at_level(logging.INFO):
        tap(ob, "act:staging:7:restart.ok")
    assert "act-run staging 7 restart web ma=0" in caplog.text


def test_a_failing_command_is_reported_with_its_code(ob):
    ob.host.result = result({"op": "restart", "target": "web"})
    ob.host.rc["restart"] = 3
    q = tap(ob, "act:staging:7:restart.ok")
    assert any(re.search(r"m[aã] 3\b", s) for s in said(q)), said(q)


def test_logs_come_back_as_a_new_message_redacted(ob):
    ob.host.result = result({"op": "logs", "target": "web"})
    q = tap(ob, "act:staging:7:logs")
    replies = [t for t, _ in q.message.replies]
    assert any("log line one" in t for t in replies), replies
    assert not any(SECRET in s for s in said(q))


def test_no_previous_release_runs_no_deploy(ob, monkeypatch):
    monkeypatch.setattr(ob, "previous_release", lambda env: None)
    ob.host.result = result({"op": "rollback", "target": None})
    tap(ob, "act:staging:7:rollback.ok")
    assert ob.host.commands() == []


# ------------------------------------------------------------------ what never runs

@pytest.mark.parametrize("data,run_value", [
    ("act:staging:7:restart", {"op": "restart", "target": "web"}),            # consequence without .ok
    ("act:staging:7:rollback", {"op": "rollback", "target": None}),
    ("act:staging:7:restore_test", {"op": "restore_test", "target": None}),
    ("act:staging:7:logs", {"op": "restart", "target": "web"}),               # pressed logs, told to restart
    ("act:staging:7:dismiss", {"op": "logs", "target": "web"}),
    ("act:staging:7:shell.ok", {"op": "shell", "target": "web"}),
    ("act:staging:7:restart.ok", {"op": "restart", "target": "radar"}),
    ("act:staging:7:restart.ok", {"op": "restart", "target": "radar-main"}),
    ("act:staging:7:restart.ok", {"op": "restart", "target": "web-staging;reboot"}),
    ("act:staging:7:restart.ok", {"op": "restart", "target": "../../bin/sh"}),
    ("act:staging:7:restart.ok", {"op": "restart", "target": None}),
    ("act:staging:7:restart.ok", {"op": "restart", "target": "web", "argv": ["/bin/sh", "-c", "reboot"]}),
    ("act:staging:7:restart.ok", {"op": "restart", "target": "web", "unit": "radar-main"}),
    ("act:staging:7:restart.ok", {"op": "restart"}),
    ("act:staging:7:restart.ok", "restart web-staging"),
    ("act:staging:7:restart.ok", ["restart", "web"]),
    ("act:staging:7:logs", {"op": "logs", "target": None}),
    ("act:staging:7:rollback.ok", {"op": "rollback", "target": "web"}),
    ("act:staging:7:restore_test.ok", {"op": "restore_test", "target": "/etc/shadow"}),
])
def test_anything_off_the_whitelist_runs_nothing(ob, data, run_value):
    ob.host.result = result(run_value)
    q = tap(ob, data)
    assert ob.host.commands() == [], ob.host.calls
    assert any(show for _, show in q.answers), "the admin must be told why nothing ran"


@pytest.mark.parametrize("kind,ok", [("confirm", True), ("done", True), ("failed", False), ("stale", False),
                                     ("not_admin", False), ("expired", False)])
def test_only_a_run_result_starts_a_command(ob, kind, ok):
    ob.host.result = result({"op": "restart", "target": "web"}, kind=kind, ok=ok)
    tap(ob, "act:staging:7:restart.ok")
    assert ob.host.commands() == []


def test_a_stranger_starts_nothing_at_all(ob):
    ob.host.result = result({"op": "restart", "target": "web"})
    tap(ob, "act:staging:7:restart.ok", uid=STRANGER)
    assert ob.host.calls == []


def test_the_old_four_key_result_still_works(ob):
    ob.host.result = result(...)
    ob.host.result["kind"] = "done"
    q = tap(ob, "act:staging:7:confirm.ok")
    assert ob.host.commands() == []
    assert q.edits and not any("Không chạy được" in s for s in said(q))


def test_no_op_touches_ssh_or_keys():
    src = (ROOT / "deploy" / "vps" / "ops_bot" / "ops_bot.py").read_text(encoding="utf-8")
    for word in ("authorized_keys", "sshd_config", "chpasswd", "usermod"):
        assert word not in src, word


# ------------------------------------------------------------------ the unit

def directives(name):
    section, out = "", {}
    for line in (ROOT / "deploy" / "vps" / name).read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith(("#", ";")):
            continue
        if s.startswith("["):
            section = s.strip("[]")
        elif "=" in s:
            k, v = s.split("=", 1)
            out.setdefault((section, k.strip()), []).append(v.strip())
    return out


def test_ops_act_unit_reads_the_journal_through_the_group_only():
    d = directives("truenest-ops-act@.service")
    groups = " ".join(d.get(("Service", "SupplementaryGroups"), [])).split()
    assert groups == ["systemd-journal"], groups
    assert d[("Service", "User")] == ["truenest"] and d[("Service", "Group")] == ["truenest"]
    for key in ("AmbientCapabilities", "CapabilityBoundingSet", "ExecStartPre", "ExecStartPost", "PermissionsStartOnly"):
        assert ("Service", key) not in d, key
    assert not any(v.startswith("+") or v.startswith("!") for v in d[("Service", "ExecStart")])
