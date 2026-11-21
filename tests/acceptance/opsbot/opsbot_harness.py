"""OPSBOT acceptance harness (21/11/2026). Spec: .coord/opsbot/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.

No test here talks to Telegram: every Bot API call of tgkit.admin_notify goes through admin_notify._post, which the
`wire` fixture replaces. Missing product code is reached through need(): a clear failure in that test, not a
collection error for the folder. Every DB lives under tmp_path.
"""
import asyncio
import hashlib
import hmac
import http.client
import importlib
import importlib.util
import json
import pathlib
import sys
import threading
import time
from types import SimpleNamespace
from urllib.parse import urlencode

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

ADMIN = 7001
OTHER = 7002
OPS_TOKEN = "222222:OPSBOT_TEST_TOKEN_ops_only_aaaaaaaaaa"
BROKER_TOKEN = "111111:OPSBOT_TEST_TOKEN_broker_bbbbbbbbbbbb"
REAL_DB = str((pathlib.Path(r"D:\TrueNest\TrueNestAssistant") / "broker_bot.db").resolve()).lower()


def need(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (OPSBOT spec): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (OPSBOT spec)")
    return getattr(mod, attr)


def run(coro):
    return asyncio.run(coro)


class Wire:
    """Replaces admin_notify._post; records (token, method, payload)."""

    def __init__(self):
        self.calls = []
        self.fail_tokens = {}   # token -> response dict or Exception

    def post(self, token, method, payload):
        self.calls.append((token, method, dict(payload)))
        bad = self.fail_tokens.get(token)
        if isinstance(bad, Exception):
            raise bad
        if bad is not None:
            return bad
        return {"ok": True, "result": {"message_id": len(self.calls)}}

    def by(self, token):
        return [c for c in self.calls if c[0] == token]


@pytest.fixture
def base_env(monkeypatch, tmp_path):
    """Admin configured, no OPS token, alerts under tmp, no env label."""
    from core import config
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    monkeypatch.delenv("OPS_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TRUENEST_ENV", raising=False)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setenv("OPS_ALERT_DIR", str(tmp_path / "alerts"))
    return tmp_path


@pytest.fixture
def wire(base_env, monkeypatch):
    w = Wire()
    try:
        an = importlib.import_module("tgkit.admin_notify")
    except ImportError:
        return w        # RED on main: the test then fails on need() or on what it observes, not in setup
    monkeypatch.setattr(an, "_post", w.post)
    return w


class FakeBot:
    def __init__(self):
        self.sent = []
        self.photos = []

    async def send_message(self, chat_id, text, **kwargs):
        self.sent.append((chat_id, text, kwargs))
        return SimpleNamespace(message_id=len(self.sent))

    async def send_photo(self, chat_id=None, photo=None, caption=None, **kwargs):
        self.photos.append((chat_id, photo, caption, kwargs))
        return SimpleNamespace(message_id=len(self.photos))


def fake_ctx():
    return SimpleNamespace(bot=FakeBot(), user_data={}, bot_data={}, job=None)


# ------------------------------------------------------------------ webapp

def sign_init_data(token, user_id, auth_date=None):
    data = {"auth_date": str(int(auth_date if auth_date is not None else time.time())),
            "query_id": "AAH_opsbot", "user": json.dumps({"id": user_id, "first_name": "T"}, separators=(",", ":"))}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(data)


class Http:
    def __init__(self, server):
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.srv.daemon_threads = True
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def call(self, method, path, token=None, uid=None, body=None, init=None):
        headers = {"Content-Type": "application/json"}
        if init is None and uid is not None:
            init = sign_init_data(token or BROKER_TOKEN, uid)
        if init is not None:
            headers["X-Telegram-Init-Data"] = init
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            conn.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers)
            res = conn.getresponse()
            raw = res.read().decode("utf-8", "replace")
            try:
                data = json.loads(raw) if raw else {}
            except ValueError:
                data = {"_raw": raw}
            return res.status, data
        finally:
            conn.close()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


@pytest.fixture
def web(monkeypatch, tmp_path):
    from core import config
    import db
    path = str(tmp_path / "opsbot.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    assert str(pathlib.Path(config.DB_PATH).resolve()).lower() != REAL_DB
    db.init_db(path)
    db.get_or_create_broker(ADMIN, username="khanh", display_name="Khanh", path=path)
    db.get_or_create_broker(OTHER, username="other", display_name="Other", path=path)
    import webapp.server as server
    monkeypatch.setattr(server, "BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setattr(server, "DEV_MODE", False)
    # raising=False: on main the attribute does not exist yet; the tests then fail on the status they check.
    monkeypatch.setattr(server, "OPS_BOT_TOKEN", OPS_TOKEN, raising=False)
    h = Http(server)
    h.path = path
    yield h
    h.close()


# ------------------------------------------------------------------ ops bot

OPS_SRC = ROOT / "deploy" / "vps" / "ops_bot" / "ops_bot.py"


def load_ops_bot():
    spec = importlib.util.spec_from_file_location("ops_bot_opsbot_acc", OPS_SRC)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["ops_bot_opsbot_acc"] = mod
    spec.loader.exec_module(mod)
    return mod


class FakeMsg:
    def __init__(self):
        self.replies = []

    async def reply_text(self, text, reply_markup=None, **kw):
        self.replies.append((text, reply_markup))


def ops_update(uid):
    return SimpleNamespace(effective_user=SimpleNamespace(id=uid), message=FakeMsg(), callback_query=None)
