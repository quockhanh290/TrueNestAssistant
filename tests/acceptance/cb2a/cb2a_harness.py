"""CB2a acceptance harness (30/10/2026). Spec: .coord/clientbot/spec-cb2.md (sections 5, 7, 8, 9.3 + addendum).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail anything in
this folder; make the tests pass by changing product code only.

Real paths only (R7): real db / feat_match / webapp.api functions run against a temporary SQLite file
(config.DB_PATH points at it, never broker_bot.db), with a fake Telegram bot that records every chat id.
Time comes from ONE fake clock that replaces db.*._now and db.vntime.now (G10).
New product modules/functions are imported inside tests through prod()/need(), so a missing one turns
only that test red (AssertionError) and never breaks collection.
"""
import asyncio
import importlib
import inspect
import json
import os
import pathlib
import pkgutil
import sqlite3
import sys
import tempfile
import time
import types
from contextlib import closing

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_FALLBACK = pathlib.Path(os.environ.get("CB2A_ROOT", r"D:\TrueNest\TrueNestCB1"))


def _find_root():
    for p in [_HERE, *_HERE.parents]:
        if (p / "bot.py").exists() and (p / "core/schema.py").exists():
            return p
    return _FALLBACK


ROOT = _find_root()
if not os.environ.get("BOT_DB_PATH"):
    os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="cb2a_"), "t.db")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DAY = 86400
HOUR = 3600
ADMIN = 990001
REQ_OWNER, B1, B2, B3, B4, B5 = 5001, 5002, 5003, 5004, 5005, 5006
RENTER_TG = 9100001
GROUP_ID = -100777000   # a legitimate negative chat id: the old broker group


def prod(name):
    """Import a product module; a missing one is an AssertionError, never an ImportError."""
    try:
        return importlib.import_module(name)
    except ImportError as exc:
        raise AssertionError(f"product module {name} is not importable yet: {exc}")


def need(modname, attr):
    """Fetch a product function by name; missing is an AssertionError."""
    mod = prod(modname)
    if not hasattr(mod, attr):
        raise AssertionError(f"{modname}.{attr} does not exist yet")
    return getattr(mod, attr)


def run(value):
    """Run a coroutine, or return a plain value (the sender / tick may be sync or async)."""
    if inspect.isawaitable(value):
        return asyncio.run(value)
    return value


class Clock:
    def __init__(self):
        self.t = float(int(time.time()))

    def ts(self):
        return self.t

    def advance(self, seconds=0, days=0, hours=0):
        self.t += seconds + days * DAY + hours * HOUR


# ---- fakes ----------------------------------------------------------------------------------
class FakeBot:
    """Records every call that carries a chat id. Never touches the network."""

    def __init__(self):
        self.calls = []        # dicts: method, chat_id, text, kw
        self.fail_for = {}     # chat_id -> exception instance to raise on send_message

    async def send_message(self, chat_id=None, text=None, **kw):
        self.calls.append({"method": "send_message", "chat_id": chat_id, "text": text or "", "kw": kw})
        exc = self.fail_for.get(chat_id)
        if exc is not None:
            raise exc
        return types.SimpleNamespace(message_id=len(self.calls))

    def __getattr__(self, name):
        async def _rec(*a, **kw):
            self.calls.append({"method": name, "chat_id": kw.get("chat_id"), "text": kw.get("text") or "",
                               "kw": kw})
            return types.SimpleNamespace(message_id=len(self.calls))
        return _rec

    def chat_ids(self):
        return [c["chat_id"] for c in self.calls if c["chat_id"] is not None]

    def to(self, chat_id, method="send_message"):
        return [c for c in self.calls if c["chat_id"] == chat_id and c["method"] == method]

    def count_to(self, chat_id):
        return len(self.to(chat_id))


def make_ctx(bot=None):
    return types.SimpleNamespace(bot=bot or FakeBot(), user_data={}, chat_data={}, application=None,
                                 job_queue=None, args=[])


class FakeQuery:
    def __init__(self, data, uid):
        self.data = data
        self.from_user = types.SimpleNamespace(id=uid, first_name="B", full_name="B", username=None)
        self.message = types.SimpleNamespace(chat=types.SimpleNamespace(id=uid), chat_id=uid, message_id=1)
        self.id = "q"

    async def answer(self, *a, **k):
        return None

    async def edit_message_text(self, *a, **k):
        return None

    async def edit_message_reply_markup(self, *a, **k):
        return None


def callback_update(data, uid):
    q = FakeQuery(data, uid)
    return types.SimpleNamespace(callback_query=q, effective_user=q.from_user, effective_message=q.message,
                                 message=None, effective_chat=q.message.chat, update_id=1)


# ---- the world --------------------------------------------------------------------------------
class World:
    def __init__(self, mp, path):
        from core import config
        self.mp, self.path = mp, path
        mp.setattr(config, "DB_PATH", path)
        mp.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
        mp.setattr(config, "BROKER_GROUP_ID", "")
        import db
        self.db = db
        for m in pkgutil.iter_modules(db.__path__):          # make sure every db module is loaded
            try:
                importlib.import_module("db." + m.name)
            except Exception:
                pass
        db.init_db(path)
        from db import renter, match, vntime
        self.renter, self.match = renter, match
        renter.migrate(path)
        self.PH = renter.PLATFORM_BROKER_ID
        self.clock = Clock()
        for name, mod in list(sys.modules.items()):
            # webapp.api_renter does `from db.core import _now`, so it holds its own copy: patch it too
            if (name == "db" or name.startswith("db.") or name.endswith("api_renter")) and hasattr(mod, "_now"):
                mp.setattr(mod, "_now", self.clock.ts)
        import datetime as dt
        from zoneinfo import ZoneInfo
        mp.setattr(vntime, "now",
                   lambda: dt.datetime.fromtimestamp(self.clock.t, ZoneInfo("Asia/Ho_Chi_Minh")))
        self.listings = {}

    # -- db helpers
    def q(self, sql, *args):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.row_factory = sqlite3.Row
            return [dict(r) for r in conn.execute(sql, args).fetchall()]

    def table_exists(self, name):
        return bool(self.q("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", name))

    def broker_row(self, uid):
        rows = self.q("SELECT * FROM brokers WHERE user_id=?", uid)
        return rows[0] if rows else None

    # -- brokers
    def broker(self, uid, tier=None, trials_used=0, listing=True, notify_match=True):
        db = self.db
        db.get_or_create_broker(uid, f"u{uid}", f"B{uid}")
        if tier:
            db.set_tier(uid, tier)
        for _ in range(trials_used):
            db.increment_trial_usage(uid, "xbroker_match")
        if not notify_match:
            db.set_notify_pref(uid, "notify_match", False)
        if listing:
            self.listings[uid] = self.listing(uid)
        return uid

    def listing(self, uid, price=12_000_000, bedrooms=2, district="Hải Châu"):
        return self.db.create_listing(
            uid, status="submitted",
            parsed={"price_vnd": price, "bedrooms": bedrooms, "district": district},
            raw_text="x" * 80, photo_file_ids=["1", "2", "3"])

    def pilot(self, on=True):
        res = self.db.gate.set_pilot_mode(ADMIN, on)
        assert not (isinstance(res, dict) and res.get("kind") == "not_admin"), res

    def trial_used(self, uid):
        return self.db.get_trial_usage(uid, "xbroker_match")

    # -- requests
    def renter_request(self, tg=RENTER_TG, bridged=True, fields=None, created_at=None, lifetime=7 * DAY):
        f = {"budget_max": 15_000_000, "bedrooms": 2, "areas": ["Hải Châu"]}
        f.update(fields or {})
        now = self.clock.t if created_at is None else created_at
        rid = self.renter.create_request(tg, "Khach", f, "tim nha 2pn lien he 0905123456", now=now,
                                         expires_at=now + lifetime)
        mr = None
        if bridged:
            mr = self.bridge(rid)
        return rid, mr

    def bridge(self, rid):
        """What CB2b will do: a match request owned by the virtual owner, linked to the renter row."""
        mr = self.match.create_match_request(self.PH, self.renter.VIRTUAL_CLIENT_PREFIX + rid,
                                             "2PN Hải Châu 15tr")
        self.renter.add_match_request(rid, mr)
        return mr

    def real_request(self, owner=REQ_OWNER, bedrooms=2, district="Hải Châu"):
        cid = self.db.create_client(owner, name="Lan", requirements={"bedrooms": bedrooms, "district": district})
        return self.match.create_match_request(owner, cid, "2PN Hải Châu")

    def mr(self, mr_id):
        return self.match.get_match_request(mr_id)

    def rr(self, rid):
        return self.renter.get_request(rid)

    def propose(self, broker, mr_id):
        """Web path: hold then submit the broker's own listing. Returns (hold_result, submit_body, code)."""
        from webapp import api
        hold, hcode = api.hold_xbroker_slot(broker, mr_id)
        assert hcode == 200, hold
        body, code = api.submit_propose(broker, mr_id, [self.listings[broker]])
        return hold, body, code

    def responses(self, mr_id):
        return self.q("SELECT * FROM match_responses WHERE request_id=?", mr_id)

    def tick(self, bot=None, release=True):
        feat = prod("broker_clients.feat_match")
        ctx = make_ctx(bot)
        asyncio.run(feat.process_outbox_notifications(ctx, _release_expired=release))
        return ctx.bot


@pytest.fixture
def w(monkeypatch, tmp_path):
    return World(monkeypatch, str(tmp_path / "cb2a.db"))


def snapshot(world, table, where="1=1", *args):
    return world.q(f"SELECT * FROM {table} WHERE {where} ORDER BY 1", *args)
