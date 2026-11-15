"""SECFIX15 M8 (15/11/2026): the VPS env template names ADMIN_TELEGRAM_ID / UNLIMITED_TELEGRAM_IDS with what must go
there, and deploy.sh refuses an env file that turns WEBAPP_DEV on (it lets ?demo=1 skip login).

deploy.sh is run for real with Git Bash against a temporary TN_ETC / TN_ROOT; the refusal must come before any
other step (the temporary root is not a git checkout, so passing the check ends on that error instead).
"""
import os
import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
DEPLOY = ROOT / "deploy" / "vps" / "deploy.sh"
ENV_EXAMPLE = ROOT / "deploy" / "vps" / "env.example"


def bash():
    for cand in (r"C:\Program Files\Git\bin\bash.exe", shutil.which("bash")):
        if cand and os.path.exists(cand) and "WindowsApps" not in cand and "System32" not in cand:
            return cand
    pytest.skip("Git Bash not found")


def run_deploy(tmp_path, env_text):
    etc = tmp_path / "etc"
    etc.mkdir()
    (etc / "prod.env").write_text(env_text, encoding="utf-8", newline="\n")
    root = tmp_path / "root"
    (root / "app").mkdir(parents=True)
    env = dict(os.environ, TN_ETC=etc.as_posix(), TN_ROOT=root.as_posix(), TN_VAR=(tmp_path / "var").as_posix())
    p = subprocess.run([bash(), DEPLOY.as_posix(), "main", "prod"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env, timeout=60)
    return p.returncode, p.stdout + p.stderr


@pytest.mark.parametrize("line", ["WEBAPP_DEV=1", "WEBAPP_DEV=true", 'WEBAPP_DEV="1"', "export WEBAPP_DEV=yes",
                                  "WEBAPP_DEV=1\r"])
def test_deploy_refuses_an_env_with_webapp_dev_on(tmp_path, line):
    code, out = run_deploy(tmp_path, "BOT_DB_PATH=/x\n" + line + "\n")
    assert code != 0
    assert "WEBAPP_DEV" in out, out
    assert "khong phai git checkout" not in out, "the check must come before the other steps"


@pytest.mark.parametrize("line", ["WEBAPP_DEV=0", "WEBAPP_DEV=", "#WEBAPP_DEV=1", ""])
def test_deploy_lets_an_env_with_webapp_dev_off_go_on(tmp_path, line):
    code, out = run_deploy(tmp_path, "BOT_DB_PATH=/x\n" + line + "\n")
    assert code != 0 and "khong phai git checkout" in out, out   # reached the next step
    assert "WEBAPP_DEV" not in out, out


def test_deploy_never_prints_env_values(tmp_path):
    code, out = run_deploy(tmp_path, "TELEGRAM_BOT_TOKEN=123:SECRETVALUE\nWEBAPP_DEV=1\n")
    assert "SECRETVALUE" not in out


def test_env_example_leaves_admin_and_unlimited_empty_and_explains_them():
    """Khanh 15/11: the template keeps both lines EMPTY (filled on the VPS only); the exemption itself stays."""
    lines = ENV_EXAMPLE.read_text(encoding="utf-8").splitlines()
    assert "ADMIN_TELEGRAM_ID=" in lines and "UNLIMITED_TELEGRAM_IDS=" in lines
    assert not [l for l in lines if l.startswith(("ADMIN_TELEGRAM_ID=", "UNLIMITED_TELEGRAM_IDS="))
                and l.split("=", 1)[1].strip()], "no account id is filled in the template"
    text = "\n".join(lines)
    i = text.index("\nADMIN_TELEGRAM_ID=")
    assert "BAT BUOC" in text[max(0, i - 400):i], "the line above ADMIN_TELEGRAM_ID says it is required"
    j = text.index("\nUNLIMITED_TELEGRAM_IDS=")
    assert "Kevin" in text[max(0, j - 400):j], "the line above says who goes there"


# --- the server itself ignores WEBAPP_DEV=1 on the VPS (Khanh 15/11) ---------------------------------------
import sys  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
for _p in (str(HERE.parent / "sec1"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from sec1_harness import sec, world  # noqa: E402,F401


@pytest.mark.parametrize("env, here, vps", [
    ({}, "/opt/truenest/app/current/prod/webapp/server.py", True),
    ({}, "/opt/truenest/app/releases/abc/webapp/server.py", True),
    # current/<env> is a symlink: realpath measured on the VPS 15/11 (units set no TRUENEST_ENV)
    ({}, "/opt/truenest/releases/dbfd40983eaa/webapp/server.py", True),
    ({}, "/opt/truenest/scratch/x/../../releases/abc/webapp/server.py", True),
    ({"TRUENEST_ENV": "staging"}, r"D:\TrueNest\TrueNestAssistant\webapp\server.py", True),
    ({}, r"D:\TrueNest\TrueNestAssistant\webapp\server.py", False),
    ({}, "/opt/truenest/scratch/run1/webapp/server.py", False),       # test copies on the VPS keep dev mode
    ({"TRUENEST_ENV": "  "}, "/home/x/webapp/server.py", False),
])
def test_on_vps_detection(sec, env, here, vps):
    import webapp.server as server
    assert server._on_vps(env, here) is vps


def test_dev_mode_is_ignored_on_the_vps(sec, caplog):
    import webapp.server as server
    assert server._dev_mode("1", on_vps=False) is True
    for raw in ("0", "", None, "true"):
        assert server._dev_mode(raw, on_vps=False) is False
    with caplog.at_level("WARNING", logger="webapp"):
        assert server._dev_mode("1", on_vps=True) is False
    assert any("WEBAPP_DEV" in r.getMessage() for r in caplog.records), "the refusal is logged"


@pytest.mark.parametrize("unit", ["truenest-web@.service", "truenest-bot@.service", "truenest-renter@.service"])
def test_app_units_tell_the_process_it_runs_on_the_vps(unit):
    lines = (ROOT / "deploy" / "vps" / unit).read_text(encoding="utf-8").splitlines()
    env = " ".join(l.split("=", 1)[1] for l in lines if l.startswith("Environment="))
    assert "TRUENEST_ENV=%i" in env.split(), env
