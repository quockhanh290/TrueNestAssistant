"""Regression proof that pytest cannot fall back to the repository database."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent.parent
REAL_DB = ROOT / "broker_bot.db"


def _db_metadata():
    try:
        stat = REAL_DB.stat()
    except FileNotFoundError:
        return None
    return (stat.st_mtime_ns, stat.st_size)


def test_subprocess_importing_db_before_test_flows_never_uses_real_database():
    """conftest must win even when a collected module imports db first."""
    before = _db_metadata()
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

    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-s", str(module_path)],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
    finally:
        module_path.unlink(missing_ok=True)

    after = _db_metadata()
    assert after == before
    assert result.returncode == 0, result.stdout + result.stderr
    output = result.stdout + result.stderr
    assert ("DATABASE TEST GUARD" in output or
            "SUBPROCESS_DB_PATH=" in output and "linh_flowtest_" in output)
