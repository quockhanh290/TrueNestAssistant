"""SEC1 acceptance harness (round 0, Opus, 10/11/2026). Spec: tests/acceptance/sec1/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (R21).

Reuses the RAWDESC world (tests/acceptance/rawdesc/rawdesc_harness.py): each test has its OWN temporary SQLite
file (config.DB_PATH checked != broker_bot.db), urllib.urlopen is a FakeAnthropic that records every request
body, every real HTTPS connection is refused.  The web fixture runs the real webapp.server routes on 127.0.0.1
with signed initData (broker token and renter token).
"""
import hashlib
import hmac
import http.client
import json
import pathlib
import sqlite3
import sys
import threading
import time
import uuid
from contextlib import closing
from urllib.parse import urlencode

import pytest

HERE = pathlib.Path(__file__).resolve().parent
RAWDESC = HERE.parent / "rawdesc"
for p in (str(RAWDESC), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from rawdesc_harness import ADMIN, BROKER, OTHER, PARSED_FULL, world  # noqa: E402,F401
import importlib  # noqa: E402


def need(module, attr=None):
    """New SEC1 product code: missing = a clear failure in that test (not a collection error)."""
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (SEC1 spec): {exc}")
    if attr is not None and not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (SEC1 spec)")
    return getattr(mod, attr) if attr else mod

THIRD = 7303            # a third registered broker (slot holder in section 5)
STRANGER = 7399         # a real Telegram user who never pressed /start in the broker bot (no brokers row)
KEVIN = 9119079238      # owner test account (UNLIMITED_TELEGRAM_IDS)
BOT_TOKEN = "333333:SEC1_BROKER_TEST_TOKEN"
RENTER_TOKEN = "444444:SEC1_RENTER_TEST_TOKEN"


def sign(uid, token=BOT_TOKEN, auth_date=None):
    """Telegram WebApp initData signed exactly like Telegram does (core.telegram.org/bots/webapps)."""
    data = {"auth_date": str(int(time.time()) if auth_date is None else int(auth_date)),
            "query_id": "AAH_sec1",
            "user": json.dumps({"id": uid, "first_name": "T"}, separators=(",", ":"))}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(data)


def ban(w, uid, *, banned=False, muted_for=0.0):
    """Put a spam state on uid the same way db.spam stores it."""
    now = time.time()
    with closing(sqlite3.connect(w.path)) as conn:
        conn.execute("INSERT OR REPLACE INTO spam_strikes (broker_id, strikes, last_strike_at, muted_until, banned,"
                     " created_at, updated_at) VALUES (?,?,?,?,?,?,?)",
                     (uid, 3, now, now + muted_for if muted_for else 0, 1 if banned else 0, now, now))
        conn.commit()


def count(w, sql, *args):
    with closing(sqlite3.connect(w.path)) as conn:
        return conn.execute(sql, args).fetchone()[0]


class Recorder:
    def __init__(self, result=None):
        self.calls, self.result = [], result

    def __call__(self, *a, **k):
        self.calls.append((a, k))
        return self.result() if callable(self.result) else self.result


@pytest.fixture
def sec(world, monkeypatch):
    """World with real owner-account settings: ADMIN and Kevin are the unlimited accounts (config does this)."""
    from core import config
    monkeypatch.setattr(config, "UNLIMITED_TELEGRAM_IDS", frozenset({ADMIN, KEVIN}), raising=False)
    world.db.get_or_create_broker(THIRD, username="third", display_name="Third", path=world.path)
    return world


@pytest.fixture
def app(sec, monkeypatch):
    import webapp.server as server
    monkeypatch.setattr(server, "BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setattr(server, "RENTER_BOT_TOKEN", RENTER_TOKEN, raising=False)
    monkeypatch.setattr(server, "DEV_MODE", False)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]

    def call(method, path, uid=BROKER, body=None, *, role="broker", auth_date=None, raw=None, ctype=None):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        try:
            token = RENTER_TOKEN if role == "renter" else BOT_TOKEN
            headers = {"X-Telegram-Init-Data": sign(uid, token, auth_date)}
            if raw is not None:
                headers["Content-Type"] = ctype or "image/png"
                payload = raw
            else:
                headers["Content-Type"] = "application/json"
                payload = json.dumps(body) if body is not None else None
            if method in ("POST", "PUT", "DELETE"):
                headers["Idempotency-Key"] = f"sec1-{uuid.uuid4().hex}"
            conn.request(method, path, body=payload, headers=headers)
            res = conn.getresponse()
            text = res.read().decode("utf-8", "replace")
            try:
                data = json.loads(text) if text else {}
            except ValueError:
                data = {"_raw": text}
            return res.status, data
        finally:
            conn.close()

    sec.call = call
    sec.server = server
    yield sec
    srv.shutdown()
    srv.server_close()
