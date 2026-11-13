"""Đo nhiều môi giới dùng bot cùng lúc — đi đường production.

Dựng Application bằng bot.main() NGUYÊN VĂN (chỉ thay: tầng mạng = FakeReq có trễ, run_polling = dừng
lại lấy app). Update thật đẩy vào app.update_queue -> bộ xử lý của PTB (max_concurrent_updates=1 mặc định).
Chạy ở bản chép (C:\\tmp\\multibroker-tree), DB tạm, không gọi mạng.

Dùng:  python mb_harness.py --n 5 --ai off|on [--writer] [--delay 0.08] --out file.json
       python mb_harness.py --mode pair|selfcheck|ratelimit --out file.json
"""
import argparse, asyncio, json, logging, os, random, socket, sqlite3, statistics, subprocess, sys, time, urllib.request
from pathlib import Path

TREE = os.environ.get("MB_TREE", r"C:\tmp\multibroker-tree")
WORK = Path(r"C:\tmp\multibroker")
WORK.mkdir(exist_ok=True)
ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=1)
ap.add_argument("--ai", default="off")
ap.add_argument("--mode", default="load")
ap.add_argument("--delay", type=float, default=0.08)
ap.add_argument("--writer", action="store_true")
ap.add_argument("--out", default=str(WORK / "out.json"))
ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--rate", type=float, default=0.2, help="poisson: tổng lần gửi/giây")
ap.add_argument("--dur", type=float, default=330, help="poisson: số giây phát sinh lần gửi")
ap.add_argument("--window", type=float, default=3.0, help="burst: cửa sổ (giây) cả nhóm bắt đầu gửi")
ap.add_argument("--legacy", action="store_true", help="mode load cũ (first_reply/run_seconds SAI, chỉ để đối chiếu)")
args = ap.parse_args()
random.seed(args.seed)

tag = f"{args.mode}_{args.n}_{args.ai}{'_w' if args.writer else ''}" if args.mode not in ("poisson", "burst") else (f"poisson_r{args.rate}_{args.ai}_d{int(args.delay*1000)}" if args.mode == "poisson" else f"burst_{args.n}_{args.ai}_d{int(args.delay*1000)}")
tag = tag + "_" + os.environ.get("MB_KIND", "") + os.environ.get("MB_TAGX", "")
DBP = str(WORK / f"mb_{tag}.db")
for suf in ("", "-journal", "-wal", "-shm"):
    try:
        os.remove(DBP + suf)
    except OSError:
        pass
os.environ["BOT_DB_PATH"] = DBP
os.environ["TELEGRAM_BOT_TOKEN"] = "123456:FAKE-TOKEN-NOT-REAL"
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ["LISTING_AI"] = "1" if args.ai == "on" else "0"
if args.ai == "on":
    os.environ["ANTHROPIC_API_KEY"] = "fake-not-a-key"
os.chdir(TREE)
sys.path.insert(0, TREE)

# ---- chặn mạng thật: mọi lần thử đều bị ghi và từ chối
NET_ATTEMPTS = []
def _blocked(*a, **k):
    NET_ATTEMPTS.append(str(a)[:120])
    raise OSError("network blocked by harness")
socket.create_connection = _blocked
urllib.request.urlopen = _blocked

# ---- đo SQLite: bọc sqlite3.connect để định giờ commit/execute ghi
DB_STATS = {"commit_ms": [], "locked": 0, "op_errors": [], "connects": 0, "timeouts": set()}
_real_connect = sqlite3.connect
class TimedConn(sqlite3.Connection):
    def commit(self):
        t = time.perf_counter()
        try:
            return super().commit()
        except sqlite3.OperationalError as e:
            DB_STATS["op_errors"].append(str(e)); DB_STATS["locked"] += "locked" in str(e)
            raise
        finally:
            DB_STATS["commit_ms"].append((time.perf_counter() - t) * 1000)
    def execute(self, *a, **k):
        try:
            return super().execute(*a, **k)
        except sqlite3.OperationalError as e:
            if "locked" in str(e):
                DB_STATS["locked"] += 1; DB_STATS["op_errors"].append(str(e))
            raise
def _tc(path, *a, **k):
    DB_STATS["connects"] += 1
    k.setdefault("factory", TimedConn)
    DB_STATS["timeouts"].add(k.get("timeout", a[0] if a else 5.0))
    return _real_connect(path, *a, **k)
sqlite3.connect = _tc

LOGREC = []
class H(logging.Handler):
    def emit(self, r):
        if r.levelno >= logging.WARNING:
            LOGREC.append((r.levelname, r.name, r.getMessage()[:300], bool(r.exc_info)))
logging.getLogger().addHandler(H()); logging.getLogger().setLevel(logging.INFO)

import telegram
from telegram import Update
from telegram.ext import Application
from telegram.request import BaseRequest

import config, db, bot, utils, listing_ai

# ---- tầng mạng giả
LAST_SENT_WALL = time.monotonic()
SENT_BY = {}       # chat_id -> [bản ghi]  (tra theo người, tránh quét cả SENT)
class _SentList(list):
    def append(self, s):
        global LAST_SENT_WALL
        LAST_SENT_WALL = time.monotonic()
        super().append(s); SENT_BY.setdefault(s[2], []).append(s)
SENT = _SentList()  # (t, method, chat_id, text, buttons, message_id)
LAST_MSG = {}      # uid -> dict message cuối
_mid = [1000]
START = time.monotonic()
def now(): return time.monotonic() - START

class FakeReq(BaseRequest):
    def __init__(self, delay): self.delay = delay; self.calls = 0; self.peak = 0; self.cur = 0
    @property
    def read_timeout(self): return 5.0
    async def initialize(self): pass
    async def shutdown(self): pass
    async def do_request(self, url, method, request_data=None, **kw):
        m = url.rsplit("/", 1)[-1]
        p = request_data.parameters if request_data else {}
        self.calls += 1; self.cur += 1; self.peak = max(self.peak, self.cur)
        try:
            await asyncio.sleep(self.delay if m != "getUpdates" else 0.5)
        finally:
            self.cur -= 1
        if m == "getMe":
            res = {"id": 1, "is_bot": True, "first_name": "Linh", "username": "linh_bot"}
        elif m in ("sendMessage", "editMessageText", "sendPhoto", "editMessageReplyMarkup", "copyMessage", "sendDocument"):
            cid = p.get("chat_id", 0)
            try: cid = int(cid)
            except Exception: pass
            mid = int(p.get("message_id") or 0) or (_mid.__setitem__(0, _mid[0] + 1) or _mid[0])
            text = p.get("text") or p.get("caption") or ""
            rm = p.get("reply_markup")
            if isinstance(rm, str):
                try: rm = json.loads(rm)
                except Exception: rm = None
            btns = []
            if isinstance(rm, dict):
                for row in rm.get("inline_keyboard", []):
                    for b in row:
                        if b.get("callback_data"): btns.append(b["callback_data"])
            SENT.append((now(), m, cid, text, btns, mid))
            LAST_MSG[cid] = {"message_id": mid, "date": int(time.time()), "chat": {"id": cid, "type": "private"},
                             "from": {"id": 1, "is_bot": True, "first_name": "Linh"}, "text": text}
            res = dict(LAST_MSG[cid])
        elif m == "sendMediaGroup":
            res = [{"message_id": 5000, "date": int(time.time()), "chat": {"id": int(p.get("chat_id", 0)), "type": "private"}}]
            SENT.append((now(), m, int(p.get("chat_id", 0)), "", [], 5000))
        elif m == "getFile":
            res = {"file_id": p.get("file_id", "x"), "file_unique_id": "u", "file_size": 10, "file_path": "p/x.jpg"}
        elif m in ("getChat",):
            res = {"id": int(p.get("chat_id", 0)), "type": "private"}
        else:
            if m not in ("answerCallbackQuery", "sendChatAction", "setMyCommands", "deleteMessage", "setChatMenuButton"):
                SENT.append((now(), "?" + m, 0, "", [], 0))
            res = True
        return 200, json.dumps({"ok": True, "result": res}).encode()

# ---- đo hàng đợi: bọc record_last_seen (handler group -1 chạy ĐẦU TIÊN của mỗi update)
T_IN = {}      # update_id -> t put vào hàng đợi
T_START = {}   # update_id -> t handler đầu chạy
T_END = {}
T_DESC = {}
_orig_seen = bot.record_last_seen
async def _seen(update, ctx):
    T_START[update.update_id] = now()
    return await _orig_seen(update, ctx)
bot.record_last_seen = _seen

REQ = FakeReq(args.delay)
_real_builder = Application.builder
class _B:
    def __getattr__(self, k): return getattr(self._b, k)
def _builder():
    b = _real_builder().request(REQ).get_updates_request(FakeReq(0.5))
    return b.concurrent_updates(int(os.environ["MB_CONCURRENT"])) if os.environ.get("MB_CONCURRENT") else b
bot.Application.builder = staticmethod(_builder)
bot._single_instance_lock = lambda: None
APP = []
def _fake_run_polling(self, *a, **k):
    APP.append(self)
Application.run_polling = _fake_run_polling
if args.ai == "on":
    AI_CALLS = []
    def _fake_call_model(text, *, timeout=8):
        d = min(5.9, random.gammavariate(4, 0.725))
        t = now(); time.sleep(d)          # chặn luồng gọi, như urlopen thật; tới từ asyncio.to_thread
        AI_CALLS.append((t, d)); return None
    listing_ai._call_model = _fake_call_model
else:
    AI_CALLS = []
bot.main()          # NGUYÊN VĂN: handlers + register_jobs đúng production
app = APP[0]

# ---------------- WATCHDOG (CONCUR): lấy mẫu stack luồng vòng lặp khi vòng lặp đứng ----------------
import threading, atexit, collections
WD = {"samples": collections.Counter(), "leaf": collections.Counter(), "chain": collections.Counter(), "episodes": collections.Counter(),
      "stall_s": 0.0, "wall_s": 0.0, "cpu": [], "stalls": [], "last_key": None}
WD_STEP = 0.05; WD_THRESH = float(os.environ.get("MB_WD_THRESH", "0.2"))
def _wd_key(frame):
    deep = None; leaf = None; chain = []
    f = frame
    while f is not None:
        fn = f.f_code.co_filename
        if leaf is None: leaf = f"{os.path.basename(fn)}:{f.f_lineno}:{f.f_code.co_name}"
        if fn.lower().startswith(TREE.lower()) and "site-packages" not in fn.lower():
            if deep is None: deep = f"{os.path.relpath(fn, TREE)}:{f.f_lineno}:{f.f_code.co_name}"
            chain.append(f"{os.path.basename(fn)}:{f.f_code.co_name}")
        f = f.f_back
    return deep or "(no repo frame) " + (leaf or "?"), leaf, " < ".join(chain[:5])
def _wd_start(loop):
    tid = threading.get_ident()
    st = {"posted": None}
    def beat(): st["posted"] = None
    def run():
        import psutil
        t_cpu = time.monotonic(); t_prev = time.monotonic()
        while not WD.get("stop"):
            time.sleep(WD_STEP)
            now_ = time.monotonic(); WD["wall_s"] += now_ - t_prev; t_prev = now_
            if st["posted"] is None:
                st["posted"] = now_
                try: loop.call_soon_threadsafe(beat)
                except Exception: pass
            elif now_ - st["posted"] > WD_THRESH:
                fr = sys._current_frames().get(tid)
                if fr is not None:
                    k, leaf, chain = _wd_key(fr)
                    WD["samples"][k] += WD_STEP; WD["leaf"][leaf] += WD_STEP; WD["chain"][chain] += WD_STEP
                    WD["stall_s"] += WD_STEP
                    if WD["last_key"] != k: WD["episodes"][k] += 1
                    WD["last_key"] = k
            if now_ - t_cpu > 5:
                t_cpu = now_; WD["cpu"].append(round(psutil.cpu_percent(None), 1))
    th = threading.Thread(target=run, daemon=True); th.start()
    def dump():
        WD["stop"] = True
        o = {"stall_s": round(WD["stall_s"], 2), "wall_s": round(WD["wall_s"], 1), "thresh_s": WD_THRESH,
             "by_func": [(k, round(v, 2), WD["episodes"][k]) for k, v in WD["samples"].most_common(40)],
             "by_leaf": [(k, round(v, 2)) for k, v in WD["leaf"].most_common(40)],
             "by_chain": [(k, round(v, 2)) for k, v in WD["chain"].most_common(25)],
             "sys_cpu_samples": WD["cpu"]}
        Path(os.environ["MB_WD_OUT"]).write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8")
    atexit.register(dump)

UPD = [0]
def _upd_id(): UPD[0] += 1; return UPD[0]
def user(uid): return {"id": uid, "is_bot": False, "first_name": f"Sim{uid}", "language_code": "vi"}
def chat(uid): return {"id": uid, "type": "private"}
FWD = {"type": "channel", "chat": {"id": -1001234, "type": "channel", "title": "Kenh Cho Thue"}, "message_id": 7, "date": 1700000000}
NIN = [0]

async def put(uid, **msg):
    uid_ = _upd_id(); NIN[0] += 1
    m = {"message_id": 100000 + uid_, "date": int(time.time()), "chat": chat(uid), "from": user(uid)}
    m.update(msg)
    u = Update.de_json({"update_id": uid_, "message": m}, app.bot)
    T_IN[uid_] = now(); T_DESC[uid_] = ('photo' if 'photo' in msg else 'text') + (':fwd' if 'forward_origin' in msg else '')
    await app.update_queue.put(u)
    return uid_

async def put_cb(uid, data):
    uid_ = _upd_id(); NIN[0] += 1
    mm = dict(LAST_MSG.get(uid) or {"message_id": 1, "date": int(time.time()), "chat": chat(uid), "text": "x"})
    u = Update.de_json({"update_id": uid_, "callback_query": {"id": str(uid_), "from": user(uid),
                        "chat_instance": "ci", "message": mm, "data": data}}, app.bot)
    T_IN[uid_] = now(); T_DESC[uid_] = 'cb:' + data.split(':')[0] + ':' + (data.split(':')[1] if ':' in data else '')
    await app.update_queue.put(u)
    return uid_

# ---- dữ liệu
CORPUS = json.load(open(Path(TREE) / ".coord/fwdfix/sim/corpus.json", encoding="utf-8"))
def code(uid, k):
    n = uid * 10 + k; s = ""
    for _ in range(6): s += chr(97 + n % 26); n //= 26
    return "Qz" + s
def mk_text(uid, k):
    base = CORPUS[(uid * 3 + k) % len(CORPUS)]["text"]
    return f"{base}\nMa tin {code(uid, k)}"
def fid(uid, k, j): return f"PH{uid}x{k}x{j}"

def make_broker(uid):
    db.get_or_create_broker(uid, f"sim{uid}", f"Sim {uid}")
    db.update_broker(uid, tier="free", pronoun="anh")
    db.set_broker_phone(uid, "0900000001")

# ---- kịch bản một môi giới
INTAKES = {}      # (uid,k) -> dict(t_in, t_first, t_card, kind)
async def wait_new(uid, since_idx, timeout):
    t_end = time.monotonic() + timeout
    while time.monotonic() < t_end:
        if len([s for s in SENT if s[2] == uid]) > since_idx: return True
        await asyncio.sleep(0.05)
    return False

async def react(uid, k, quiet=8.0, maxt=float(os.environ.get('MB_MAXT', '600'))):
    """Phản ứng như người: thấy nút lưu/đủ rồi thì bấm; thấy câu hỏi trường thì trả lời."""
    rec = INTAKES[(uid, k)]; t0 = time.monotonic(); seen = 0; acted = set()
    while time.monotonic() - t0 < maxt:
        mine = [s for s in SENT if s[2] == uid]
        if len(mine) > seen:
            for s in mine[seen:]:
                if rec.get("t_first") is None and s[0] >= rec["t_in"]: rec["t_first"] = s[0]
                if any(b.startswith(("cfm:save:", "buf:done")) for b in s[4]) and rec.get("t_card") is None and s[0] >= rec["t_in"]:
                    rec["t_card"] = s[0]
            seen = len(mine); last = mine[-1]; qstart = time.monotonic()
            # chọn phản ứng theo tin cuối
            btn = next((b for b in last[4] if b.startswith("buf:done")), None) or next((b for b in last[4] if b.startswith("cfm:save:")), None)
            if btn and (last[5], btn) not in acted:
                acted.add((last[5], btn)); await asyncio.sleep(0.6)
                n0 = len([s for s in SENT if s[2] == uid]); tt = now()
                rec.setdefault("taps", []).append((btn.split(":")[0] + ":" + btn.split(":")[1], tt))
                await put_cb(uid, btn)
                continue
            miss = next((b for b in last[4] if b.startswith(("miss", "ask", "fill"))), None)
            if miss and (last[5], miss) not in acted:
                acted.add((last[5], miss)); await asyncio.sleep(0.6); await put_cb(uid, miss); continue
            if "?" in last[3] and not last[4] and (last[5], "txt") not in acted:
                acted.add((last[5], "txt")); await asyncio.sleep(0.6); await put(uid, text="10 trieu"); continue
        if time.monotonic() - (qstart if seen else t0) > quiet and seen:
            break
        await asyncio.sleep(0.1)
    rec["replies"] = len([s for s in SENT if s[2] == uid])

async def intake(uid, k, kind):
    INTAKES[(uid, k)] = rec = {"kind": kind, "t_in": now(), "t_first": None, "t_card": None}
    txt = mk_text(uid, k)
    if kind == "fwd":
        await put(uid, text=txt, forward_origin=dict(FWD, date=1700000000 + k))
        await asyncio.sleep(0.5)
        await put(uid, photo=[{"file_id": fid(uid, k, 0), "file_unique_id": fid(uid, k, 0), "width": 90, "height": 90}],
                  forward_origin=dict(FWD, date=1700000000 + k))
    elif kind == "album":
        mg = f"MG{uid}x{k}"
        for j in range(4):
            await put(uid, photo=[{"file_id": fid(uid, k, j), "file_unique_id": fid(uid, k, j), "width": 90, "height": 90}],
                      media_group_id=mg, forward_origin=dict(FWD, date=1700000000 + k),
                      **({"caption": txt} if j == 0 else {}))
            await asyncio.sleep(0.1)
    elif kind == "paste":
        await put(uid, text=txt)
        await asyncio.sleep(0.5)
        await put(uid, photo=[{"file_id": fid(uid, k, 0), "file_unique_id": fid(uid, k, 0), "width": 90, "height": 90}])
    await react(uid, k)

KINDS = ["fwd", "album", "paste", "fwd"]
async def broker_run(uid, start_jitter):
    await asyncio.sleep(start_jitter)
    order = KINDS[uid % 4:] + KINDS[:uid % 4]
    for k, kind in enumerate(order):
        await intake(uid, k, kind)
        await asyncio.sleep(3.0)

async def loop_lag(out, stop):
    while not stop.is_set():
        t = time.perf_counter(); await asyncio.sleep(0.05)
        out.append((time.perf_counter() - t - 0.05) * 1000)

async def qdepth(out, stop):
    while not stop.is_set():
        out.append(app.update_queue.qsize()); await asyncio.sleep(0.1)

def pct(xs, p):
    if not xs: return None
    xs = sorted(xs); i = min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1)))); return round(xs[i], 3)

async def start_app():
    await app.initialize()
    orig = app.process_update
    async def pu(update):
        try: return await orig(update)
        finally: T_END[update.update_id] = now()
    app.process_update = pu
    await app.start()

async def stop_app():
    await app.stop(); await app.shutdown()

def collect_db(uids):
    """Soát chéo dữ liệu: mỗi căn của uid chỉ chứa mã tin + file_id của uid đó."""
    import re
    conn = _real_connect(DBP); conn.row_factory = sqlite3.Row
    cols = [r[1] for r in conn.execute("PRAGMA table_info(tg_listings)")]
    rows = [dict(r) for r in conn.execute("SELECT * FROM tg_listings")]
    code_to_uid = {code(u, k): u for u in uids for k in range(4)}
    mix = []; per = {u: 0 for u in uids}; byuid_codes = {u: set() for u in uids}
    for r in rows:
        own = r["broker_id"]; per[own] = per.get(own, 0) + 1
        blob = json.dumps({k: v for k, v in r.items() if k not in ("id",)}, ensure_ascii=False, default=str)
        for c in re.findall(r"Qz[a-z]{6}", blob):
            if c in code_to_uid:
                byuid_codes.setdefault(own, set()).add(c)
                if code_to_uid[c] != own: mix.append(("code", own, code_to_uid[c], c))
        for m in re.findall(r"PH(\d+)x\d+x\d+", blob):
            if int(m) != own: mix.append(("photo", own, int(m)))
    pj = {}
    conn.close()
    return {"rows": len(rows), "per_broker": per, "mixed": mix, "cols": cols, "codes_per_broker": {u: len(v) for u, v in byuid_codes.items()}}

def cross_in_replies(uids):
    """Tin bot gửi cho uid X có chứa mã tin / file_id của uid khác không."""
    import re
    code_to_uid = {code(u, k): u for u in uids for k in range(4)}
    bad = []
    for s in SENT:
        for c in re.findall(r"Qz[a-z]{6}", s[3]):
            if c in code_to_uid and code_to_uid[c] != s[2]: bad.append((s[2], code_to_uid[c], c))
        for b in s[4]:
            for m in re.findall(r"PH(\d+)x", b):
                if int(m) != s[2]: bad.append((s[2], int(m), b))
    return bad

async def run_load():
    n = args.n; uids = [9000 + i for i in range(n)]
    for u in uids: make_broker(u)
    writer = None
    if args.writer:
        writer = subprocess.Popen([sys.executable, str(Path(__file__).parent / "mb_writer.py"), DBP, "0.05", "0.02"])
    await start_app()
    lag, depth, stop = [], [], asyncio.Event()
    tl = asyncio.create_task(loop_lag(lag, stop)); tq = asyncio.create_task(qdepth(depth, stop))
    t0 = now()
    await asyncio.gather(*[broker_run(u, random.uniform(0, 3)) for u in uids])
    # chờ cạn hàng đợi
    for _ in range(300):
        if app.update_queue.qsize() == 0 and len(T_END) >= NIN[0]: break
        await asyncio.sleep(0.1)
    t1 = now(); stop.set(); await asyncio.gather(tl, tq)
    if writer: writer.terminate()
    await stop_app()
    return uids, t0, t1, lag, depth

def summarise(uids, t0, t1, lag, depth):
    qwait = [(T_START[i] - T_IN[i]) for i in T_IN if i in T_START]
    dur = [(T_END[i] - T_START[i]) * 1000 for i in T_IN if i in T_START and i in T_END]
    first = [(r["t_first"] - r["t_in"]) for r in INTAKES.values() if r.get("t_first") is not None]
    card = [(r["t_card"] - r["t_in"]) for r in INTAKES.values() if r.get("t_card") is not None]
    nofirst = sum(1 for r in INTAKES.values() if r.get("t_first") is None)
    nocard = sum(1 for r in INTAKES.values() if r.get("t_card") is None)
    # độ trễ phản hồi cho nút bấm: tap -> tin kế tiếp của uid
    tapl = []
    for (u, k), r in INTAKES.items():
        for name, tt in r.get("taps", []):
            nxt = [s[0] for s in SENT if s[2] == u and s[0] >= tt]
            if nxt: tapl.append(nxt[0] - tt)
    dbn = collect_db(uids)
    cr = cross_in_replies(uids)
    cm = DB_STATS["commit_ms"]
    errs = [l for l in LOGREC if l[0] in ("ERROR", "CRITICAL") or l[3]]
    return {
        "tag": tag, "n": args.n, "ai": args.ai, "writer": args.writer, "delay": args.delay,
        "updates_in": NIN[0], "updates_started": len(T_START), "updates_done": len(T_END),
        "run_seconds": round(t1 - t0, 1), "sent_msgs": len(SENT), "net_attempts": len(NET_ATTEMPTS),
        "queue_wait_s": {"p50": pct(qwait, 50), "p95": pct(qwait, 95), "max": pct(qwait, 100)},
        "slowest_handlers": sorted([(round((T_END[i]-T_START[i])*1000), T_DESC.get(i)) for i in T_IN if i in T_END and i in T_START], reverse=True)[:6],
        "handler_ms_by_kind": by_kind(),
        "handler_ms": {"p50": pct(dur, 50), "p95": pct(dur, 95), "max": pct(dur, 100), "sum_s": round(sum(dur) / 1000, 1)},
        "first_reply_s": {"p50": pct(first, 50), "p95": pct(first, 95), "max": pct(first, 100), "n": len(first), "none": nofirst},
        "confirm_card_s": {"p50": pct(card, 50), "p95": pct(card, 95), "max": pct(card, 100), "n": len(card), "none": nocard},
        "tap_to_reply_s": {"p50": pct(tapl, 50), "p95": pct(tapl, 95), "max": pct(tapl, 100), "n": len(tapl)},
        "loop_lag_ms": {"p95": pct(lag, 95), "p99": pct(lag, 99), "max": pct(lag, 100)},
        "queue_depth_max": max(depth) if depth else 0,
        "send_peak_inflight": REQ.peak, "send_calls": REQ.calls,
        "send_per_s_peak": peak_rate(),
        "db": {"rows": dbn["rows"], "expected_rows_sent_in": args.n * 4, "per_broker_min": min(dbn["per_broker"].values() or [0]),
               "per_broker_max": max(dbn["per_broker"].values() or [0]), "mixed": len(dbn["mixed"]), "mixed_sample": dbn["mixed"][:3],
               "brokers_with_all4_codes": sum(1 for v in dbn["codes_per_broker"].values() if v >= 4)},
        "cross_in_replies": len(cr),
        "sqlite": {"commits": len(cm), "commit_ms_p50": pct(cm, 50), "commit_ms_p95": pct(cm, 95), "commit_ms_max": pct(cm, 100),
                   "commit_sum_s": round(sum(cm) / 1000, 2), "locked": DB_STATS["locked"], "op_errors": sorted(set(DB_STATS["op_errors"]))[:3],
                   "connects": DB_STATS["connects"], "timeouts_used": sorted(DB_STATS["timeouts"], key=str)},
        "ai_calls": len(AI_CALLS), "ai_mean_s": round(statistics.mean([d for _, d in AI_CALLS]), 2) if AI_CALLS else None,
        "log_errors": len(errs), "log_error_sample": [e[2][:160] for e in errs[:3]],
        "unknown_tg_methods": sorted({s[1] for s in SENT if s[1].startswith("?")}),
    }

def by_kind():
    d = {}
    for i in T_IN:
        if i in T_START and i in T_END: d.setdefault(T_DESC.get(i), []).append((T_END[i]-T_START[i])*1000)
    return {k: {"n": len(v), "p50": pct(v, 50), "max": pct(v, 100)} for k, v in d.items()}

def peak_rate():
    ts = sorted(s[0] for s in SENT); best = 0; j = 0
    for i in range(len(ts)):
        while ts[i] - ts[j] > 1.0: j += 1
        best = max(best, i - j + 1)
    return best

async def run_selfcheck():
    """Tái tạo 1 tin trả lời đã biết: /help phải trả đúng HELP_TEXT."""
    make_broker(9500)
    await start_app()
    i = await put(9500, text="/help", entities=[{"type": "bot_command", "offset": 0, "length": 5}])
    for _ in range(100):
        if i in T_END: break
        await asyncio.sleep(0.05)
    await stop_app()
    mine = [s for s in SENT if s[2] == 9500]
    ok = bool(mine) and bot.HELP_TEXT[:40] in mine[0][3]
    out = {"selfcheck_help_reply_matches_HELP_TEXT": ok, "n_replies": len(mine), "first": (mine[0][3][:80] if mine else None),
           "updates_in": NIN[0], "done": len(T_END)}
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8"); print(out)
    assert ok and NIN[0] == len(T_END), out

async def run_pair():
    """Hai môi giới gửi CÙNG tin (cùng chữ, cùng file_id ảnh); rồi album trùng media_group_id."""
    for u in (9601, 9602): make_broker(u)
    await start_app()
    text = CORPUS[3]["text"] + "\nMa tin SAMEPAIRTEXT"
    for uid in (9601, 9602):
        await put(uid, text=text, forward_origin=FWD); await asyncio.sleep(0.3)
        await put(uid, photo=[{"file_id": "SAMEFILE", "file_unique_id": "SAMEU", "width": 9, "height": 9}], forward_origin=FWD)
    await asyncio.sleep(11)
    for uid in (9601, 9602):
        for s in [x for x in SENT if x[2] == uid and any(b.startswith(("buf:done", "cfm:save:")) for b in x[4])][:1]:
            await put_cb(uid, next(b for b in s[4] if b.startswith(("buf:done", "cfm:save:"))))
    await asyncio.sleep(8)
    for uid in (9601, 9602):
        for j in range(3):
            await put(uid, photo=[{"file_id": f"AL{uid}x{j}", "file_unique_id": f"AL{uid}x{j}", "width": 9, "height": 9}], media_group_id="MGCOLLIDE",
                      forward_origin=FWD, **({"caption": CORPUS[5]["text"] + f"\nMa tin ALB{uid}"} if j == 0 else {}))
            await asyncio.sleep(0.1)
    await asyncio.sleep(12)
    await stop_app()
    conn = _real_connect(DBP); conn.row_factory = sqlite3.Row
    rows = [dict(r) for r in conn.execute("SELECT id,broker_id,status,photos,raw_text FROM tg_listings")]
    per = {}
    for r in rows: per.setdefault(r["broker_id"], []).append((r["status"], r["photos"][:90], r["raw_text"][-28:].replace("\n", " ")))
    texts = {u: [x[3][:100].replace("\n", " ") for x in SENT if x[2] == u] for u in (9601, 9602)}
    dupw = {u: [t for t in texts[u] if any(w in t.lower() for w in ("trùng", "đã có", "giống", "gửi rồi", "đã gửi"))] for u in texts}
    out = {"listings_per_broker": per, "n_msgs": {u: len(v) for u, v in texts.items()}, "dup_like_msgs": dupw, "msgs": texts,
           "updates_in": NIN[0], "done": len(T_END)}
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps(out, ensure_ascii=False, indent=1)[:5000])

async def run_ratelimit():
    """Gate gọi trực tiếp (không qua Update): A đạt trần free 10 tin/giờ; B và A hiện sao?"""
    import db.listing_rules as lr
    for u in (9701, 9702): make_broker(u)
    before = {u: lr.listing_create_gate(u, source="bot") for u in (9701, 9702)}
    for i in range(10): db.create_listing(9701, f"tin {i}", status="draft")
    after = {u: (lr.listing_create_gate(u, source="bot") or {}).get("kind") for u in (9701, 9702)}
    sp = {u: db.get_spam_status(u) for u in (9701, 9702)}
    r = lr.listing_rate_limit_attempt(9701, source="bot")
    sp2 = {u: db.get_spam_status(u) for u in (9701, 9702)}
    out = {"gate_before": str(before), "gate_after_A_has_10": after, "limit_free": config.RATE_LIMITS_PER_HOUR,
           "A_refusal_kind": (r or {}).get("kind"), "spam_A_after": str(sp2[9701])[:150], "spam_B_after": str(sp2[9702])[:150]}
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps(out, ensure_ascii=False, indent=1))

# =====================================================================================
# ĐO MỚI (2/11): mỗi lần gửi = một uid riêng => mọi tin bot gửi cho uid đó thuộc đúng lần gửi đó.
#   t_first = lúc phần đầu của tin được đẩy vào hàng đợi.
#   t_last = lúc phần cuối của tin được đẩy vào hàng đợi.
#   T_ack = phản hồi đầu tiên tới uid có t >= t_first.
#   T2 = thẻ xác nhận (tin có nút cfm:save:) đầu tiên có t >= t_last.
#   T2_net = T2 trừ cửa sổ gom cố ý đọc từ code của cây đang đo:
#            paste=utils.COLLECT_WINDOW, album=utils.MEDIA_GROUP_WINDOW, fwd=0.
#   T3 = từ lúc bấm Lưu (put_cb) tới tin kế tiếp gửi cho uid
#   Không bỏ cuộc vì hết giờ: trần mỗi lần gửi 7200 s, vượt thì ghi "gave_up".
# =====================================================================================
try:
    import psutil
except Exception:
    psutil = None
SEND_CAP = float(os.environ.get("MB_SEND_CAP", "7200"))
SR = {}            # uid -> bản ghi lần gửi
UPD_OF = {}        # uid -> [update_id]
_put_orig = put
async def put_u(uid, **msg):
    i = await _put_orig(uid, **msg); UPD_OF.setdefault(uid, []).append(i); return i
_putcb_orig = put_cb
async def put_cb_u(uid, data):
    i = await _putcb_orig(uid, data); UPD_OF.setdefault(uid, []).append(i); return i

def _ph(uid, j=0): return {"file_id": fid(uid, 0, j), "file_unique_id": fid(uid, 0, j), "width": 90, "height": 90}

async def send_parts(uid, kind):
    """Gửi các phần của một tin; trả về timestamp hàng đợi đầu/cuối."""
    txt = mk_text(uid, 0)
    if kind == "fwd":
        first_id = await put_u(uid, text=txt, forward_origin=dict(FWD, date=1700000000)); await asyncio.sleep(0.5)
        await put_u(uid, photo=[_ph(uid)], forward_origin=dict(FWD, date=1700000000))
    elif kind == "album":
        mg = f"MG{uid}"
        for j in range(4):
            update_id = await put_u(uid, photo=[_ph(uid, j)], media_group_id=mg, forward_origin=dict(FWD, date=1700000000),
                                    **({"caption": txt} if j == 0 else {}))
            if j == 0: first_id = update_id
            if j < 3: await asyncio.sleep(0.1)
    else:  # paste
        first_id = await put_u(uid, text=txt); await asyncio.sleep(0.5)
        await put_u(uid, photo=[_ph(uid)])
    return T_IN[first_id], now()

async def one_send(uid, kind, t_sched):
    rec = SR[uid] = {"uid": uid, "kind": kind, "t_sched": t_sched, "t_first": None, "t_ack": None, "t1": None, "t2": None,
                     "tap": None, "t3": None, "kept": False, "gave_up": False, "no_card": False, "t3_text": None, "n_msgs": 0}
    rec["t_first"], rec["t_last"] = await send_parts(uid, kind)
    seen = 0; last_new = time.monotonic(); t_wall0 = time.monotonic(); pending_btn = None
    while True:
        mine = SENT_BY.get(uid, [])
        for s in mine[seen:]:
            last_new = time.monotonic()
            if s[1] not in ("sendMessage", "editMessageText", "sendPhoto"): continue
            rec["n_msgs"] += 1
            if s[0] >= rec["t_first"] and rec["t_ack"] is None: rec["t_ack"] = s[0]
            if s[0] >= rec["t_last"] and rec["t1"] is None: rec["t1"] = s[0]
            if s[3].startswith(("Em đã giữ bài", "Em đã nhận ảnh rồi")) and not rec["kept"]: rec["kept"] = True; rec["kept_t"] = s[0]
            sv = next((b for b in s[4] if b.startswith("cfm:save:")), None)
            if sv and rec["t2"] is None and s[0] >= rec["t_last"]:
                rec["t2"] = s[0]; pending_btn = sv
            if rec["tap"] is not None and rec["t3"] is None and s[0] >= rec["tap"]:
                rec["t3"] = s[0]; rec["t3_text"] = s[3][:40]
        seen = len(mine)
        if rec["t3"] is not None: return
        if pending_btn and rec["tap"] is None:
            await asyncio.sleep(0.6)           # người đọc thẻ rồi bấm
            rec["tap"] = now(); await put_cb_u(uid, pending_btn); continue
        # không có thẻ: chỉ kết luận "không có thẻ" khi cả hệ thống im: hàng đợi rỗng, mọi update xong, KHÔNG ai nhận tin nào 40 s thật
        if rec["tap"] is None and rec["t2"] is None and app.update_queue.qsize() == 0 and len(T_END) >= NIN[0]                 and time.monotonic() - LAST_SENT_WALL > 40:
            rec["no_card"] = True; return
        if time.monotonic() - t_wall0 > SEND_CAP:
            rec["gave_up"] = True; return
        await asyncio.sleep(0.25)

def balanced_kinds(n):
    ks = []
    while len(ks) < n:
        b = ["paste", "fwd", "album"]; random.shuffle(b); ks += b
    return ks[:n]

async def sys_cpu(out, stop):
    if not psutil: return
    psutil.cpu_percent(None)
    me = psutil.Process(); me.cpu_percent(None)
    while not stop.is_set():
        await asyncio.sleep(5)
        out.append((psutil.cpu_percent(None), me.cpu_percent(None)))

def pc(xs, p): return pct(xs, p)
def stat(xs):
    return {"n": len(xs), "p50": pc(xs, 50), "p95": pc(xs, 95), "max": pc(xs, 100)}

async def run_sched(plan):
    """plan = [(t_offset, uid, kind)]. Đo tới khi hàng đợi cạn thật."""
    for _, u, _k in plan: make_broker(u)
    await start_app()
    if os.environ.get("MB_WD_OUT"): _wd_start(asyncio.get_running_loop())
    if os.environ.get("MB_ASYNCIO_DEBUG"): asyncio.get_running_loop().slow_callback_duration = 0.2
    lag, depth, cpu, stop = [], [], [], asyncio.Event()
    series = []
    async def qser():
        while not stop.is_set():
            series.append((round(now(), 1), app.update_queue.qsize())); await asyncio.sleep(2)
    bg = [asyncio.create_task(x) for x in (loop_lag(lag, stop), qdepth(depth, stop), sys_cpu(cpu, stop), qser())]
    t0 = now()
    async def launch(off, u, k):
        d = t0 + off - now()
        if d > 0: await asyncio.sleep(d)
        await one_send(u, k, off)
    await asyncio.gather(*[launch(o, u, k) for o, u, k in plan])
    sends_done = now()
    for _ in range(36000):
        if app.update_queue.qsize() == 0 and len(T_END) >= NIN[0]: break
        await asyncio.sleep(0.1)
    t1 = now(); stop.set(); await asyncio.gather(*bg)
    await stop_app()
    return t0, t1, sends_done, lag, depth, cpu, series

def summarise2(plan, t0, t1, sends_done, lag, depth, cpu, series):
    recs = list(SR.values())
    collect_windows = {"paste": float(utils.COLLECT_WINDOW), "album": float(utils.MEDIA_GROUP_WINDOW), "fwd": 0.0}
    T_ACK = [r["t_ack"] - r["t_first"] for r in recs if r["t_ack"] is not None]
    T1 = [r["t1"] - r["t_last"] for r in recs if r["t1"] is not None]
    T2 = [r["t2"] - r["t_last"] for r in recs if r["t2"] is not None]
    T2_NET = [r["t2"] - r["t_last"] - collect_windows[r["kind"]] for r in recs if r["t2"] is not None]
    T3 = [r["t3"] - r["tap"] for r in recs if r["t3"] is not None]
    by = {}
    for r in recs:
        b = by.setdefault(r["kind"], {"T_ack": [], "T1": [], "T2": [], "T2_net": [], "T3": []})
        if r["t_ack"] is not None: b["T_ack"].append(r["t_ack"] - r["t_first"])
        if r["t1"] is not None: b["T1"].append(r["t1"] - r["t_last"])
        if r["t2"] is not None:
            b["T2"].append(r["t2"] - r["t_last"])
            b["T2_net"].append(r["t2"] - r["t_last"] - collect_windows[r["kind"]])
        if r["t3"] is not None: b["T3"].append(r["t3"] - r["tap"])
    qwait = [(T_START[i] - T_IN[i]) for i in T_IN if i in T_START]
    sched = sorted(r["t_sched"] for r in recs)
    recs_s = sorted(recs, key=lambda r: r["t_sched"]); third = max(1, len(recs_s) // 3)
    thirds = [[r["t2"] - r["t_last"] for r in recs_s[a:b] if r["t2"] is not None] for a, b in ((0, third), (third, 2 * third), (2 * third, len(recs_s)))]
    arr_end = max(sched) if sched else 0
    qd_at = lambda frac: next((q for tt, q in series if tt >= t0 + frac * arr_end), None)
    wmax = max([x for x in (T_ACK + T1 + T2 + T3)] or [0])
    chk = {
        "updates_in==started==done": NIN[0] == len(T_START) == len(T_END),
        "T2>=T1 mọi ca": all(r["t2"] >= r["t1"] for r in recs if r["t2"] is not None and r["t1"] is not None),
        "max_wait<=run_seconds": wmax <= (t1 - t0) + 0.5,
        "send_tasks==plan": len(SR) == len(plan),
        "mang_that_0": len(NET_ATTEMPTS) == 0,
    }
    return {
        "tag": tag, "mode": args.mode, "ai": args.ai, "delay": args.delay, "rate": args.rate if args.mode == "poisson" else None,
        "n_sends": len(plan), "kinds": {k: sum(1 for r in recs if r["kind"] == k) for k in ("paste", "fwd", "album")},
        "arrival_span_s": round(arr_end, 1), "run_seconds": round(t1 - t0, 1), "sends_done_at_s": round(sends_done - t0, 1),
        "updates_in": NIN[0], "updates_done": len(T_END), "broker_run_timeouts_gave_up": sum(1 for r in recs if r["gave_up"]),
        "no_card_cases": sum(1 for r in recs if r["no_card"]), "no_T1": sum(1 for r in recs if r["t1"] is None),
        "no_T_ack": sum(1 for r in recs if r["t_ack"] is None), "no_T2": sum(1 for r in recs if r["t2"] is None), "no_T3": sum(1 for r in recs if r["t3"] is None),
        "kept_notice_total": sum(1 for r in recs if r["kept"]),
        "kept_by_5s_timer": sum(1 for r in recs if r["kept"] and UPD_OF.get(r["uid"]) and UPD_OF[r["uid"]][0] in T_START and r["kept_t"] - T_START[UPD_OF[r["uid"]][0]] >= 4.9),
        "collect_windows_s": collect_windows,
        "T_ack_s": stat(T_ACK), "T1_s": stat(T1), "T2_s": stat(T2), "T2_net_s": stat(T2_NET), "T3_s": stat(T3),
        "by_kind": {k: {kk: stat(vv) for kk, vv in v.items()} for k, v in by.items()},
        "T2_by_arrival_third_p50": [pc(x, 50) for x in thirds],
        "queue_wait_s": stat(qwait), "queue_depth_max": max(depth) if depth else 0,
        "queue_depth_mid_arrivals": qd_at(0.5), "queue_depth_end_arrivals": qd_at(1.0),
        "loop_lag_ms": {"p95": pc(lag, 95), "p99": pc(lag, 99), "max": pc(lag, 100)},
        "cpu_sys_pct": {"mean": round(statistics.mean(c[0] for c in cpu), 1) if cpu else None, "max": max((c[0] for c in cpu), default=None)},
        "cpu_proc_pct": {"mean": round(statistics.mean(c[1] for c in cpu), 1) if cpu else None, "max": max((c[1] for c in cpu), default=None)},
        "ai_calls": len(AI_CALLS), "ai_mean_s": round(statistics.mean([d for _, d in AI_CALLS]), 2) if AI_CALLS else None,
        "ai_max_s": round(max([d for _, d in AI_CALLS]), 2) if AI_CALLS else None,
        "log_errors": len([l for l in LOGREC if l[0] in ("ERROR", "CRITICAL") or l[3]]),
        "log_error_sample": [l[2][:140] for l in LOGREC if l[0] in ("ERROR", "CRITICAL") or l[3]][:3],
        "net_attempts": len(NET_ATTEMPTS), "checks": chk,
        "per_send": [{"uid": r["uid"], "kind": r["kind"], "off": round(r["t_sched"], 2),
                      "T_ack": None if r["t_ack"] is None else round(r["t_ack"] - r["t_first"], 2),
                      "T1": None if r["t1"] is None else round(r["t1"] - r["t_last"], 2),
                      "T2": None if r["t2"] is None else round(r["t2"] - r["t_last"], 2),
                      "T2_net": None if r["t2"] is None else round(r["t2"] - r["t_last"] - collect_windows[r["kind"]], 2),
                      "T3": None if r["t3"] is None else round(r["t3"] - r["tap"], 2),
                      "t_first_abs": round(r["t_first"], 2), "t_last_abs": round(r["t_last"], 2),
                      "tap_abs": None if r["tap"] is None else round(r["tap"], 2), "kept": r["kept"], "t3_text": r["t3_text"]} for r in recs_s],
    }

def finish2(plan, res):
    out = summarise2(plan, *res)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(args.out.replace('.json', '_sent.jsonl'), 'w', encoding='utf-8') as fh:
        for r in SENT: fh.write(json.dumps({'t': round(r[0], 2), 'm': r[1], 'uid': r[2], 'text': r[3][:100], 'btn': r[4]}, ensure_ascii=False) + chr(10))
    o2 = {k: v for k, v in out.items() if k != "per_send"}
    print(json.dumps(o2, ensure_ascii=False, indent=1))
    bad = [k for k, v in out["checks"].items() if not v]
    assert not bad, ("tự kiểm hỏng", bad)

async def run_poisson():
    t = 0.0; plan = []; i = 0
    while True:
        t += random.expovariate(args.rate)
        if t > args.dur: break
        plan.append((t, 20000 + i, None)); i += 1
    ks = balanced_kinds(len(plan)); plan = [(o, u, ks[j]) for j, (o, u, _) in enumerate(plan)]
    return plan, await run_sched(plan)

async def run_burst():
    ks = balanced_kinds(args.n)
    plan = sorted([(random.uniform(0, args.window), 30000 + i, ks[i]) for i in range(args.n)])
    return plan, await run_sched(plan)

async def run_n1():
    """Một lần gửi duy nhất (đối chiếu tay). Kiểu chọn bằng --n 1 và --kind."""
    plan = [(0.0, 40001, os.environ.get("MB_KIND", "paste"))]
    return plan, await run_sched(plan)

if __name__ == "__main__" and args.mode in ("poisson", "burst", "n1"):
    _pl, _res = asyncio.run({"poisson": run_poisson, "burst": run_burst, "n1": run_n1}[args.mode]())
    finish2(_pl, _res)
    sys.exit(0)

if __name__ == "__main__" and args.mode not in ("load", "poisson", "burst", "n1"):
    asyncio.run({"selfcheck": run_selfcheck, "pair": run_pair, "ratelimit": run_ratelimit}[args.mode]())
    sys.exit(0)

if __name__ == "__main__":
    if args.mode == "load":
        if not args.legacy: raise SystemExit("mode load cu co loi do (first_reply gan nham, run_seconds dung som); dung poisson|burst|n1, hoac --legacy de doi chieu")
        res = asyncio.run(run_load())
        out = summarise(*res)
        # tự kiểm
        assert out["updates_in"] == out["updates_started"] == out["updates_done"], ("update mất", out["updates_in"], out["updates_started"], out["updates_done"])
        out["selfcheck"] = "ok: updates_in == started == done"
        Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        with open(args.out.replace('.json', '_sent.jsonl'), 'w', encoding='utf-8') as fh:
            for r in SENT: fh.write(json.dumps({'t': round(r[0], 2), 'm': r[1], 'uid': r[2], 'text': r[3][:160], 'btn': r[4]}, ensure_ascii=False) + chr(10))
        print(json.dumps(out, ensure_ascii=False, indent=1))
