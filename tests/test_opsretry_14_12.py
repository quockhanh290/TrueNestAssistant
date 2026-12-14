"""OPSRETRY 14/12: a Telegram ConnectError at ops-bot start must not end the process, and deploy.sh must not roll the
release back because systemd restarted a unit once (RestartSec=10) after a transient exit."""
import asyncio
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

import pytest
from telegram.error import InvalidToken, NetworkError
from telegram.ext import Application
from telegram.request import BaseRequest

ROOT = Path(__file__).resolve().parent.parent
DEPLOY = (ROOT / "deploy" / "vps" / "deploy.sh").read_text(encoding="utf-8").replace("\r\n", "\n")
GETME = (b'{"ok":true,"result":{"id":123,"is_bot":true,"first_name":"T","username":"t_bot"}}')


def _ops_bot():
    spec = importlib.util.spec_from_file_location("ops_bot_retry_test", ROOT / "deploy" / "vps" / "ops_bot" / "ops_bot.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def fast(monkeypatch):
    from telegram.ext._utils import networkloop
    real = asyncio.sleep

    async def quick(seconds, *a, **k):
        await real(0)

    monkeypatch.setattr(networkloop.asyncio, "sleep", quick)


def _builder(token):
    async def post_init(app):
        app.stop_running()
    return Application.builder().token("123:test").post_init(post_init).build()


@pytest.fixture(autouse=True)
def _restore_loop():
    yield
    asyncio.set_event_loop(None)


def test_connect_error_on_first_getme_is_retried_by_ptb_and_bot_runs(monkeypatch, fast):
    calls = []

    async def fake(self, url, *a, **k):
        calls.append(url)
        if len(calls) <= 3:
            raise NetworkError("httpx.ConnectError: TLS")
        return GETME

    monkeypatch.setattr(BaseRequest, "_request_wrapper", fake)
    mod, pauses = _ops_bot(), []
    assert mod.run_with_retry("t", sleep=pauses.append, build=_builder) == 0
    assert len(calls) == 4 and pauses == []          # PTB's own bootstrap retry absorbed it, no outer restart


def test_outer_restart_gets_a_fresh_event_loop(monkeypatch, fast):
    """Regression for 14/12 17:10: after run_polling raised, the next run_polling hit 'Event loop is closed'."""
    calls = []

    async def fake(self, url, *a, **k):
        calls.append(url)
        if len(calls) == 1:
            raise NetworkError("httpx.ConnectError: TLS")
        return GETME

    monkeypatch.setattr(BaseRequest, "_request_wrapper", fake)
    mod, pauses = _ops_bot(), []
    monkeypatch.setattr(mod, "BOOTSTRAP_RETRIES", 0)   # force the outer layer to do the retry
    assert mod.run_with_retry("t", sleep=pauses.append, build=_builder) == 0
    assert len(calls) == 2 and pauses == [2]


def test_invalid_token_ends_at_once(monkeypatch, fast):
    calls = []

    async def fake(self, url, *a, **k):
        calls.append(url)
        raise InvalidToken("bad token")

    monkeypatch.setattr(BaseRequest, "_request_wrapper", fake)
    mod, pauses = _ops_bot(), []
    with pytest.raises(InvalidToken):
        mod.run_with_retry("t", sleep=pauses.append, build=_builder)
    assert len(calls) == 1 and pauses == []


def test_start_passes_bootstrap_retries_to_run_polling():
    mod = _ops_bot()
    seen = {}

    class App:
        def run_polling(self, **kw):
            seen.update(kw)

    mod.run_with_retry("t", sleep=lambda s: None, build=lambda t: App())
    assert seen["bootstrap_retries"] == mod.BOOTSTRAP_RETRIES >= 5


# ------------------------------------------------------------------ deploy.sh: unit_settled
def _unit_settled_src():
    m = re.search(r"\nunit_settled\(\) \{\n.*?\n\}\n", DEPLOY, re.S)
    assert m, "deploy.sh has no unit_settled()"
    return m.group(0)


def _bash():
    """Git Bash, not the WSL launcher in System32 that may come first on PATH."""
    import shutil
    for c in (r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe"):
        if Path(c).exists():
            return c
    found = shutil.which("bash")
    if not found:
        pytest.skip("no bash")
    return found


def _judge(tmp_path, seq, **env):
    """Run unit_settled against a fake systemctl that replays `seq` ('state nrestarts' per is-active call)."""
    fake = tmp_path / "bin"
    fake.mkdir(exist_ok=True)
    (tmp_path / "seq").write_text("\n".join(seq) + "\n", encoding="utf-8", newline="\n")
    (tmp_path / "idx").write_text("0", encoding="utf-8")
    # builtins only (mapfile/read): every external command costs ~0.5 s under Git Bash on Windows
    (fake / "systemctl").write_text(f"""#!/bin/bash
D="{tmp_path.as_posix()}"
mapfile -t L < "$D/seq"; read -r i < "$D/idx"
n=${{#L[@]}}
case "$1" in
  is-active) i=$((i+1)); [ "$i" -gt "$n" ] && i=$n; echo "$i" > "$D/idx"; set -- ${{L[$((i-1))]}}; echo "$1" ;;
  show) [ "$i" -lt 1 ] && i=1; set -- ${{L[$((i-1))]}}; echo "$2" ;;
esac
""", encoding="utf-8", newline="\n")
    script = tmp_path / "t.sh"
    script.write_text(_unit_settled_src() + '\nunit_settled u\necho "rc=$?"\n', encoding="utf-8", newline="\n")
    import os
    e = dict(os.environ, PATH=f"{fake.as_posix()}:{os.environ['PATH']}", TN_SETTLE="0", TN_REVIVE_POLL="0", **env)
    done = subprocess.run([_bash(), str(script)], capture_output=True, text=True, env=e, timeout=90)
    m = re.search(r"rc=(\d+)", done.stdout)
    assert m, f"bash gave no verdict: rc={done.returncode} out={done.stdout!r} err={done.stderr!r}"
    return int(m.group(1)), done.stdout


def test_running_unit_passes(tmp_path):
    assert _judge(tmp_path, ["active 0"])[0] == 0


def test_one_transient_exit_then_systemd_restart_is_not_a_failure(tmp_path):
    # the 14/12 case: first check sees activating (auto-restart), then active after one restart
    rc, out = _judge(tmp_path, ["activating 0", "activating 0", "active 1", "active 1"])
    assert rc == 0, out


def test_crash_loop_still_fails(tmp_path):
    rc, out = _judge(tmp_path, ["activating 1", "active 2", "activating 2"])
    assert rc == 1 and "chet lien tuc" in out


def test_failed_state_fails_at_once(tmp_path):
    assert _judge(tmp_path, ["failed 0"])[0] == 1          # import error / StartLimit reached


def test_dies_again_during_confirmation_fails(tmp_path):
    assert _judge(tmp_path, ["activating 0", "active 1", "failed 1"])[0] == 1


def test_stuck_activating_gives_up(tmp_path):
    rc, out = _judge(tmp_path, ["activating 0"], TN_REVIVE_WAIT="1")
    assert rc == 1


def test_wait_healthy_uses_unit_settled_for_non_workers():
    body = DEPLOY[DEPLOY.index("\nwait_healthy() {"):]
    body = body[:body.index("\n}\n")]
    assert 'unit_settled "${UNITS[$i]}"' in body
    assert "systemctl is-active --quiet" not in body
