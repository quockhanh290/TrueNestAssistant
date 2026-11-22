"""OPSACT turn 1 (22/11): the admin alerts of deploy/vps must be able to start and must read the right files.

Measured on the VPS 22/11 04:16: disk guard died with "No module named 'tgkit'" (python -m from cwd=/) and the
error was swallowed; alert@ used current/prod, which does not exist before the prod cut; alert-check@ looked for
heartbeats in <env>/data while the bots write them beside BOT_DB_PATH in <env>/.

disk_guard.sh is really executed (Git Bash, stub python/runuser/df/du/find), units are checked statically.
"""
import os
import pathlib
import re
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
VPS = ROOT / "deploy" / "vps"
STAGING = "/opt/truenest/app/current/staging"
CALL = re.compile(r"-m\s+tgkit\.\w+")


def _bash():
    for cand in (r"C:\Program Files\Git\bin\bash.exe", shutil.which("bash")):
        if cand and os.path.exists(cand) and "WindowsApps" not in cand and "System32" not in cand:
            return cand
    pytest.skip("Git Bash not found")


def _lines(path):
    return [s for s in (x.strip() for x in path.read_text(encoding="utf-8").splitlines())
            if s and not s.startswith("#")]


def _calls():
    out = []
    for path in sorted(VPS.rglob("*")):
        if not path.is_file() or path.suffix in {".md", ".pyc"} or "__pycache__" in path.parts:
            continue
        lines = _lines(path)
        out += [(path, lines, i) for i, line in enumerate(lines) if CALL.search(line)]
    return out


def test_every_tgkit_call_has_a_release_directory():
    calls = _calls()
    assert len(calls) >= 7, "scanner found too few calls"
    bad = []
    for path, lines, i in calls:
        line = lines[i]
        where = re.findall(r"PYTHONPATH=\"?([^\s\"]+)", line)
        if path.suffix == ".service":
            where += [x.split("=", 1)[1].lstrip("-") for x in lines if x.startswith("WorkingDirectory=")]
            ok = any(w in (STAGING, "/opt/truenest/app/current/%i") for w in where)
        else:
            before = "\n".join(lines[:i + 1])
            ok = bool(where) or ("/opt/truenest/app/current/" in before and re.search(r"(^|[(;&|\s])cd ", before))
        if not ok:
            bad.append(f"{path.name}: {line[:90]}")
    assert not bad, bad


@pytest.mark.parametrize("name", ["truenest-backup.service", "truenest-restore-test.service"])
def test_backup_units_do_not_depend_on_staging_to_run(name):
    lines = _lines(VPS / name)
    post = [x for x in lines if x.startswith("ExecStartPost=")]
    assert len(post) == 1 and post[0].startswith("ExecStartPost=-")
    assert f"PYTHONPATH={STAGING}" in post[0]
    assert not any(x.startswith("WorkingDirectory=") for x in lines), "a missing release must not stop the backup"
    assert "Environment=OPS_ALERT_DIR=/var/lib/truenest/ops/alerts" in lines


def test_alert_unit_runs_from_staging_before_the_prod_cut():
    lines = _lines(VPS / "truenest-alert@.service")
    assert f"WorkingDirectory={STAGING}" in lines
    assert "EnvironmentFile=-/etc/truenest/staging.env" in lines
    assert not any("prod" in x for x in lines)
    assert "Environment=OPS_ALERT_DIR=/var/lib/truenest/ops/alerts" in lines


def test_alert_check_reads_heartbeats_where_the_bots_write_them():
    src = (VPS / "truenest-alert-check@.service").read_text(encoding="utf-8")
    got = re.search(r"--health-dir (\S+)", src).group(1)
    db = re.search(r"^BOT_DB_PATH=(\S+)", (VPS / "env.example").read_text(encoding="utf-8"), re.M).group(1)
    assert got == db.rsplit("/", 1)[0].replace("ENVNAME", "%i")


def _guard(tmp_path, free_gb, release=True, send_ok=True):
    box = tmp_path / "box"
    venv = box / "opt/truenest/venv/bin"
    stub = box / "stub"
    for d in (venv, stub, box / "etc/truenest", box / "log", box / "opt/truenest/app/current"):
        d.mkdir(parents=True)
    if release:
        pkg = box / "opt/truenest/app/current/staging/tgkit"
        pkg.mkdir(parents=True)
        (pkg / "admin_notify.py").write_text("", encoding="utf-8")

    def sh(path, body):
        path.write_text("#!/bin/bash\n" + body + "\n", encoding="utf-8", newline="\n")
        path.chmod(0o755)

    log = (box / "calls").as_posix()
    sh(venv / "python",
       'if [ ! -f "$PWD/tgkit/admin_notify.py" ] && [ ! -f "${PYTHONPATH:-/none}/tgkit/admin_notify.py" ]; then '
       "echo \"No module named 'tgkit'\" >&2; exit 1; fi\n"
       f'echo "python $*" >> "{log}"\nexit {0 if send_ok else 1}')
    sh(stub / "id", "echo 0")
    sh(stub / "runuser",
       f'echo "runuser $*" >> "{log}"\n'
       '[ "$1" = "-u" ] && [ "$2" = "truenest" ] || exit 9\nshift 2\n[ "$1" = "--" ] && shift\nexec "$@"')
    sh(stub / "du", r"printf '1\tx\n'")
    sh(stub / "df", f'echo Avail; echo "{free_gb}G"')
    sh(stub / "find", "exit 0")
    src = (VPS / "disk_guard.sh").read_text(encoding="utf-8")
    for real, fake in (("/var/log/", "log/"), ("/opt/truenest", "opt/truenest"), ("/etc/truenest", "etc/truenest")):
        src = src.replace(real, f"{box.as_posix()}/{fake}")
    (box / "guard.sh").write_text(src, encoding="utf-8", newline="\n")
    p = subprocess.run([_bash(), "-c", 'export PATH="$PWD/stub:$PATH"; exec bash ./guard.sh report'], cwd=box,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=25)
    calls = (box / "calls").read_text(encoding="utf-8") if (box / "calls").exists() else ""
    return p, calls


@pytest.mark.parametrize("free,verb,code", [(1, "incident disk", 1), (100, "resolve disk", 0)])
def test_disk_guard_alert_really_starts(tmp_path, free, verb, code):
    p, calls = _guard(tmp_path, free)
    assert p.returncode == code, p.stdout + p.stderr
    sent = [x for x in calls.splitlines() if x.startswith("python ")]
    assert len(sent) == 1 and verb in sent[0], calls + p.stderr
    assert "staging.env" in sent[0] and "prod.env" not in sent[0]


def test_disk_guard_never_runs_release_code_as_root(tmp_path):
    _, calls = _guard(tmp_path, 1)
    # release and venv are writable by truenest: root running them would be a privilege escalation
    assert calls.startswith("runuser -u truenest"), calls


@pytest.mark.parametrize("release,send_ok", [(False, True), (True, False)])
def test_disk_guard_does_not_hide_a_failed_alert(tmp_path, release, send_ok):
    p, _ = _guard(tmp_path, 100, release=release, send_ok=send_ok)
    assert p.returncode == 0, "alert failure must not fail the report"
    assert "disk_guard: khong gui duoc canh bao" in p.stderr
