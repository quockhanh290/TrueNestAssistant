"""Test bot dieu hanh. Khong can mang / Telegram that / VPS. Khong import ung dung TrueNest."""
import ast
import asyncio
import importlib.util
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "ops_bot.py"
ADMIN = 4242
FAKE_TOKEN = "1234567890:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw9"

FAKE_TOOL = r'''
import os, sys
argv = sys.argv[1:]
with open(os.environ["OPS_FAKE_LOG"], "a", encoding="utf-8") as f:
    f.write(" ".join(argv) + "\n")
tag = argv[0] if argv else ""
if tag == "opsctl":
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "list":
        print("web-prod         web      truenest-web@prod.service      env=prod")
        print("broker-prod      broker   truenest-bot@prod.service      env=prod")
        print("renter-prod      renter   truenest-renter@prod.service   env=prod")
        print("broker-staging   broker   truenest-bot@staging.service   env=staging")
        print("ops              ops      truenest-ops.service           env=ops")
        if os.environ.get("FAKE_EVIL"):
            print("radar-sweep      worker   radar-sweep.service            env=prod")
    elif cmd == "status":
        print("web-prod         active    kind=web     pid=1")
        print("broker-prod      active    kind=broker  pid=2")
        print("renter-prod      failed    kind=renter  pid=0")
        print("ops              active    kind=ops     pid=3")
    elif cmd == "logs":
        if os.environ.get("FAKE_BIG"):
            print("x" * 10000)
        else:
            print("2026-11-13 INFO start")
            print("token=" + os.environ["FAKE_TOKEN"])
            print("url https://api.telegram.org/bot" + os.environ["FAKE_TOKEN"] + "/getMe")
    elif cmd == "restart":
        print("restarted " + argv[2])
elif tag == "sleep":
    import time; time.sleep(30)
else:
    print("ran " + " ".join(argv))
'''


def _load():
    spec = importlib.util.spec_from_file_location("ops_bot_under_test", SRC)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["ops_bot_under_test"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def ob(tmp_path, monkeypatch):
    mod = _load()
    tool = tmp_path / "fake_tool.py"
    tool.write_text(FAKE_TOOL, encoding="utf-8")
    calls = tmp_path / "calls.log"
    calls.write_text("", encoding="utf-8")
    monkeypatch.setenv("OPS_FAKE_LOG", str(calls))
    monkeypatch.setenv("FAKE_TOKEN", FAKE_TOKEN)
    monkeypatch.delenv("FAKE_BIG", raising=False)
    monkeypatch.delenv("FAKE_EVIL", raising=False)
    py = sys.executable
    var = tmp_path / "var"
    (var / "prod" / "logs").mkdir(parents=True)
    (var / "prod" / "logs" / "backup_r2.last_ok").write_text("2026-11-13 03:00:12\nkey\n", encoding="utf-8")
    cg = tmp_path / "cg"
    (cg / "truenest.slice").mkdir(parents=True)
    (cg / "truenest.slice" / "memory.current").write_text(str(300 * 1048576), encoding="utf-8")
    proc = tmp_path / "proc"
    proc.mkdir()
    (proc / "loadavg").write_text("0.10 0.20 0.30 1/100 999\n", encoding="utf-8")
    (proc / "meminfo").write_text("MemTotal: 4194304 kB\nMemAvailable: 2097152 kB\n", encoding="utf-8")
    mod.CFG = mod.Config(
        admin_id=ADMIN,
        opsctl=[py, str(tool), "opsctl"],
        deploy=[py, str(tool), "deploy"],
        backup=[py, str(tool), "backup"],
        restore=[py, str(tool), "restore"],
        tn_root=str(tmp_path / "root"), tn_var=str(var),
        cgroup_root=str(cg), proc_dir=str(proc), timeout=20, long_timeout=20,
    )
    mod.PENDING.clear()
    mod._calls = lambda: [ln for ln in calls.read_text(encoding="utf-8").splitlines() if ln]
    mod._tool = str(tool)
    return mod


class FakeMsg:
    def __init__(self):
        self.replies = []

    async def reply_text(self, text, reply_markup=None, **kw):
        self.replies.append((text, reply_markup))


class FakeQuery:
    def __init__(self, data):
        self.data = data
        self.answers = []
        self.edits = []

    async def answer(self, text=None, **kw):
        self.answers.append(text)

    async def edit_message_text(self, text, **kw):
        self.edits.append(text)


def upd(uid=ADMIN):
    return SimpleNamespace(effective_user=SimpleNamespace(id=uid), message=FakeMsg(), callback_query=None)


def ctx(*args):
    return SimpleNamespace(args=list(args))


def go(coro):
    return asyncio.run(coro)


def nonce_of(u):
    markup = u.message.replies[-1][1]
    return markup.inline_keyboard[0][0].callback_data.split(":", 1)[1]


def click(ob, action, nonce, uid=ADMIN):
    q = FakeQuery(f"{action}:{nonce}")
    u = SimpleNamespace(effective_user=SimpleNamespace(id=uid), message=None, callback_query=q)
    go(ob.on_callback(u, ctx()))
    return q


# ---------- nguoi la / admin ----------

def stranger_is_ignored(ob):
    u = upd(999)
    go(ob.cmd_status(u, ctx()))
    go(ob.cmd_restart(u, ctx("broker-prod")))
    return not u.message.replies and not ob._calls()


def test_stranger_ignored(ob):
    assert stranger_is_ignored(ob)


def test_mutation_no_admin_check_is_detected(ob, monkeypatch):
    monkeypatch.setattr(ob, "is_admin", lambda update: True)
    assert not stranger_is_ignored(ob)  # test_stranger_ignored se do


def test_stranger_callback_ignored(ob):
    u = upd()
    go(ob.cmd_restart(u, ctx("broker-prod")))
    n = nonce_of(u)
    q = click(ob, "ok", n, uid=999)
    assert not q.edits and not q.answers
    assert not any(c.startswith("opsctl restart") for c in ob._calls())


def test_missing_admin_id_refuses(ob, monkeypatch):
    with pytest.raises(ob.ConfigError):
        ob.load_config({})
    with pytest.raises(ob.ConfigError):
        ob.load_config({"ADMIN_TELEGRAM_ID": "abc"})
    with pytest.raises(ob.ConfigError):
        ob.load_config({"ADMIN_TELEGRAM_ID": "  "})
    assert ob.load_config({"ADMIN_TELEGRAM_ID": "123"}).admin_id == 123
    monkeypatch.delenv("ADMIN_TELEGRAM_ID", raising=False)
    monkeypatch.setenv("OPS_BOT_TOKEN", "x")
    assert ob.main() == 2  # tu choi khoi dong, khong poll


def test_missing_token_refuses(ob, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_ID", "5")
    monkeypatch.delenv("OPS_BOT_TOKEN", raising=False)
    assert ob.main() == 2


# ---------- don vi / env hop le ----------

def unit_probe(ob):
    """True neu moi ten xau bi chan truoc khi toi opsctl logs/restart."""
    for bad in ("radar-sweep", "gap-fwd", "radar-watchdog", "nope", "../etc", "web-prod;id", "BROKER"):
        go(ob.cmd_logs(upd(), ctx(bad)))
        go(ob.cmd_restart(upd(), ctx(bad)))
    return not any(c.startswith(("opsctl logs", "opsctl restart")) for c in ob._calls()) and not ob.PENDING


def test_unknown_and_radar_units_rejected(ob):
    assert unit_probe(ob)


def test_radar_rejected_even_if_registry_lists_it(ob, monkeypatch):
    monkeypatch.setenv("FAKE_EVIL", "1")
    assert "radar-sweep" in ob.registry_services()
    assert unit_probe(ob)


def test_mutation_unit_allowlist_removed_is_detected(ob, monkeypatch):
    monkeypatch.setattr(ob, "valid_unit", lambda n: n)
    assert not unit_probe(ob)


def test_env_validation(ob):
    assert ob.valid_env("prod") == "prod"
    assert ob.valid_env("staging") == "staging"
    assert ob.valid_env("ops") is None
    assert ob.valid_env("radar") is None
    assert ob.valid_env("prod;ls") is None


# ---------- xac nhan ----------

def test_restart_needs_confirm_and_runs_after(ob):
    u = upd()
    go(ob.cmd_restart(u, ctx("broker-prod")))
    assert not any(c.startswith("opsctl restart") for c in ob._calls())
    assert len(ob.PENDING) == 1
    q = click(ob, "ok", nonce_of(u))
    assert "opsctl restart broker-prod" in ob._calls()
    assert "restarted broker-prod" in q.edits[-1]
    assert not ob.PENDING
    # bam lan hai khong chay lai
    click(ob, "ok", nonce_of(u))
    assert ob._calls().count("opsctl restart broker-prod") == 1


def test_cancel_does_not_run(ob):
    u = upd()
    go(ob.cmd_restart(u, ctx("web-prod")))
    click(ob, "no", nonce_of(u))
    assert not any(c.startswith("opsctl restart") for c in ob._calls())


def expire_probe(ob, monkeypatch):
    """True neu xac nhan sau 61 giay KHONG chay lenh."""
    u = upd()
    go(ob.cmd_restart(u, ctx("broker-prod")))
    n = nonce_of(u)
    t0 = time.monotonic()
    monkeypatch.setattr(ob, "_now", lambda: t0 + 61)
    q = click(ob, "ok", n)
    return "opsctl restart broker-prod" not in ob._calls() and "Het han" in q.edits[-1]


def test_confirm_expires_after_60s(ob, monkeypatch):
    assert expire_probe(ob, monkeypatch)


def test_mutation_no_expiry_is_detected(ob, monkeypatch):
    monkeypatch.setattr(ob, "_sweep", lambda: None)
    # bo luon kiem han: take_pending khong con quet -> nonce het han van chay
    monkeypatch.setattr(ob, "take_pending", lambda nonce, uid: ob.PENDING.pop(nonce, None))
    assert not expire_probe(ob, monkeypatch)


def test_deploy_rollback_restore_need_confirm_and_argv_exact(ob, tmp_path):
    u = upd()
    go(ob.cmd_deploy(u, ctx("staging", "abc1234")))
    go(ob.cmd_deploy(u, ctx("prod")))
    go(ob.cmd_restore_test(u, ctx()))
    assert ob._calls() == [c for c in ob._calls() if c.startswith("opsctl list")]  # chua chay gi that
    assert len(ob.PENDING) == 3
    for n in list(ob.PENDING):
        click(ob, "ok", n)
    calls = ob._calls()
    assert "deploy abc1234 staging" in calls
    assert "deploy main prod" in calls
    assert "restore prod --latest" in calls


def test_deploy_bad_args_rejected(ob):
    for args in (("ops",), ("prod", "--evil"), ("prod", ";rm -rf /"), ("prod", "a b"), ("nope", "main"),
                 ("prod", "x" * 200), ()):
        go(ob.cmd_deploy(upd(), ctx(*args)))
    assert not ob.PENDING


def test_backup_runs_with_env_list_args(ob):
    u = upd()
    go(ob.cmd_backup(u, ctx()))
    assert "backup prod" in ob._calls()
    go(ob.cmd_backup(u, ctx("prod;id")))
    assert "backup prod;id" not in ob._calls()


def test_rollback_picks_previous_release(ob, tmp_path):
    root = Path(ob.cfg().tn_root)
    rel = root / "releases"
    cur = root / "app" / "current"
    cur.mkdir(parents=True)
    for i, h in enumerate(("aaaaaaaaaaaa", "bbbbbbbbbbbb", "cccccccccccc")):
        d = rel / h
        d.mkdir(parents=True)
        os.utime(d, (1000 + i * 100, 1000 + i * 100))
    try:
        os.symlink(rel / "cccccccccccc", cur / "prod", target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlink khong tao duoc tren may nay")
    assert ob.previous_release("prod") == "bbbbbbbbbbbb"
    u = upd()
    go(ob.cmd_rollback(u, ctx("prod")))
    click(ob, "ok", nonce_of(u))
    assert "deploy bbbbbbbbbbbb prod" in ob._calls()


# ---------- dau ra ----------

def leak_probe(ob):
    u = upd()
    go(ob.cmd_logs(u, ctx("broker-prod", "20")))
    text = u.message.replies[-1][0]
    return FAKE_TOKEN not in text and FAKE_TOKEN.split(":")[1] not in text


def test_token_masked_in_output(ob):
    assert leak_probe(ob)


def test_mutation_no_redact_is_detected(ob, monkeypatch):
    monkeypatch.setattr(ob, "redact", lambda t: t)
    assert not leak_probe(ob)


def test_long_output_truncated(ob, monkeypatch):
    monkeypatch.setenv("FAKE_BIG", "1")
    u = upd()
    go(ob.cmd_logs(u, ctx("broker-prod", "500")))
    text = u.message.replies[-1][0]
    assert len(text) < 3700
    assert "cat bot" in text


def test_logs_line_count_validated(ob):
    for n in ("0", "501", "abc", "-1"):
        go(ob.cmd_logs(upd(), ctx("broker-prod", n)))
    assert not any(c.startswith("opsctl logs") for c in ob._calls())
    go(ob.cmd_logs(upd(), ctx("broker-prod", "7")))
    assert "opsctl logs broker-prod 7" in ob._calls()


def test_timeout_returns_124(ob):
    rc, out = ob.run_cmd([sys.executable, ob._tool, "sleep"], timeout=0.5)
    assert rc == 124 and "het gio" in out


# ---------- lenh doc ----------

def test_status_usage_bots(ob):
    u = upd()
    go(ob.cmd_status(u, ctx()))
    t = u.message.replies[-1][0]
    assert "renter-prod" in t and "failed" in t
    assert "RAM: 2048 / 4096 MB" in t and "tai: 0.10 0.20 0.30" in t
    assert "sao luu prod: 2026-11-13 03:00:12" in t
    u = upd()
    go(ob.cmd_usage(u, ctx()))
    t = u.message.replies[-1][0]
    assert "truenest.slice: 300 MB" in t and "truenest-prod.slice: n/a" in t
    u = upd()
    go(ob.cmd_bots(u, ctx()))
    t = u.message.replies[-1][0]
    assert "Bot moi gioi" in t and "Bot leads (Radar)" in t and "khong dieu khien" in t


# ---------- ma nguon ----------

def test_no_shell_true_in_source():
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            for kw in node.keywords:
                if kw.arg == "shell":
                    bad.append(("shell kwarg", node.lineno))
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
            owner = f.value.id if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) else ""
            if owner == "os" and name in ("system", "popen"):
                bad.append((name, node.lineno))
            if name in ("eval", "exec"):
                bad.append((name, node.lineno))
            if owner == "subprocess" and name in ("getoutput", "getstatusoutput"):
                bad.append((name, node.lineno))
    assert not bad, bad


def test_source_never_reads_env_files_or_touches_radar():
    src = SRC.read_text(encoding="utf-8")
    assert "/etc/truenest" not in src
    assert "systemctl" not in src
    assert "read_text" in src and ".env\"" not in src  # chi doc last_ok / proc / cgroup
