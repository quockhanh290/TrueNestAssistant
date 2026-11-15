"""Suite-wide database isolation for tests.

This module is imported by pytest before test collection.  Keep the database
selection here so no test module can import ``config`` with its production
default database path.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import datetime as dt
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

from ui_timeout import (
    install_collected_browser_wait_timeouts,
    install_playwright_timeout,
)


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
_LISTING_AI_ORIGINAL = os.environ.get("LISTING_AI")


_PINNED_CALENDAR_TESTS = {
    "tests/acceptance/small29/test_small29.py": {
        "test_available_from_followed_by_price",
        "test_usd_price_still_read_next_to_the_date",
        "test_vietnamese_move_in_unchanged",
    },
    "tests/acceptance/simgap/test_simgap.py": {
        "test_english_date_is_move_in_not_unit_number",
    },
    "tests/test_small_intake.py": {
        "test_reader_en_monthly_terms_and_fixed_usd_rate",
    },
    "tests/test_send_parity.py": {
        "test_public_booking_creates_one_pending_viewing_and_notice_buttons_then_deduplicates",
    },
}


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
    from core import config

    if _unsafe_db_path(config.DB_PATH):
        pytest.exit(
            f"DATABASE TEST GUARD: {stage}: config.DB_PATH resolves to "
            f"{_realpath(config.DB_PATH)!r}, which is inside the repository "
            "instead of this test run's temporary directory.",
            returncode=2,
        )


def _testfast_target_path(path):
    from core import config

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


# Hang guard (6/11): twice a busy loop under the patched instant sleep spun for
# over an hour with no output.  Any single test running longer than this kills
# the whole run with every thread's stack printed, so a hang is loud and short.
HANG_LIMIT_S = float(os.environ.get("TEST_HANG_LIMIT", "180"))
# pytest captures fd 2, so the stack goes to a file: <tmp>/truenest_hang_dump.txt
_HANG_DUMP = open(os.path.join(tempfile.gettempdir(), "truenest_hang_dump.txt"),
                  "w", encoding="utf-8")


@pytest.fixture(autouse=True)
def _hang_guard(request):
    import faulthandler
    _HANG_DUMP.seek(0)
    _HANG_DUMP.truncate()
    _HANG_DUMP.write(f"HANG > {HANG_LIMIT_S:.0f}s in {request.node.nodeid}\n")
    _HANG_DUMP.flush()
    faulthandler.dump_traceback_later(HANG_LIMIT_S, exit=True, file=_HANG_DUMP)
    try:
        yield
    finally:
        faulthandler.cancel_dump_traceback_later()


@pytest.fixture(autouse=True)
def _no_connection_pool_leak():
    """bot.main() turns on the bot's SQLite pool; keep it out of other tests."""
    yield
    from db import core
    if core._POOL_ON:
        core.enable_connection_pool(False)
    from intake import parser as listing_parser
    if listing_parser._PARSE_CACHE_ON:
        listing_parser.enable_parse_cache(False)


@pytest.fixture(autouse=True)
def _photo_fetch_cache_isolation():
    """photos._fetch_cache is keyed by file_id and only emptied after a stored upload.

    A test whose upload ends with url=None (e.g. test_photo_storage::test_save_failure_
    preserves_hashes) left ("file-id" -> png bytes) behind, so a later test using the
    same file_id on the same xdist worker got a .png key instead of .jpg.
    """
    import sys
    cache = getattr(sys.modules.get("media.photos"), "_fetch_cache", None)
    if cache is not None:
        cache.clear()
    yield
    cache = getattr(sys.modules.get("media.photos"), "_fetch_cache", None)
    if cache is not None:
        cache.clear()


@pytest.fixture(autouse=True)
def _real_init_db_marker(request, monkeypatch):
    if request.node.get_closest_marker("real_init_db") is not None:
        monkeypatch.setenv("TESTFAST_OFF", "1")


@pytest.fixture(autouse=True)
def _forced_vietnam_clock(monkeypatch):
    """Test-only outer clock used to prove pinned tests ignore the run date."""
    value = os.environ.get("TRUENEST_FORCED_VN_DATE")
    if not value:
        return
    from db import vntime
    import time

    forced_day = dt.date.fromisoformat(value)
    forced_now = dt.datetime.combine(forced_day, dt.time(12), tzinfo=vntime.VN_TZ)
    monkeypatch.setattr(vntime, "today", lambda: forced_day)
    monkeypatch.setattr(vntime, "now", lambda: forced_now)
    monkeypatch.setattr(time, "time", lambda: vntime.to_ts(forced_now))


@pytest.fixture(autouse=True)
def _isolate_named_test_clocks_and_fwdfix_env(
        request, monkeypatch, _forced_vietnam_clock):
    """Keep calendar contracts and fwdfix's AI switch local to their tests."""
    test_path = request.path.relative_to(_REPO_ROOT).as_posix()
    if test_path.startswith((
            "tests/acceptance/fwdfix/",
            "tests/acceptance/intake2/",
    )):
        monkeypatch.setenv("LISTING_AI", "0")

    pinned = _PINNED_CALENDAR_TESTS.get(test_path, set())
    if request.node.name.split("[")[0] not in pinned:
        return

    from db import vntime

    pinned_day = dt.date(2026, 10, 31)
    pinned_now = dt.datetime.combine(
        pinned_day, dt.time(12), tzinfo=vntime.VN_TZ
    )
    monkeypatch.setattr(vntime, "today", lambda: pinned_day)
    monkeypatch.setattr(vntime, "now", lambda: pinned_now)
    if test_path == "tests/test_send_parity.py":
        import time

        monkeypatch.setattr(time, "time", lambda: vntime.to_ts(pinned_now))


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
        from core import config

        candidate = config.DB_PATH if path is None else path
        if _realpath(candidate) == _realpath(_REAL_DB):
            raise RuntimeError(
                "DATABASE TEST GUARD: refusing db.core.connect() to the real "
                f"production database {_realpath(_REAL_DB)!r} during tests"
            )
        return original_connect(path)

    monkeypatch = pytest.MonkeyPatch()
    install_playwright_timeout(monkeypatch)
    for module, name in aliases:
        monkeypatch.setattr(module, name, _testfast_init_db)
    monkeypatch.setattr(core, "connect", guarded_connect)
    # db.__init__ re-exports connect, so guard that public compatibility path too.
    monkeypatch.setattr(db, "connect", guarded_connect)
    session.config.stash["database_test_guard_monkeypatch"] = monkeypatch


def pytest_collection_finish(session):
    """Catch any collection-time import that replaced config.DB_PATH."""
    install_collected_browser_wait_timeouts()
    from core import config

    if _LISTING_AI_ORIGINAL is None:
        os.environ.pop("LISTING_AI", None)
    else:
        os.environ["LISTING_AI"] = _LISTING_AI_ORIGINAL
    if os.environ.get("BOT_DB_PATH") != config.DB_PATH:
        print(
            "WARNING: collection-time BOT_DB_PATH change detected; "
            "restoring config.DB_PATH."
        )
        os.environ["BOT_DB_PATH"] = config.DB_PATH
    _abort_if_unsafe_config_path("collection finish")
