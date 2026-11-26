"""Regression proof that pytest cannot fall back to the repository database.

26/11: the old check compared the mtime of <checkout>/broker_bot.db before and after the subprocess. In the main
checkout (D:\\TrueNest\\TrueNestAssistant) the live Windows bot writes that file about once a minute (measured
26/11: 2 mtime changes in 120 s), so the check went red whenever the subprocess run overlapped a bot write: about
1 in 8 alone (7.6 s), most of the time under -n 4 where the subprocess runs longer. That was noise from a
legitimate writer, not evidence about the tests. The subprocess now records every sqlite3.connect it makes through
a Python audit hook installed before pytest (and so before conftest) is imported, and the test asserts that none
of them opened the real database. The file-level check stays only where it is noise-free: if the real database
does not exist (every worktree), the subprocess must not create it.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent.parent
REAL_DB = ROOT / "broker_bot.db"

# Runs in the subprocess. The hook is in place before pytest, conftest, db or test_flows is imported.
_CHILD = r"""
import json, os, sys
log_path = sys.argv[1]
opened = []
def hook(event, args):
    if event == "sqlite3.connect" and args:
        opened.append(os.fspath(args[0]) if not isinstance(args[0], (bytes, str)) else
                      (args[0].decode("utf-8", "replace") if isinstance(args[0], bytes) else args[0]))
sys.addaudithook(hook)
import pytest
code = pytest.main(["-q", "-s", "-p", "no:cacheprovider", sys.argv[2]])
with open(log_path, "w", encoding="utf-8") as fh:
    json.dump(opened, fh)
sys.exit(int(code))
"""


def _same_file(a, b):
    try:
        return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))
    except (OSError, ValueError):
        return False


def test_subprocess_importing_db_before_test_flows_never_uses_real_database():
    """conftest must win even when a collected module imports db first."""
    existed_before = REAL_DB.exists()
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", prefix="_tmp_db_guard_", dir=ROOT / "tests",
        encoding="utf-8", delete=False,
    ) as module:
        module.write(
            "import db\n"
            "import test_flows\n"
            "from core import config\n\n"
            "def test_import_order_is_safe():\n"
            "    print('SUBPROCESS_DB_PATH=' + config.DB_PATH)\n"
            "    db.init_db()\n"
            "    assert 'linh_flowtest_' in config.DB_PATH\n"
        )
        module_path = Path(module.name)
    log = tempfile.NamedTemporaryFile(suffix=".json", prefix="db_guard_connects_", delete=False)
    log.close()
    log_path = Path(log.name)

    try:
        result = subprocess.run(
            [sys.executable, "-c", _CHILD, str(log_path), str(module_path)],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        opened = json.loads(log_path.read_text(encoding="utf-8") or "[]")
    finally:
        module_path.unlink(missing_ok=True)
        log_path.unlink(missing_ok=True)

    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    assert any("linh_flowtest_" in p for p in opened), \
        f"the audit hook did not see the test database being opened: the probe is blind ({opened[:5]})"
    real = [p for p in opened if p != ":memory:" and _same_file(p, REAL_DB)]
    assert real == [], f"subprocess opened the real database: {real}"
    if not existed_before:
        assert not REAL_DB.exists(), "subprocess created the real database file"
    assert ("DATABASE TEST GUARD" in output or
            "SUBPROCESS_DB_PATH=" in output and "linh_flowtest_" in output)
