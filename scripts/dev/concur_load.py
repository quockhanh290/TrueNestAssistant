"""CONC100: do bot chiu N moi gioi dung cung luc (duong production, mang gia).

Dung Application that bang bot.main() (nhu .coord/concur/mb_harness_v2.py), chi thay:
  - tang mang Telegram = FakeReq co tre co dinh (--api-delay, mac dinh 0.15 s / loi goi API);
  - run_polling = lay app roi dung; update that day vao app.update_queue -> PerUserUpdateProcessor
    cua bot -> handler that (bot.on_text, feat_intake.on_photo, bot.on_callback ...), khong goi thang db.
  - listing_ai._call_model = stub ngu --ai-min..--ai-max giay (chan luong nhu urlopen that), tra None
    (ra parser du phong); photos._get_file_path/_download_file = anh nho cuc bo + tre 0.15 s; R2 tat;
    moi socket that bi chan va dem.
DB rieng C:\\tmp\\conc100\\*.db (khong bao gio broker_bot.db). Khong cham Telegram that.

Kich ban moi nguoi (cua so 60 s, thoi diem ngau nhien theo seed):
  S1 forward album 3 anh + bai thieu gia  -> cho  "hoi gia"
  S2 tra loi gia                          -> cho  the xac nhan (cfm:save)  [roi bam Luu]
  S3 mo danh sach can (menu:listings)     -> cho  tin danh sach
  S4 gui khach (send2client start/toggle/done/sent) -> cho tin soan + xac nhan da gui
T_ack = tin phan hoi dau tien toi nguoi do sau luc dua phan dau cua buoc vao hang doi.
T_done = tin cuoi cua buoc (tin dich: S1 hoi gia, S2 the cfm, S3 danh sach, S4 buoc cuoi).

Dung:  python scripts/dev/concur_load.py --n 10 --rep 1          (mot lan do, ghi JSON)
       python scripts/dev/concur_load.py --all                    (10/50/100 x 2 lan, kiem may ranh, bang)
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..")))
import argparse, asyncio, collections, json, logging, os, random, re, socket, sqlite3, statistics, subprocess, sys, threading, time, urllib.request
from pathlib import Path

TREE = str(Path(__file__).resolve().parents[2])
WORK = Path(r"C:\tmp\conc100")
ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=1)
ap.add_argument("--rep", type=int, default=1)
ap.add_argument("--seed", type=int, default=100)
ap.add_argument("--window", type=float, default=60.0, help="cua so (giay) cac buoc bat dau")
ap.add_argument("--api-delay", type=float, default=0.15)
ap.add_argument("--ai-min", type=float, default=1.0)
ap.add_argument("--ai-max", type=float, default=2.0)
ap.add_argument("--net-delay", type=float, default=0.15, help="tre gia cua getFile/tai anh")
ap.add_argument("--trace", action="store_true", help="in tin bot cua nguoi dau tien")
ap.add_argument("--prof", action="store_true", help="lay mau stack luong vong lap khi vong lap dung")
ap.add_argument("--busy", default="", help="nhan 'may ban' do --all gan")
ap.add_argument("--cpu-load", default="", help="tai CPU 10 s truoc luot (do --all truyen)")
ap.add_argument("--out", default="")
ap.add_argument("--all", action="store_true")
args = ap.parse_args()

if args.all:
    import psutil
    WORK.mkdir(exist_ok=True)
    rows = []
    for n in (10, 50, 100):
        for rep in (1, 2):
            load = psutil.cpu_percent(interval=10)
            busy = "may ban" if load > 30 else ""
            out = WORK / f"out_{n}_{rep}.json"
            cmd = [sys.executable, __file__, "--n", str(n), "--rep", str(rep), "--out", str(out),
                   "--busy", busy, "--cpu-load", str(load), "--prof"]
            print("RUN", cmd[2:], "cpu10s=", load, busy, flush=True)
            subprocess.run(cmd, check=False)
            try:
                rows.append(json.loads(out.read_text(encoding="utf-8")))
            except Exception as exc:
                print("khong doc duoc", out, exc)
    print("\n n  rep  may       done_p95  tap_p95  PASS  PASS_TAP  S4 done p95 (tho / tru nghi)")
    for r in rows:
        s4_ = r.get("steps", {}).get("S4_sendclient", {})
        print(f"{r['n']:>3} {r['rep']:>3}  {r['busy']:<9} {r['all']['done_p95']!s:>8}  {r['s4_taps']['p95']!s:>7}  "
              f"{r['PASS']!s:<5} {r['PASS_TAP']!s:<8}  {s4_.get('done_p95')} / {s4_.get('done_net_p95')}")
    sys.exit(0)

random.seed(args.seed * 1000 + args.n * 10 + args.rep)
WORK.mkdir(exist_ok=True)
DBP = str(WORK / f"conc_{args.n}_{args.rep}.db")
for suf in ("", "-journal", "-wal", "-shm"):
    try:
        os.remove(DBP + suf)
    except OSError:
        pass
if os.path.basename(DBP).lower() == "broker_bot.db":
    raise SystemExit("unsafe DB path")
os.environ["BOT_DB_PATH"] = DBP
os.environ["TELEGRAM_BOT_TOKEN"] = "123456:SIMULATION-ONLY"
os.environ.update({"TRANSLATION_ENABLED": "0", "WEBAPP_DEV": "0", "LISTING_AI": "1",
                   "ANTHROPIC_API_KEY": "fake-not-a-key", "R2_PHOTOS_ENABLED": "0"})
os.chdir(TREE)
sys.path.insert(0, TREE)

NET_ATTEMPTS = []
def _blocked(*a, **k):
    NET_ATTEMPTS.append(str(a)[:100])
    raise OSError("network blocked by concur_load")
socket.create_connection = _blocked
urllib.request.urlopen = _blocked

DB_STATS = {"commit_ms": [], "locked": 0, "op_errors": [], "connects": 0}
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
            DB_STATS["op_errors"].append(str(e)); DB_STATS["locked"] += "locked" in str(e)
            raise
def _tc(path, *a, **k):
    DB_STATS["connects"] += 1
    k.setdefault("factory", TimedConn)
    return _real_connect(path, *a, **k)
sqlite3.connect = _tc

LOGREC = []
class H(logging.Handler):
    def emit(self, r):
        if r.levelno >= logging.WARNING:
            LOGREC.append((r.levelname, r.name, r.getMessage()[:300], bool(r.exc_info)))
logging.getLogger().addHandler(H()); logging.getLogger().setLevel(logging.INFO)

from telegram import Update
from telegram.ext import Application
from telegram.request import BaseRequest
from core import config
import db
import bot
from core import utils
from ai import listing_ai
from media import photos

assert os.path.abspath(config.DB_PATH) == os.path.abspath(DBP), (config.DB_PATH, DBP)

# ---- tang mang gia
START = time.monotonic()
def now(): return time.monotonic() - START
SENT = []              # (t, method, chat_id, text, [callback_data], message_id)
ANS = {}               # callback_query_id (= update id) -> time of answerCallbackQuery (S2CFAST, information)
LANG_PICKER_SEEN = [0]
BY_UID = collections.defaultdict(list)
LAST_MSG = {}
_mid = [1000]

class FakeReq(BaseRequest):
    def __init__(self, delay): self.delay = delay; self.calls = 0; self.cur = 0; self.peak = 0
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
            res = {"id": 1, "is_bot": True, "first_name": "Daisy", "username": "linh_bot"}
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
            rec = (now(), m, cid, text, btns, mid)
            SENT.append(rec); BY_UID[cid].append(rec)
            LAST_MSG[cid] = {"message_id": mid, "date": int(time.time()), "chat": {"id": cid, "type": "private"},
                             "from": {"id": 1, "is_bot": True, "first_name": "Daisy"}, "text": text}
            res = dict(LAST_MSG[cid])
        elif m == "sendMediaGroup":
            cid = int(p.get("chat_id", 0)); rec = (now(), m, cid, "", [], 5000)
            SENT.append(rec); BY_UID[cid].append(rec)
            res = [{"message_id": 5000, "date": int(time.time()), "chat": {"id": cid, "type": "private"}}]
        elif m == "getFile":
            res = {"file_id": p.get("file_id", "x"), "file_unique_id": "u", "file_size": 10, "file_path": "p/x.jpg"}
        elif m == "getChat":
            res = {"id": int(p.get("chat_id", 0)), "type": "private"}
        else:
            if m == "answerCallbackQuery":
                ANS[str(p.get("callback_query_id"))] = now()
            res = True
        return 200, json.dumps({"ok": True, "result": res}).encode()

# ---- ranh ngoai: AI, tai anh
AI_CALLS = []
def _fake_call_model(text, *, timeout=8):
    d = random.uniform(args.ai_min, args.ai_max)
    t = now(); time.sleep(d)
    AI_CALLS.append((t, d)); return None
listing_ai._call_model = _fake_call_model

_JPG = {}
def _jpeg(seed):
    from io import BytesIO
    from PIL import Image
    if seed not in _JPG:
        h = abs(hash(seed))
        im = Image.new("RGB", (96, 96), (h % 255, (h >> 8) % 255, (h >> 16) % 255))
        b = BytesIO(); im.save(b, format="JPEG", quality=70); _JPG[seed] = b.getvalue()
    return _JPG[seed]
def _fake_path(file_id, *_a, **_k):
    time.sleep(args.net_delay); return f"photos/{file_id}.jpg"
def _fake_get(file_path, *_a, **_k):
    time.sleep(args.net_delay); return _jpeg(file_path)
photos._get_file_path = _fake_path
photos._download_file = _fake_get
photos.R2_ENABLED = False

REQ = FakeReq(args.api_delay)
_real_builder = Application.builder
def _builder():
    return _real_builder().request(REQ).get_updates_request(FakeReq(0.5))
Application.builder = staticmethod(_builder)
bot._single_instance_lock = lambda: None
APP = []
Application.run_polling = lambda self, *a, **k: APP.append(self)

# ---- do hang doi: handler dau tien cua moi update
T_IN, T_START, T_END, T_DESC = {}, {}, {}, {}
_orig_seen = bot.record_last_seen
async def _seen(update, ctx):
    T_START[update.update_id] = now()
    return await _orig_seen(update, ctx)
bot.record_last_seen = _seen

bot.main()
app = APP[0]
assert type(app.update_processor).__name__ == "PerUserUpdateProcessor", type(app.update_processor)

UPD = [0]
def user(uid): return {"id": uid, "is_bot": False, "first_name": f"Sim{uid}", "language_code": "vi"}
def chat(uid): return {"id": uid, "type": "private"}
FWD = {"type": "channel", "chat": {"id": -1001234, "type": "channel", "title": "Kenh Cho Thue"}, "message_id": 7, "date": 1700000000}
NIN = [0]

async def put(uid, **msg):
    UPD[0] += 1; i = UPD[0]; NIN[0] += 1
    m = {"message_id": 100000 + i, "date": int(time.time()), "chat": chat(uid), "from": user(uid)}
    m.update(msg)
    u = Update.de_json({"update_id": i, "message": m}, app.bot)
    T_IN[i] = now(); T_DESC[i] = ("photo" if "photo" in msg else "text")
    await app.update_queue.put(u)
    return i

async def put_cb(uid, data):
    UPD[0] += 1; i = UPD[0]; NIN[0] += 1
    mm = dict(LAST_MSG.get(uid) or {"message_id": 1, "date": int(time.time()), "chat": chat(uid), "text": "x"})
    u = Update.de_json({"update_id": i, "callback_query": {"id": str(i), "from": user(uid),
                        "chat_instance": "ci", "message": mm, "data": data}}, app.bot)
    T_IN[i] = now(); T_DESC[i] = "cb:" + data.split(":")[0]
    await app.update_queue.put(u)
    return i

# ---- du lieu
def post_text(n):
    district = ["Thanh Khê", "Liên Chiểu", "Cẩm Lệ", "Ngũ Hành Sơn", "Hòa Vang"][n % 5]
    return (f"Cho thuê căn hộ {1 + n % 3} phòng ngủ 1 WC tại {district}, {30 + 7 * n}m2, full nội thất. "
            f"Trống ngay. Cho nuôi thú cưng. Cọc 1 tháng. Thuê tối thiểu 6 tháng. Liên hệ 09057{n:05d}.")

def _img(uid, j):
    f = f"PH{uid}x{j}"
    return [{"file_id": f, "file_unique_id": f, "width": 90, "height": 90}]

def seed_broker(uid):
    from scripts.e2e.seed_data import load_seed
    os.environ["E2E_FAMILY"] = "E"
    return load_seed(db, broker_id=uid, tier="free", listing_count=4)

# ---- kich ban
STEPS = ["S1_forward3", "S2_price", "S3_list", "S4_sendclient"]
REC = {}   # (uid, step) -> dict(t_in, t_ack, t_done, ok, n_msgs)

def _noise(s): return any(b.startswith("eve:") for b in s[4]) or s[3].startswith("🌙")   # tong ket toi (job dinh ky)
def mine_since(uid, t): return [s for s in BY_UID[uid] if s[0] >= t and not _noise(s)]

async def wait_marker(uid, t_in, pred, timeout=120.0, quiet=0.0):
    """Cho tin dich xuat hien (pred(rec)); tra rec hoac None."""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        for s in mine_since(uid, t_in):
            if pred(s):
                return s
        await asyncio.sleep(0.05)
    return None

def finish(uid, step, t_in, mark):
    msgs = mine_since(uid, t_in)
    r = REC[(uid, step)]
    r["n_msgs"] = len(msgs)
    r["t_ack"] = (msgs[0][0] - t_in) if msgs else None
    r["t_done"] = (mark[0] - t_in) if mark else None
    r["ok"] = mark is not None
    r["last_text"] = (mark[3][:80] if mark else (msgs[-1][3][:80] if msgs else None))

async def person(uid, seed):
    gap = lambda: random.uniform(1.0, 6.0)
    await asyncio.sleep(random.uniform(0, args.window * 0.5))
    # S1
    t = now(); REC[(uid, "S1_forward3")] = {"t_in": t}
    cap = post_text(uid)
    for j in range(3):
        await put(uid, photo=_img(uid, j), media_group_id=f"MG{uid}", forward_origin=FWD,
                  **({"caption": cap} if j == 0 else {}))
        await asyncio.sleep(0.1)
    mark = await wait_marker(uid, t, lambda s: "giá" in s[3].lower() and "?" in s[3] or any(b.startswith("cfm:save:") for b in s[4]))
    finish(uid, "S1_forward3", t, mark)
    REC[(uid, "S1_forward3")]["asked_price"] = bool(mark and not any(b.startswith("cfm:save:") for b in mark[4]))
    await asyncio.sleep(gap())
    # S2: tra loi gia (neu bot hoi gia), cho the cfm roi bam Luu
    t = now(); REC[(uid, "S2_price")] = {"t_in": t}
    await put(uid, text="10 triệu")
    mark = await wait_marker(uid, t, lambda s: any(b.startswith("cfm:save:") for b in s[4]))
    finish(uid, "S2_price", t, mark)
    if mark:
        save = next(b for b in mark[4] if b.startswith("cfm:save:"))
        await asyncio.sleep(0.5)
        await put_cb(uid, save)
        await asyncio.sleep(1.5)
    await asyncio.sleep(gap())
    # S3: Quan ly can -> danh sach
    t = now(); REC[(uid, "S3_list")] = {"t_in": t}
    await put_cb(uid, "menu:listings")
    m1 = await wait_marker(uid, t, lambda s: any(b.startswith("menu:list:") for b in s[4]))
    mark = None
    if m1:
        await asyncio.sleep(0.4); t2 = now()
        await put_cb(uid, next(b for b in m1[4] if b.startswith("menu:list:")))
        mark = await wait_marker(uid, t2, lambda s: s[3] and s[3] != m1[3] or s[0] > t2 + 0.0)
    finish(uid, "S3_list", t, mark)
    await asyncio.sleep(gap())
    # S4 gui khach (S2CFAST luong 5 cham): start -> chon 2 can -> done -> sent. Khong con buoc chon ngon ngu.
    cid = seed["client"]
    t = now(); REC[(uid, "S4_sendclient")] = rec = {"t_in": t, "pauses": [], "taps": [], "uid": uid}

    async def nap(secs):
        t0_ = time.monotonic(); await asyncio.sleep(secs); rec["pauses"].append(time.monotonic() - t0_)

    async def tap(action, data):
        t_tap = now(); i = await put_cb(uid, data)
        rec["taps"].append((t_tap, action, i))

    await tap("start", f"send2client:start:{cid}")
    m1 = await wait_marker(uid, t, lambda s: any(b.startswith("send2client:toggle:") for b in s[4]))
    mark = None
    if m1:
        await nap(0.4)
        for tb in [b for b in m1[4] if b.startswith("send2client:toggle:")][:2]:
            await tap("toggle", tb); await nap(0.4)
        t3 = now(); await tap("done", "send2client:done")
        m2 = await wait_marker(uid, t3, lambda s: any(b.startswith("send2client:sent") or
                                                      (b.startswith("send2client:lang:") and b != "send2client:lang:pick")
                                                      for b in s[4]))
        if m2 and not any(b.startswith("send2client:sent") for b in m2[4]):
            LANG_PICKER_SEEN[0] += 1; m2 = None
        if m2:
            await nap(0.4); t4 = now(); await tap("sent", "send2client:sent")
            mark = await wait_marker(uid, t4, lambda s: True)
    finish(uid, "S4_sendclient", t, mark)

async def start_app():
    await app.initialize()
    orig = app.process_update
    async def pu(update):
        try: return await orig(update)
        finally: T_END[update.update_id] = now()
    app.process_update = pu
    await app.start()

sys.path.insert(0, str(Path(__file__).resolve().parent))
from concur_taps import pct, pair_taps, tap_summary, net_chain   # S2CFAST: pure per-tap statistics

WD = {"samples": collections.Counter(), "stall_s": 0.0, "stop": False}
def wd_start(loop):
    tid = threading.get_ident(); st = {"posted": None}
    def beat(): st["posted"] = None
    def run():
        while not WD["stop"]:
            time.sleep(0.05); n_ = time.monotonic()
            if st["posted"] is None:
                st["posted"] = n_
                try: loop.call_soon_threadsafe(beat)
                except Exception: pass
            elif n_ - st["posted"] > 0.2:
                fr = sys._current_frames().get(tid)
                if fr is None: continue
                deep = None; f = fr
                while f is not None:
                    fn = f.f_code.co_filename
                    if fn.startswith(TREE) and "site-packages" not in fn and "concur_load" not in fn:
                        deep = f"{os.path.relpath(fn, TREE)}:{f.f_code.co_name}"; break
                    f = f.f_back
                WD["samples"][deep or "(thu vien/ngoai repo) " + os.path.basename(fr.f_code.co_filename) + ":" + fr.f_code.co_name] += 0.05
                WD["stall_s"] += 0.05
    threading.Thread(target=run, daemon=True).start()

async def run_load():
    uids = [20000 + i for i in range(args.n)]
    seeds = {u: seed_broker(u) for u in uids}
    DB_STATS["commit_ms"].clear(); DB_STATS["locked"] = 0
    await start_app()
    if args.prof: wd_start(asyncio.get_running_loop())
    lag, stop = [], asyncio.Event()
    async def loop_lag():
        while not stop.is_set():
            t = time.perf_counter(); await asyncio.sleep(0.05)
            lag.append((time.perf_counter() - t - 0.05) * 1000)
    tl = asyncio.create_task(loop_lag())
    t0 = now()
    await asyncio.gather(*[person(u, seeds[u]) for u in uids])
    for _ in range(300):
        if app.update_queue.qsize() == 0 and len(T_END) >= NIN[0]: break
        await asyncio.sleep(0.1)
    t1 = now(); stop.set(); await tl
    WD["stop"] = True
    await app.stop(); await app.shutdown()
    return uids, t0, t1, lag

def ordering_violations(uids):
    """Tin cua moi nguoi: buoc sau khong duoc co tin truoc t_in cua buoc do ma thuoc buoc truoc tre qua (kiem message_id tang)."""
    bad = 0
    for u in uids:
        ids = [s[5] for s in BY_UID[u] if s[1] == "sendMessage"]
        if ids != sorted(ids): bad += 1
        # buoc phai bat dau dung thu tu
        tin = [REC[(u, s)]["t_in"] for s in STEPS if (u, s) in REC]
        if tin != sorted(tin): bad += 1
    return bad

def _attrib(uids):
    """Moi tin (tru tin dinh ky) thuoc dung 1 buoc cua nguoi do; tong phai bang so tin gui."""
    tot = 0; pre = 0
    for u in uids:
        ts = [REC[(u, st)]["t_in"] for st in STEPS]
        for s in BY_UID[u]:
            if _noise(s): continue
            tot += 1; pre += s[0] < ts[0]
    return {"attributed": tot, "before_S1": pre, "non_noise_sent": sum(1 for s in SENT if not _noise(s))}

def summarise(uids, t0, t1, lag):
    out = {"n": args.n, "rep": args.rep, "busy": args.busy or "may ranh", "cpu10s_before": args.cpu_load,
           "api_delay": args.api_delay, "ai_s": [args.ai_min, args.ai_max], "run_seconds": round(t1 - t0, 1)}
    steps = {}
    for s in STEPS:
        recs = [REC[(u, s)] for u in uids if (u, s) in REC]
        ack = [r["t_ack"] for r in recs if r.get("t_ack") is not None]
        done = [r["t_done"] for r in recs if r.get("t_done") is not None]
        steps[s] = {"n": len(recs), "ack_n": len(ack), "done_n": len(done), "lost": sum(1 for r in recs if not r.get("ok")),
                    "no_reply": sum(1 for r in recs if r.get("t_ack") is None),
                    "ack_p50": pct(ack, 50), "ack_p95": pct(ack, 95), "ack_max": pct(ack, 100),
                    "done_p50": pct(done, 50), "done_p95": pct(done, 95), "done_max": pct(done, 100)}
    out["steps"] = steps
    s4 = [REC[(u, "S4_sendclient")] for u in uids if (u, "S4_sendclient") in REC]
    lat_all, lat_by, ack_lat = [], collections.defaultdict(list), []
    for r in s4:
        taps = r.get("taps") or []
        if not taps: continue
        screens = [m[0] for m in mine_since(r["uid"], taps[0][0]) if m[1] in ("editMessageText", "sendMessage")]
        for (t_tap, action, i), lat in zip(taps, pair_taps([x[0] for x in taps], screens)):
            lat_all.append(lat); lat_by[action].append(lat)
            if str(i) in ANS: ack_lat.append(ANS[str(i)] - t_tap)
    out["s4_taps"] = tap_summary(lat_all, 2.0)
    out["s4_taps"]["by_action"] = {a_: tap_summary(lat_by[a_], 2.0) for a_ in ("start", "toggle", "done", "sent")}
    out["s4_taps"]["answer_p95_info"] = pct(ack_lat, 95)
    net = [net_chain(r.get("t_done"), r.get("pauses") or []) for r in s4]
    net = [x for x in net if x is not None]
    steps["S4_sendclient"].update(done_net_p50=pct(net, 50), done_net_p95=pct(net, 95), done_net_max=pct(net, 100),
                                  pause_sum_p50=pct([sum(r.get("pauses") or []) for r in s4], 50))
    out["lang_picker_seen"] = LANG_PICKER_SEEN[0]
    allack = [r["t_ack"] for r in REC.values() if r.get("t_ack") is not None]
    alldone = [r["t_done"] for r in REC.values() if r.get("t_done") is not None]
    out["all"] = {"steps_recorded": len(REC), "steps_expected": args.n * len(STEPS),
                  "ack_p50": pct(allack, 50), "ack_p95": pct(allack, 95), "done_p50": pct(alldone, 50), "done_p95": pct(alldone, 95),
                  "lost": sum(1 for r in REC.values() if not r.get("ok")),
                  "no_reply": sum(1 for r in REC.values() if r.get("t_ack") is None)}
    out["updates"] = {"in": NIN[0], "started": len(T_START), "done": len(T_END), "sent_msgs": len(SENT),
                      "api_calls": REQ.calls, "api_peak_inflight": REQ.peak}
    qwait = [T_START[i] - T_IN[i] for i in T_IN if i in T_START]
    dur = [(T_END[i] - T_START[i]) * 1000 for i in T_IN if i in T_START and i in T_END]
    out["queue_wait_s"] = {"p50": pct(qwait, 50), "p95": pct(qwait, 95), "max": pct(qwait, 100)}
    out["handler_ms"] = {"p50": pct(dur, 50), "p95": pct(dur, 95), "max": pct(dur, 100), "sum_s": round(sum(dur) / 1000, 1)}
    bk = collections.defaultdict(list)
    for i in T_IN:
        if i in T_START and i in T_END: bk[T_DESC[i]].append((T_END[i] - T_START[i]) * 1000)
    out["handler_ms_by_kind"] = {k: {"n": len(v), "p50": pct(v, 50), "p95": pct(v, 95), "max": pct(v, 100)} for k, v in bk.items()}
    out["loop_lag_ms"] = {"p95": pct(lag, 95), "p99": pct(lag, 99), "max": pct(lag, 100)}
    cm = DB_STATS["commit_ms"]
    locked_log = sum(1 for l in LOGREC if "database is locked" in l[2].lower())
    out["sqlite"] = {"commits": len(cm), "commit_sum_s": round(sum(cm) / 1000, 1), "commit_ms_p50": pct(cm, 50), "commit_ms_p95": pct(cm, 95), "commit_ms_max": pct(cm, 100),
                     "locked": DB_STATS["locked"] + locked_log, "op_errors": sorted(set(DB_STATS["op_errors"]))[:3]}
    errs = [l for l in LOGREC if l[0] in ("ERROR", "CRITICAL") or l[3]]
    out["log_errors"] = len(errs); out["log_error_sample"] = [e[2][:160] for e in errs[:3]]
    out["ordering_violations"] = ordering_violations(uids)
    out["net_blocked_attempts"] = len(NET_ATTEMPTS)
    out["ai_calls"] = len(AI_CALLS)
    cur = _real_connect(DBP)
    out["db_listings"] = cur.execute("SELECT COUNT(*) FROM tg_listings").fetchone()[0]
    out["db_listings_expected_min"] = args.n * 5   # 4 seed + 1 forward da luu
    out["sent_msgs_by_step"] = _attrib(uids); out["digest_noise_msgs"] = sum(1 for s in SENT if _noise(s))
    cur.close()
    out["stall_top"] = [(k, round(v, 2)) for k, v in WD["samples"].most_common(8)]
    out["stall_s"] = round(WD["stall_s"], 2)
    verdict = (out["all"]["ack_p95"] is not None and out["all"]["ack_p95"] <= 5 and out["all"]["done_p95"] is not None
               and out["all"]["done_p95"] <= 10 and out["all"]["lost"] == 0 and out["sqlite"]["locked"] == 0
               and out["ordering_violations"] == 0)
    out["PASS"] = bool(verdict)
    out["PASS_TAP"] = bool(out["s4_taps"]["PASS"] and out["lang_picker_seen"] == 0)
    return out

if __name__ == "__main__":
    uids, t0, t1, lag = asyncio.run(run_load())
    res = summarise(uids, t0, t1, lag)
    if args.trace:
        u = uids[0]
        for s in BY_UID[u]:
            print(round(s[0], 2), s[1], repr(s[3][:90]), s[4][:6])
    outp = args.out or str(WORK / f"out_{args.n}_{args.rep}.json")
    Path(outp).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1)[:6000])
