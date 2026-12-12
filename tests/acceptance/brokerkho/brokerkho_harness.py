"""BROKER-KHO acceptance harness (03/12/2026). Spec: docs/spec/broker-kho-page-2026-12-03.md

ACCEPTANCE FILE: written by the gate (Opus). The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only. If a test looks wrong, stop and report file:line and the reason.

Every test gets its OWN temporary SQLite file (tmp_path); config.DB_PATH points there and is checked against the real
broker_bot.db (tests/conftest.py already sets BOT_DB_PATH before config is imported). The real webapp.server runs in a
thread on port 0; broker calls carry a real signed initData. New product code (db/broker_page.py, webapp/broker_page.py,
the /m/ and /api/broker-page routes) is reached through need() or over HTTP: missing = a clear failure in that test,
never a collection error for the folder.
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
import uuid
from contextlib import closing
from urllib.parse import urlencode

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DAY = 86400.0
P, Q, F, E = 9301, 9302, 9303, 9304          # P, Q premium; F free (never premium); E premium that ends in a test
NAMES = {P: "Trần Minh Anh", Q: "Trần Minh Anh", F: "Hoa Le", E: "Nam Pham"}   # P and Q share a name (slug -2 rule)
PHONES = {P: "0901234567", Q: "0912345678", F: "0923456789", E: "0934567890"}
POST_PHONE = "0909999999"                     # the phone inside the listing post: never on /m/
BROKER_TOKEN = "111111:BROKERKHO_TEST_TOKEN"
REAL_DB = str((pathlib.Path(r"D:\TrueNest\TrueNestAssistant") / "broker_bot.db").resolve()).lower()
SPEC = "docs/spec/broker-kho-page-2026-12-03.md"


def need(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có ({SPEC}): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có ({SPEC})")
    return getattr(mod, attr)


def bp():
    return need("db.broker_page")


def good_parsed(**over):
    parsed = {
        "price_vnd": 12_000_000, "primary_phone": POST_PHONE, "district": "Hải Châu", "ward": "Thạch Thang",
        "bedrooms": 2, "bathrooms": 2, "property_type": "apartment", "furnishing": "full",
        "available_from": "2026-12-01", "area_m2": 65, "street": "Bạch Đằng", "building_name": "Secret Tower",
        "location": "12 Bạch Đằng", "amenities": ["pool", "gym"],
    }
    parsed.update(over)
    return parsed


class World:
    def __init__(self, monkeypatch, path):
        from core import config
        import db
        self.path = path
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setattr(config, "UNLIMITED_TELEGRAM_IDS", frozenset(), raising=False)
        monkeypatch.setattr(config, "WEBAPP_URL", "https://truenest.test", raising=False)
        assert str(pathlib.Path(config.DB_PATH).resolve()).lower() != REAL_DB
        db.init_db(path)
        now = time.time()
        with closing(sqlite3.connect(path)) as conn:
            for uid in (P, Q, F, E):
                conn.execute("INSERT INTO brokers(user_id, name, display_name, phone, created_at, updated_at, pronoun)"
                             " VALUES (?,?,?,?,?,?,?)", (uid, NAMES[uid], NAMES[uid], PHONES[uid], now, now, "anh"))
            conn.commit()
        for uid in (P, Q, E):
            self.set_premium(uid)
        from db import gate
        assert gate.effective_tier(F, path=path) == "free", "fixture: F must be free (pilot mode off, no trial)"
        assert gate.effective_tier(P, path=path) == "premium", "fixture: P must be premium"

    # -- tiers ------------------------------------------------------------
    def set_premium(self, uid, days=30):
        self.exec("UPDATE brokers SET tier='premium', tier_expires_at=? WHERE user_id=?", (time.time() + days * DAY, uid))

    def end_premium(self, uid):
        """Premium ran out yesterday (db/gate.py effective_tier reads tier_expires_at < now as free)."""
        self.exec("UPDATE brokers SET tier_expires_at=? WHERE user_id=?", (time.time() - DAY, uid))

    # -- data ---------------------------------------------------------------
    def add(self, lid, broker, status="submitted", photos=3, **over):
        entries = [{"id": f"p{lid}_{i}", "telegram_file_id": f"f{lid}_{i}",
                    "web_url": f"/media/pub/{lid}_{i}.jpg"} for i in range(photos)]
        now = time.time()
        self.exec("INSERT INTO tg_listings(id, broker_id, raw_text, photos, parsed, status, created_at, updated_at)"
                  " VALUES (?,?,?,?,?,?,?,?)",
                  (lid, broker, f"Cho thuê 12 Bạch Đằng, Secret Tower, gọi {POST_PHONE}", json.dumps(entries),
                   json.dumps(good_parsed(**over), ensure_ascii=False), status, now, now))
        return lid

    def deal(self, did, broker, source):
        now = time.time()
        self.exec("INSERT INTO deals(id, broker_id, client_name, closed_at, created_at, updated_at, source)"
                  " VALUES (?,?,?,?,?,?,?)", (did, broker, "Khách", now, now, now, source))

    def exec(self, sql, args=()):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute(sql, args)
            conn.commit()

    def rows(self, sql, args=()):
        _flush_counts()                         # LISTINGREPORT PERF: page counts are written by a background thread
        with closing(sqlite3.connect(self.path)) as conn:
            conn.row_factory = sqlite3.Row
            return [dict(r) for r in conn.execute(sql, args).fetchall()]


def _flush_counts():
    broker_page = sys.modules.get("broker_page")        # the module webapp/server.py imported (top-level name)
    if broker_page is not None and hasattr(broker_page, "flush_counts"):
        broker_page.flush_counts()


@pytest.fixture
def world(monkeypatch, tmp_path):
    yield World(monkeypatch, str(tmp_path / "brokerkho.db"))
    _flush_counts()                             # nothing queued may write into the next test's database


def sign_init_data(token, user_id, username=None):
    """username: the Telegram username inside initData (BROKERKHO-SETTINGS 04/12: the page name follows it)."""
    user = {"id": user_id, "first_name": "T"}
    if username:
        user["username"] = username
    data = {"auth_date": str(int(time.time())), "query_id": "AAH_brokerkho",
            "user": json.dumps(user, separators=(",", ":"))}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(data)


class Http:
    """The real webapp.server in a thread. Never follows a redirect (http.client), so 301 + Location are visible."""

    def __init__(self, server):
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.srv.daemon_threads = True
        self.port = self.srv.server_address[1]
        self.usernames = {}        # uid -> Telegram username sent in initData (none = the broker has no username)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def call(self, method, path, uid=None, body=None, headers=None):
        """-> (status, json-or-{'_raw': text}, raw text, lower-cased headers)."""
        headers = {"Content-Type": "application/json", **(headers or {})}
        if uid is not None:
            headers["X-Telegram-Init-Data"] = sign_init_data(BROKER_TOKEN, uid, self.usernames.get(uid))
        if method in ("PUT", "POST", "DELETE"):
            headers.setdefault("Idempotency-Key", uuid.uuid4().hex)
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            conn.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers)
            res = conn.getresponse()
            raw = res.read().decode("utf-8", "replace")
            try:
                data = json.loads(raw) if raw else {}
            except ValueError:
                data = {"_raw": raw}
            return res.status, data, raw, {k.lower(): v for k, v in res.getheaders()}
        finally:
            conn.close()

    # broker side (mini app)
    def page_settings(self, uid):
        return self.call("GET", "/api/broker-page", uid=uid)

    def put(self, uid, **fields):
        return self.call("PUT", "/api/broker-page", uid=uid, body=fields)

    # public side
    def m(self, slug, query=""):
        return self.call("GET", f"/m/{slug}" + (f"?{query}" if query else ""))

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


def open_page(app, uid):
    """First GET of Cài đặt › Trang kho by a premium broker creates the page row and returns its slug (spec 3.1)."""
    status, data, raw, _ = app.page_settings(uid)
    assert status == 200, f"GET /api/broker-page cho MG premium phải 200 (spec 3.1), nhận {status}: {raw[:200]}"
    assert data.get("slug"), f"thiếu slug trong {data}"
    return data["slug"]


# Verbatim lines of ui/mock-broker-kho-2026-12-03/COPY.md (Khanh approved all 79 lines 03/12/2026).
COPY = {
    # MMAP 10/12: K7 was "Bản đồ theo khu" (one circle per home now)
    "K6": "Danh sách", "K7": "Bản đồ", "K8": "Tìm theo tên, khu vực…", "K10": "Tất cả",
    "K11": "Căn nổi bật", "K15": "Chưa ưng căn nào?",
    "M2": "Vị trí gần đúng, dựa trên thông tin tin đăng.",   # Khanh duyet nguyen van 11/12
    "N1": "Trang này không còn",
    "N2": "Link có thể đã đổi hoặc trang đang tạm ẩn. Hỏi lại môi giới đã gửi link cho bạn.",
    "N3": "Tìm căn qua TrueNest",
    "C1": "Trang Môi giới cá nhân của tôi",
    "C2": "Đổi gì cũng lưu ngay. Khách thấy bản mới khi mở lại trang.",
    "C25": "Cho Google tìm thấy trang",
    "C26": "Tắt thì chỉ người có link mới mở được",
    "C30": "Dòng «Đã xác minh · N căn đã cho thuê» do TrueNest tính, không sửa tay. Chỉ đếm căn chốt qua TrueNest; "
           "chưa có căn nào thì ẩn số.",
    "C33": "Tên này đã có người dùng. Thử {suggest}.",
    "C34": "Tên chỉ gồm chữ thường không dấu, số và dấu gạch ngang, dài 3–30 ký tự.",
    "C35": "{you} đổi tên được lần nữa sau {date}.",
    "C36": "Số Telegram khác số trong hồ sơ. Sửa số trong Hồ sơ rồi xác minh lại.",
    "C37": "Trang Môi giới cá nhân có ở gói Premium. Khách xem được mọi căn của {you} qua một link.",
    "C39": "Trang Môi giới cá nhân đang ẩn vì gói Premium đã hết. Tên {slug} vẫn giữ cho {you}.",
}
