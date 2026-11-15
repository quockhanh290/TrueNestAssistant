"""Focused tests for the SEP separation checker."""

from __future__ import annotations

import contextlib
import io
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts/dev/sep_check.py"
SPEC = importlib.util.spec_from_file_location("sep_check", SCRIPT)
CHECKER = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(CHECKER)


def test_line_rules_have_real_findings() -> None:
    assert CHECKER.check_line("db/rules.py", "from telegram import Bot") [0][0] == "S1"
    assert CHECKER.check_line("db/rules.py", "from telegram.ext import Application")[0][0] == "S1"
    assert CHECKER.check_line("db/rules.py", "import telegram.error")[0][0] == "S1"
    assert CHECKER.check_line("webapp/api.py", "import bot.helpers")[0][0] == "S6"
    assert CHECKER.check_line("db/rules.py", "import os, sys, telegram") [0][0] == "S1"
    assert CHECKER.check_line("db/rules.py", "# from telegram import Bot") == []
    assert CHECKER.check_line("webapp/api.py", "import os; from account import feat_payment") [0][0] == "S6"
    assert CHECKER.check_line("bot.py", "cursor.execute('SELECT 1')")[0][0] == "S2"
    assert CHECKER.check_line("bot.py", "stamp = datetime.now()")[0][0] == "S3"
    assert CHECKER.check_line("bot.py", "stamp = datetime.now()  # ui-timer") == []
    assert CHECKER.check_line("webapp/static/v2/app.js", "if (new Date() > expires) {}")[0][0] == "S4"
    assert CHECKER.check_line("webapp/static/v2/app.js", "const d = new Date(row.created_at);") == []
    assert CHECKER.check_line("webapp/static/v2/app.js", "if (status === 'active') {}")[0][0] == "S4"
    assert CHECKER.check_line("webapp/static/v2/app.js", "const n = price * 1e6;")[0][0] == "S4"
    assert CHECKER.check_line("webapp/static/v2/app.js", "rows.slice(0, 10)")[0][0] == "S4"
    assert CHECKER.check_line("bot.py", "if len(buttons) > 6:")[0][0] == "S5"
    assert CHECKER.check_line("intake/parser.py", "from telegram import Bot")[0][0] == "S1"


def test_display_only_marker_covers_each_s4_rule() -> None:
    for line in (
        "if (new Date() > expires) {} // display-only",
        "if (status === 'active') {} // display-only",
        "const n = price * 1e6; // display-only",
        "rows.slice(0, 10) // display-only",
    ):
        assert CHECKER.check_line("webapp/static/v2/app.js", line) == []


def init_repo(tmp_path: Path, files: dict[str, str]) -> str:
    for name, text in files.items():
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.email", "sep@test"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "sep"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-qm", "base"], cwd=tmp_path, check=True)
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True).strip()


def run_checker(repo: Path, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    if env is not None:
        return subprocess.run(
            ["python", str(SCRIPT), *args], cwd=repo, text=True, capture_output=True, env=env
        )
    old_root, old_inventory, old_argv = CHECKER.ROOT, CHECKER.INVENTORY, sys.argv
    stdout, stderr = io.StringIO(), io.StringIO()
    CHECKER.ROOT = repo
    CHECKER.INVENTORY = repo / "scripts" / "dev" / "sep_inventory.json"
    sys.argv = [str(SCRIPT), *args]
    try:
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            returncode = CHECKER.main()
    finally:
        CHECKER.ROOT, CHECKER.INVENTORY, sys.argv = old_root, old_inventory, old_argv
    return subprocess.CompletedProcess(
        ["python", str(SCRIPT), *args], returncode, stdout.getvalue(), stderr.getvalue()
    )


def test_end_to_end_diff_inventory_and_untracked_file(tmp_path: Path) -> None:
    base = init_repo(tmp_path, {"clean.py": "pass\n"})
    (tmp_path / "db").mkdir()
    (tmp_path / "db/rules.py").write_text(
        "from telegram.ext import (\n    Application,\n)\n", encoding="utf-8"
    )
    (tmp_path / "webapp").mkdir()
    (tmp_path / "webapp/api.py").write_text(
        "try: from account import feat_payment\nexcept ImportError: pass\n", encoding="utf-8"
    )
    (tmp_path / "bot.py").write_text("if len(buttons) > 6:\n", encoding="utf-8")
    (tmp_path / "feat_new.py").write_text("conn = sqlite3.connect('x')\n", encoding="utf-8")
    (tmp_path / "odd.py").write_bytes(b"pass \x80\n")
    result = run_checker(tmp_path, "--base", base)
    assert result.returncode == 1
    assert "db/rules.py:1 S1" in result.stdout and "db/rules.py:2 S1" in result.stdout
    assert "webapp/api.py:1 S6" in result.stdout
    assert "S2" in result.stdout and "S5" in result.stdout
    assert "Traceback" not in result.stderr


def test_inventory_entries_are_ignored_and_have_counts(tmp_path: Path) -> None:
    base_file = "from telegram import Bot\npass\n"
    base = init_repo(tmp_path, {"db/rules.py": base_file})
    result = run_checker(tmp_path, "--base", base, "--all")
    assert result.returncode == 0
    data = json.loads((tmp_path / "scripts/dev/sep_inventory.json").read_text(encoding="utf-8"))
    assert data["base"] == base
    assert data["db/rules.py"]["from telegram import Bot"]["count"] == 1
    (tmp_path / "db/rules.py").write_text("pass\nfrom telegram import Bot\n", encoding="utf-8")
    assert run_checker(tmp_path, "--base", base).stdout == ""
    (tmp_path / "db/rules.py").write_text(
        "from telegram import Bot\nfrom telegram import Bot\n", encoding="utf-8"
    )
    duplicate = run_checker(tmp_path, "--base", base)
    assert duplicate.returncode == 1
    assert duplicate.stdout.count("S1") == 1
    assert ":2 S1" in duplicate.stdout
    (tmp_path / "extra.py").write_text("pass\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-qm", "file"], cwd=tmp_path, check=True)
    current = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True).strip()
    old = subprocess.check_output(["git", "rev-parse", "HEAD^"], cwd=tmp_path, text=True).strip()
    assert run_checker(tmp_path, "--base", current, "--all").returncode == 0
    result = run_checker(tmp_path, "--base", old)
    assert "newer than requested base" in result.stdout


def test_non_utf8_pipe_does_not_crash(tmp_path: Path) -> None:
    base = init_repo(tmp_path, {"bot.py": "pass\n"})
    (tmp_path / "bot.py").write_text("if len(buttons) > 6: # Tiếng Việt 😀\n", encoding="utf-8")
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "cp1252"
    result = run_checker(tmp_path, "--base", base, env=env)
    assert result.returncode == 0
    assert "WARN" in result.stdout
    assert "Ti" in result.stdout
    assert "Traceback" not in result.stderr


def test_inventory_base_not_ancestor_is_reported(tmp_path: Path) -> None:
    base = init_repo(tmp_path, {"clean.py": "pass\n"})
    subprocess.run(["git", "checkout", "-qb", "diverged"], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "--allow-empty", "-qm", "diverged"], cwd=tmp_path, check=True)
    diverged = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True).strip()
    subprocess.run(["git", "checkout", "-q", "master"], cwd=tmp_path, check=True)
    assert run_checker(tmp_path, "--base", diverged, "--all").returncode == 0
    result = run_checker(tmp_path, "--base", base)
    assert "not an ancestor of HEAD" in result.stdout


def test_ui_to_ui_imports_are_not_s1() -> None:
    """Gate-added (SEP0 round 4): round 1 item 2 had no test after the suite shrank."""
    assert CHECKER.check_line("bot.py", "from broker_clients import feat_clients") == []
    assert CHECKER.check_line("feat_a.py", "from feat_b import x") == []
    assert CHECKER.check_line("core/utils.py", "import bot") == []