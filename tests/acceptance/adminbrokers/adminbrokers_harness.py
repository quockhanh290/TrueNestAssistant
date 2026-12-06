"""ADMINBROKERS acceptance harness (05/12/2026). Spec: docs/specs/adminbrokers-2026-12-05.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.

Every test gets its OWN temporary SQLite file (tmp_path); config.DB_PATH is pointed there and checked, so no test
can touch broker_bot.db. Seeding is plain SQL on tables that already exist on main (schema read 05/12 from db/*.py),
so the seed itself never depends on the code under test. New product code (db.admin_brokers, the API, the settings,
db.brokers.touch_last_seen) is reached through need(): missing = a clear failure in that test, not a collection error.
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
TESTS = ROOT / "tests"
for p in (str(ROOT), str(TESTS)):
    if p not in sys.path:
        sys.path.insert(0, p)

ADMIN = 7001          # config.ADMIN_TELEGRAM_ID in every test
OTHER = 7002          # a signed-in broker who is not the admin
BROKER_TOKEN = "111111:ADMINBROKERS_TEST_TOKEN"
REAL_DB = str((pathlib.Path(r"D:\TrueNest\TrueNestAssistant") / "broker_bot.db").resolve()).lower()

DAY = 86400
HOUR = 3600
NOW = 1_796_000_000.0      # fixed clock for the db-level tests (06/12/2026 ~ 13:33 VN)

FLAG_CODES = ("debt", "quiet", "reports", "outside_group", "missed_lead", "deal_gap", "stale_viewing",
              "low_rating", "premium_ending")
NEW_SETTINGS = {"ADMIN_QUIET_DAYS": 7, "ADMIN_LEAD_REPLY_HOURS": 24, "ADMIN_VIEWING_STALE_HOURS": 24,
                "ADMIN_REVIEW_MIN_COUNT": 3, "ADMIN_PREMIUM_SOON_DAYS": 3}

# Client data that must never leave the server through these screens (spec 5).
SECRET_CLIENT_NAME = "Khach Bi Mat Tuan"
SECRET_CLIENT_PHONE = "0912000111"


def need(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (ADMINBROKERS spec): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (ADMINBROKERS spec)")
    return getattr(mod, attr)


def ab():
    return need("db.admin_brokers")


def rows(world, now=NOW):
    return need("db.admin_brokers", "rows")(now=now, path=world.path)


def row_of(world, broker_id, now=NOW):
    found = [r for r in rows(world, now) if r["broker_id"] == broker_id]
    assert found, f"không thấy môi giới {broker_id} trong rows()"
    return found[0]


def codes(row):
    return [f["code"] for f in row["flags"]]


def flag(row, code):
    found = [f for f in row["flags"] if f["code"] == code]
    return found[0] if found else None


class World:
    def __init__(self, monkeypatch, path):
        from core import config
        import db
        self.path, self.mp, self.config, self.db = path, monkeypatch, config, db
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
        monkeypatch.setattr(config, "UNLIMITED_TELEGRAM_IDS", frozenset(), raising=False)
        for key in NEW_SETTINGS:
            monkeypatch.delenv(key, raising=False)
        assert str(pathlib.Path(config.DB_PATH).resolve()).lower() != REAL_DB
        db.init_db(path)
        from db import renter, ops_act
        renter.migrate(path)
        ops_act.ensure_tables(path)
        with closing(sqlite3.connect(path)) as conn:
            from db import bridge
            conn.row_factory = sqlite3.Row
            bridge.migrate(conn)
            conn.commit()
        self._ids = 0

    # ------------------------------------------------------------------ raw SQL
    def sql(self, query, args=()):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.execute(query, args)
            out = [dict(r) for r in cur.fetchall()] if cur.description else []
            conn.commit()
            return out

    def many(self, query, seq):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.executemany(query, seq)
            conn.commit()

    def nid(self, prefix):
        self._ids += 1
        return f"{prefix}{self._ids}"

    # ------------------------------------------------------------------ seeds
    def broker(self, uid, name="Môi giới", *, created=NOW - 60 * DAY, seen=NOW - HOUR, phone=None, username=None,
               tier="free", tier_expires_at=None, trial_ends_at=None):
        self.db.get_or_create_broker(uid, username=username or f"u{uid}", display_name=name, path=self.path)
        self.sql("UPDATE brokers SET created_at=?, last_seen_at=?, phone=?, tier=?, tier_expires_at=?, "
                 "trial_ends_at=? WHERE user_id=?",
                 (created, seen, phone, tier, tier_expires_at, trial_ends_at, uid))
        return uid

    def listing(self, uid, status="submitted", created=NOW - 20 * DAY):
        lid = self.nid("L")
        self.sql("INSERT INTO tg_listings (id, broker_id, status, created_at, updated_at) VALUES (?,?,?,?,?)",
                 (lid, uid, status, created, created))
        return lid

    def client(self, uid, cid=None, name=SECRET_CLIENT_NAME, phone=SECRET_CLIENT_PHONE, created=NOW - 10 * DAY):
        cid = cid or self.nid("C")
        self.sql("INSERT INTO clients (id, broker_id, name, phone, created_at, updated_at) VALUES (?,?,?,?,?,?)",
                 (cid, uid, name, phone, created, created))
        return cid

    def viewing(self, uid, scheduled, status="scheduled", created=None, client_name=SECRET_CLIENT_NAME):
        vid = self.nid("V")
        created = scheduled - DAY if created is None else created
        self.sql("INSERT INTO viewings (id, broker_id, client_name, scheduled_at, status, created_at, updated_at) "
                 "VALUES (?,?,?,?,?,?,?)", (vid, uid, client_name, scheduled, status, created, created))
        return vid

    def send(self, uid, sent_at, cancelled=None):
        tok = self.nid("T")
        self.sql("INSERT INTO share_pages (token, broker_id, created_at, expires_at, sent_confirmed_at, cancelled_at) "
                 "VALUES (?,?,?,?,?,?)", (tok, uid, sent_at, sent_at + 30 * DAY, sent_at, cancelled))
        return tok

    def deal(self, uid, closed=NOW - 30 * DAY, commission=10_000_000, paid=0, client_name=SECRET_CLIENT_NAME):
        did = self.nid("D")
        self.sql("INSERT INTO deals (id, broker_id, client_name, commission_vnd, paid, closed_at, created_at, "
                 "updated_at) VALUES (?,?,?,?,?,?,?,?)", (did, uid, client_name, commission, paid, closed, closed, closed))
        return did

    def report(self, uid, reviewed=0, created=NOW - 2 * DAY):
        self.sql("INSERT INTO listing_reports (token, listing_id, broker_id, reason, created_at, reviewed) "
                 "VALUES (?,?,?,?,?,?)", (self.nid("RT"), self.nid("RL"), uid, "sai giá", created, reviewed))

    def review(self, uid, stars, created=NOW - 5 * DAY):
        vid = self.nid("RV")
        self.sql("INSERT INTO renter_broker_review (viewing_id, request_id, broker_id, stars, tags, source, "
                 "created_at, updated_at) VALUES (?,?,?,?,'[]','bot',?,?)", (vid, "rq-" + vid, uid, stars, created, created))

    def match_request(self, owner, status="open", updated=None, created=NOW - 3 * DAY):
        mid = self.nid("MR")
        self.sql("INSERT INTO match_requests (id, broker_id, client_id, status, created_at, updated_at) "
                 "VALUES (?,?,?,?,?,?)", (mid, owner, "renter-client:" + mid, status, created,
                                          created if updated is None else updated))
        return mid

    def lead(self, uid, sent_at, mid=None, status="sent", request_status="open", request_updated=None):
        mid = mid or self.match_request(ADMIN, status=request_status, updated=request_updated)
        self.sql("INSERT INTO send_queue (kind, request_id, broker_id, payload, status, attempts, next_try_at, sent_at) "
                 "VALUES ('renter_lead',?,?,'{}',?,1,?,?)", (mid, uid, status, sent_at, sent_at if status == "sent" else None))
        return mid

    def respond(self, mid, uid, at):
        self.sql("INSERT INTO match_responses (id, request_id, responder_broker_id, listing_ids, created_at, updated_at) "
                 "VALUES (?,?,?,'[\"L1\"]',?,?)", (self.nid("RS"), mid, uid, at, at))

    def hold_history(self, mid, uid, at):
        self.sql("INSERT INTO match_slot_history (request_id, broker_id, held_at) VALUES (?,?,?)", (mid, uid, at))

    def deal_gap(self, uid, status="open", created=NOW - DAY):
        key = self.nid("deal_gap:rq:")
        self.sql("INSERT INTO ops_alerts (key, signal, target, data, created_at, status) VALUES (?,?,?,?,?,?)",
                 (key, "deal_gap", key, json.dumps({"broker_id": uid, "request_id": "rq", "listing_id": "L1"}),
                  created, status))

    def bridge(self, uid, channel, last_at):
        self.sql("INSERT OR REPLACE INTO bridge_sessions (broker_id, channel, last_at) VALUES (?,?,?)",
                 (uid, channel, last_at))

    def set_setting(self, key, value):
        from db import settings
        settings.set(key, value, ADMIN, source="webapp", path=self.path)
        clear = getattr(settings, "clear_cache", None) or getattr(settings, "_clear_cache", None)
        if clear:
            clear()


@pytest.fixture
def world(monkeypatch, tmp_path):
    return World(monkeypatch, str(tmp_path / "adminbrokers.db"))


def sign_init_data(token, user_id, auth_date=None):
    data = {"auth_date": str(int(auth_date if auth_date is not None else time.time())),
            "query_id": "AAH_adminbrokers", "user": json.dumps({"id": user_id, "first_name": "T"}, separators=(",", ":"))}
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
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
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

    def get(self, path, uid=ADMIN):
        return self.call("GET", path, uid=uid)

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


@pytest.fixture
def app(world, monkeypatch):
    import webapp.server as server
    monkeypatch.setattr(server, "BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setattr(server, "DEV_MODE", False)
    world.broker(ADMIN, "Khanh Admin", seen=time.time() - 60)
    world.broker(OTHER, "Other Broker", seen=time.time() - 60)
    h = Http(server)
    h.world = world
    yield h
    h.close()
