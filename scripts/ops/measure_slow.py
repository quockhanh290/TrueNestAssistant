"""SQLITEBLOCK round 0: measure whether SQLite WAL auto-checkpoint stalls the asyncio loop.

Never opens the real broker_bot.db: BOT_DB_PATH is set to a fresh DB in --dir
BEFORE importing db, and the script refuses to run if the path ends in broker_bot.db.

Load: --writers asyncio tasks call real db.* write functions ON THE LOOP THREAD
(as bot handlers do today) with the bot's pool settings (enable_connection_pool(wal=True)).
A heartbeat task measures loop lag. After each db call the WAL header salt is read:
a salt change means the WAL was reset, i.e. a checkpoint completed in the call
before (the auto-checkpoint runs inside the commit that pushed the WAL past 1000 pages).
--stress N starts N processes writing+fsyncing a big file on the same drive.
--ckpt-probe N also times N explicit PRAGMA wal_checkpoint(PASSIVE) on ~1000-page WALs.

Usage: python .coord/sqliteblock/measure_ckpt.py --dir <scratch> --seconds 40 --stress 2 --out r.json
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..")))
import _layout  # noqa: E402,F401
import argparse
import asyncio
import json
import os
import random
import statistics
import struct
import subprocess
import sys
import threading
import time

ap = argparse.ArgumentParser()
ap.add_argument("--dir", required=True)
ap.add_argument("--seconds", type=float, default=40)
ap.add_argument("--writers", type=int, default=20)
ap.add_argument("--stress", type=int, default=0, help="disk stress processes")
ap.add_argument("--ckpt-probe", type=int, default=0, help="explicit checkpoint probes")
ap.add_argument("--autockpt", type=int, default=-1,
                help="set PRAGMA wal_autocheckpoint on pooled conns (-1 = leave default)")
ap.add_argument("--periodic", type=float, default=0,
                help="what-if option A: PRAGMA wal_checkpoint(PASSIVE) every S s via asyncio.to_thread")
ap.add_argument("--passes", type=int, default=1,
                help="periodic: repeat PASSIVE until log==checkpointed and the WAL restarted, at most N passes")
ap.add_argument("--pause", default="0.01,0.05", help="writer pause between calls, lo,hi seconds")
ap.add_argument("--product-job", type=float, default=0,
                help="after the fix: await asyncio.to_thread(db.core.checkpoint_wal) every S s (gate)")
ap.add_argument("--out", default="")
ap.add_argument("--stress-child", default="")
args = ap.parse_args()

if args.stress_child:  # disk hog: 16 MB chunks + fsync, file capped at 1 GB then rewound
    buf = os.urandom(16 << 20)
    with open(args.stress_child, "wb", buffering=0) as f:
        while True:
            for _ in range(64):
                f.write(buf)
                os.fsync(f.fileno())
            f.seek(0)

os.makedirs(args.dir, exist_ok=True)
DB = os.path.abspath(os.path.join(args.dir, "sqlb_measure.db"))
assert not DB.lower().endswith("broker_bot.db")
for suf in ("", "-wal", "-shm"):
    try:
        os.remove(DB + suf)
    except FileNotFoundError:
        pass
os.environ["BOT_DB_PATH"] = DB
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import psutil  # noqa: E402
import config  # noqa: E402
config.DB_PATH = DB
import db  # noqa: E402
from db import core  # noqa: E402

db.init_db(DB)
core.enable_connection_pool(True, wal=True)
if args.autockpt >= 0:  # what-if: emulate option A's per-connection setting
    _orig_connect = core.sqlite3.connect

    def _connect(*a, **k):
        c = _orig_connect(*a, **k)
        c.execute(f"PRAGMA wal_autocheckpoint={args.autockpt}")
        return c
    core.sqlite3.connect = _connect
WAL = DB + "-wal"


_walf = [None]


def wal_state():
    # keep one read handle (opening a file per call costs ms on Windows and
    # distorted the first runs' loop-lag numbers)
    try:
        if _walf[0] is None:
            _walf[0] = open(WAL, "rb", buffering=0)  # unbuffered: a buffered seek(0) re-served a stale header
        f = _walf[0]
        f.seek(0)
        h = f.read(32)
        size = os.fstat(f.fileno()).st_size
    except OSError:
        return 0, None
    if len(h) < 32:
        return size, None
    return size, struct.unpack(">I", h[16:20])[0]


def pct(xs, p):
    if not xs:
        return None
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(p / 100 * len(xs)))], 2)


PAUSE = tuple(float(x) for x in args.pause.split(","))
TEXT = ("Cho thue can ho 2PN view song Han, full noi that, gan bien My Khe. " * 25)[:1600]
brokers = list(range(900001, 900001 + args.writers))
for b in brokers:
    db.get_or_create_broker(b, username=f"u{b}", display_name=f"B{b}")

calls = []        # (t, dur_ms, kind, wal_size, salt)
lags = []         # (t, ms)
cpu = []          # (t, pct)
walsz = []        # (t, bytes)
stop = threading.Event()


def sampler():
    psutil.cpu_percent(None)
    t0 = time.perf_counter()
    while not stop.wait(0.25):
        walsz.append((time.perf_counter() - t0, wal_state()[0]))
        if len(walsz) % 4 == 0:
            cpu.append((time.perf_counter() - t0, psutil.cpu_percent(None)))


async def heartbeat(end):
    step = 0.005
    while time.perf_counter() < end:
        t = time.perf_counter()
        await asyncio.sleep(step)
        lags.append((t, (time.perf_counter() - t - step) * 1000))


async def writer(bid, end):
    rnd = random.Random(bid)
    lid = cid = None
    while time.perf_counter() < end:
        op = rnd.choice(("listing", "listing", "field", "event", "client", "note"))
        t = time.perf_counter()
        try:
            if op == "listing" or lid is None:
                op = "listing"
                r = db.create_listing(bid, raw_text=TEXT + str(rnd.random()), status="draft")
                lid = r[0] if isinstance(r, tuple) else r
            elif op == "field":
                db.update_listing_field(lid, "price_vnd", rnd.randrange(5, 30) * 1_000_000)
            elif op == "event":
                db.record_intake_event(broker_id=bid, kind="photo", chat_id=bid)
            elif op == "client" or cid is None:
                op = "client"
                cid = db.create_client(bid, name="Khach", phone="", requirements_raw=TEXT[:400])
            else:
                db.add_note(cid, TEXT[:300], broker_id=bid)
        except Exception as e:  # keep load going; count errors
            op = "ERR:" + type(e).__name__ + ":" + str(e)[:60]
        dur = (time.perf_counter() - t) * 1000
        size, salt = wal_state()
        calls.append((t, dur, op, size, salt))
        await asyncio.sleep(rnd.uniform(*PAUSE))


periodic_ms = []


def _checkpoint_once():
    import sqlite3
    c = sqlite3.connect(DB)
    try:
        t = time.perf_counter()
        r = c.execute("PRAGMA wal_checkpoint(PASSIVE)").fetchone()
        periodic_ms.append(((time.perf_counter() - t) * 1000, tuple(r)))
    finally:
        c.close()


wal_resets_seen = [0]


async def periodic(end):
    while time.perf_counter() < end:
        await asyncio.sleep(args.periodic)
        for _ in range(max(1, args.passes)):
            await asyncio.to_thread(_checkpoint_once)
            busy, log, done = periodic_ms[-1][1]
            if log == done and log <= 0:
                break   # WAL already restarted by a writer
            if log == done:
                await asyncio.sleep(0.05)  # let the next writer restart the WAL, then check again


product_runs = []
job_windows = []


async def product_job(end):
    fn = getattr(core, "checkpoint_wal", None)
    if fn is None:
        return                      # main today: no product checkpoint function
    while time.perf_counter() < end:
        await asyncio.sleep(args.product_job)
        t = time.perf_counter()
        await asyncio.to_thread(fn)
        product_runs.append((time.perf_counter() - t) * 1000)
        job_windows.append((t, time.perf_counter()))


async def run_load():
    end = time.perf_counter() + args.seconds
    extra = [periodic(end)] if args.periodic else []
    if args.product_job:
        extra.append(product_job(end))
    await asyncio.gather(heartbeat(end), *extra, *(writer(b, end) for b in brokers))


def ckpt_probe(n):
    import sqlite3
    out = []
    c = sqlite3.connect(DB, isolation_level=None)
    c.execute("PRAGMA synchronous=NORMAL")
    c.execute("PRAGMA wal_autocheckpoint=0")
    c.execute("CREATE TABLE IF NOT EXISTS _probe(x BLOB)")
    blob = os.urandom(3500)
    for _ in range(n):
        c.execute("BEGIN")
        for _ in range(1000):
            c.execute("INSERT INTO _probe VALUES (?)", (blob,))
        c.execute("COMMIT")
        c.execute("DELETE FROM _probe")
        t = time.perf_counter()
        r = c.execute("PRAGMA wal_checkpoint(PASSIVE)").fetchone()
        out.append(((time.perf_counter() - t) * 1000, tuple(r)))
    c.close()
    return out


procs = []
for i in range(args.stress):
    hog = os.path.join(args.dir, f"hog{i}.bin")
    procs.append(subprocess.Popen([sys.executable, __file__, "--dir", args.dir, "--stress-child", hog]))
if procs:
    time.sleep(3)
th = threading.Thread(target=sampler, daemon=True)
th.start()
try:
    asyncio.run(run_load())
    probe = ckpt_probe(args.ckpt_probe) if args.ckpt_probe else []
finally:
    stop.set()
    for p in procs:
        p.kill()
        p.wait()
    for i in range(args.stress):
        try:
            os.remove(os.path.join(args.dir, f"hog{i}.bin"))
        except OSError:
            pass

# checkpoint attribution: salt changes between call i-1 and call i -> checkpoint ran in call i-1
ok = sorted((c for c in calls if not c[2].startswith("ERR")), key=lambda c: c[0])
ckpt_calls = []
for prev, c in zip(ok, ok[1:]):
    if c[4] is not None and prev[4] is not None and c[4] != prev[4]:
        ckpt_calls.append(prev)
ck_ids = {id(c) for c in ckpt_calls}
non_ckpt = [c[1] for c in ok if id(c) not in ck_ids]
ck = [c[1] for c in ckpt_calls]
lagv = [x for _, x in lags]
# loop stalls > 100 ms: how many overlap a checkpointing call
stalls = [(t, x) for t, x in lags if x > 100]
ck_windows = [(c[0], c[0] + c[1] / 1000) for c in ckpt_calls]
stall_on_ckpt = sum(1 for t, x in stalls
                    if any(a <= t + x / 1000 and t <= b for a, b in ck_windows))
res = {
    "pause": args.pause, "periodic": args.periodic, "passes": args.passes,
    "wal_resets": sum(1 for a, b in zip(ok, ok[1:]) if a[4] is not None and b[4] is not None and a[4] != b[4]),
    "calls_per_s": round(len(ok) / args.seconds, 1),
    "dir": args.dir, "seconds": args.seconds, "writers": args.writers, "stress": args.stress,
    "autockpt": args.autockpt, "sqlite": __import__("sqlite3").sqlite_version,
    "calls": len(ok), "err_count": len(calls) - len(ok),
    "errors": sorted({c[2] for c in calls if c[2].startswith("ERR")})[:5],
    "loop_lag_ms": {"n": len(lagv), "p50": pct(lagv, 50), "p95": pct(lagv, 95), "p99": pct(lagv, 99),
                    "max": pct(lagv, 100), "over100": len(stalls), "over100_during_ckpt": stall_on_ckpt},
    "call_ms_non_ckpt": {"n": len(non_ckpt), "p50": pct(non_ckpt, 50), "p95": pct(non_ckpt, 95),
                         "max": pct(non_ckpt, 100), "over100": sum(1 for x in non_ckpt if x > 100)},
    "ckpt_calls": {"n": len(ck), "p50": pct(ck, 50), "max": pct(ck, 100),
                   "over100": sum(1 for x in ck if x > 100), "all_ms": [round(x, 1) for x in ck]},
    "wal_bytes_max": max((s for _, s in walsz), default=0),
    "wal_bytes_end": wal_state()[0],
    "cpu_pct_mean": round(statistics.mean(p for _, p in cpu), 1) if cpu else None,
    "cpu_pct_max": max((p for _, p in cpu), default=None),
    "periodic_ckpt_ms": {"n": len(periodic_ms), "p50": pct([p[0] for p in periodic_ms], 50),
                         "max": pct([p[0] for p in periodic_ms], 100),
                         "results": [p[1] for p in periodic_ms[:5]]},
    "product_job_runs": len(product_runs),
    "slow_calls": [{"op": c[2], "ms": round(c[1], 1),
                    "in_job": any(a <= c[0] + c[1] / 1000 and c[0] <= b for a, b in job_windows),
                    "wal_grew": c[3] > max([p[3] for p in ok if p[0] < c[0]] or [0]),
                    "wal_bytes": c[3]} for c in ok if c[1] > 100],
    "slow_by_op": {op: sum(1 for c in ok if c[1] > 100 and c[2] == op) for op in sorted({c[2] for c in ok})},
    "calls_by_op": {op: sum(1 for c in ok if c[2] == op) for op in sorted({c[2] for c in ok})},
    "job_windows_s": round(sum(b - a for a, b in job_windows), 2),
    "product_job_ms_max": pct(product_runs, 100),
    "probe_ckpt_ms": {"n": len(probe), "p50": pct([p[0] for p in probe], 50),
                      "max": pct([p[0] for p in probe], 100),
                      "over100": sum(1 for p in probe if p[0] > 100),
                      "results": [p[1] for p in probe[:3]]},
}
s = json.dumps(res, indent=1)
print(s)
if args.out:
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(s)
