"""KHOREVIEW acceptance harness (21/11/2026). Spec: .coord/khoreview/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder (R21);
make the tests pass by changing product code only.

Every test gets its OWN temporary SQLite file (tmp_path); config.DB_PATH points there and is checked against the real
broker_bot.db, so no test can touch it (tests/conftest.py already sets BOT_DB_PATH before config is imported).
New product code (db/kho_review.py, tgkit/admin_notify.py, the admin routes) is reached through need(): missing = a
clear failure in that test, not a collection error for the folder.
"""
import hashlib
import hmac
import http.client
import importlib
import json
import pathlib
import sqlite3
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

ADMIN = 7101                 # config.ADMIN_TELEGRAM_ID in every test
OTHER = 7102                 # a signed-in broker who is not the admin
A, B, C, D = 9101, 9102, 9103, 9104
NAMES = {A: "Linh Nguyen", B: "Tuan Tran", C: "Hoa Le", D: "Nam Pham"}
PHONES = {A: "0901234567", B: "0912345678", C: "0923456789", D: "0934567890"}
POST_PHONE = "0909999999"    # parsed.primary_phone and in raw_text
BROKER_TOKEN = "111111:KHOREVIEW_TEST_TOKEN"
BOT_USERNAME = "truenest_test_bot"
START_URL = f"https://t.me/{BOT_USERNAME}?startapp=kr"      # spec 8.2
BUTTON_TEXT = "Mở trang chấm"                                # spec 8.2
REAL_DB = str((pathlib.Path(r"D:\TrueNest\TrueNestAssistant") / "broker_bot.db").resolve()).lower()
DAY = 86400.0
T0 = 1_795_000_000.0         # fixed clock for scans (Nov 2026)


def need(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (KHOREVIEW spec mục 5/7/8): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (KHOREVIEW spec mục 5/7/8)")
    return getattr(mod, attr)


def kr():
    return need("db.kho_review")


def H(name):
    """A 64-bit photo hash far from every other H(...) (sha256; pairwise distance checked in add())."""
    return int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "big")


def good_parsed(**over):
    parsed = {
        "price_vnd": 12_000_000, "primary_phone": POST_PHONE, "district": "Hải Châu", "ward": "Thạch Thang",
        "bedrooms": 2, "bathrooms": 2, "property_type": "apartment", "furnishing": "full",
        "available_from": "2026-12-01", "min_lease_months": 6, "deposit_months": 1, "pet_policy": "no",
        "area_m2": 65, "floor_number": 5, "management_fee": 0, "balcony_direction": "east",
        "electricity_price": 3500, "water_price": 20000,
        "amenities": ["pool", "gym", "elevator", "parking", "security", "washer"],
        "highlights": ["river view", "new building", "near market"],
        "street": "45 Bach Dang", "building_name": "Secret Tower", "location": "12 Bach Dang",
    }
    parsed.update(over)
    return parsed


class World:
    def __init__(self, monkeypatch, path):
        from core import config
        import db
        self.path = path
        self.mp = monkeypatch
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
        monkeypatch.setattr(config, "BOT_USERNAME", BOT_USERNAME)
        monkeypatch.setattr(config, "UNLIMITED_TELEGRAM_IDS", frozenset(), raising=False)
        assert str(pathlib.Path(config.DB_PATH).resolve()).lower() != REAL_DB
        db.init_db(path)
        now = time.time()
        with closing(sqlite3.connect(path)) as conn:
            for uid in (A, B, C, D, ADMIN, OTHER):
                conn.execute("INSERT OR IGNORE INTO brokers(user_id, name, display_name, phone, created_at, updated_at)"
                             " VALUES (?,?,?,?,?,?)",
                             (uid, NAMES.get(uid, "Admin"), NAMES.get(uid, "Admin"), PHONES.get(uid, ""), now, now))
            conn.commit()
        self._hashes = {}

    def add(self, lid, broker, hashes, status="submitted", **over):
        """A kho-eligible listing; `hashes` are names passed to H(). Checks the fixture is reachable (R9)."""
        for name in hashes:
            value = H(name)
            for other_name, other in self._hashes.items():
                if other_name != name:
                    assert (value ^ other).bit_count() > 12, (name, other_name)
            self._hashes[name] = value
        parsed = good_parsed(**over)
        entries = [{"id": f"p{lid}_{i}", "telegram_file_id": f"f{lid}_{i}"} for i in range(4)]
        hashed = {f"u{lid}_{name}": "%016x" % H(name) for name in hashes}
        now = time.time()
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute(
                "INSERT INTO tg_listings(id, broker_id, raw_text, photos, parsed, status, created_at, updated_at,"
                " photo_hashes) VALUES (?,?,?,?,?,?,?,?,?)",
                (lid, broker, f"Cho thuê 12 Bach Dang, Secret Tower, gọi {POST_PHONE}", json.dumps(entries),
                 json.dumps(parsed, ensure_ascii=False), status, now, now, json.dumps(hashed)))
            conn.commit()
        if status == "submitted":
            from db import public_stock
            assert public_stock.eligible(self.listing(lid)), f"fixture {lid} is not kho-eligible"
        return lid

    def listing(self, lid):
        from db.listings import _listing_dict
        with closing(sqlite3.connect(self.path)) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("SELECT * FROM tg_listings WHERE id=?", (lid,)).fetchone()
        return _listing_dict(row)

    def set_hashes(self, lid, hashes):
        hashed = {f"u{lid}_{name}": "%016x" % H(name) for name in hashes}
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute("UPDATE tg_listings SET photo_hashes=? WHERE id=?", (json.dumps(hashed), lid))
            conn.commit()

    def set_status(self, lid, status):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute("UPDATE tg_listings SET status=? WHERE id=?", (status, lid))
            conn.commit()

    def maybe_pair(self, tag, broker_a=A, broker_b=B, price_a=12_000_000, price_b=11_500_000):
        """Two listings of two brokers sharing ONE photo, districts differ -> judge says maybe (same_home.py:165-167)."""
        a, b = f"k{tag}a", f"k{tag}b"
        self.add(a, broker_a, [f"S{tag}", f"Ua{tag}"], price_vnd=price_a, district="Hải Châu")
        self.add(b, broker_b, [f"S{tag}", f"Ub{tag}"], price_vnd=price_b, district="Sơn Trà")
        return a, b

    def rows(self, sql, args=()):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.row_factory = sqlite3.Row
            return [dict(r) for r in conn.execute(sql, args).fetchall()]

    def stock_ids(self):
        from db import public_stock
        return sorted(e["id"] for e in public_stock.public_stock(self.path))

    def stock(self):
        from db import public_stock
        return public_stock.public_stock(self.path)


@pytest.fixture
def world(monkeypatch, tmp_path):
    return World(monkeypatch, str(tmp_path / "khoreview.db"))


def sign_init_data(token, user_id, auth_date=None):
    data = {"auth_date": str(int(auth_date if auth_date is not None else time.time())),
            "query_id": "AAH_khoreview", "user": json.dumps({"id": user_id, "first_name": "T"}, separators=(",", ":"))}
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

    def call(self, method, path, uid=None, body=None):
        headers = {"Content-Type": "application/json"}
        if uid is not None:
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
    import kho_public                      # webapp/ is on sys.path once webapp.server is imported
    monkeypatch.setattr(server, "BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setattr(server, "DEV_MODE", False)
    monkeypatch.setattr(kho_public, "DB_PATH", world.path)
    kho_public.reset()
    h = Http(server)
    h.world = world
    yield h
    h.close()
    kho_public.reset()


class Recorder:
    """The `send` adapter passed to kho_review.run_digest (spec 5): records (text, button_text, url)."""

    def __init__(self, ok=True):
        self.ok = ok
        self.calls = []

    def __call__(self, text, button_text, url):
        self.calls.append((text, button_text, url))
        return self.ok
