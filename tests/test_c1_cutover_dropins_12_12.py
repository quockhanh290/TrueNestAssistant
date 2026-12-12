from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "deploy" / "vps" / "cutover-prod.sh"
VPS = ROOT / "deploy" / "vps"
DROPINS = {
    "truenest-backup.service": "r2-staging-backup.conf",
    "truenest-backup-hourly.service": "r2-staging-backup-hourly.conf",
    "truenest-restore-test.service": "r2-staging-restore-test.conf",
}


def _write_executable(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")
    path.chmod(0o755)


def _bash():
    # Giong tests/acceptance/p2/test_p2_promote_script.py _bash(): tren Windows uu tien Git Bash,
    # bo bash cua WSL (WindowsApps) vi khong thay duong dan D:/.
    if sys.platform == "win32":
        for cand in (r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe"):
            if os.path.exists(cand):
                return cand
        found = shutil.which("bash")
        if found and "system32" not in found.lower() and "windowsapps" not in found.lower():
            return found
        return None
    return shutil.which("bash")


@pytest.fixture
def cutover_sandbox(tmp_path: Path):
    bash = _bash()
    if not bash:
        pytest.skip("bash (Git Bash tren Windows) is required to exercise cutover-prod.sh")

    etc = tmp_path / "etc"
    units = tmp_path / "units"
    cur = tmp_path / "current"
    tools = tmp_path / "tools"
    for path in (etc, units, cur / "prod" / "deploy" / "vps" / "ops_bot", cur / "prod" / "tgkit", tools):
        path.mkdir(parents=True, exist_ok=True)
    (cur / "prod" / "deploy" / "vps" / "ops_bot" / "ops_bot.py").write_text("", encoding="utf-8")
    (cur / "prod" / "tgkit" / "admin_notify.py").write_text("", encoding="utf-8")
    (etc / "prod.env").write_text(
        "TELEGRAM_BOT_TOKEN=x\nWEBAPP_URL=https://app.example\nWEBAPP_DEV=0\n", encoding="utf-8"
    )
    (etc / "ops.env").write_text("OPS_HOST_ENV=staging\n", encoding="utf-8")
    disk_guard = tmp_path / "disk_guard"
    disk_guard.write_text("# reads OPS_HOST_ENV\n", encoding="utf-8")
    calls = tmp_path / "systemctl.calls"

    _write_executable(tools / "id", "#!/bin/sh\n[ \"$1\" = -u ] && { echo 0; exit 0; }\nexit 1\n")
    _write_executable(tools / "sleep", "#!/bin/sh\nexit 0\n")
    _write_executable(tools / "chown", "#!/bin/sh\nexit 0\n")
    _write_executable(tools / "stat", "#!/bin/sh\necho '640 root:truenest'\n")
    systemctl = tools / "systemctl-fake"
    _write_executable(
        systemctl,
        """#!/bin/sh
echo "$*" >> "$TN_CALLS"
case "$*" in
  "show -p WorkingDirectory --value "*) echo "$TN_CUR/prod" ;;
  "show -p ExecStartPost --value "*) echo "PYTHONPATH=$TN_CUR/prod" ;;
  "show -p EnvironmentFiles --value "*) echo "$TN_ETC/prod.env" ;;
  "is-enabled "*) echo disabled ;;
  "is-active "*) echo active ;;
esac
exit 0
""",
    )
    env = dict(
        os.environ,
        PATH=f"{tools}{os.pathsep}{os.environ.get('PATH', '')}",
        TN_ETC=etc.as_posix(),
        TN_UNIT_DIR=units.as_posix(),
        TN_CUR=cur.as_posix(),
        TN_DEPLOY_VPS=VPS.as_posix(),
        TN_DISK_GUARD=disk_guard.as_posix(),
        TN_SYSTEMCTL=systemctl.as_posix(),
        TN_CALLS=calls.as_posix(),
    )
    # Tren Windows, Git Bash khong chay tep gia (khong duoi .exe) trong PATH, nen gia lap
    # id/sleep/chown/stat bang ham bash xuat qua env (bash tu nap BASH_FUNC_<ten>%%).
    # Dung return (khong exit) de ham khong thoat script.
    env["BASH_FUNC_id%%"] = '() { if [ "$1" = -u ]; then echo 0; return 0; fi; return 1; }'
    env["BASH_FUNC_sleep%%"] = "() { return 0; }"
    env["BASH_FUNC_chown%%"] = "() { return 0; }"
    env["BASH_FUNC_stat%%"] = "() { echo '640 root:truenest'; }"
    return bash, env, units, calls


def _run(cutover_sandbox, mode: str) -> subprocess.CompletedProcess[str]:
    bash, env, _, _ = cutover_sandbox
    return subprocess.run(
        [bash, SCRIPT.as_posix(), mode], cwd=ROOT, env=env, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120, check=False,
    )


def test_c1_apply_removes_only_repo_staging_dropins_and_reloads(cutover_sandbox):
    _, _, units, calls = cutover_sandbox
    for unit in DROPINS:
        directory = units / f"{unit}.d"
        directory.mkdir(parents=True)
        (directory / "staging.conf").write_text("temporary staging\n", encoding="utf-8")
        (directory / "operator.conf").write_text("keep me\n", encoding="utf-8")

    result = _run(cutover_sandbox, "--apply")

    assert result.returncode == 0, result.stdout
    for unit in DROPINS:
        directory = units / f"{unit}.d"
        assert not (directory / "staging.conf").exists()
        assert (directory / "operator.conf").read_text(encoding="utf-8") == "keep me\n"
        assert f"xoa drop-in staging {directory.as_posix()}/staging.conf" in result.stdout
    assert "daemon-reload" in calls.read_text(encoding="utf-8")


def test_c1_rollback_restores_all_three_sources_and_is_idempotent(cutover_sandbox):
    _, _, units, calls = cutover_sandbox
    for unit in DROPINS:
        directory = units / f"{unit}.d"
        directory.mkdir(parents=True)
        (directory / "operator.conf").write_text("keep me\n", encoding="utf-8")

    first = _run(cutover_sandbox, "--rollback")
    second = _run(cutover_sandbox, "--rollback")

    assert first.returncode == second.returncode == 0, first.stdout + second.stdout
    for unit, source in DROPINS.items():
        directory = units / f"{unit}.d"
        assert (directory / "staging.conf").read_bytes() == (VPS / source).read_bytes()
        assert (directory / "operator.conf").read_text(encoding="utf-8") == "keep me\n"
        assert f"phuc hoi drop-in staging {directory.as_posix()}/staging.conf" in second.stdout
    assert calls.read_text(encoding="utf-8").count("daemon-reload") == 2


def test_c1_dry_run_reports_actions_without_writing(cutover_sandbox):
    _, _, units, calls = cutover_sandbox
    targets = []
    for unit in DROPINS:
        target = units / f"{unit}.d" / "staging.conf"
        target.parent.mkdir(parents=True)
        target.write_text("unchanged\n", encoding="utf-8")
        targets.append(target)

    result = _run(cutover_sandbox, "--dry-run")

    assert result.returncode == 0, result.stdout
    assert all(target.read_text(encoding="utf-8") == "unchanged\n" for target in targets)
    assert result.stdout.count("--apply se xoa") == 3
    assert "daemon-reload" not in calls.read_text(encoding="utf-8")
