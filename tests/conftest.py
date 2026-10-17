"""Suite-wide database isolation for tests.

This module is imported by pytest before test collection.  Keep the database
selection here so no test module can import ``config`` with its production
default database path.
"""
import os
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


def pytest_sessionstart(session):
    """Validate config before collection and reject direct real-DB connects."""
    _abort_if_unsafe_config_path("session start")

    import db
    import db.core as core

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
    monkeypatch.setattr(core, "connect", guarded_connect)
    # db.__init__ re-exports connect, so guard that public compatibility path too.
    monkeypatch.setattr(db, "connect", guarded_connect)
    session.config.stash["database_test_guard_monkeypatch"] = monkeypatch


def pytest_collection_finish(session):
    """Catch any collection-time import that replaced config.DB_PATH."""
    _abort_if_unsafe_config_path("collection finish")
