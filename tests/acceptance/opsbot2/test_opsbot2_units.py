"""OPSBOT2 spec mục 5 (wrapper) + 7 (systemd units): files under deploy/vps/.

RED on main (reason): truenest-ops-report@.service/.timer and deploy/vps/opsreport do not exist; install.sh does not
copy opsreport; ops.env.example has no OPS_DEFAULT_ENV / OPS_REPORT_RADAR.
These are deployment files with no Python entry point; reading them is the only check available before the VPS gate
(spec 12, items 4-5, run there).
"""
import pathlib
import re

import pytest

VPS = pathlib.Path(__file__).resolve().parents[3] / "deploy" / "vps"


def _read(name):
    p = VPS / name
    if not p.exists():
        pytest.fail(f"deploy/vps/{name} chưa có (OPSBOT2 spec)")
    return p.read_text(encoding="utf-8")


def _keys(text):
    out = {}
    for line in text.splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            out.setdefault(k.strip(), []).append(v.strip())
    return out


def test_timer_fires_at_08_00_vietnam_time_and_catches_up_after_downtime():
    k = _keys(_read("truenest-ops-report@.timer"))
    assert k["OnCalendar"] == ["*-*-* 08:00:00 Asia/Ho_Chi_Minh"]   # zone written in the unit, not host time
    assert k["Persistent"] == ["true"]
    assert k["Unit"] == ["truenest-ops-report@%i.service"]
    assert k["WantedBy"] == ["timers.target"]


def test_report_service_runs_the_cli_for_its_env():
    k = _keys(_read("truenest-ops-report@.service"))
    assert k["Type"] == ["oneshot"]
    assert k["User"] == ["truenest"]
    assert k["WorkingDirectory"] == ["/opt/truenest/app/current/%i"]
    assert k["ExecStart"] == ["/opt/truenest/venv/bin/python -m tgkit.ops_report --env %i report "
                              "--registry /etc/truenest/registry.toml"]
    assert "-/etc/truenest/ops.env" in k["EnvironmentFile"] and "/etc/truenest/%i.env" in k["EnvironmentFile"]
    env = " ".join(k["Environment"])
    assert "TRUENEST_ENV=%i" in env and "OPS_ALERT_DIR=/var/lib/truenest/ops/alerts" in env
    rw = " ".join(k["ReadWritePaths"]).split()
    assert "/var/lib/truenest/ops" in rw and "/var/lib/truenest/%i" in rw
    assert k["ProtectSystem"] == ["strict"]


def test_wrapper_checks_env_sets_label_and_execs_the_cli_without_eval():
    text = _read("opsreport")
    assert text.startswith("#!/usr/bin/env bash")
    assert "^[a-z][a-z0-9]{0,20}$" in text
    assert re.search(r'/etc/truenest/\$\{?env\}?\.env', text)
    assert re.search(r'export TRUENEST_ENV="\$\{?env\}?"', text)
    assert re.search(r'cd "?/opt/truenest/app/current/\$\{?env\}?"?', text)
    assert re.search(r'exec /opt/truenest/venv/bin/python -m tgkit\.ops_report --env-file /etc/truenest/ops\.env '
                     r'--env-file "/etc/truenest/\$\{?env\}?\.env" --env "\$\{?env\}?" "\$@"', text)
    assert "eval" not in text and "bash -c" not in text and "sh -c" not in text


def test_install_copies_the_wrapper_with_the_other_bin_tools():
    text = _read("install.sh")
    loop = [l for l in text.splitlines() if l.startswith("for f in ") and "opsctl" in l]
    assert loop and "opsreport" in loop[0].split(";")[0]


def test_ops_env_example_has_the_new_settings():
    k = _keys(_read("ops.env.example"))
    assert k.get("OPS_DEFAULT_ENV") == ["staging"]
    assert k.get("OPS_REPORT_RADAR") == ["0"]
