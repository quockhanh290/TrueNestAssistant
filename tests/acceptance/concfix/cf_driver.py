"""CONCFIX driver: the real bot app (bot.main()) in a child process, fake network.

Run only by test_concfix.py through subprocess (keeps bot.main()'s process-wide
switches - connection pool, tg_safe, parse cache - out of the pytest process).
Like scripts/dev/concur_load.py: real Application, real PerUserUpdateProcessor,
real handlers; only the Telegram network is fake (FakeReq) and sockets are blocked.

    python cf_driver.py <db_path> <json_spec>
spec: {"updates": [[uid, "text"|"cb", payload], ...], "gap_s": 0.0,
       "slow_uid": uid|null, "slow_ms": 0, "mut": ""}
Prints one JSON line: per-update timings, loop heartbeat, PRAGMAs, commits.
mut="nolock": the per-person lock is removed (mutation, ordering test must go red).
mut="drop": the last person's updates are swallowed (mutation, nothing-lost check must go red).
"""
import asyncio
import collections
import contextvars
import json
import os
import socket
import sqlite3
import sys
import time
import urllib.request
from pathlib import Path

DBP, SPEC = sys.argv[1], json.loads(sys.argv[2])
if os.path.basename(DBP).lower() == "broker_bot.db":
    raise SystemExit("unsafe DB path")
ROOT = str(Path(__file__).resolve().parents[3])
os.environ.update({"BOT_DB_PATH": DBP, "TELEGRAM_BOT_TOKEN": "123456:CONCFIX-ONLY",
                   "TRANSLATION_ENABLED": "0", "WEBAPP_DEV": "0", "LISTING_AI": "0",
                   "R2_PHOTOS_ENABLED": "0"})
os.chdir(ROOT)
sys.path.insert(0, ROOT)


def _blocked(*a, **k):
    raise OSError("network blocked by cf_driver")


socket.create_connection = _blocked
urllib.request.urlopen = _blocked

# Who is running: set per update in the wrapped process_update.
WHO = contextvars.ContextVar("who", default=None)
KIND = contextvars.ContextVar("kind", default="(outside)")
COMMITS = collections.Counter()
ERRORS = []
_real_connect = sqlite3.connect


class SlowConn(sqlite3.Connection):
    """A slower disk for one person: every statement of slow_uid sleeps (sync)."""

    def _maybe_slow(self):
        if SPEC.get("slow_uid") is not None and WHO.get() == SPEC["slow_uid"]:
            time.sleep(SPEC.get("slow_ms", 0) / 1000)

    def execute(self, *a, **k):
        self._maybe_slow()
        try:
            return super().execute(*a, **k)
        except sqlite3.OperationalError as e:
            ERRORS.append(str(e))
            raise

    def commit(self):
        if self.in_transaction:
            COMMITS[KIND.get()] += 1
        self._maybe_slow()
        return super().commit()


def _connect(path, *a, **k):
    k.setdefault("factory", SlowConn)
    return _real_connect(path, *a, **k)


sqlite3.connect = _connect

from telegram import Update  # noqa: E402
from telegram.ext import Application  # noqa: E402
from telegram.request import BaseRequest  # noqa: E402

import bot  # noqa: E402
from core import concurrency  # noqa: E402
from core import config  # noqa: E402

assert os.path.abspath(config.DB_PATH) == os.path.abspath(DBP)
START = time.monotonic()


def now():
    return time.monotonic() - START


class FakeReq(BaseRequest):
    def __init__(self, delay):
        self.delay = delay

    @property
    def read_timeout(self):
        return 5.0

    async def initialize(self):
        pass

    async def shutdown(self):
        pass

    async def do_request(self, url, method, request_data=None, **kw):
        m = url.rsplit("/", 1)[-1]
        p = request_data.parameters if request_data else {}
        await asyncio.sleep(self.delay if m != "getUpdates" else 0.5)
        if m == "getMe":
            res = {"id": 1, "is_bot": True, "first_name": "Daisy", "username": "linh_bot"}
        elif m in ("sendMessage", "editMessageText", "sendPhoto", "editMessageReplyMarkup"):
            cid = int(p.get("chat_id") or 0)
            res = {"message_id": int(p.get("message_id") or 0) or 5000, "date": int(time.time()),
                   "chat": {"id": cid, "type": "private"}, "text": p.get("text") or "x"}
        elif m == "getUpdates":
            res = []
        else:
            res = True
        return 200, json.dumps({"ok": True, "result": res}).encode()


if SPEC.get("mut") == "nolock":
    async def _nolock(self, update, coroutine):
        await coroutine
    concurrency.PerUserUpdateProcessor.do_process_update = _nolock
if SPEC.get("mut") == "drop":          # mutation: updates of the last person vanish
    _orig_dpu = concurrency.PerUserUpdateProcessor.do_process_update

    async def _drop(self, update, coroutine):
        if update.effective_user.id == SPEC["updates"][-1][0]:
            coroutine.close()
            return
        await _orig_dpu(self, update, coroutine)
    concurrency.PerUserUpdateProcessor.do_process_update = _drop

_real_builder = Application.builder
Application.builder = staticmethod(lambda: _real_builder().request(FakeReq(0.03))
                                   .get_updates_request(FakeReq(0.5)))
bot._single_instance_lock = lambda: None
APP = []
Application.run_polling = lambda self, *a, **k: APP.append(self)
bot.main()
app = APP[0]
assert isinstance(app.update_processor, concurrency.PerUserUpdateProcessor)

REC = {}


async def main():
    await app.initialize()
    orig = app.process_update

    async def pu(update):
        uid = update.effective_user.id
        WHO.set(uid)
        KIND.set(REC[update.update_id]["kind"])
        REC[update.update_id]["start"] = now()
        try:
            return await orig(update)
        finally:
            REC[update.update_id]["end"] = now()

    app.process_update = pu
    await app.start()
    gaps, stop = [], asyncio.Event()

    async def heartbeat():
        while not stop.is_set():
            t = time.perf_counter()
            await asyncio.sleep(0.005)
            gaps.append((time.perf_counter() - t - 0.005) * 1000)

    hb = asyncio.create_task(heartbeat())
    for i, (uid, kind, payload) in enumerate(SPEC["updates"], start=1):
        user = {"id": uid, "is_bot": False, "first_name": f"Cf{uid}", "language_code": "vi"}
        chat = {"id": uid, "type": "private"}
        if kind == "text":
            ents = [{"type": "bot_command", "offset": 0, "length": len(payload.split()[0])}] \
                if payload.startswith("/") else []
            raw = {"update_id": i, "message": {"message_id": 100 + i, "date": int(time.time()),
                                               "chat": chat, "from": user, "text": payload,
                                               "entities": ents}}
        else:
            raw = {"update_id": i, "callback_query": {
                "id": str(i), "from": user, "chat_instance": "ci", "data": payload,
                "message": {"message_id": 7, "date": int(time.time()), "chat": chat, "text": "x"}}}
        REC[i] = {"uid": uid, "kind": kind + ":" + payload.split(":")[0], "in": now()}
        await app.update_queue.put(Update.de_json(raw, app.bot))
        if SPEC.get("gap_s"):
            await asyncio.sleep(SPEC["gap_s"])
    for _ in range(600):
        if all("end" in r for r in REC.values()):
            break
        await asyncio.sleep(0.02)
    stop.set()
    await hb
    # PRAGMAs as the bot sees them: a pooled connection on the loop thread.
    from db.core import connect
    lease = connect()
    sync_level = lease.execute("PRAGMA synchronous").fetchone()[0]
    lease.close()
    await app.stop()
    await app.shutdown()
    raw_conn = _real_connect(DBP)
    mode = raw_conn.execute("PRAGMA journal_mode").fetchone()[0]
    raw_conn.close()
    print("CFJSON " + json.dumps({
        "updates": REC, "max_gap_ms": max(gaps) if gaps else None,
        "journal_mode": mode, "synchronous": sync_level,
        "commits": dict(COMMITS), "errors": ERRORS}))


asyncio.run(main())
