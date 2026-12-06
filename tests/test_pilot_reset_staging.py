"""PILOTRESET 06/12: pilot_reset_staging.sh keeps Admin settings + pilot mode, empties business data.

Runs the real script under a temp dir (VAR/ENV_FILE/APP/PY/OPS/RUN_AS/OWNER overrides) with a DB built by the
real schema (db.migrate). Skips if no usable bash (Git Bash) exists. Never touches /var/lib.
"""
import os
import shutil
import sqlite3
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "deploy" / "vps" / "pilot_reset_staging.sh"


def _find_bash():
    for cand in (r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe", shutil.which("bash")):
        if cand and Path(cand).exists() and "WindowsApps" not in cand:
            return cand
    return None


BASH = _find_bash()
pytestmark = pytest.mark.skipif(BASH is None or not SCRIPT.exists(), reason="khong co bash that (Git Bash) tren may nay")


def _posix(p):
    p = Path(p).resolve()
    if os.name == "nt":
        return "/" + p.drive[0].lower() + p.as_posix()[2:]
    return p.as_posix()


@pytest.fixture(scope="module")
def template_db(tmp_path_factory):
    """Real schema from the real db.migrate, built once; the script's own migrate step is stubbed in tests
    (copies this file) so each test stays fast."""
    p = tmp_path_factory.mktemp("tpl") / "tpl.db"
    r = subprocess.run([sys.executable, "-m", "db.migrate"], cwd=ROOT, env={**os.environ, "BOT_DB_PATH": str(p)},
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    return p


def _stub_app(tmp_path, template_db):
    app = tmp_path / "app"
    (app / "db").mkdir(parents=True)
    (app / "db" / "__init__.py").write_text("")
    (app / "db" / "migrate.py").write_text("import os, shutil\nshutil.copy(%r, os.environ['BOT_DB_PATH'])\n" % str(template_db))
    return app


def _make_env(tmp_path, template_db):
    var = tmp_path / "var"
    var.mkdir()
    db = var / "broker_bot.db"
    env_file = tmp_path / "staging.env"
    env_file.write_text(f"BOT_DB_PATH={_posix(db)}\nWEBAPP_PORT=1\n")
    shutil.copy(template_db, db)
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at REAL NOT NULL, updated_by INTEGER NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS settings_audit (id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT NOT NULL, old_value TEXT, new_value TEXT, old_source TEXT NOT NULL, actor_id INTEGER NOT NULL, source TEXT NOT NULL, at REAL NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS pilot_mode (id INTEGER PRIMARY KEY CHECK (id = 1), enabled INTEGER NOT NULL DEFAULT 0, changed_by INTEGER, changed_at REAL, round_no INTEGER NOT NULL DEFAULT 0)")
    c.execute("CREATE TABLE IF NOT EXISTS pilot_mode_audit (id INTEGER PRIMARY KEY AUTOINCREMENT, changed_by INTEGER NOT NULL, changed_at REAL NOT NULL, enabled INTEGER NOT NULL)")
    c.execute("DELETE FROM settings"); c.execute("DELETE FROM pilot_mode")
    c.executemany("INSERT INTO settings VALUES (?,?,?,?)", [("GROUPGATE_CHAT_ID", "-1001234567890", 1.0, 1), ("GROUPGATE_INVITE_LINK", "https://t.me/+abc", 2.0, 1)])
    c.executemany("INSERT INTO settings_audit (key,old_value,new_value,old_source,actor_id,source,at) VALUES (?,?,?,?,?,?,?)",
                  [("GROUPGATE_CHAT_ID", None, "-1001234567890", "code", 1, "bot", 1.0), ("GROUPGATE_INVITE_LINK", None, "x", "code", 1, "bot", 2.0)])
    c.execute("INSERT INTO pilot_mode (id, enabled, changed_by, changed_at, round_no) VALUES (1, 1, 1, 3.0, 2)")
    c.execute("INSERT INTO pilot_mode_audit (changed_by, changed_at, enabled) VALUES (1, 3.0, 1)")
    c.execute("CREATE TABLE IF NOT EXISTS pilot_round_usage (round_no INTEGER NOT NULL, broker_id INTEGER NOT NULL, used_at REAL NOT NULL, ended_at REAL, PRIMARY KEY (round_no, broker_id))")
    c.execute("INSERT INTO pilot_round_usage VALUES (2, 7, 1.0, NULL)")
    biz = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN ('brokers','clients')")]
    assert "brokers" in biz
    cols = [r[1] for r in c.execute("PRAGMA table_info(brokers)")]
    notnull = [r for r in c.execute("PRAGMA table_info(brokers)") if r[3] and r[4] is None and not r[5]]
    vals = {r[1]: (0 if (r[2] or "").upper().startswith(("INT", "REAL")) else "x") for r in notnull}
    vals["user_id"] = 424242
    c.execute(f"INSERT INTO brokers ({','.join(vals)}) VALUES ({','.join('?' * len(vals))})", list(vals.values()))
    c.commit(); c.close()
    (var / "photos").mkdir()
    (var / "photos" / "a.jpg").write_bytes(b"x")
    ops = tmp_path / "opsctl"
    ops.write_text("#!/usr/bin/env bash\necho \"$@\" >> \"$(dirname \"$0\")/ops.log\"\n")
    ops.chmod(ops.stat().st_mode | stat.S_IEXEC)
    return var, db, env_file, ops


def _run(tmp_path, env_file, ops, template_db, *args):
    env = {**os.environ, "VAR": _posix(tmp_path / "var"), "ENV_FILE": _posix(env_file), "APP": _posix(_stub_app(tmp_path, template_db)),
           "PY": _posix(sys.executable), "OPS": _posix(ops), "RUN_AS": "", "OWNER": "", "SLEEP_S": "0", "TS": "T1"}
    return subprocess.run([BASH, _posix(SCRIPT), *args], env=env, capture_output=True, text=True, timeout=120)


def _rows(db, sql):
    with sqlite3.connect(db) as c:
        return c.execute(sql).fetchall()


def test_dry_run_changes_nothing(tmp_path, template_db):
    var, db, env_file, ops = _make_env(tmp_path, template_db)
    r = _run(tmp_path, env_file, ops, template_db, "--dry-run")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "giu settings: 2" in r.stdout and "giu pilot_mode: 1" in r.stdout
    assert not (var / "backups").exists() and (var / "photos" / "a.jpg").exists()
    assert _rows(db, "select count(*) from brokers") == [(1,)]


def test_reset_keeps_settings_and_pilot_mode_and_empties_business(tmp_path, template_db):
    var, db, env_file, ops = _make_env(tmp_path, template_db)
    r = _run(tmp_path, env_file, ops, template_db, "--yes")
    assert r.returncode == 0, r.stdout + r.stderr
    assert dict(_rows(db, "select key, value from settings"))["GROUPGATE_CHAT_ID"] == "-1001234567890"
    assert _rows(db, "select count(*) from settings") == [(2,)]
    assert _rows(db, "select count(*) from settings_audit") == [(2,)]
    assert _rows(db, "select enabled, round_no from pilot_mode where id=1") == [(1, 2)]
    assert _rows(db, "select count(*) from pilot_mode_audit") == [(1,)]
    assert "GROUPGATE_CHAT_ID=-1001234567890" in r.stdout and "pilot_mode.enabled=1" in r.stdout
    assert "/pilotmode on" not in r.stdout and "/linkzalo" in r.stdout
    assert _rows(db, "select count(*) from brokers") == [(0,)]
    assert _rows(db, "select count(*) from pilot_round_usage") == [(0,)]
    bak = var / "backups" / "pre-pilot-T1"
    assert _rows(bak / "broker_bot.db", "select count(*) from brokers") == [(1,)]
    assert (bak / "photos" / "a.jpg").exists() and not (var / "photos" / "a.jpg").exists()
    log = (tmp_path / "ops.log").read_text().splitlines()
    assert [x for x in log if x.startswith("start")][0] == "start web-staging"


def test_mismatch_after_restore_exits_nonzero_and_does_not_start(tmp_path, template_db):
    var, db, env_file, ops = _make_env(tmp_path, template_db)
    # an old snapshot-only column mismatch cannot be forced from outside, so break the restore itself:
    # a trigger in the new schema is not available before migrate; instead make PY wrapper fail verify.
    wrapper = tmp_path / "py.sh"
    wrapper.write_text('#!/usr/bin/env bash\nif [ "${3:-}" = verify ]; then exit 1; fi\nexec "' + _posix(sys.executable) + '" "$@"\n')
    wrapper.chmod(wrapper.stat().st_mode | stat.S_IEXEC)
    env = {**os.environ, "VAR": _posix(var), "ENV_FILE": _posix(env_file), "APP": _posix(_stub_app(tmp_path, template_db)), "PY": _posix(wrapper),
           "OPS": _posix(ops), "RUN_AS": "", "OWNER": "", "SLEEP_S": "0", "TS": "T2"}
    r = subprocess.run([BASH, _posix(SCRIPT), "--yes"], env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode != 0
    assert "LUI LAI" in r.stdout
    assert not any(x.startswith("start") for x in (tmp_path / "ops.log").read_text().splitlines())
