"""SQLITEBLOCK acceptance driver (round 0, Opus). Runs in a child process so the
bot's pool/WAL switch (process-global) never leaks into other tests.

argv: <db path (never broker_bot.db)> <mode> ; prints one line "SBJSON {...}".
The DB is fresh (init_db) and the pool is switched on exactly as bot.main does:
enable_connection_pool(wal=True).

Modes
  inline  : writes ~2,500 WAL pages through pooled connections ON the asyncio loop
            thread and reports whether the main DB file changed (a change can
            only come from a checkpoint run inside one of those commits).
  job     : writes ~1,500 pages on the loop, then awaits the bot's periodic
            WAL-checkpoint job (taken from bot.register_jobs with a fake app);
            every SQL statement is traced with its thread id.
  cycles  : 5 x (~1,500 pages on the loop, then the job if the bot has one);
            reports the largest -wal file seen.
  burst   : ~20,000 pages (~80 MB) on the loop, then the job (if any), then one
            small write; reports the -wal file size at the end.
"""
import asyncio
import hashlib
import json
import os
import sqlite3
import struct
import sys
import threading
import time

DB, MODE = sys.argv[1], sys.argv[2]
assert os.path.basename(DB).lower() != "broker_bot.db"
os.environ["BOT_DB_PATH"] = DB
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
# cwd stays where the test put it (its tmp dir): a stray relative path never reaches the repo.

TRACE = []                       # (thread id, sql)
_real_connect = sqlite3.connect


def _traced_connect(*a, **k):
    c = _real_connect(*a, **k)
    c.set_trace_callback(lambda sql: TRACE.append((threading.get_ident(), sql)))
    return c


sqlite3.connect = _traced_connect   # every connection: db.core, bot, anything

from core import config  # noqa: E402
config.DB_PATH = DB
import db  # noqa: E402
from db import core  # noqa: E402

db.init_db(DB)
core.enable_connection_pool(True, wal=True)
WAL = DB + "-wal"
PAGE = 4096
BLOB = os.urandom(3500)          # one row ~ one page


def sha_main():
    with open(DB, "rb", buffering=0) as f:
        return hashlib.sha256(f.read()).hexdigest()


def wal_size():
    try:
        return os.path.getsize(WAL)
    except OSError:
        return 0


def wal_salt():
    try:
        with open(WAL, "rb", buffering=0) as f:
            h = f.read(32)
    except OSError:
        return None
    return struct.unpack(">I", h[16:20])[0] if len(h) >= 32 else None


def write_pages(n, per_commit=100):
    """n page-sized rows through pooled connections (what db.* does), plus a few real db.* calls."""
    conn = core.connect()
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS _sqlb_fill(x BLOB)")
        conn.commit()
    finally:
        conn.close()
    done = 0
    while done < n:
        conn = core.connect()
        try:
            k = min(per_commit, n - done)
            conn.executemany("INSERT INTO _sqlb_fill VALUES (?)", [(BLOB,)] * k)
            conn.execute("DELETE FROM _sqlb_fill WHERE rowid % 2 = 0")
            conn.commit()
        finally:
            conn.close()
        done += k
    db.get_or_create_broker(990001, username="sqlb", display_name="SQLB")
    db.create_listing(990001, raw_text="Cho thue can ho 2PN " * 40, status="draft")


def find_job():
    """The bot's periodic WAL-checkpoint job, or None (main today)."""
    import bot
    jobs = []

    class _JQ:
        def run_repeating(self, cb, *a, **k):
            jobs.append((cb, a, k))

        def run_daily(self, *a, **k):
            pass

        def run_once(self, *a, **k):
            pass

    class _App:
        job_queue = _JQ()

    bot.register_jobs(_App())
    for cb, a, k in jobs:
        label = (str(k.get("name") or "") + " " + getattr(cb, "__name__", "")).lower()
        if "checkpoint" in label or "wal" in label.split("_"):
            interval = k.get("interval", a[0] if a else None)
            if hasattr(interval, "total_seconds"):
                interval = interval.total_seconds()
            return cb, interval
    return None, None


class _Ctx:
    bot = None
    job = None
    application = None


async def run_job(cb):
    await cb(_Ctx())


out = {"mode": MODE}


async def main():
    loop_tid = threading.get_ident()
    out["loop_tid"] = loop_tid
    if MODE == "inline":
        write_pages(50)               # WAL exists, schema settled
        before = sha_main()
        w0 = wal_size()
        write_pages(2500)
        out["main_db_changed"] = sha_main() != before
        out["wal_bytes_start"] = w0
        out["wal_bytes_end"] = wal_size()
        out["wal_resets"] = None
    elif MODE == "job":
        cb, interval = find_job()
        out["job_found"] = cb is not None
        out["interval_s"] = interval
        write_pages(1500)
        before = sha_main()
        n0 = len(TRACE)
        if cb is not None:
            await run_job(cb)
        ck = [(tid, sql) for tid, sql in TRACE[n0:] if "wal_checkpoint" in sql.lower()]
        out["ckpt_stmts"] = [sql for _, sql in ck]
        out["ckpt_on_loop_thread"] = sum(1 for tid, _ in ck if tid == loop_tid)
        out["ckpt_off_loop_thread"] = sum(1 for tid, _ in ck if tid != loop_tid)
        out["main_db_changed_by_job"] = sha_main() != before
        s0 = wal_salt()
        write_pages(5)
        out["wal_restarted_after_job"] = wal_salt() != s0
    elif MODE == "cycles":
        cb, _ = find_job()
        out["job_found"] = cb is not None
        sizes = []
        for _ in range(5):
            write_pages(1500)
            sizes.append(wal_size())
            if cb is not None:
                await run_job(cb)
            await asyncio.sleep(0.1)
        write_pages(5)
        sizes.append(wal_size())
        out["wal_sizes"] = sizes
        out["wal_bytes_max"] = max(sizes)
    elif MODE == "burst":
        cb, _ = find_job()
        out["job_found"] = cb is not None
        write_pages(20000, per_commit=500)
        out["wal_bytes_peak_seen"] = wal_size()
        if cb is not None:
            await run_job(cb)
        await asyncio.sleep(0.1)
        write_pages(5)
        if cb is not None:
            await run_job(cb)
        write_pages(5)
        out["wal_bytes_end"] = wal_size()
    else:
        raise SystemExit("unknown mode " + MODE)
    # writes on the loop thread: commits issued by this thread
    out["loop_commits"] = sum(1 for tid, sql in TRACE if tid == loop_tid and sql.upper().startswith("COMMIT"))


t0 = time.perf_counter()
asyncio.run(main())
out["seconds"] = round(time.perf_counter() - t0, 2)
print("SBJSON " + json.dumps(out), flush=True)
