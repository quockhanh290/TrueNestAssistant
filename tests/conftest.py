"""Suite-wide database isolation for tests.

This module is imported by pytest before test collection.  Keep the database
selection here so no test module can import ``config`` with its production
default database path.
"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest


# Match tests/test_flows.py exactly: config reads this value only once.
_TMPDIR = tempfile.mkdtemp(prefix="linh_flowtest_")
os.environ["BOT_DB_PATH"] = os.path.join(_TMPDIR, "test_broker.db")

# test_flows also establishes this exact fresh-DB harness.  Import it while
# pytest is still loading conftest so its per-test cleanup keeps targeting the
# same path that config captured, regardless of collection order.
import test_flows as _test_flows  # noqa: E402
_TMPDIR = _test_flows._TMPDIR

_REPO_ROOT = Path(__file__).resolve().parent.parent
_REAL_DB = _REPO_ROOT / "broker_bot.db"
_TESTFAST_TEMPLATE = None
_TESTFAST_ORIGINAL_INIT_DB = None
_TESTFAST_ALIASES = []


def _realpath(path):
    """Canonical, case-insensitive path comparison (including on Windows)."""
    return os.path.normcase(os.path.realpath(os.fspath(path)))


def _is_within(path, directory):
    try:
        return os.path.commonpath([_realpath(path), _realpath(directory)]) == _realpath(directory)
    except ValueError:
        return False


def _unsafe_db_path(path):
    resolved = _realpath(path)
    if resolved == _realpath(_REAL_DB):
        return True
    return _is_within(resolved, _REPO_ROOT) and not _is_within(resolved, _TMPDIR)


def _abort_if_unsafe_config_path(stage):
    import config

    if _unsafe_db_path(config.DB_PATH):
        pytest.exit(
            f"DATABASE TEST GUARD: {stage}: config.DB_PATH resolves to "
            f"{_realpath(config.DB_PATH)!r}, which is inside the repository "
            "instead of this test run's temporary directory.",
            returncode=2,
        )


def _testfast_target_path(path):
    import config

    return os.fspath(config.DB_PATH if path is None else path)


def _testfast_init_db(path=None):
    """Use the session schema copy only for a fresh regular database path."""
    original = _TESTFAST_ORIGINAL_INIT_DB
    if os.environ.get("TESTFAST_OFF") == "1":
        return original(path)
    try:
        target = _testfast_target_path(path)
    except Exception:
        return original(path)
    # Preserve the original safety guard exactly: the production DB is never
    # a valid copy target, even when it is missing or empty. Keep this call
    # outside the fallback below so a guard exception is raised only once.
    if _realpath(target) == _realpath(_REAL_DB):
        return original(path)
    try:
        target_path = Path(target)
        if target_path.exists():
            if not target_path.is_file() or target_path.stat().st_size != 0:
                return original(path)
        if _TESTFAST_TEMPLATE is None:
            return original(path)
        shutil.copyfile(_TESTFAST_TEMPLATE, target_path)
        return None
    except Exception:
        return original(path)


@pytest.fixture(autouse=True)
def _real_init_db_marker(request, monkeypatch):
    if request.node.get_closest_marker("real_init_db") is not None:
        monkeypatch.setenv("TESTFAST_OFF", "1")


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "real_init_db: run init_db and migrations without the testfast copy"
    )


def pytest_sessionstart(session):
    """Validate config before collection and reject direct real-DB connects."""
    _abort_if_unsafe_config_path("session start")

    import db
    import db.core as core

    global _TESTFAST_TEMPLATE, _TESTFAST_ORIGINAL_INIT_DB, _TESTFAST_ALIASES
    _TESTFAST_ORIGINAL_INIT_DB = core.init_db
    _TESTFAST_TEMPLATE = Path(_TMPDIR) / "testfast-template.db"
    _TESTFAST_ORIGINAL_INIT_DB(str(_TESTFAST_TEMPLATE))

    aliases = []
    for module in list(sys.modules.values()):
        if module is None or not hasattr(module, "__dict__"):
            continue
        for name, value in list(vars(module).items()):
            if value is _TESTFAST_ORIGINAL_INIT_DB and not (
                module is sys.modules[__name__] and name.startswith("_TESTFAST_")
            ):
                aliases.append((module, name))
    _TESTFAST_ALIASES = [(module.__name__, name) for module, name in aliases]

    original_connect = core.connect

    def guarded_connect(path=None):
        import config

        candidate = config.DB_PATH if path is None else path
        if _realpath(candidate) == _realpath(_REAL_DB):
            raise RuntimeError(
                "DATABASE TEST GUARD: refusing db.core.connect() to the real "
                f"production database {_realpath(_REAL_DB)!r} during tests"
            )
        return original_connect(path)

    monkeypatch = pytest.MonkeyPatch()
    for module, name in aliases:
        monkeypatch.setattr(module, name, _testfast_init_db)
    monkeypatch.setattr(core, "connect", guarded_connect)
    # db.__init__ re-exports connect, so guard that public compatibility path too.
    monkeypatch.setattr(db, "connect", guarded_connect)
    session.config.stash["database_test_guard_monkeypatch"] = monkeypatch


def pytest_collection_finish(session):
    """Catch any collection-time import that replaced config.DB_PATH."""
    _abort_if_unsafe_config_path("collection finish")
