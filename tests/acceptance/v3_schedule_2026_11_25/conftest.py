"""v3 Lich ranh: one test's server work never runs into the next test (Opus 27/11, fix for the -n 4 hang of the gate).

Measured 27/11 with -n 4 (worktree truenest-telegram-accounts-9b58aa): runs ended in "no such table: brokers",
"database disk image is malformed", or never ended (the merge gate killed one after 67 min). Mechanism:
1. The harness server (reqedit Http) has daemon handler threads; closing it does not wait for requests in flight.
2. Pages here load home photos through /api/renter/tgphoto/, which called real api.telegram.org getFile with a fake
   token: 3 attempts with back-off, seconds per photo (tests/conftest.py stubs that only for renterui*/hubperf).
3. So handler threads outlived their test. config.DB_PATH is a module global, already pointed at the NEXT test's
   database, which conftest's TESTFAST has just copied from the schema template: a late thread opened or wrote it
   mid-copy and the next test found it empty or corrupt.
Fix, local to this folder: no real getFile (same "no file" answer, at once), and after each test wait for the
server's handler threads to finish before monkeypatch restores anything and before the next test builds its world.
"""
import threading
import time

import pytest

_DRAIN_LIMIT_S = 15


def _handler_threads():
    return [t for t in threading.enumerate() if "process_request_thread" in t.name and t.is_alive()]


@pytest.fixture(autouse=True)
def _no_real_telegram_getfile(monkeypatch):
    import media.photos as photos
    monkeypatch.setattr(photos, "_get_file_path", lambda *a, **k: None)


@pytest.fixture(autouse=True)
def _drain_server_threads(request, _no_real_telegram_getfile):
    """Set up after the getFile stub, so it is torn down before it: the stub stays on while late requests finish.
    Tests that open a server request `app` after this fixture, so the phone and its page are closed first."""
    yield
    deadline = time.monotonic() + _DRAIN_LIMIT_S
    for t in _handler_threads():
        t.join(max(0.0, deadline - time.monotonic()))
    left = _handler_threads()
    assert not left, f"{len(left)} server handler threads still running {_DRAIN_LIMIT_S}s after the test"
