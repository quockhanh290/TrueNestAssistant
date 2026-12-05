"""Kiem chế độ -DryRun của scripts/dev/merge-branch.ps1: quyết định tầng 2 và khoá."""
import datetime
import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "dev" / "merge-branch.ps1"

pytestmark = pytest.mark.skipif(os.name != "nt", reason="script PowerShell 5.1 cua Windows")


def run(lock: Path, *extra, mode="auto", files=(), wait=2):
    cmd = [
        "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT),
        "-Branch", "x", "-DryRun", "-Tier2", mode, "-LockPath", str(lock), "-LockWaitSec", str(wait),
    ]
    if files:
        cmd += ["-ChangedFiles", ",".join(files)]
    cmd += list(extra)
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    return p.returncode, p.stdout


def test_auto_core_file_runs_tier2(tmp_path):
    for f in ("db.py", "webapp/server.py", "webapp/static/v2/api2.js", "webapp/static/v2/ui2.js", "tests/conftest.py"):
        code, out = run(tmp_path / "l.lock", files=[f, "docs/a.md"])
        assert code == 0 and "tier2=run" in out, (f, out)


def test_auto_noncore_skips(tmp_path):
    code, out = run(tmp_path / "l.lock", files=["docs/a.md", "feat_intake.py", "tests/test_x.py"])
    assert code == 0 and "tier2=skip" in out
    assert "LOCK" not in out


def test_yes_and_no_override(tmp_path):
    assert "tier2=run" in run(tmp_path / "l.lock", mode="yes", files=["docs/a.md"])[1]
    assert "tier2=skip" in run(tmp_path / "l.lock", mode="no", files=["db.py"])[1]


def test_lock_acquired_and_released(tmp_path):
    lock = tmp_path / "l.lock"
    code, out = run(lock, mode="yes")
    assert code == 0 and "LOCK acquired" in out and "LOCK released" in out
    assert not lock.exists()


def test_lock_held_by_live_pid_times_out(tmp_path):
    lock = tmp_path / "l.lock"
    lock.write_text(f"{os.getpid()}|{datetime.datetime.now().isoformat()}")
    code, out = run(lock, mode="yes", wait=2)
    assert code == 3 and "LOCK timeout" in out
    assert lock.exists()  # khong xoa khoa cua nguoi khac


def test_lock_dead_pid_is_reclaimed(tmp_path):
    lock = tmp_path / "l.lock"
    lock.write_text(f"999999|{datetime.datetime.now().isoformat()}")
    code, out = run(lock, mode="yes")
    assert code == 0 and "LOCK acquired" in out
    assert not lock.exists()


def test_lock_older_than_3h_is_reclaimed(tmp_path):
    lock = tmp_path / "l.lock"
    old = datetime.datetime.now() - datetime.timedelta(hours=4)
    lock.write_text(f"{os.getpid()}|{old.isoformat()}")
    code, out = run(lock, mode="yes")
    assert code == 0 and "LOCK acquired" in out
