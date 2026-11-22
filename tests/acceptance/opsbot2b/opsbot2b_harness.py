"""OPSBOT lượt 2b acceptance harness (21/11/2026). Spec: .coord/opsbot2/spec.md mục 15.

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.

Nothing here talks to Telegram: admin_notify._post / _post_photo are replaced by Wire, the ops bot's run_cmd by
FakeRun, the broker bot's ctx.bot by FakeBot. Every DB lives under C:/tmp/opsbot2b/<random>/ (guarded against the
real broker_bot.db). Missing product code is reached through need(): a clear failure in that test.

Race(): a sqlite3.Connection factory that makes two named threads both finish their first read of a table before
either of them goes on. It reproduces "two taps processed at the same time" deterministically: a check-then-write
rule lets both through, an atomic `UPDATE ... WHERE <still pending>` lets exactly one through. Rows are fully read
before waiting, so no SQLite lock is held while a thread waits (no deadlock), and the wait has a timeout.
"""
import asyncio
import importlib
import importlib.util
import json
import pathlib
import shutil
import sqlite3
import sys
import threading
import time
import uuid
from types import SimpleNamespace

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

ADMIN = 7001
BROKER = 8101
BROKER2 = 8102
STRANGER = 9999
OPS_TOKEN = "222222:OPSBOT2B_TEST_TOKEN_ops_only_aaaaaaaa"
BROKER_TOKEN = "111111:OPSBOT2B_TEST_TOKEN_broker_bbbbbbbbbb"
REAL_DB = str((pathlib.Path(r"D:\TrueNest\TrueNestAssistant") / "broker_bot.db").resolve()).lower()
DAY = 86400
TMP_ROOT = pathlib.Path("C:/tmp/opsbot2b")


def need(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (OPSBOT2b spec 15): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (OPSBOT2b spec 15)")
    return getattr(mod, attr)


def run(coro):
    return asyncio.run(coro)


# ------------------------------------------------------------------ admin / tokens / Telegram wire

class Wire:
    """Replaces admin_notify._post (and _post_photo when present); records (token, method, payload)."""

    def __init__(self):
        self.calls = []
        self.photos = []
        self.fail = False

    def post(self, token, method, payload):
        self.calls.append((token, method, dict(payload)))
        if self.fail:
            return {"ok": False, "description": "Forbidden"}
        return {"ok": True, "result": {"message_id": len(self.calls)}}

    def post_photo(self, token, payload, photo):
        self.photos.append((token, dict(payload), bytes(photo)))
        if self.fail:
            return {"ok": False, "description": "Forbidden"}
        return {"ok": True, "result": {"message_id": 100 + len(self.photos)}}


@pytest.fixture
def admin_env(monkeypatch):
    from core import config
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setenv("TRUENEST_ENV", "staging")


@pytest.fixture
def wire(admin_env, monkeypatch):
    w = Wire()
    an = importlib.import_module("tgkit.admin_notify")
    monkeypatch.setattr(an, "_post", w.post)
    monkeypatch.setattr(an, "_post_photo", w.post_photo, raising=False)
    return w


# ------------------------------------------------------------------ DB under C:/tmp

@pytest.fixture
def dbp(monkeypatch, admin_env):
    """A fresh DB under C:/tmp/opsbot2b/<random>/, used by config.DB_PATH and BOT_DB_PATH."""
    from core import config
    import db
    d = TMP_ROOT / uuid.uuid4().hex[:12]
    d.mkdir(parents=True, exist_ok=True)
    path = str(d / "opsbot2b.db")
    assert str(pathlib.Path(path).resolve()).lower() != REAL_DB
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db(path)
    db.get_or_create_broker(BROKER, username="mg1", display_name="Lan Anh", path=path)
    db.get_or_create_broker(BROKER2, username="mg2", display_name="Minh", path=path)
    db.get_or_create_broker(ADMIN, username="khanh", display_name="Khanh", path=path)
    yield path
    shutil.rmtree(d, ignore_errors=True)


def seed_deal(path, broker=BROKER, commission_vnd=4_000_000, bill_sent=True, paid=0):
    """An unpaid deal whose bill has reached the admin (bill_sent_at set), as forward_receipt_to_admin leaves it."""
    deal_id = "deal:" + uuid.uuid4().hex[:12]
    now = time.time()
    conn = sqlite3.connect(path)
    try:
        conn.execute("INSERT INTO deals (id, broker_id, client_name, commission_vnd, paid, closed_at, created_at,"
                     " updated_at, bill_sent_at) VALUES (?,?,?,?,?,?,?,?,?)",
                     (deal_id, broker, "Khách", commission_vnd, paid, now - DAY, now - DAY, now - DAY,
                      int((now - 60) * 1000) / 1000 if bill_sent else None))
        conn.commit()
    finally:
        conn.close()
    return deal_id


def bill_tok(path, deal_id):
    """The mark a photo button carries: send time in milliseconds, base 36 (OPSACT 2b)."""
    n, out = round(deal_row(path, deal_id)["bill_sent_at"] * 1000), ""
    while n:
        n, r = divmod(n, 36)
        out = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + out
    return out


def deal_row(path, deal_id):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        r = conn.execute("SELECT * FROM deals WHERE id=?", (deal_id,)).fetchone()
        return dict(r) if r else None
    finally:
        conn.close()


def broker_row(path, uid):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        return dict(conn.execute("SELECT * FROM brokers WHERE user_id=?", (uid,)).fetchone())
    finally:
        conn.close()


def outbox_rows(path, ntype=None):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        try:
            rows = conn.execute("SELECT * FROM outbox_notifications ORDER BY created_at").fetchall()
        except sqlite3.OperationalError:
            return []
        out = [dict(r) for r in rows]
    finally:
        conn.close()
    for r in out:
        try:
            r["payload"] = json.loads(r.get("payload") or "{}")
        except ValueError:
            r["payload"] = {}
    return [r for r in out if ntype is None or r["ntype"] == ntype]


def dump(path):
    conn = sqlite3.connect(path)
    try:
        return list(conn.iterdump())
    finally:
        conn.close()


def add_audit(path, deal_id, broker=BROKER, action="edit", field="commission_vnd", old="4000000", new="3000000",
              at=None):
    conn = sqlite3.connect(path)
    try:
        conn.execute("INSERT INTO deal_audit (id, deal_id, broker_id, action, field, old_value, new_value, fee_old,"
                     " fee_new, fee_rate, actor_id, source, snapshot, at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     ("dlog:" + uuid.uuid4().hex[:12], deal_id, broker, action, field, old, new, 1_200_000, 900_000,
                      0.3, broker, "bot", "{}", at if at is not None else time.time() - 3600))
        conn.commit()
    finally:
        conn.close()


# ------------------------------------------------------------------ deterministic race

class _Rows:
    """A fully read result standing in for a cursor (fetchone / fetchall / iteration / rowcount)."""

    def __init__(self, rows, cur):
        self._rows = list(rows)
        self.rowcount = cur.rowcount
        self.lastrowid = cur.lastrowid
        self.description = cur.description

    def fetchone(self):
        return self._rows.pop(0) if self._rows else None

    def fetchall(self):
        rows, self._rows = self._rows, []
        return rows

    def fetchmany(self, n=1):
        rows, self._rows = self._rows[:n], self._rows[n:]
        return rows

    def __iter__(self):
        return iter(self.fetchall())


class Race:
    """Install with race.install(monkeypatch, table); then race.run(fn_a, fn_b) runs both in threads."""

    def __init__(self, timeout=1.5):
        self.barrier = threading.Barrier(2, timeout=timeout)
        self.local = threading.local()
        self.names = {"race-a", "race-b"}
        self.met = 0

    def install(self, monkeypatch, table):
        race = self
        needle = f"from {table}".lower()

        class RaceConn(sqlite3.Connection):
            def execute(self, sql, *args, **kw):
                cur = super().execute(sql, *args, **kw)
                low = " ".join(str(sql).lower().split())
                if (threading.current_thread().name in race.names and low.startswith("select")
                        and needle in low and not getattr(race.local, "waited", False)):
                    race.local.waited = True
                    rows = cur.fetchall()
                    try:
                        race.barrier.wait()
                        race.met += 1
                    except threading.BrokenBarrierError:
                        pass
                    return _Rows(rows, cur)
                return cur

        real = sqlite3.connect

        def connect(*a, **kw):
            kw.setdefault("factory", RaceConn)
            kw.setdefault("timeout", 10)
            return real(*a, **kw)

        monkeypatch.setattr(sqlite3, "connect", connect)
        return self

    def run(self, fn_a, fn_b):
        out, errs = {}, []

        def wrap(key, fn):
            try:
                out[key] = fn()
            except BaseException as exc:  # noqa: BLE001 - reported below
                errs.append(exc)

        ta = threading.Thread(target=wrap, args=("a", fn_a), name="race-a")
        tb = threading.Thread(target=wrap, args=("b", fn_b), name="race-b")
        ta.start(); tb.start(); ta.join(30); tb.join(30)
        if errs:
            raise errs[0]
        return out.get("a"), out.get("b")


# ------------------------------------------------------------------ broker bot fakes (python-telegram-bot shapes)

class FakeBot:
    def __init__(self):
        self.sent = []      # (chat_id, text, kwargs)
        self.photos = []
        self.file_bytes = b"\xff\xd8\xff\xe0FAKEJPEG"

    async def send_message(self, chat_id=None, text=None, **kw):
        self.sent.append((chat_id, text, kw))
        return SimpleNamespace(message_id=len(self.sent))

    async def send_photo(self, chat_id=None, photo=None, caption=None, **kw):
        self.photos.append((chat_id, photo, caption, kw))
        return SimpleNamespace(message_id=500 + len(self.photos))

    async def get_file(self, file_id):
        data = self.file_bytes

        class _F:
            async def download_as_bytearray(self_inner):
                return bytearray(data)
        return _F()

    def to(self, chat_id):
        return [t for c, t, _ in self.sent if c == chat_id]


class FakeMessage:
    def __init__(self, uid, caption="💰 Broker Lan Anh vừa up bill chuyển khoản!"):
        self.caption = caption
        self.chat_id = uid
        self.from_user = SimpleNamespace(id=uid)
        self.replies = []

    async def reply_text(self, text, **kw):
        self.replies.append((text, kw))


class FakeQuery:
    def __init__(self, uid, data, caption="💰 Broker Lan Anh vừa up bill chuyển khoản!"):
        self.from_user = SimpleNamespace(id=uid)
        self.data = data
        self.message = FakeMessage(uid, caption)
        self.answers = []
        self.captions = []
        self.edits = []

    async def answer(self, text=None, show_alert=False, **kw):
        self.answers.append((text, show_alert))

    async def edit_message_caption(self, caption=None, **kw):
        self.captions.append((caption, kw))
        self.message.caption = caption

    async def edit_message_text(self, text=None, **kw):
        self.edits.append((text, kw))


def broker_ctx(bot=None, args=()):
    return SimpleNamespace(bot=bot or FakeBot(), args=list(args), user_data={}, bot_data={}, chat_data={})


def cb(uid, data, caption="💰 Broker Lan Anh vừa up bill chuyển khoản!"):
    q = FakeQuery(uid, data, caption)
    return SimpleNamespace(callback_query=q, effective_user=q.from_user, message=None,
                           effective_chat=SimpleNamespace(id=uid)), q


def cmd(uid, text):
    m = FakeMessage(uid)
    m.text = text
    return SimpleNamespace(message=m, effective_user=m.from_user, callback_query=None,
                           effective_chat=SimpleNamespace(id=uid)), m


# ------------------------------------------------------------------ ops bot

OPS_SRC = ROOT / "deploy" / "vps" / "ops_bot" / "ops_bot.py"


def load_ops_bot(name="ops_bot_opsbot2b_acc"):
    spec = importlib.util.spec_from_file_location(name, OPS_SRC)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class FakeRun:
    """Replaces ops_bot.run_cmd. answers: tuple(argv tail after the opsreport path) -> (rc, out)."""

    def __init__(self, answers=None):
        self.answers = dict(answers or {})
        self.calls = []

    def __call__(self, argv, timeout=None):
        self.calls.append(list(argv))
        return self.answers.get(tuple(argv[1:]), (0, ""))


def ops_update(uid):
    m = FakeMessage(uid)
    return SimpleNamespace(effective_user=SimpleNamespace(id=uid), message=m, callback_query=None), m


def ops_cb(uid, data, caption="💰 Broker Lan Anh vừa up bill chuyển khoản!"):
    q = FakeQuery(uid, data, caption)
    return SimpleNamespace(effective_user=SimpleNamespace(id=uid), message=None, callback_query=q), q


def ops_ctx(args=()):
    return SimpleNamespace(args=list(args), bot=None, user_data={}, bot_data={})
