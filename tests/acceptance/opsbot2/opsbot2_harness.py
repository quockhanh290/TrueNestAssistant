"""OPSBOT lượt 2 acceptance harness (21/11/2026). Spec: .coord/opsbot2/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.

Nothing here talks to Telegram or runs systemctl: admin_notify._post is replaced by Wire, ops_report._run /
_disk / _now and admin_notify._http_status are replaced per test, the ops bot's run_cmd is replaced by FakeRun.
Every DB lives under tmp_path (guarded against the real broker_bot.db). Missing product code is reached through
need(): a clear failure in that test, not a collection error for the folder.
"""
import asyncio
import datetime as dt
import importlib
import importlib.util
import json
import pathlib
import sqlite3
import sys
from types import SimpleNamespace

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

ADMIN = 7001
BROKER = 8101
BROKER2 = 8102
OPS_TOKEN = "222222:OPSBOT2_TEST_TOKEN_ops_only_aaaaaaaaa"
BROKER_TOKEN = "111111:OPSBOT2_TEST_TOKEN_broker_bbbbbbbbbbb"
REAL_DB = str((pathlib.Path(r"D:\TrueNest\TrueNestAssistant") / "broker_bot.db").resolve()).lower()
VN = dt.timezone(dt.timedelta(hours=7))


def vn_ts(y, m, d, hh=8, mm=0):
    """Epoch seconds of a Vietnam wall-clock time (UTC+7, no DST)."""
    return dt.datetime(y, m, d, hh, mm, tzinfo=VN).timestamp()


# 08:00 Monday 23/11/2026 in Vietnam = 01:00 UTC Monday = 18:00 Sunday 22/11 in Calgary (MST, UTC-7).
MON_0800 = vn_ts(2026, 11, 23, 8, 0)
SUN_0800 = vn_ts(2026, 11, 22, 8, 0)
# 00:30 Tuesday 24/11 in Vietnam = 17:30 UTC Monday 23/11 = 10:30 Monday in Calgary.
TUE_0030 = vn_ts(2026, 11, 24, 0, 30)


def need(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (OPSBOT2 spec): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (OPSBOT2 spec)")
    return getattr(mod, attr)


class Wire:
    """Replaces admin_notify._post; records (token, method, payload)."""

    def __init__(self):
        self.calls = []
        self.fail = False

    def post(self, token, method, payload):
        self.calls.append((token, method, dict(payload)))
        if self.fail:
            return {"ok": False, "description": "Forbidden"}
        return {"ok": True, "result": {"message_id": len(self.calls)}}

    def texts(self):
        return [c[2].get("text") for c in self.calls]


@pytest.fixture
def alerts(monkeypatch, tmp_path):
    """Admin configured, ops token present, alert markers under tmp."""
    from core import config
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.delenv("TRUENEST_ENV", raising=False)
    monkeypatch.delenv("OPS_REPORT_RADAR", raising=False)
    d = tmp_path / "alerts"
    monkeypatch.setenv("OPS_ALERT_DIR", str(d))
    return d


@pytest.fixture
def wire(alerts, monkeypatch):
    w = Wire()
    an = importlib.import_module("tgkit.admin_notify")
    monkeypatch.setattr(an, "_post", w.post)
    return w


@pytest.fixture
def dbp(monkeypatch, tmp_path):
    """A fresh DB under tmp_path, used by config.DB_PATH and BOT_DB_PATH."""
    from core import config
    import db
    path = str(tmp_path / "opsbot2.db")
    assert str(pathlib.Path(path).resolve()).lower() != REAL_DB
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db(path)
    db.get_or_create_broker(BROKER, username="mg1", display_name="Lan Anh", path=path)
    db.get_or_create_broker(BROKER2, username="mg2", display_name="Minh", path=path)
    return path


# ------------------------------------------------------------------ DB seeding (product functions where they exist)

def seed_ai_calls(path, rows):
    """rows: (vn_day, cost_usd, ok). Table made by the product migration (ai/ai_budget.py:168)."""
    from ai import ai_budget
    conn = sqlite3.connect(path)
    try:
        ai_budget._migrate(conn)
        for day, cost, ok in rows:
            conn.execute("INSERT INTO ai_calls (actor_id, role, module, called_at, vn_day, cost_usd, ok)"
                         " VALUES (?,?,?,?,?,?,?)", (BROKER, "broker", "listing_ai", 0.0, day, cost, ok))
        conn.commit()
    finally:
        conn.close()


def seed_ai_notice(path, kind, target, day):
    from ai import ai_budget
    conn = sqlite3.connect(path)
    try:
        ai_budget._migrate(conn)
        conn.execute("INSERT INTO ai_budget_notices (kind, target_id, vn_day) VALUES (?,?,?)", (kind, target, day))
        conn.commit()
    finally:
        conn.close()


def seed_listing(path, broker=BROKER):
    import db
    lid = db.create_listing(broker, raw_text="Cho thuê căn hộ Hải Châu 8tr", status="submitted",
                            parsed={"district": "Hải Châu", "price_vnd": 8000000, "property_type": "apartment"},
                            path=path)
    assert lid, "seed: create_listing returned nothing"
    return lid


def seed_report(path, broker=BROKER, reason="price_wrong"):
    from db import share
    lid = seed_listing(path, broker)
    rid = share.create_listing_report("tok" + str(lid)[-6:], lid, broker, reason, path=path)
    assert rid, "seed: create_listing_report returned nothing"
    return int(rid)


def seed_unpaid_deal(path, broker, commission_vnd, closed_at):
    conn = sqlite3.connect(path)
    try:
        conn.execute("INSERT INTO deals (id, broker_id, client_name, commission_vnd, paid, closed_at, created_at,"
                     " updated_at) VALUES (?,?,?,?,0,?,?,?)",
                     (f"d{broker}{int(commission_vnd)}", broker, "Khách", commission_vnd, closed_at, closed_at,
                      closed_at))
        conn.commit()
    finally:
        conn.close()


# ------------------------------------------------------------------ ops_report system fakes

REGISTRY = """
[[service]]
name = "web-prod"
kind = "web"
unit = "truenest-web@prod.service"
env = "prod"
health = "http://127.0.0.1:18080/api/health"

[[service]]
name = "web-staging"
kind = "web"
unit = "truenest-web@staging.service"
env = "staging"
health = "http://127.0.0.1:18081/api/health"

[[service]]
name = "broker-staging"
kind = "broker"
unit = "truenest-bot@staging.service"
env = "staging"

[[service]]
name = "renter-staging"
kind = "renter"
unit = "truenest-renter@staging.service"
env = "staging"

[[service]]
name = "ops"
kind = "ops"
unit = "truenest-ops.service"
env = "ops"
"""


def write_registry(tmp_path, text=REGISTRY):
    p = tmp_path / "registry.toml"
    p.write_text(text, encoding="utf-8")
    return str(p)


class FakeSystem:
    """Replaces ops_report._run. active: unit -> 'active'/'failed'; restarts: unit -> NRestarts."""

    def __init__(self, active=None, restarts=None):
        self.active = dict(active or {})
        self.restarts = dict(restarts or {})
        self.calls = []

    def run(self, argv, timeout=10):
        argv = list(argv)
        self.calls.append(argv)
        if argv[:2] == ["systemctl", "is-active"]:
            return (0 if self.active.get(argv[2]) == "active" else 3), (self.active.get(argv[2], "inactive") + "\n")
        if argv[:2] == ["systemctl", "show"] and "NRestarts" in argv:
            return 0, f"{self.restarts.get(argv[-1], 0)}\n"
        return 1, ""


@pytest.fixture
def rep(monkeypatch, dbp, wire, tmp_path):
    """tgkit.ops_report with system calls faked; returns a namespace of handles."""
    try:
        opsr = importlib.import_module("tgkit.ops_report")
    except ImportError:
        opsr = None      # RED on main: report() below fails through need() inside the test, not in setup
    sysf = FakeSystem(active={"truenest-web@staging.service": "active", "truenest-bot@staging.service": "active",
                              "truenest-renter@staging.service": "active"})
    if opsr is not None:
        monkeypatch.setattr(opsr, "_run", sysf.run, raising=False)
        monkeypatch.setattr(opsr, "_disk", lambda p: (40 * 2 ** 30, 80 * 2 ** 30), raising=False)
        monkeypatch.setattr(opsr, "_now", lambda: MON_0800, raising=False)
    var = tmp_path / "var"
    (var / "staging" / "logs").mkdir(parents=True)
    ns = SimpleNamespace(mod=opsr, sys=sysf, var=var, reg=write_registry(tmp_path), path=dbp, wire=wire,
                         alerts=pathlib.Path(str(tmp_path / "alerts")))

    def clock(ts):
        monkeypatch.setattr(need("tgkit.ops_report"), "_now", lambda: ts, raising=False)
    ns.clock = clock

    def main(*argv):
        return need("tgkit.ops_report", "main")(list(argv))
    ns.main = main

    def report(*extra):
        return main("--env", "staging", "report", "--registry", ns.reg, "--var", str(var), *extra)
    ns.report = report
    return ns


# ------------------------------------------------------------------ ops bot

OPS_SRC = ROOT / "deploy" / "vps" / "ops_bot" / "ops_bot.py"


def load_ops_bot(name="ops_bot_opsbot2_acc"):
    spec = importlib.util.spec_from_file_location(name, OPS_SRC)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class FakeMsg:
    def __init__(self):
        self.replies = []

    async def reply_text(self, text, reply_markup=None, **kw):
        self.replies.append((text, reply_markup))


class FakeQuery:
    def __init__(self, uid, data):
        self.from_user = SimpleNamespace(id=uid)
        self.data = data
        self.answers = []
        self.edits = []
        self.message = FakeMsg()

    async def answer(self, text=None, show_alert=False, **kw):
        self.answers.append((text, show_alert))

    async def edit_message_text(self, text, reply_markup=None, **kw):
        self.edits.append((text, reply_markup))


def ops_update(uid):
    return SimpleNamespace(effective_user=SimpleNamespace(id=uid), message=FakeMsg(), callback_query=None)


def cb_update(uid, data):
    q = FakeQuery(uid, data)
    return SimpleNamespace(effective_user=SimpleNamespace(id=uid), message=None, callback_query=q), q


def ctx(args=()):
    return SimpleNamespace(args=list(args), bot=None, user_data={}, bot_data={})


class FakeRun:
    """Replaces ops_bot.run_cmd. answers: tuple(argv tail after the opsreport path) -> (rc, out)."""

    def __init__(self, answers=None):
        self.answers = dict(answers or {})
        self.calls = []

    def __call__(self, argv, timeout=None):
        self.calls.append(list(argv))
        return self.answers.get(tuple(argv[1:]), (0, ""))


def run(coro):
    return asyncio.run(coro)


def page_json(text, buttons):
    return json.dumps({"text": text, "buttons": buttons}, ensure_ascii=False)
