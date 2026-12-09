"""ADMINCFG acceptance harness (07/11/2026). Spec: .coord/admincfg/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.

Every test gets its OWN temporary SQLite file (tmp_path); config.DB_PATH is pointed there and checked, so no test
can touch broker_bot.db. tests/conftest.py already sets BOT_DB_PATH to a temp file before config is imported.
New product code (db/settings.py, webapp/api_admin.py, the two routes) is reached through need()/settings_mod():
missing = a clear failure in that test, not a collection error for the folder.
"""
import hashlib
import hmac
import http.client
import importlib
import json
import os
import pathlib
import sqlite3
import subprocess
import sys
import threading
import time
from contextlib import closing
from urllib.parse import urlencode

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

ADMIN = 7001          # config.ADMIN_TELEGRAM_ID in every test
OTHER = 7002          # a signed-in broker who is not the admin
BROKER_TOKEN = "111111:ADMINCFG_TEST_TOKEN"
REAL_DB = str((pathlib.Path(r"D:\TrueNest\TrueNestAssistant") / "broker_bot.db").resolve()).lower()

# The 31 keys the inventory marks for the first round (spec 2.1). Two are new for DEAL30.
FIRST_ROUND_KEYS = {
    "TRUENEST_FEE_ENABLED", "TRUENEST_FEE_RATE", "PAYMENT_BANK", "PAYMENT_MOMO",
    "PILOT_MODE", "PREMIUM_PRICE_VND", "PERSONAL_TRIAL_DAYS",
    "BROADCAST_DAILY_LIMIT", "BROADCAST_WEEKLY_LIMIT", "BROADCAST_COOLDOWN_HOURS",
    "TRANSLATION_ENABLED", "LISTING_AI", "REPLY_AI", "REPLY_AI_DAILY_CAP", "REPLY_AI_GLOBAL_DAILY_CAP",
    "LISTING_RATE_FREE_PER_HOUR", "LISTING_RATE_PREMIUM_PER_HOUR", "SEND_MAX_LISTINGS", "REMIND_DAILY_CAP",
    "RENTER_QUIET_START", "RENTER_QUIET_END", "RENTER_FIRST_NOTICE_MINUTES", "RENTER_NOTICE_GAP_MINUTES",
    "RENTER_NO_OFFER_INVITE_MINUTES", "RENTER_STOCK_ENABLED", "RENTER_STOCK_INVITE_MIN_OFFERS",
    "RENTER_STOCK_INVITE_LATE_HOURS", "RENTER_REQUEST_DAYS", "RENTER_REQUESTS_PER_WEEK", "RENTER_EDITS_MAX",
    "LEAD_BROKERS_PER_ROUND", "LEAD_PRIORITY_MIN_QUALITY", "LEAD_PRIORITY_WINDOW_MINUTES",
}
SECRET_SAMPLE = ("ANTHROPIC_API_KEY", "TELEGRAM_BOT_TOKEN", "RENTER_BOT_TOKEN", "ADMIN_TELEGRAM_ID",
                 "UNLIMITED_TELEGRAM_IDS", "BOT_DB_PATH", "BROKER_GROUP_ID", "WEBAPP_DEV", "R2_ACCOUNT_ID",
                 "PLATFORM_FEE_RATE")  # PLATFORM_FEE_RATE: old deals only (Khanh 07/11), never on the dashboard
GROUPS = {"broker", "renter", "money", "system"}


def need(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (ADMINCFG spec mục 2/3): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (ADMINCFG spec)")
    return getattr(mod, attr)


def settings_mod():
    return need("db.settings")


def advance_past_cache(monkeypatch, settings):
    """Move the settings clock past the cache window without sleeping."""
    real = time.monotonic
    step = float(settings.CACHE_SECONDS) + 1.0
    monkeypatch.setattr(settings, "_clock", lambda: real() + step)


def audit_rows(path):
    with closing(sqlite3.connect(path)) as conn:
        try:
            return conn.execute("SELECT key, old_value, new_value, actor_id, source FROM settings_audit "
                                "ORDER BY id").fetchall()
        except sqlite3.OperationalError:
            return []


def settings_rows(path):
    with closing(sqlite3.connect(path)) as conn:
        try:
            return dict(conn.execute("SELECT key, value FROM settings").fetchall())
        except sqlite3.OperationalError:
            return {}


class World:
    def __init__(self, monkeypatch, path):
        from core import config
        import db
        self.path, self.mp, self.config, self.db = path, monkeypatch, config, db
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
        monkeypatch.setattr(config, "UNLIMITED_TELEGRAM_IDS", frozenset(), raising=False)
        for key in FIRST_ROUND_KEYS:
            monkeypatch.delenv(key, raising=False)
        assert str(pathlib.Path(config.DB_PATH).resolve()).lower() != REAL_DB
        db.init_db(path)
        db.get_or_create_broker(ADMIN, username="khanh", display_name="Khanh", path=path)
        db.get_or_create_broker(OTHER, username="other", display_name="Other", path=path)

    def child(self, action, key, value=None):
        """Run db.settings in a SECOND python process on the same DB file (the bot vs the webapp)."""
        env = dict(os.environ, BOT_DB_PATH=self.path, ADMIN_TELEGRAM_ID=str(ADMIN), PYTHONIOENCODING="utf-8")
        for k in FIRST_ROUND_KEYS:
            env.pop(k, None)
        args = [sys.executable, str(HERE / "_child.py"), action, key, json.dumps(value)]
        out = subprocess.run(args, cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120)
        assert out.returncode == 0, out.stderr[-2000:]
        return json.loads(out.stdout.strip().splitlines()[-1])


@pytest.fixture
def world(monkeypatch, tmp_path):
    return World(monkeypatch, str(tmp_path / "admincfg.db"))


def sign_init_data(token, user_id, auth_date=None):
    data = {"auth_date": str(int(auth_date if auth_date is not None else time.time())),
            "query_id": "AAH_admincfg", "user": json.dumps({"id": user_id, "first_name": "T"}, separators=(",", ":"))}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(data)


class Http:
    """The real webapp.server in a thread, on the test database."""

    def __init__(self, server):
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.srv.daemon_threads = True
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def call(self, method, path, uid=None, body=None, init=None):
        headers = {"Content-Type": "application/json"}
        if init is not None:
            headers["X-Telegram-Init-Data"] = init
        elif uid is not None:
            headers["X-Telegram-Init-Data"] = sign_init_data(BROKER_TOKEN, uid)
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            conn.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers)
            res = conn.getresponse()
            raw = res.read().decode("utf-8", "replace")
            try:
                data = json.loads(raw) if raw else {}
            except ValueError:
                data = {"_raw": raw}
            return res.status, data, raw
        finally:
            conn.close()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


@pytest.fixture
def app(world, monkeypatch):
    import webapp.server as server
    monkeypatch.setattr(server, "BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setattr(server, "DEV_MODE", False)
    h = Http(server)
    h.world = world
    yield h
    h.close()
