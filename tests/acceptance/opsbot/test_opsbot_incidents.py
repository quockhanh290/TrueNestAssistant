"""OPSBOT spec 2: one message per incident + one on recovery, the CLI, and the VPS wiring.

All RED on main: tgkit.admin_notify (incident/resolve/main) does not exist, and the unit files / disk_guard.sh do
not call it yet.
"""
import os
import pathlib
import time

import pytest

from opsbot_harness import ADMIN, OPS_TOKEN, ROOT, base_env, need, wire  # noqa: F401

VPS = ROOT / "deploy" / "vps"


@pytest.fixture
def ops(wire, monkeypatch):
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    return wire


def texts(w):
    return [c[2]["text"] for c in w.calls]


def test_incident_is_sent_once_then_resolve_once_then_a_new_incident_again(ops):
    an = need("tgkit.admin_notify")
    assert an.incident("disk", "⚠️ đầy") is True
    assert an.incident("disk", "⚠️ đầy") is True          # already reported: True, nothing sent
    assert texts(ops) == ["⚠️ đầy"]
    assert an.resolve("disk", "✅ ổn") is True
    an.resolve("disk", "✅ ổn")                             # nothing open any more: nothing sent
    assert texts(ops) == ["⚠️ đầy", "✅ ổn"]
    an.incident("disk", "⚠️ đầy lại")
    assert texts(ops)[-1] == "⚠️ đầy lại"


def test_resolve_without_an_open_incident_sends_nothing(ops):
    an = need("tgkit.admin_notify")
    an.resolve("disk", "✅ ổn")
    assert ops.calls == []


def test_an_undelivered_incident_is_retried_next_time(ops, monkeypatch):
    from opsbot_harness import BROKER_TOKEN
    an = need("tgkit.admin_notify")
    ops.fail_tokens[OPS_TOKEN] = OSError("down")
    ops.fail_tokens[BROKER_TOKEN] = OSError("down")
    assert an.incident("disk", "⚠️ đầy") is False
    ops.fail_tokens.clear()
    assert an.incident("disk", "⚠️ đầy") is True
    assert texts(ops)[-1] == "⚠️ đầy"


def test_bad_keys_are_refused(ops):
    an = need("tgkit.admin_notify")
    for key in ("", "../x", "A", "x" * 100, "a b"):
        assert an.incident(key, "t") is False
    assert ops.calls == []


def test_cli_unit_failed_and_unit_ok_use_the_spec_texts(ops, monkeypatch):
    an = need("tgkit.admin_notify")
    monkeypatch.setenv("TRUENEST_ENV", "prod")
    assert an.main(["unit-failed", "truenest-backup.service"]) == 0
    assert an.main(["unit-failed", "truenest-backup.service"]) == 0
    assert an.main(["unit-ok", "truenest-backup.service"]) == 0
    assert texts(ops) == [
        "⚠️ Sao lưu lên R2 thất bại (prod). Hôm nay chưa có bản sao ngoài VPS. Xem /status trong bot ops.",
        "✅ Sao lưu lên R2 đã chạy lại được (prod).",
    ]


def test_cli_restore_test_failure_text(ops, monkeypatch):
    an = need("tgkit.admin_notify")
    monkeypatch.setenv("TRUENEST_ENV", "prod")
    an.main(["unit-failed", "truenest-restore-test.service"])
    assert texts(ops) == ["⚠️ Thử khôi phục bản sao lưu thất bại (prod): bản trên R2 có thể không dùng được, "
                          "cần kiểm tay."]


def test_cli_unit_ok_without_a_failure_sends_nothing(ops):
    an = need("tgkit.admin_notify")
    assert an.main(["unit-ok", "truenest-backup.service"]) == 0
    assert ops.calls == []


def test_cli_reads_env_files_without_overriding_the_environment(wire, tmp_path, monkeypatch):
    an = need("tgkit.admin_notify")
    from core import config
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 0)
    monkeypatch.delenv("ADMIN_TELEGRAM_ID", raising=False)
    monkeypatch.delenv("OPS_BOT_TOKEN", raising=False)
    f = tmp_path / "ops.env"
    f.write_text(f"# ops\nOPS_BOT_TOKEN={OPS_TOKEN}\nADMIN_TELEGRAM_ID=9119\n\nOPS_ALERT_DIR=/nowhere\n",
                 encoding="utf-8")
    keep = os.environ["OPS_ALERT_DIR"]
    assert an.main(["--env-file", str(f), "send", "--text", "thử"]) == 0
    assert wire.calls == [(OPS_TOKEN, "sendMessage", {"chat_id": 9119, "text": "thử"})]
    assert os.environ["OPS_ALERT_DIR"] == keep


def test_cli_usage_error_is_exit_2(ops):
    an = need("tgkit.admin_notify")
    assert an.main(["nonsense"]) == 2
    assert ops.calls == []


def test_cli_not_delivered_is_exit_1(ops):
    from opsbot_harness import BROKER_TOKEN
    an = need("tgkit.admin_notify")
    ops.fail_tokens[OPS_TOKEN] = OSError("down")
    ops.fail_tokens[BROKER_TOKEN] = OSError("down")
    assert an.main(["send", "--text", "thử"]) == 1


# ------------------------------------------------------------------ check: both bots silent, stale backup

def _beat(bot_health, d, kind, silent_for):
    now = time.time()
    bot_health.start_tracking(kind, now=now - silent_for - 100, directory=d)
    bot_health.record_result(kind, True, now=now - silent_for, directory=d)


def test_check_reports_both_bots_down_once_and_recovery_once(ops, tmp_path, monkeypatch):
    an = need("tgkit.admin_notify")
    from tgkit import bot_health
    monkeypatch.setenv("TRUENEST_ENV", "prod")
    bot_health._runtime.clear()
    d = str(tmp_path / "hb")
    _beat(bot_health, d, "broker", 900)
    _beat(bot_health, d, "renter", 900)
    assert an.main(["check", "--env", "prod", "--health-dir", d]) == 0
    assert an.main(["check", "--env", "prod", "--health-dir", d]) == 0
    assert texts(ops) == ["🚨 Cả bot môi giới và bot khách đều im hơn 5 phút (prod). Không bot nào tự báo được; "
                          "xem /status trong bot ops."]
    _beat(bot_health, d, "broker", 1)
    an.main(["check", "--env", "prod", "--health-dir", d])
    assert texts(ops)[1:] == ["✅ Ít nhất một bot đã chạy lại (prod); bot nào còn im sẽ được báo riêng."]


def test_check_is_quiet_when_only_one_bot_is_silent_or_no_heartbeat_exists(ops, tmp_path):
    an = need("tgkit.admin_notify")
    from tgkit import bot_health
    bot_health._runtime.clear()
    d = str(tmp_path / "hb")
    assert an.main(["check", "--env", "prod", "--health-dir", d]) == 0     # no files at all
    _beat(bot_health, d, "broker", 900)
    _beat(bot_health, d, "renter", 1)
    assert an.main(["check", "--env", "prod", "--health-dir", d]) == 0
    assert ops.calls == []


def test_check_reports_a_stale_backup_once(ops, tmp_path, monkeypatch):
    an = need("tgkit.admin_notify")
    monkeypatch.setenv("TRUENEST_ENV", "prod")
    ok = tmp_path / "backup_r2.last_ok"
    ok.write_text("2026-11-19\nkey\n", encoding="utf-8")
    old = time.time() - 40 * 3600
    os.utime(ok, (old, old))
    hb = str(tmp_path / "hb")
    args = ["check", "--env", "prod", "--health-dir", hb, "--backup-ok", str(ok), "--backup-max-hours", "30"]
    an.main(args)
    an.main(args)
    assert len(ops.calls) == 1
    assert texts(ops)[0].startswith("⚠️ Chưa có bản sao lưu R2 mới trong 30 giờ qua (prod)")
    os.utime(ok, None)
    an.main(args)
    assert texts(ops)[1:] == ["✅ Sao lưu R2 đã có bản mới (prod)."]


def test_check_ignores_a_missing_backup_marker(ops, tmp_path):
    an = need("tgkit.admin_notify")
    an.main(["check", "--env", "prod", "--health-dir", str(tmp_path / "hb"),
             "--backup-ok", str(tmp_path / "missing.last_ok")])
    assert ops.calls == []


# ------------------------------------------------------------------ VPS wiring (static; systemd is not on Windows)

def test_alert_template_unit_runs_the_cli():
    unit = VPS / "truenest-alert@.service"
    assert unit.exists(), "deploy/vps/truenest-alert@.service chưa có"
    src = unit.read_text(encoding="utf-8")
    assert "-m tgkit.admin_notify unit-failed %i" in src
    assert "EnvironmentFile=-/etc/truenest/ops.env" in src
    assert "/var/lib/truenest/ops" in src


@pytest.mark.parametrize("name", ["truenest-backup.service", "truenest-restore-test.service"])
def test_backup_and_restore_units_alert_on_failure_and_on_recovery(name):
    src = (VPS / name).read_text(encoding="utf-8")
    assert "OnFailure=truenest-alert@%n.service" in src
    assert "ExecStartPost=-" in src and "unit-ok %n" in src
    assert "EnvironmentFile=-/etc/truenest/ops.env" in src
    assert "/var/lib/truenest/ops" in src


def test_disk_guard_reports_and_resolves_through_the_cli():
    src = (VPS / "disk_guard.sh").read_text(encoding="utf-8")
    assert "tgkit.admin_notify" in src
    assert "incident disk" in src and "resolve disk" in src
    assert "/etc/truenest/ops.env" in src


def test_alert_check_timer_exists():
    svc, tmr = VPS / "truenest-alert-check@.service", VPS / "truenest-alert-check@.timer"
    assert svc.exists() and tmr.exists(), "timer kiểm hai bot + sao lưu chưa có (spec 2.3)"
    src = svc.read_text(encoding="utf-8")
    assert "-m tgkit.admin_notify" in src and "check --env %i" in src


# ------------------------------------------------------------------ Q3 (21/11): backup enabled but never ran

def _enabled(tmp_path):
    r2, key = tmp_path / "r2.env", tmp_path / "backup.key"
    r2.write_text("x", encoding="utf-8")
    key.write_text("x", encoding="utf-8")
    return ["--backup-enabled-if", str(r2), "--backup-enabled-if", str(key)]


def test_backup_enabled_over_30_hours_without_any_backup_is_reported_once(ops, tmp_path, monkeypatch):
    an = need("tgkit.admin_notify")
    monkeypatch.setenv("TRUENEST_ENV", "prod")
    ok = tmp_path / "backup_r2.last_ok"
    args = ["check", "--env", "prod", "--health-dir", str(tmp_path / "hb"), "--backup-ok", str(ok),
            "--backup-max-hours", "30"] + _enabled(tmp_path)
    assert an.main(args) == 0
    assert ops.calls == []                                   # just started watching
    since = pathlib.Path(os.environ["OPS_ALERT_DIR"]) / "backup-watch-prod.since"
    assert since.exists(), "spec 2.3: lần check đầu phải ghi backup-watch-<env>.since"
    since.write_text(str(time.time() - 31 * 3600), encoding="utf-8")
    an.main(args)
    an.main(args)
    assert texts(ops) == ["⚠️ Đã bật sao lưu hơn 30 giờ mà chưa có bản sao lưu R2 nào (prod)."]
    ok.write_text("2026-11-21\nkey\n", encoding="utf-8")
    an.main(args)
    assert texts(ops)[1:] == ["✅ Sao lưu R2 đã có bản mới (prod)."]
    assert not since.exists()


def test_backup_not_enabled_is_never_reported(ops, tmp_path):
    an = need("tgkit.admin_notify")
    args = ["check", "--env", "prod", "--health-dir", str(tmp_path / "hb"),
            "--backup-ok", str(tmp_path / "missing.last_ok"),
            "--backup-enabled-if", str(tmp_path / "r2.env")]          # r2.env does not exist
    an.main(args)
    since = pathlib.Path(os.environ["OPS_ALERT_DIR"]) / "backup-watch-prod.since"
    if since.exists():
        since.write_text(str(time.time() - 99 * 3600), encoding="utf-8")
    an.main(args)
    assert ops.calls == []


def test_alert_check_unit_passes_the_backup_enabled_paths():
    src = (VPS / "truenest-alert-check@.service").read_text(encoding="utf-8")
    assert "--backup-enabled-if /etc/truenest/r2.env" in src
    assert "--backup-enabled-if /etc/truenest/backup.key" in src


# ------------------------------------------------------------------ Q5 (21/11): ops bot runs early from staging

def test_ops_unit_runs_from_the_staging_release_with_ops_env():
    src = (VPS / "truenest-ops.service").read_text(encoding="utf-8")
    assert "/opt/truenest/app/current/staging/deploy/vps/ops_bot/ops_bot.py" in src
    assert "WorkingDirectory=/opt/truenest/app/current/staging" in src
    assert "current/prod" not in src
    assert "EnvironmentFile=/etc/truenest/ops.env" in src
    assert "ConditionPathExists=/etc/truenest/ops.env" in src


def test_ops_env_example_lists_every_key_with_an_empty_token():
    f = VPS / "ops.env.example"
    assert f.exists(), "deploy/vps/ops.env.example chưa có (spec 5)"
    lines = dict(ln.split("=", 1) for ln in f.read_text(encoding="utf-8").splitlines()
                 if "=" in ln and not ln.lstrip().startswith("#"))
    for key in ("OPS_BOT_TOKEN", "ADMIN_TELEGRAM_ID", "OPS_ALERT_DIR", "OPS_ADMIN_URL", "OPS_ADMIN_URL_STAGING"):
        assert key in lines, key
    assert lines["OPS_BOT_TOKEN"].strip() == ""             # only Khanh pastes the token
    assert lines["OPS_ALERT_DIR"].strip() == "/var/lib/truenest/ops/alerts"
