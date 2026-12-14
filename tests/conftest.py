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
import time
from pathlib import Path

import pytest

from ui_timeout import (
    install_collected_browser_wait_timeouts,
    install_playwright_timeout,
)


# Match tests/test_flows.py exactly: config reads this value only once.
_TMPDIR = tempfile.mkdtemp(prefix="linh_flowtest_")
os.environ["BOT_DB_PATH"] = os.path.join(_TMPDIR, "test_broker.db")
# GROUPGATE (05/12): the test-group gate is on by default in production; the suite runs with it off (env sits below a
# DB row, so tests/test_groupgate.py switches it on per test). Without this every broker in every test is blocked.
os.environ.setdefault("GROUPGATE_ENABLED", "0")
# PUBLICGUARD (06/12): production blocks an empty/scripted User-Agent on /api/kho* and /api/m/*; test clients (http.client)
# send none, so the suite runs with the layer off. tests/test_public_guard_06_12.py switches it on per test.
os.environ.setdefault("PUBLIC_UA_BLOCK", "0")

# test_flows also establishes this exact fresh-DB harness.  Import it while
# pytest is still loading conftest so its per-test cleanup keeps targeting the
# same path that config captured, regardless of collection order.
import test_flows as _test_flows  # noqa: E402
_TMPDIR = _test_flows._TMPDIR
# RENTERGATE (05/12): production default is mode 1 (only renters from a broker's link); the suite runs open (mode 3).
# tests/test_rentergate_05_12.py sets its own mode per test (env sits below a DB row).
os.environ.setdefault("RENTERGATE_MODE", "3")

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
def _brokers_agreed_to_terms(request, monkeypatch):
    """FEEBLOCK (01/12): every broker a test builds has already agreed to the current terms, so terms_missing does
    not stop confirm/hold/propose in the older tests. FEEBLOCK's own tests (any path with "feeblock") use the real rule."""
    if "feeblock" in request.node.nodeid.lower():
        yield
        return
    from db import broker_terms
    monkeypatch.setattr(broker_terms, "has_accepted", lambda *a, **k: True)
    yield


# NIGHTLYFIX 12/12: tests that are slow on purpose get their own limit, for BOTH guards (this hang guard and
# pytest-timeout --timeout=120).  Nightly 04/12-10/12: the 3 chatfix a3 tests landed on the 3 xdist workers at
# once, each worker ran the whole CHATFIX scenario child cold (168-173 s on 03/12, more since), passed 180 s,
# and the hang guard ended all 3 workers; xdist --dist loadgroup then crashed (KeyError WorkerController).
# Limit = about 2-4x the slowest measured time (nightly 27/11-03/12, 3 workers; night_tests.txt, 1 thread).
# Prefix of the repo-relative path -> seconds.  A test's own @pytest.mark.timeout wins.
SLOW_LIMITS_S = (
    ("tests/acceptance/err1_clean/test_e1c_sites_guarded.py", 1800),  # setup 801 s
    ("tests/acceptance/dupupdate2/test_l1_equiv.py", 900),             # setup 357 s
    ("tests/acceptance/multicity2/test_mc2_a_cities.py", 1500),        # call 298 s, own guard 1500 s
    ("tests/acceptance/multicity1/test_multicity1.py", 1200),          # call 262 s, own guard 1200 s
    ("tests/acceptance/dupfix/", 900),                                 # setup 242 s
    ("tests/acceptance/chatfix/", 900),                                # call 173 s (cold child run), child timeout 900 s
    ("tests/acceptance/readfix3/test_readfix3.py", 900),               # night, 174 s one thread
    ("tests/acceptance/geoseg/test_geoseg_golden.py", 600),            # call 148 s
    ("tests/acceptance/pregate_clean/", 600),                          # call 125 s
    ("tests/test_v3_v2routes.py", 600),                                # night, 115 s one thread
    ("tests/acceptance/uirow/", 600),                                  # call 113 s
    ("tests/acceptance/err1_clean/test_e1c_no_source_grep.py", 600),   # call 102 s
    ("tests/acceptance/hoian/", 600),                                  # call 89 s
    ("tests/acceptance/renterui6/test_langmix.py", 300),               # night, 45 s one thread
)


def _slow_limit(rel):
    for prefix, limit in SLOW_LIMITS_S:
        if rel.startswith(prefix):
            return limit
    return None


def _item_timeout(node):
    mark = node.get_closest_marker("timeout")
    if mark is None:
        return None
    value = mark.args[0] if mark.args else mark.kwargs.get("timeout")
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


@pytest.fixture(autouse=True)
def _hang_guard(request):
    import faulthandler
    limit = HANG_LIMIT_S
    own = _item_timeout(request.node)
    if own and own > 0:
        limit = max(limit, own + 30)   # pytest-timeout reports first, with the test's stack
    _HANG_DUMP.seek(0)
    _HANG_DUMP.truncate()
    _HANG_DUMP.write(f"HANG > {limit:.0f}s in {request.node.nodeid}\n")
    _HANG_DUMP.flush()
    faulthandler.dump_traceback_later(limit, exit=True, file=_HANG_DUMP)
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
def _read_meter_isolation():
    """webapp/read_meter keeps per-account read counts in module RAM and flushes them into whatever DB is current
    when the first GET after 60 s arrives. A test that made GETs left (account, hour) -> n dirty; a later test on the
    same worker (own tmp DB) then got those rows written INSIDE its own GET (ISOLATE 14/12: test_preview_writes_
    nothing_to_the_db saw INSERT read_counts for 77401 and 790423). Clear it before and after every test.
    """
    web_dir = str(Path(__file__).resolve().parents[1] / "webapp")
    if web_dir not in sys.path:
        sys.path.append(web_dir)    # server.py inserts it too; read_meter must be loaded HERE, not lazily inside a test
    import read_meter  # noqa: F401
    mods = [sys.modules[n] for n in ("read_meter", "webapp.read_meter") if n in sys.modules]

    def _reset(start_window=False):
        for mod in mods:
            mod.reset()
            if start_window:
                # reset() sets the last-flush mark to 0, so the FIRST GET of the next test would write its count at
                # once (ISOLATE 14/12: test_api_templates saw INSERT read_counts for its own GET). Start the 60 s
                # window now; test_read_meter_06_12 calls reset() itself and drives flush() directly.
                mod._last_flush = time.time()
    _reset(start_window=True)
    yield
    _reset()


@pytest.fixture(autouse=True)
def _asyncio_run_beside_shared_phone_browser(monkeypatch):
    """A live shared sync-Playwright browser leaves an event loop "running" in the main thread, so the harnesses'
    plain `asyncio.run(...)` would raise.  Only in that case, run the coroutine in a fresh thread (same result)."""
    import asyncio
    real_run = asyncio.run

    def run(main, *args, **kwargs):
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return real_run(main, *args, **kwargs)
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(real_run, main, *args, **kwargs).result()

    monkeypatch.setattr(asyncio, "run", run)


_NO_TELEGRAM_FILES = ("tests/acceptance/renterui", "tests/acceptance/hubperf/")


@pytest.fixture(autouse=True)
def _no_real_telegram_getfile_in_renter_ui_suites(request, monkeypatch):
    """The renter-UI suites load pages whose photos go through /api/renter/tgphoto/, which called the real
    api.telegram.org getFile (fake token -> HTTP error, 3 attempts, each a network round trip, in every test that
    opens a phone).  The answer was always "no file" (404), so give that answer at once: same result, no network.
    Photo tests that mock urlopen themselves live outside these folders (TESTSPEED 17/11)."""
    path = request.path.relative_to(_REPO_ROOT).as_posix()
    if not path.startswith(_NO_TELEGRAM_FILES):
        return
    photos = sys.modules.get("media.photos")
    if photos is None:
        try:
            import media.photos as photos
        except Exception:  # noqa: BLE001
            return
    monkeypatch.setattr(photos, "_get_file_path", lambda *a, **k: None)


@pytest.fixture(scope="module", autouse=True)
def _close_shared_phone_browser():
    """compare_harness.Phone shares one Chromium per test module; close it when the module ends so tests that
    start their own `sync_playwright()` never meet a live shared instance (TESTSPEED 17/11)."""
    yield
    harness = sys.modules.get("compare_harness")
    if harness is not None:
        harness.shutdown_shared_browser()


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


def _night_ids():
    path = Path(__file__).with_name("night_tests.txt")
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return set()
    return {ln.split("\t", 1)[0] for ln in lines if ln.strip() and not ln.startswith("#")}


def pytest_collection_modifyitems(config, items):
    """Tests listed in tests/night_tests.txt (slow on purpose: real Chromium + a full world) get the `night` marker and
    are left out of ordinary runs.  They run with `-m night`, with TRUENEST_NIGHT=1, or when named by ::nodeid.
    Tests in SLOW_LIMITS_S get a timeout marker with their own limit (NIGHTLYFIX 12/12)."""
    night = _night_ids()
    marked = []
    for item in items:
        try:
            rel = item.path.relative_to(_REPO_ROOT).as_posix()
        except ValueError:
            continue
        slow = _slow_limit(rel)
        if slow and _item_timeout(item) is None:
            item.add_marker(pytest.mark.timeout(slow))
        if f"{rel}::{item.name}" in night:
            item.add_marker(pytest.mark.night)
            marked.append(item)
    if (config.getoption("markexpr") or os.environ.get("TRUENEST_NIGHT") == "1"
            or any("::" in str(arg) for arg in config.args)):
        return
    if marked:
        keep = [item for item in items if item not in marked]
        config.hook.pytest_deselected(items=marked)
        items[:] = keep


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "real_init_db: run init_db and migrations without the testfast copy"
    )
    config.addinivalue_line(
        "markers", "night: slow on purpose (real browser/timing); run nightly, skip with -m 'not night'"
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
