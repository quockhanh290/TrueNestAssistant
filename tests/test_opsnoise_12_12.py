"""OPSNOISE 12/12 (Khanh duyet truoc): (a) khong bao «cau da dung» ngay sau deploy; (b) ops bot thu lai khi Telegram ConnectError."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from account import ops_signals_bridge as B

ROOT = Path(__file__).resolve().parent.parent
NOW = 1_800_000_000.0


@pytest.fixture
def dead(monkeypatch, tmp_path):
    monkeypatch.setenv("TRUENEST_ENV", "staging")
    monkeypatch.setenv("OPS_ALERT_DIR", str(tmp_path))
    monkeypatch.setattr(B, "_units", lambda env, registry=None: {"wa": "truenest-wa@staging"})
    monkeypatch.setattr(B, "_unit", lambda unit: {"UnitFileState": "enabled", "ActiveState": "inactive",
                                                 "NRestarts": "0", "StateChangeTimestampMonotonic": "555"})
    return tmp_path


def _dead_keys(now=NOW):
    return [r["key"] for r in B.bridge_service(now) if r["data"]["state"] == "dead"]


def test_dead_bridge_without_a_deploy_still_alerts(dead):
    assert _dead_keys() == ["bridge_service:wa:dead:555"]


def test_dead_bridge_during_a_deploy_is_silent(dead):
    (dead / "deploy-start-staging").write_text(str(int(NOW - 100)))
    assert _dead_keys() == []


def test_deploy_end_record_also_counts(dead):
    (dead / "deploy-staging.json").write_text(json.dumps({"hash": "abc", "env": "staging", "at": int(NOW - 200), "result": "ok"}))
    assert _dead_keys() == []


def test_bridge_still_dead_more_than_5_minutes_after_the_deploy_alerts(dead):
    (dead / "deploy-start-staging").write_text(str(int(NOW - 301)))
    (dead / "deploy-staging.json").write_text(json.dumps({"at": int(NOW - 301)}))
    assert _dead_keys() == ["bridge_service:wa:dead:555"]


def test_other_env_deploy_does_not_hide_this_env(dead):
    (dead / "deploy-start-prod").write_text(str(int(NOW - 10)))
    assert _dead_keys() == ["bridge_service:wa:dead:555"]


def test_deploy_script_writes_the_start_stamp_before_stopping():
    sh = (ROOT / "deploy" / "vps" / "deploy.sh").read_text(encoding="utf-8")
    assert sh.index("deploy-start-$ENVN") < sh.index("\nstop_all\n")


# ---------------------------------------------------------------- (b) ops bot start retry
def _ops_bot():
    spec = importlib.util.spec_from_file_location("ops_bot_under_test", ROOT / "deploy" / "vps" / "ops_bot" / "ops_bot.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod          # dataclasses in the module look themselves up here
    spec.loader.exec_module(mod)
    return mod


class _App:
    def __init__(self, fails):
        self.fails = fails
        self.runs = 0

    def run_polling(self, **kw):
        self.runs += 1
        if self.fails:
            self.fails -= 1
            from telegram.error import NetworkError
            raise NetworkError("httpx.ConnectError: All connection attempts failed")


def test_start_retries_with_pauses_then_runs():
    mod, app, pauses = _ops_bot(), _App(3), []
    assert mod.run_with_retry("t", sleep=pauses.append, build=lambda token: app) == 0
    assert app.runs == 4 and pauses == [2, 5, 10]


def test_start_gives_up_after_five_retries():
    from telegram.error import NetworkError
    mod, app, pauses = _ops_bot(), _App(99), []
    with pytest.raises(NetworkError):
        mod.run_with_retry("t", sleep=pauses.append, build=lambda token: app)
    assert app.runs == 6 and pauses == [2, 5, 10, 20, 30]


def test_other_errors_do_not_retry():
    mod, pauses = _ops_bot(), []

    class Boom:
        def run_polling(self, **kw):
            raise ValueError("bad")

    with pytest.raises(ValueError):
        mod.run_with_retry("t", sleep=pauses.append, build=lambda token: Boom())
    assert pauses == []
