"""BRIDGELOAD: do bot chiu N moi gioi dung cau Zalo / WhatsApp cung luc (duong production, bien gia).

Cung khung voi concur_load.py (CONC100): bot.main() nguyen van, chi gia
  - tang mang Telegram = FakeReq tre co dinh (--api-delay 0.15 s); sendPhoto/sendMediaGroup tra anh co file_id
    (bot dang lai ban goc vao chat moi gioi roi doc nhu tin forward: intake/feat_bridge.py);
  - AI stub ngu --ai-min..--ai-max, tra None (parser du phong); getFile/tai anh = anh 96x96 + 0.15 s; R2 tat;
  - socket that bi chan va dem.
Bien cau gia (khong goi mang, khong chay node/zca, khong WA Cloud API):
  - vao: bridge_save.forward_to_bot / bridge_save.answer_to_bot  (dung ham cau that goi);
      Zalo forward = moi bai mot luong (cau that: moi bai mot tien trinh save_cli.py forward);
      Zalo tra loi + quet relay = MOT luong noi tiep (cau that: mot tien trinh save_cli.py worker);
      WA forward/tra loi = luong song song (cau that: luong HTTP webhook).
  - ra: moi kenh mot vong lap 1 s: db.bridge.pending_relays -> "gui" (tre --api-delay) -> mark_relay_sent
      (giong whatsapp_bridge/bridge.py _tick_once va zalo_bridge core.tick).
  - Bo qua cua so gom bai cua cau (batch.js / batch.py): T do tu luc cau giao bai cho bot.
DB rieng C:\\tmp\\bridgeload\\*.db. Khong cham Telegram/Zalo/WA that.

Kich ban moi nguoi (bat dau ngau nhien trong --window/2 giay dau):
  B1 Zalo: 3 anh + bai thieu gia                  -> dich: hoi gia / the cfm ve Zalo
  B3 WA:   2 anh + bai thieu gia (0-1 s sau B1)  -> dich: hoi gia / the cfm ve WhatsApp
  B4 TG:   album 3 anh forward thieu gia (0-1 s sau B3) -> dich: hoi gia / the cfm tren Telegram
  roi ba kenh chay song song:
  B2 Zalo tra loi "10 trieu"  -> the cfm (nut Luu) ve Zalo; tra so cua nut Luu -> "Da luu" ve Zalo
  B3b WA tra loi "12 trieu"   -> nhu tren ve WA;  B4b TG go "11 trieu" -> the cfm; bam Luu -> "Da luu"
Moi bai co dien tich rieng theo kenh (Zalo 1xx m2, WA 3xx, TG 5xx) de nhan ra:
  - the ve sai kenh: dong relay kenh X mang dien tich cua bai kenh Y;
  - tra loi an nham: cuoi luot, can da luu co dien tich kenh X phai co gia cua kenh X.

NGUONG DAT TRUOC KHI CHAY (27/11, giong CONC100): moi muc n, DAT khi
  T_ack p95 <= 5 s, T_done p95 <= 10 s (moi buoc, do o bien cau: luc cau gia "gui" xong),
  mat buoc 0, database locked 0, sai thu tu 0, the ve sai kenh 0, tra loi an nham 0.

Dung:  python scripts/dev/bridge_load.py --n 1 --trace   (xem duong di)
       python scripts/dev/bridge_load.py --all           (10/50/100 x 2, kiem CPU 10 s truoc moi luot)
"""
import os as _lo, sys as _ls
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..")))
import argparse, asyncio, collections, concurrent.futures, json, logging, os, random, re, socket, sqlite3, subprocess, sys, threading, time, urllib.request
from pathlib import Path

TREE = str(Path(__file__).resolve().parents[2])
WORK = Path(r"C:\tmp\bridgeload")
ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=1)
ap.add_argument("--rep", type=int, default=1)
ap.add_argument("--seed", type=int, default=200)
ap.add_argument("--window", type=float, default=60.0)
ap.add_argument("--api-delay", type=float, default=0.15)
ap.add_argument("--ai-min", type=float, default=1.0)
ap.add_argument("--ai-max", type=float, default=2.0)
ap.add_argument("--net-delay", type=float, default=0.15)
ap.add_argument("--poll", type=float, default=1.0, help="chu ky quet relay cua cau gia")
ap.add_argument("--timeout", type=float, default=150.0, help="cho toi da moi buoc")
ap.add_argument("--trace", action="store_true")
ap.add_argument("--prof", action="store_true")
ap.add_argument("--busy", default="")
ap.add_argument("--cpu-load", default="")
ap.add_argument("--label", default="", help="nhan nhanh/commit ghi vao JSON")
ap.add_argument("--out", default="")
ap.add_argument("--all", action="store_true")
ap.add_argument("--levels", default="10,50,100")
ap.add_argument("--mode", default="tron", choices=["tron", "motkenh", "don10"],
                help="tron: moi nguoi 3 bai Zalo+WA+TG cung luc; motkenh: moi nguoi 1 kenh (2/5 Zalo, 2/5 WA, 1/5 TG); "
                     "don10: moi nguoi chuyen DON 10 bai mot luc (--don-ch)")
ap.add_argument("--no-chatpace", action="store_true", help="tat gioi han theo chat de do truoc/sau")
ap.add_argument("--no-lanefair", action="store_true", help="tat nhuong lan LANEFAIR de do phan dong gop")
ap.add_argument("--don-ch", default="tg", choices=["tg", "zalo", "whatsapp"], help="don10: kenh chuyen 10 bai")
ap.add_argument("--tg-chat-burst", type=int, default=5,
                help="Telegram gia: moi chat rieng cho don N tin tao moi roi nap 1 tin/giay, vuot thi 429 "
                     "(gia dinh: tai lieu chi noi ~1 tin/giay, cho don ngan); 0 = tat")
args = ap.parse_args()

if args.all:
    import psutil
    WORK.mkdir(exist_ok=True)
    rows = []
    for n in [int(x) for x in args.levels.split(",")]:
        for rep in (1, 2):
            load = psutil.cpu_percent(interval=10)
            busy = "may ban" if load > 30 else ""
            tag = f"_{args.mode}" + (f"_{args.don_ch}" if args.mode == "don10" else "") + (f"_{args.label}" if args.label else "")
            out = WORK / f"out{tag}_{n}_{rep}.json"
            cmd = [sys.executable, __file__, "--n", str(n), "--rep", str(rep), "--out", str(out), "--don-ch", args.don_ch, *(["--no-chatpace"] if args.no_chatpace else []), *(["--no-lanefair"] if args.no_lanefair else []),
                   "--busy", busy, "--cpu-load", str(load), "--prof", "--label", args.label, "--mode", args.mode]
            print("RUN", cmd[2:], "cpu10s=", load, busy, flush=True)
            subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL)
            try:
                rows.append(json.loads(out.read_text(encoding="utf-8")))
            except Exception as exc:
                print("khong doc duoc", out, exc)
    print("\n n rep cpu   ack50/95   done50/95  mat locked thu_tu sai_kenh an_nham 429 PASS")
    for r in rows:
        a = r["all"]
        print(f"{r['n']:>3} {r['rep']} {r['cpu10s_before']:>5} {a['ack_p50']}/{a['ack_p95']}  {a['done_p50']}/{a['done_p95']}  "
              f"{a['lost']} {r['sqlite']['locked']} {r['ordering_violations']} {r['wrong_channel']['rows']} {r['cross_eaten']['bad']} "
              f"{r.get('tg_429', {}).get('n')} {r['PASS']}")
    sys.exit(0)

random.seed(args.seed * 1000 + args.n * 10 + args.rep)
WORK.mkdir(exist_ok=True)
DBP = str(WORK / f"bl_{args.mode}_{args.n}_{args.rep}.db")
for suf in ("", "-journal", "-wal", "-shm"):
    try:
        os.remove(DBP + suf)
    except OSError:
        pass
if os.path.basename(DBP).lower() == "broker_bot.db" or not DBP.lower().startswith("c:\\tmp\\"):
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
    raise OSError("network blocked by bridge_load")
socket.create_connection = _blocked
urllib.request.urlopen = _blocked

DB_STATS = {"commit_ms": [], "locked": 0, "op_errors": []}
_real_connect = sqlite3.connect
import weakref
LIVE_CONNS = weakref.WeakSet()
TX_SEEN = {}          # id(conn) -> [first_seen, thread_id, stack luc thay lan dau, conn_ref]
LONG_TX = []          # giao dich ghi giu > 0,5 s: (giay, cho bat dau)
TX_TOTAL = [0, 0.0]   # tu kiem: so giao dich bo quet thay, giu lau nhat (s)
LOCK_EVENTS = []      # moi lan "database is locked": nan nhan + nguoi dang giu


def _stack_of(tid, limit=7):
    fr = sys._current_frames().get(tid)
    out = []
    while fr is not None and len(out) < limit:
        fn = fr.f_code.co_filename
        if fn.startswith(TREE) and "bridge_load" not in fn and "site-packages" not in fn:
            out.append(f"{os.path.relpath(fn, TREE)}:{fr.f_code.co_name}:{fr.f_lineno}")
        fr = fr.f_back
    return out


def _tx_watch():
    """Quet 20 lan/giay: ket noi nao dang mo giao dich ghi, tu luc nao, o dau."""
    while True:
        t = time.monotonic()
        live = set()
        for c in list(LIVE_CONNS):
            try:
                busy = c.in_transaction
            except Exception:
                continue
            k = id(c); live.add(k) if busy else None
            if busy and k not in TX_SEEN:
                tid = getattr(c, "_last_tid", None)
                TX_SEEN[k] = [t, tid, _stack_of(tid) if tid else [], weakref.ref(c)]
        for k in [k for k in TX_SEEN if k not in live]:
            t0, tid, st, _ = TX_SEEN.pop(k)
            TX_TOTAL[0] += 1; TX_TOTAL[1] = max(TX_TOTAL[1], t - t0)
            if t - t0 > 0.5:
                LONG_TX.append((round(t - t0, 2), " < ".join(st[:4]) or "?"))
        time.sleep(0.05)


def _on_locked(victim_t0):
    t = time.monotonic()
    holders = []
    for k, (t0, tid, st, ref) in list(TX_SEEN.items()):
        c = ref()
        holders.append({"age_s": round(t - t0, 2), "began": " < ".join(st[:4]) or "?",
                        "now": " < ".join(_stack_of(tid)[:4]) if tid else "?",
                        "thread": threading.current_thread().name if tid == threading.get_ident() else
                        next((th.name for th in threading.enumerate() if th.ident == tid), str(tid))})
    LOCK_EVENTS.append({"waited_s": round(t - victim_t0, 2), "victim": " < ".join(_stack_of(threading.get_ident())[:4]),
                        "victim_thread": threading.current_thread().name, "holders": holders})


class TimedConn(sqlite3.Connection):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        LIVE_CONNS.add(self)
        self._last_tid = threading.get_ident()

    def commit(self):
        t = time.perf_counter()
        self._last_tid = threading.get_ident(); t0 = time.monotonic()
        try:
            return super().commit()
        except sqlite3.OperationalError as e:
            DB_STATS["op_errors"].append(str(e)); DB_STATS["locked"] += "locked" in str(e)
            if "locked" in str(e): _on_locked(t0)
            raise
        finally:
            DB_STATS["commit_ms"].append((time.perf_counter() - t) * 1000)
    def execute(self, *a, **k):
        self._last_tid = threading.get_ident(); t0 = time.monotonic()
        try:
            return super().execute(*a, **k)
        except sqlite3.OperationalError as e:
            DB_STATS["op_errors"].append(str(e)); DB_STATS["locked"] += "locked" in str(e)
            if "locked" in str(e): _on_locked(t0)
            raise
def _tc(path, *a, **k):
    k.setdefault("factory", TimedConn)
    return _real_connect(path, *a, **k)
sqlite3.connect = _tc
threading.Thread(target=_tx_watch, daemon=True, name="tx_watch").start()

LOGREC = []
class H(logging.Handler):
    def emit(self, r):
        msg = r.getMessage()
        if r.levelno >= logging.WARNING or "bridge outbox" in msg:
            tb = ""
            if r.exc_info:
                import traceback
                tb = "".join(traceback.format_exception(*r.exc_info))[-2500:]
            LOGREC.append((r.levelname, r.name, msg[:300], bool(r.exc_info), tb))
logging.getLogger().addHandler(H()); logging.getLogger().setLevel(logging.INFO)

from telegram import Update
from telegram.ext import Application
from telegram.request import BaseRequest
from core import config
import db
import bot
import bridge_save
from db import bridge as bridge_db, zalo as zalo_db, whatsapp as wa_db
from ai import listing_ai
from media import photos

assert os.path.abspath(config.DB_PATH) == os.path.abspath(DBP), (config.DB_PATH, DBP)

START = time.monotonic()
WALL0 = time.time()
def now(): return time.monotonic() - START
def wall_rel(ts): return float(ts) - WALL0 if ts is not None else None

# ---- tang mang Telegram gia
SENT = []                # (t, method, chat_id, text, [callback_data], message_id, reply_to)
BY_UID = collections.defaultdict(list)
LAST_MSG = {}
MID_REC = {}            # tg message id -> rec
MID_DRAFT = {}          # tg message id -> draft id (tu nut cfm:/editval:)
POST_MID = {}           # tg message id cua ban goc bai -> kenh ("zalo"/"whatsapp"/"tg")
NEXT_POST = {}          # chat -> kenh cua album sap dang (sau dong "📥 Tin chuyển từ ...")
_DRAFT_RE = re.compile(r"(?:cfm:[a-z_]+|editval):(tg:[0-9a-f]{6,})")
def draft_id_of(data):
    m_ = _DRAFT_RE.match(str(data or "")); return m_.group(1) if m_ else None
_mid = [1000]
def _next_mid():
    _mid[0] += 1; return _mid[0]

def _photo(mid):
    return [{"file_id": f"BR{mid}", "file_unique_id": f"BRU{mid}", "width": 90, "height": 90}]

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
        if args.tg_chat_burst > 0 and m in _trl.MESSAGE_ENDPOINTS:
            try: _c = int(p.get("chat_id", 0))
            except Exception: _c = 0
            if _c > 0:
                _t = time.monotonic()
                _l0, _t0 = CHAT_LVL.get(_c, (0.0, _t))
                lvl = max(0.0, _l0 - (_t - _t0))
                if lvl + 1 > args.tg_chat_burst:
                    CHAT_LVL[_c] = (lvl, _t); TG429[m] += 1; TG429_CHATS.add(_c); self.cur -= 1
                    return 429, json.dumps({"ok": False, "error_code": 429, "description": "Too Many Requests: retry after 1",
                                            "parameters": {"retry_after": 1}}).encode()
                CHAT_LVL[_c] = (lvl + 1, _t)
        try:
            await asyncio.sleep(self.delay if m != "getUpdates" else 0.5)
        finally:
            self.cur -= 1
        if m == "getMe":
            res = {"id": 1, "is_bot": True, "first_name": "Linh", "username": "linh_bot"}
        elif m in ("sendMessage", "editMessageText", "sendPhoto", "editMessageReplyMarkup", "copyMessage",
                   "sendDocument", "editMessageCaption"):
            cid = p.get("chat_id", 0)
            try: cid = int(cid)
            except Exception: pass
            mid = int(p.get("message_id") or 0) or _next_mid()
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
            rp = p.get("reply_parameters")
            if isinstance(rp, str):
                try: rp = json.loads(rp)
                except Exception: rp = None
            reply = p.get("reply_to_message_id") or (rp or {}).get("message_id")
            rec = (now(), m, cid, text, btns, mid, reply)
            SENT.append(rec); BY_UID[cid].append(rec); MID_REC[mid] = rec
            for lbl, ch in (("Zalo", "zalo"), ("WhatsApp", "whatsapp")):
                if text.startswith(f"📥 Tin chuyển từ {lbl}"):
                    NEXT_POST[cid] = ch
            for d in btns:
                did = draft_id_of(d)
                if did: MID_DRAFT[mid] = did
            LAST_MSG[cid] = {"message_id": mid, "date": int(time.time()), "chat": {"id": cid, "type": "private"},
                             "from": {"id": 1, "is_bot": True, "first_name": "Linh"}, "text": text}
            res = dict(LAST_MSG[cid])
            if m == "sendPhoto":
                res.pop("text", None); res["photo"] = _photo(mid)
                if text: res["caption"] = text
        elif m == "sendMediaGroup":
            cid = int(p.get("chat_id", 0))
            media = p.get("media")
            if isinstance(media, str):
                try: media = json.loads(media)
                except Exception: media = []
            k = max(1, len(media or []))
            res = []
            first = None
            for j in range(k):
                mid = _next_mid(); first = first or mid
                res.append({"message_id": mid, "date": int(time.time()), "chat": {"id": cid, "type": "private"},
                            "media_group_id": f"mg{first}", "photo": _photo(mid)})
            rec = (now(), m, cid, "", [], first, None)
            SENT.append(rec); BY_UID[cid].append(rec)
            ch = NEXT_POST.pop(cid, None)
            cap0 = ((media or [{}])[0] or {}).get("caption") or "" if isinstance((media or [{}])[0], dict) else ""
            for lbl, ch_ in (("Zalo", "zalo"), ("WhatsApp", "whatsapp")):
                if cap0.startswith(f"📥 Tin chuyển từ {lbl}"):   # BRIDGELANE b: tieu de trong chu thich album
                    ch = ch_
            for r_ in res:
                if ch: POST_MID[r_["message_id"]] = ch
        elif m == "getFile":
            res = {"file_id": p.get("file_id", "x"), "file_unique_id": "u", "file_size": 10, "file_path": "p/x.jpg"}
        elif m == "getChat":
            res = {"id": int(p.get("chat_id", 0)), "type": "private"}
        else:
            res = True
        return 200, json.dumps({"ok": True, "result": res}).encode()

AI_CALLS = []
CHAT_LVL = {}                      # Telegram gia: chat -> (muc xo, luc) cho luat 429 theo chat
TG429 = collections.Counter(); TG429_CHATS = set()
# cho trong bo gioi han 30 loi goi/giay cua bot (tgkit.tg_rate_limit), theo endpoint
LIMWAIT = collections.defaultdict(list)
CALLS_BY_CHAT = collections.defaultdict(collections.Counter)   # chat -> endpoint -> so loi goi
CALL_TIMES = []                                                 # thoi diem moi loi goi qua bo gioi han
CHAT_LOG = collections.defaultdict(list)                        # chat -> [(t, endpoint)]
UID_CH = {}                                                     # motkenh: uid -> kenh
from tgkit import tg_rate_limit as _trl
_orig_pr = _trl.IntakeRateLimiter.process_request
async def _tap_pr(self, callback, args, kwargs, endpoint, data, rate_limit_args):
    t_in = time.monotonic(); first = []
    try:
        _cid = int((data or {}).get("chat_id") or 0)
        CALLS_BY_CHAT[_cid][endpoint] += 1; CHAT_LOG[_cid].append((now(), endpoint))
    except Exception: pass
    low = bool(getattr(_trl, "is_low_priority", lambda: False)())
    async def cb(*a, **k):
        if not first: first.append(time.monotonic()); CALL_TIMES.append(now())
        return await callback(*a, **k)
    try:
        return await _orig_pr(self, cb, args, kwargs, endpoint, data, rate_limit_args)
    finally:
        if first:
            LIMWAIT[endpoint].append(first[0] - t_in)
            LIMWAIT["_low" if low else "_high"].append(first[0] - t_in)
_trl.IntakeRateLimiter.process_request = _tap_pr
if args.no_lanefair:    # do phan dong gop cua LANEFAIR: lan khong nhuong giua chung
    from broker_clients import feat_match as _fm_nolf
    _fm_nolf._others_waiting = lambda key: False
if args.no_chatpace:    # do "truoc": tat gioi han theo chat (CHATPACE) de so
    _trl.IntakeRateLimiter._chat_bucket = lambda self, endpoint, data: None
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

T_IN, T_START, T_END, T_DESC = {}, {}, {}, {}
_orig_seen = bot.record_last_seen
async def _seen(update, ctx):
    T_START[update.update_id] = now()
    return await _orig_seen(update, ctx)
bot.record_last_seen = _seen

bot.main()
app = APP[0]
assert type(app.update_processor).__name__ == "PerUserUpdateProcessor", type(app.update_processor)
from intake.bridge_relay import RelayRequest
assert isinstance(app.bot._request[1], RelayRequest), "relay chua boc tang mang"

# ---- bien cau gia
EDGE = {"zalo_fwd": concurrent.futures.ThreadPoolExecutor(32, "zfwd"),
        "zalo_worker": concurrent.futures.ThreadPoolExecutor(1, "zworker"),
        "wa": concurrent.futures.ThreadPoolExecutor(16, "wa")}
DELIV = collections.defaultdict(list)     # (uid, channel) -> [(t_sent, text, options, tg_mid, row_id, t_created, ext)]
DELIV_ALL = []
EDGE_CALLS = collections.Counter()
EDGE_ERR = []
STOP = threading.Event()

def _edge_tick(channel):
    worker = EDGE["zalo_worker"] if channel == "zalo" else None
    def one_pass():
        rows = bridge_db.pending_relays(channel)
        out = []
        for row in rows:
            rcpt = bridge_db.recipient_for(channel, row["broker_id"])
            if not rcpt:
                continue
            time.sleep(args.api_delay)          # zca / Graph API gia
            ext = f"{channel[0]}x{row['id']}"
            bridge_db.mark_relay_sent(row["id"], ext_msg_id=ext)
            out.append((now(), row, ext))
        return out
    while not STOP.is_set():
        time.sleep(args.poll)
        try:
            got = worker.submit(one_pass).result() if worker else one_pass()
        except Exception as exc:
            EDGE_ERR.append(f"tick {channel}: {exc}"[:200]); continue
        for t, row, ext in got:
            opts = json.loads(row.get("options_json") or "[]")
            rec = (t, row.get("text") or "", opts, row.get("tg_message_id"), row["id"], wall_rel(row.get("created_at")), ext)
            DELIV[(int(row["broker_id"]), channel)].append(rec); DELIV_ALL.append((channel, int(row["broker_id"]), rec))

async def edge_call(pool, fn, *a, **k):
    EDGE_CALLS[fn.__name__] += 1
    loop = asyncio.get_running_loop()
    try:
        return await loop.run_in_executor(EDGE[pool], lambda: fn(*a, **k))
    except Exception as exc:
        EDGE_ERR.append(f"{fn.__name__}: {exc}"[:200]); return None

# ---- Telegram vao
UPD = [0]
NIN = [0]
def user(uid): return {"id": uid, "is_bot": False, "first_name": f"Sim{uid}", "language_code": "vi"}
def chat(uid): return {"id": uid, "type": "private"}
FWD = {"type": "channel", "chat": {"id": -1001234, "type": "channel", "title": "Kenh Cho Thue"}, "message_id": 7, "date": 1700000000}
TG_POST_MIDS = collections.defaultdict(set)

async def put(uid, **msg):
    UPD[0] += 1; i = UPD[0]; NIN[0] += 1
    m = {"message_id": 100000 + i, "date": int(time.time()), "chat": chat(uid), "from": user(uid)}
    m.update(msg)
    u = Update.de_json({"update_id": i, "message": m}, app.bot)
    T_IN[i] = now(); T_DESC[i] = ("photo" if "photo" in msg else "text")
    await app.update_queue.put(u)
    return 100000 + i

async def put_cb(uid, data):
    UPD[0] += 1; i = UPD[0]; NIN[0] += 1
    mm = dict(LAST_MSG.get(uid) or {"message_id": 1, "date": int(time.time()), "chat": chat(uid), "text": "x"})
    u = Update.de_json({"update_id": i, "callback_query": {"id": str(i), "from": user(uid),
                        "chat_instance": "ci", "message": mm, "data": data}}, app.bot)
    T_IN[i] = now(); T_DESC[i] = "cb:" + data.split(":")[0]
    await app.update_queue.put(u)
    return i

# ---- du lieu: moi kenh mot quan + so phong ngu rieng, hien ca trong the lan cau hoi ("Căn 1PN · Thanh Khê")
POST = {"zalo": ("căn hộ", 1, "Thanh Khê"), "whatsapp": ("nhà nguyên căn", 2, "Liên Chiểu"),
        "tg": ("căn hộ dịch vụ", 3, "Cẩm Lệ")}
AREA_BASE = {"zalo": 100, "whatsapp": 300, "tg": 500}
PRICE = {"zalo": 10, "whatsapp": 12, "tg": 11}
def post_text(ch, uid):
    i = uid - 20000; kind, pn, district = POST[ch]
    return (f"Cho thuê {kind} {pn} phòng ngủ 1 WC tại {district}, {AREA_BASE[ch] + i % 100}m2, full nội thất. "
            f"Trống ngay. Cọc 1 tháng. Thuê tối thiểu 6 tháng. Liên hệ 09{AREA_BASE[ch] // 100}7{i:05d}.")

DRAFT_CH = {}
def draft_channel(did):
    if did not in DRAFT_CH:
        con = _real_connect(DBP)
        try:
            r = con.execute("SELECT source_channel FROM tg_listings WHERE id=?", (did,)).fetchone()
        finally:
            con.close()
        if not r: return None
        DRAFT_CH[did] = {"telegram": "tg"}.get(r[0], r[0])
    return DRAFT_CH[did]

def owners(text, buttons=(), reply=None, mid=None):
    """Bai (kenh) ma mot tin cua bot noi toi: quan trong chu, nut cua nhap, tin goc no tra loi."""
    out = {ch for ch, (_, _, dist) in POST.items() if dist in (text or "")}
    for d in buttons:
        did = draft_id_of(d)
        if did and draft_channel(did): out.add(draft_channel(did))
    for m_ in (reply, mid):
        if m_ is None: continue
        if m_ in POST_MID: out.add(POST_MID[m_])
        if m_ in MID_DRAFT and draft_channel(MID_DRAFT[m_]): out.add(draft_channel(MID_DRAFT[m_]))
    if reply is not None and not out and reply in MID_REC:
        r = MID_REC[reply]; out |= owners(r[3], r[4], None, None)
    return out

def owners_tg(s): return owners(s[3], s[4], s[6], None)
def owners_row(d):
    rec = MID_REC.get(d[3])
    out = owners(d[1], [o.get("data") for o in d[2]])
    if rec: out |= owners(rec[3], rec[4], rec[6], rec[5])
    return out

def seed_broker(uid):
    from scripts.e2e.seed_data import load_seed
    os.environ["E2E_FAMILY"] = "E"
    load_seed(db, broker_id=uid, tier="free", listing_count=4)
    zalo_db.init_zalo_tables(); wa_db.init_whatsapp_tables()
    r1 = zalo_db.redeem_pairing_code(zalo_db.create_pairing_code(uid), f"zl{uid}", "Sim")
    r2 = wa_db.redeem_wa_pairing_code(wa_db.create_wa_pairing_code(uid), f"8490{uid:07d}", "Sim")
    assert r1.get("ok") and r2.get("ok"), (r1, r2)
    if args.mode == "don10":
        # 4 can mau vua tao tinh vao han muc 10 tin/gio cua goi Free; doi lui 2 gio de 10 bai don la 10 bai trong gio
        con = _real_connect(DBP)
        con.execute("UPDATE tg_listings SET created_at = created_at - 7200 WHERE broker_id=?", (uid,))
        con.commit(); con.close()

# ---- do
KEYS = {"zalo": ("B1_zalo_post", "B2a_zalo_save", "B2b_zalo_price"),
        "whatsapp": ("B3_wa_post", "B3a_wa_save", "B3b_wa_price"),
        "tg": ("B4_tg_post", "B4a_tg_save", "B4b_tg_price")}
STEPS = [k for ch in ("zalo", "whatsapp", "tg") for k in KEYS[ch]]
REC = {}
ANSWER_RES = collections.Counter()
PRICE_SENT = set()

def _has_save(btns): return any(str(b or "").startswith("cfm:save:") for b in btns)
def _is_price_q(text): t = (text or "").lower(); return "giá" in t and "?" in t

async def wait_for(getter, pred, timeout):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        for s in getter():
            if pred(s): return s
        await asyncio.sleep(0.05)
    return None

def close_step(key, t_in, first, mark, extra=None):
    r = REC[key]
    r["t_ack"] = (first - t_in) if first is not None else None
    r["t_done"] = (mark[0] - t_in) if mark else None
    r["ok"] = mark is not None
    if extra: r.update(extra)

class View:
    """Tin ma moi gioi thay tren mot kenh: Telegram (tin bot) hoac cau (dong relay da gui)."""
    def __init__(self, uid, ch):
        self.uid, self.ch = uid, ch
    def since(self, t):
        if self.ch == "tg":
            return [(s[0], s[3], s[4], s) for s in BY_UID[self.uid] if s[0] >= t and s[1] != "sendMediaGroup"]
        return [(d[0], d[1], [o.get("data") for o in d[2]], d) for d in DELIV[(self.uid, self.ch)] if d[0] >= t]
    def own(self, item):
        return self.ch in (owners_tg(item[3]) if self.ch == "tg" else owners_row(item[3]))

async def chain(uid, ch, t_post):
    post_k, save_k, price_k = KEYS[ch]
    v = View(uid, ch)
    timeout = args.timeout
    first = await wait_for(lambda: v.since(t_post), v.own, timeout)
    card = await wait_for(lambda: v.since(t_post), lambda it: v.own(it) and _has_save(it[2]), timeout)
    close_step((uid, post_k), t_post, first[0] if first else None, first,
               {"card_s": (card[0] - t_post) if card else None})
    if not card: return
    await asyncio.sleep(random.uniform(1.0, 3.0))
    # Luu tren the (con thieu gia) -> bot hoi gia
    t = now(); REC[(uid, save_k)] = {"t_in": t}
    save = next(b for b in card[2] if str(b).startswith("cfm:save:"))
    if ch == "tg":
        await put_cb(uid, save)
    else:
        n = next(o["n"] for o in card[3][2] if o.get("data") == save)
        res = await edge_call("zalo_worker" if ch == "zalo" else "wa", bridge_save.answer_to_bot, uid, str(n), ch)
        ANSWER_RES[f"{ch}:save:{(res or {}).get('kind') or (res or {}).get('error')}"] += 1
    q = await wait_for(lambda: v.since(t), lambda it: v.own(it) and (_is_price_q(it[1]) or "Đã lưu" in it[1]), timeout)
    f = next((it for it in v.since(t) if v.own(it)), None)
    close_step((uid, save_k), t, f[0] if f else None, q)
    if not q or not _is_price_q(q[1]): return
    await asyncio.sleep(random.uniform(1.0, 3.0))
    # Tra gia -> tin tiep theo cua bai nay mang gia moi (vd "Căn 1PN · Thanh Khê 10tr: ...") hoac "Đã lưu"
    t = now(); REC[(uid, price_k)] = {"t_in": t}; PRICE_SENT.add((uid, ch))
    if ch == "tg":
        await put(uid, text=f"{PRICE[ch]} triệu")
    else:
        res = await edge_call("zalo_worker" if ch == "zalo" else "wa", bridge_save.answer_to_bot, uid, f"{PRICE[ch]} triệu", ch)
        ANSWER_RES[f"{ch}:price:{(res or {}).get('kind') or (res or {}).get('error')}"] += 1
    tag = f"{PRICE[ch]}tr"
    done = await wait_for(lambda: v.since(t), lambda it: v.own(it) and (tag in it[1] or "Đã lưu" in it[1]), timeout)
    f = next((it for it in v.since(t) if v.own(it)), None)
    close_step((uid, price_k), t, f[0] if f else None, done)

async def person_one(uid):
    ch = ("zalo", "zalo", "whatsapp", "whatsapp", "tg")[(uid - 20000) % 5]
    UID_CH[uid] = ch
    await asyncio.sleep(random.uniform(0, args.window * 0.5))
    t = now(); REC[(uid, KEYS[ch][0])] = {"t_in": t}
    if ch == "tg":
        cap = post_text("tg", uid)
        for j in range(3):
            mid = await put(uid, photo=[{"file_id": f"PH{uid}x{j}", "file_unique_id": f"PH{uid}x{j}", "width": 90, "height": 90}],
                            media_group_id=f"MG{uid}", forward_origin=FWD, **({"caption": cap} if j == 0 else {}))
            POST_MID[mid] = "tg"
            await asyncio.sleep(0.1)
    else:
        res = await edge_call("zalo_fwd" if ch == "zalo" else "wa", bridge_save.forward_to_bot, uid, post_text(ch, uid),
                              [_jpeg(f"{ch[0]}{uid}{j}") for j in range(3)], ch, src_ref=f"{ch[0]}src{uid}")
        ANSWER_RES[f"{ch}:forward:{'ok' if (res or {}).get('ok') else (res or {}).get('error')}"] += 1
    await chain(uid, ch, t)

DON = {}    # uid -> {"t0", "cards": [(draft_id, s)]}
async def person_don10(uid):
    """Moi gioi chuyen don 10 bai khac nhau trong ~1 giay; do 429, so the, thu tu."""
    ch = args.don_ch
    await asyncio.sleep(random.uniform(0, args.window * 0.5))
    t0 = now(); DON[uid] = {"t0": t0}
    def txt(k):
        i = uid - 20000; kind, pn, district = POST[ch]
        return (f"Cho thuê {kind} {pn} phòng ngủ 1 WC tại {district}, {40 + k * 7}m2, full nội thất, căn số {k + 1}. "
                f"Trống ngay. Cọc 1 tháng. Liên hệ 09{k}8{i:05d}.")
    futs = []
    for k in range(10):
        if ch == "tg":
            for j in range(2):
                mid = await put(uid, photo=[{"file_id": f"D{uid}x{k}x{j}", "file_unique_id": f"D{uid}x{k}x{j}", "width": 90, "height": 90}],
                                media_group_id=f"DG{uid}x{k}", forward_origin=dict(FWD, message_id=100 + k),
                                **({"caption": txt(k)} if j == 0 else {}))
                POST_MID[mid] = "tg"
            await asyncio.sleep(0.05)
        else:
            futs.append(asyncio.ensure_future(edge_call("zalo_fwd" if ch == "zalo" else "wa", bridge_save.forward_to_bot, uid,
                                                        txt(k), [_jpeg(f"d{ch[0]}{uid}{k}{j}") for j in range(2)], ch,
                                                        src_ref=f"d{ch[0]}src{uid}x{k}")))
            await asyncio.sleep(0.1)
    for f in futs:
        res = await f
        ANSWER_RES[f"{ch}:forward:{'ok' if (res or {}).get('ok') else (res or {}).get('error')}"] += 1
    v = View(uid, ch); seen = {}
    end = time.monotonic() + args.timeout
    replied = lambda: sum(1 for it in v.since(t0) if v.own(it) and ("lưu nháp tin này" in (it[1] or "") or _has_save(it[2])))
    while time.monotonic() < end and not (seen and replied() >= 10):   # 10 bai, moi bai mot tin tra loi
        for it in v.since(t0):
            for d in it[2]:
                did = draft_id_of(d) if str(d or "").startswith("cfm:save:") else None
                if did and did not in seen: seen[did] = it[0] - t0
        await asyncio.sleep(0.1)
    DON[uid]["cards"] = sorted(seen.items(), key=lambda x: x[1])
    DON[uid]["all_replied_s"] = now() - t0
    # Bot hien tung the mot (xac nhan the truoc roi moi hien the sau), nen do "du 10 bai" bang nhap trong DB
    # va moi bai co mot tin tra loi (the, hoac "da luu nhap ... hien tiep")
    end = time.monotonic() + args.timeout
    while time.monotonic() < end:
        con = _real_connect(DBP)
        try:
            n = con.execute("SELECT COUNT(*) FROM tg_listings WHERE broker_id=? AND raw_text LIKE 'Cho thuê%căn số%'",
                            (uid,)).fetchone()[0]
        finally:
            con.close()
        if n >= 10: break
        await asyncio.sleep(0.2)
    DON[uid]["drafts"] = n; DON[uid]["drafts_s"] = now() - t0
    DON[uid]["queued_replies"] = sum(1 for it in v.since(t0) if "lưu nháp tin này" in (it[1] or ""))
    DON[uid]["blocked"] = sum(1 for it in v.since(t0) if "trong giờ này" in (it[1] or "") or "tạm khóa" in (it[1] or ""))
    DON[uid]["blocked_text"] = [it[1][:120] for it in v.since(t0) if "trong giờ này" in (it[1] or "") or "tạm khóa" in (it[1] or "")][:2]

async def person(uid):
    if args.mode == "don10":
        return await person_don10(uid)
    if args.mode == "motkenh":
        return await person_one(uid)
    await asyncio.sleep(random.uniform(0, args.window * 0.5))
    tz = now(); REC[(uid, KEYS["zalo"][0])] = {"t_in": tz}
    zf = asyncio.ensure_future(edge_call("zalo_fwd", bridge_save.forward_to_bot, uid, post_text("zalo", uid),
                                         [_jpeg(f"z{uid}{j}") for j in range(3)], "zalo", src_ref=f"zsrc{uid}"))
    await asyncio.sleep(random.uniform(0, 1))
    tw = now(); REC[(uid, KEYS["whatsapp"][0])] = {"t_in": tw}
    wf = asyncio.ensure_future(edge_call("wa", bridge_save.forward_to_bot, uid, post_text("whatsapp", uid),
                                         [_jpeg(f"w{uid}{j}") for j in range(2)], "whatsapp", src_ref=f"wsrc{uid}"))
    await asyncio.sleep(random.uniform(0, 1))
    tt = now(); REC[(uid, KEYS["tg"][0])] = {"t_in": tt}
    cap = post_text("tg", uid)
    for j in range(3):
        mid = await put(uid, photo=[{"file_id": f"PH{uid}x{j}", "file_unique_id": f"PH{uid}x{j}", "width": 90, "height": 90}],
                        media_group_id=f"MG{uid}", forward_origin=FWD, **({"caption": cap} if j == 0 else {}))
        POST_MID[mid] = "tg"
        await asyncio.sleep(0.1)
    for fut, ch in ((zf, "zalo"), (wf, "whatsapp")):
        res = await fut
        ANSWER_RES[f"{ch}:forward:{'ok' if (res or {}).get('ok') else (res or {}).get('error')}"] += 1
    await asyncio.gather(chain(uid, "zalo", tz), chain(uid, "whatsapp", tw), chain(uid, "tg", tt))


async def start_app():
    await app.initialize()
    orig = app.process_update
    async def pu(update):
        try: return await orig(update)
        finally: T_END[update.update_id] = now()
    app.process_update = pu
    await app.start()

sys.path.insert(0, str(Path(__file__).resolve().parent))
from concur_taps import pct

WD = {"samples": collections.Counter(), "chains": collections.Counter(), "stall_s": 0.0, "stop": False}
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
                deep = None; f = fr; chain = []
                while f is not None:
                    fn = f.f_code.co_filename
                    if fn.startswith(TREE) and "site-packages" not in fn:
                        tag = f"{os.path.basename(fn)}:{f.f_code.co_name}:{f.f_lineno}"
                        if "bridge_load" not in fn and deep is None:
                            deep = f"{os.path.relpath(fn, TREE)}:{f.f_code.co_name}"
                        if len(chain) < 8: chain.append(tag)
                    f = f.f_back
                if chain: WD["chains"][" < ".join(chain)] += 0.05
                WD["samples"][deep or "(thu vien) " + os.path.basename(fr.f_code.co_filename) + ":" + fr.f_code.co_name] += 0.05
                WD["stall_s"] += 0.05
    threading.Thread(target=run, daemon=True).start()

OUTBOX_LAT = []
async def run_load():
    uids = [20000 + i for i in range(args.n)]
    for u in uids: seed_broker(u)
    DB_STATS["commit_ms"].clear(); DB_STATS["locked"] = 0
    await start_app()
    ticks = [threading.Thread(target=_edge_tick, args=(ch,), daemon=True) for ch in ("zalo", "whatsapp")]
    for t in ticks: t.start()
    if args.prof: wd_start(asyncio.get_running_loop())
    lag, stop = [], asyncio.Event()
    async def loop_lag():
        while not stop.is_set():
            t = time.perf_counter(); await asyncio.sleep(0.05)
            lag.append((time.perf_counter() - t - 0.05) * 1000)
    tl = asyncio.create_task(loop_lag())
    t0 = now()
    await asyncio.gather(*[person(u) for u in uids])
    for _ in range(300):
        if app.update_queue.qsize() == 0 and len(T_END) >= NIN[0]: break
        await asyncio.sleep(0.1)
    await asyncio.sleep(args.poll * 2 + 0.5)    # het mot vong quet relay
    t1 = now(); stop.set(); await tl
    STOP.set(); WD["stop"] = True
    await app.stop(); await app.shutdown()
    for t in ticks: t.join(timeout=5)
    return uids, t0, t1, lag

def ordering_violations(uids):
    bad = 0
    for u in uids:
        ids = [s[5] for s in BY_UID[u] if s[1] in ("sendMessage", "sendPhoto", "sendMediaGroup")]
        bad += ids != sorted(ids)
        for ch in ("zalo", "whatsapp"):
            rid = [d[4] for d in DELIV[(u, ch)]]
            bad += rid != sorted(rid)
    return bad

def wrong_channel():
    """Dong relay da gui ve kenh X nhung noi ve bai cua kenh khac (Y != X); dem ca dong khong ro chu."""
    rows, unknown = [], 0
    for ch, uid, d in DELIV_ALL:
        own = owners_row(d)
        if not own:
            unknown += 1; continue
        if ch not in own:
            rows.append({"channel": ch, "uid": uid, "owners": sorted(own), "text": d[1][:90]})
    kinds = collections.Counter(f"{'+'.join(r['owners'])}->{r['channel']}" for r in rows)
    return {"rows": len(rows), "by_route": dict(kinds), "unknown_owner_rows": unknown, "sample": rows[:4]}

def cross_eaten(uids):
    """Gia trong DB cua tung bai phai dung gia tra loi tren CHINH kenh cua bai do."""
    con = _real_connect(DBP)
    got = {"checked": 0, "bad": 0, "not_applied": 0, "by_route": collections.Counter(), "sample": []}
    for u in uids:
        for lid, src, parsed in con.execute("SELECT id, source_channel, parsed FROM tg_listings WHERE broker_id=? AND raw_text LIKE 'Cho thuê%'", (u,)):
            ch = {"telegram": "tg"}.get(src, src)
            p = (json.loads(parsed or "{}") or {}).get("price_vnd")
            want = PRICE[ch] * 1e6 if (u, ch) in PRICE_SENT else None
            got["checked"] += 1
            if p is None:
                got["not_applied"] += want is not None; continue
            if want is None or abs(float(p) - want) > 1:
                got["bad"] += 1
                src_ch = next((c for c, v in PRICE.items() if abs(float(p) - v * 1e6) < 1), "?")
                got["by_route"][f"{src_ch}->{ch}"] += 1
                if len(got["sample"]) < 4: got["sample"].append({"uid": u, "draft_of": ch, "price": p})
    con.close()
    got["by_route"] = dict(got["by_route"])
    return got

def outbox_wait():
    """Cho trong outbox (sent_at = luc lay ra - created_at), theo loai dong cau."""
    con = _real_connect(DBP)
    try:
        rows = con.execute("SELECT ntype, sent_at - created_at FROM outbox_notifications"
                           " WHERE ntype LIKE 'bridge%' AND sent_at IS NOT NULL").fetchall()
        unsent = con.execute("SELECT COUNT(*) FROM outbox_notifications WHERE ntype LIKE 'bridge%'"
                             " AND sent_at IS NULL").fetchone()[0]
    finally:
        con.close()
    out = {"unsent": unsent}
    for nt in ("bridge_forward", "bridge_answer", None):
        w = [x for t, x in rows if nt is None or t == nt]
        out[nt or "all"] = {"n": len(w), "p50": pct(w, 50), "p95": pct(w, 95), "max": pct(w, 100)}
    return out

def summarise(uids, t0, t1, lag):
    out = {"n": args.n, "rep": args.rep, "mode": args.mode, "label": args.label, "busy": args.busy or "may ranh", "cpu10s_before": args.cpu_load,
           "api_delay": args.api_delay, "ai_s": [args.ai_min, args.ai_max], "poll_s": args.poll, "run_seconds": round(t1 - t0, 1)}
    steps = {}
    for s in STEPS:
        recs = [REC[(u, s)] for u in uids if (u, s) in REC]
        ack = [r["t_ack"] for r in recs if r.get("t_ack") is not None]
        done = [r["t_done"] for r in recs if r.get("t_done") is not None]
        steps[s] = {"n": len(recs), "lost": sum(1 for r in recs if not r.get("ok")),
                    "ack_p50": pct(ack, 50), "ack_p95": pct(ack, 95),
                    "done_p50": pct(done, 50), "done_p95": pct(done, 95), "done_max": pct(done, 100)}
    out["steps"] = steps
    lagc = [d[0] - d[5] for _, _, d in DELIV_ALL if d[5] is not None]
    out["relay_row_to_edge_s"] = {"p50": pct(lagc, 50), "p95": pct(lagc, 95), "max": pct(lagc, 100)}
    for ch in ("zalo", "whatsapp", "tg"):
        cs = [REC[(u, KEYS[ch][0])].get("card_s") for u in uids if (u, KEYS[ch][0]) in REC]
        steps[KEYS[ch][0]].update(card_n=sum(x is not None for x in cs), card_p50=pct([x for x in cs if x is not None], 50),
                                  card_p95=pct([x for x in cs if x is not None], 95))
    allack = [r["t_ack"] for r in REC.values() if r.get("t_ack") is not None]
    alldone = [r["t_done"] for r in REC.values() if r.get("t_done") is not None]
    out["all"] = {"steps_recorded": len(REC), "steps_expected": args.n * (3 if args.mode == "motkenh" else len(STEPS)),
                  "ack_p50": pct(allack, 50), "ack_p95": pct(allack, 95), "done_p50": pct(alldone, 50), "done_p95": pct(alldone, 95),
                  "lost": sum(1 for r in REC.values() if not r.get("ok"))}
    per = collections.defaultdict(collections.Counter); cnt = collections.Counter()
    for uid, ch in UID_CH.items():
        cnt[ch] += 1; per[ch].update(CALLS_BY_CHAT.get(uid, {}))
    out["calls_per_broker_by_channel"] = {ch: {k: round(v / cnt[ch], 2) for k, v in sorted(c.items())} | {"_tong": round(sum(c.values()) / cnt[ch], 2)}
                                          for ch, c in per.items()}
    # so loi goi Telegram cua chinh chat do trong khoang [bat dau buoc, xong buoc], theo buoc
    stepc = collections.defaultdict(list)
    for (uid, k), r in REC.items():
        if r.get("t_done") is None: continue
        lo, hi = r["t_in"], r["t_in"] + r["t_done"]
        stepc[k].append(collections.Counter(e for t, e in CHAT_LOG.get(uid, []) if lo <= t <= hi))
    out["calls_per_step"] = {k: {e: round(sum(c[e] for c in v) / len(v), 2) for e in sorted(set().union(*v))}
                             | {"_tong": round(sum(sum(c.values()) for c in v) / len(v), 2)}
                             for k, v in sorted(stepc.items()) if v}
    if CALL_TIMES:
        sec = collections.Counter(int(t) for t in CALL_TIMES)
        out["call_rate_per_s"] = {"max": max(sec.values()), "giay_>=28": sum(1 for v in sec.values() if v >= 28),
                                  "khoang_s": round(max(CALL_TIMES) - min(CALL_TIMES), 1), "tong": len(CALL_TIMES)}
    out["answers"] = dict(ANSWER_RES); out["edge_calls"] = dict(EDGE_CALLS); out["edge_errors"] = EDGE_ERR[:5]
    out["relay_delivered"] = len(DELIV_ALL)
    out["updates"] = {"in": NIN[0], "started": len(T_START), "done": len(T_END), "sent_msgs": len(SENT),
                      "api_calls": REQ.calls, "api_peak_inflight": REQ.peak}
    qwait = [T_START[i] - T_IN[i] for i in T_IN if i in T_START]
    out["queue_wait_s_tg"] = {"p50": pct(qwait, 50), "p95": pct(qwait, 95), "max": pct(qwait, 100)}
    bo = [l[2] for l in LOGREC if "bridge outbox" in l[2] and "chạy" in l[2]]
    out["bridge_outbox_slow_rows"] = len(bo)
    out["bridge_outbox_ms"] = sorted(int(re.search(r"(\d+) ms", x).group(1)) for x in bo if re.search(r"(\d+) ms", x))[-5:]
    out["loop_lag_ms"] = {"p95": pct(lag, 95), "p99": pct(lag, 99), "max": pct(lag, 100)}
    cm = DB_STATS["commit_ms"]
    locked_log = sum(1 for l in LOGREC if "database is locked" in l[2].lower())
    lt = collections.Counter(w for _, w in LONG_TX)
    out["long_tx"] = {"seen_total": TX_TOTAL[0], "seen_max_s": round(TX_TOTAL[1], 2), "n": len(LONG_TX), "max_s": max((d for d, _ in LONG_TX), default=None),
                      "top": [(w, n, max(d for d, ww in LONG_TX if ww == w)) for w, n in lt.most_common(6)]}
    out["lock_events"] = LOCK_EVENTS[:8]
    out["sqlite"] = {"commits": len(cm), "commit_sum_s": round(sum(cm) / 1000, 1), "commit_ms_p95": pct(cm, 95),
                     "locked": DB_STATS["locked"] + locked_log, "op_errors": sorted(set(DB_STATS["op_errors"]))[:3]}
    errs = [l for l in LOGREC if l[0] in ("ERROR", "CRITICAL") or l[3]]
    out["log_errors"] = len(errs); out["log_error_sample"] = [e[2][:160] for e in errs[:3]]
    out["ordering_violations"] = ordering_violations(uids)
    out["wrong_channel"] = wrong_channel()
    out["cross_eaten"] = cross_eaten(uids)
    out["net_blocked_attempts"] = len(NET_ATTEMPTS)
    out["ai_calls"] = len(AI_CALLS)
    out["stall_top"] = [(k, round(v, 2)) for k, v in WD["samples"].most_common(8)]
    out["stall_s"] = round(WD["stall_s"], 2)
    out["stall_chains"] = [(k, round(v, 2)) for k, v in WD["chains"].most_common(6)]
    out["log_tracebacks"] = sorted({l[4] for l in LOGREC if len(l) > 4 and l[4]})[:4]
    out["outbox_wait_s"] = outbox_wait()
    allw = LIMWAIT["_low"] + LIMWAIT["_high"]
    out["limiter_wait_s"] = {"all": {"n": len(allw), "p50": pct(allw, 50), "p95": pct(allw, 95), "max": pct(allw, 100)},
                             **{k: {"n": len(v), "p95": pct(v, 95)} for k, v in LIMWAIT.items() if len(v) >= 20}}
    out["tg_429"] = {"n": sum(TG429.values()), "by_endpoint": dict(TG429), "chats": len(TG429_CHATS),
                     "rule": f"burst {args.tg_chat_burst}, 1/s" if args.tg_chat_burst else "tat"}
    out["chat_paced"] = getattr(getattr(app.bot, "rate_limiter", None), "chat_paced", None)
    if args.mode == "don10":
        out["don10"] = {"channel": args.don_ch, "brokers": len(DON),
                        "cards_per_broker": sorted(collections.Counter(len(d.get("cards") or []) for d in DON.values()).items()),
                        "first_card_s_max": pct([c[0][1] for d in DON.values() if (c := d.get("cards"))], 100),
                        "drafts_per_broker": sorted(collections.Counter(d.get("drafts") for d in DON.values()).items()),
                        "all_drafts_s_p50": pct([d["drafts_s"] for d in DON.values()], 50),
                        "all_drafts_s_max": pct([d["drafts_s"] for d in DON.values()], 100),
                        "all_replied_s_p50": pct([d["all_replied_s"] for d in DON.values()], 50),
                        "all_replied_s_max": pct([d["all_replied_s"] for d in DON.values()], 100),
                        "queued_replies": sum(d.get("queued_replies", 0) for d in DON.values()),
                        "blocked_replies": sum(d.get("blocked", 0) for d in DON.values()),
                        "blocked_sample": [t for d in DON.values() for t in d.get("blocked_text", [])][:2]}
        # Thoi gian cua tung moi gioi: bai dau duoc lay khoi outbox luc nao, bao nhieu tin Telegram truoc the dau
        con = _real_connect(DBP)
        try:
            picked = {}
            for pl, sent in con.execute("SELECT payload, sent_at FROM outbox_notifications WHERE ntype='bridge_forward'"
                                        " AND sent_at IS NOT NULL"):
                try: b = int((json.loads(pl or "{}") or {}).get("broker_id") or 0)
                except Exception: b = 0
                if b: picked.setdefault(b, []).append(wall_rel(sent))
        finally:
            con.close()
        per = []
        for u, d in sorted(DON.items(), key=lambda x: x[1]["t0"]):
            c = d.get("cards") or []
            fc = (d["t0"] + c[0][1]) if c else None
            tg = [s_ for s_ in BY_UID[u] if s_[0] >= d["t0"]]
            fc_tg = next((s_[0] for s_ in tg if _has_save(s_[4])), None)
            pk = sorted(picked.get(u, []))
            per.append({"uid": u, "t0": round(d["t0"], 1),
                        "lane_first_pick_s": round(pk[0] - d["t0"], 1) if pk else None,
                        "lane_last_pick_s": round(pk[-1] - d["t0"], 1) if pk else None,
                        "card_tg_s": round(fc_tg - d["t0"], 1) if fc_tg else None,
                        "card_bridge_s": round(c[0][1], 1) if c else None,
                        "tg_msgs_before_card": sum(1 for s_ in tg if fc_tg and s_[0] < fc_tg),
                        "tg_kinds_before_card": dict(collections.Counter(
                            ("album" if s_[1] == "sendMediaGroup" else (s_[3] or "")[:18]) for s_ in tg if fc_tg and s_[0] < fc_tg))})
        out["don10"]["per_broker"] = per
        # tin Telegram cua moi bai (album, "Da nhan anh", the/"da luu nhap", cau goi y...): Khanh duyet <= 3
        mpp = [sum(1 for s_ in BY_UID[u] if s_[0] >= d["t0"]) / 10 for u, d in DON.items()]
        out["don10"]["tg_msgs_per_post"] = {"avg": round(sum(mpp) / len(mpp), 2), "max": max(mpp)}
        out["don10"]["tg_kinds_all"] = dict(collections.Counter(
            ("album" if s_[1] == "sendMediaGroup" else (s_[3] or "")[:22]) for u, d in DON.items()
            for s_ in BY_UID[u] if s_[0] >= d["t0"]).most_common(12))
        out["PASS"] = bool(out["tg_429"]["n"] == 0 and all(d.get("drafts") == 10 and d.get("cards") for d in DON.values())
                           and max(mpp) <= 3
                           and out["ordering_violations"] == 0 and out["sqlite"]["locked"] == 0 and out["log_errors"] == 0)
        return out
    a = out["all"]
    out["PASS"] = bool(a["ack_p95"] is not None and a["ack_p95"] <= 5 and a["done_p95"] is not None and a["done_p95"] <= 10
                       and a["lost"] == 0 and out["sqlite"]["locked"] == 0 and out["ordering_violations"] == 0
                       and out["wrong_channel"]["rows"] == 0 and out["cross_eaten"]["bad"] == 0)
    return out

if __name__ == "__main__":
    uids, t0, t1, lag = asyncio.run(run_load())
    res = summarise(uids, t0, t1, lag)
    if args.trace:
        u = uids[0]
        ev = [(s[0], "TG", s[1], s[3][:110].replace("\n", " | "), s[4][:4], s[6]) for s in BY_UID[u]]
        ev += [(d[0], ch.upper(), f"row{d[4]} tg{d[3]}", d[1][:110].replace("\n", " | "),
                [o.get("data") for o in d[2]][:4], None) for (uu, ch), lst in DELIV.items() if uu == u for d in lst]
        for e in sorted(ev, key=lambda x: x[0]):
            print(round(e[0], 2), *e[1:])
        for k in sorted((k for k in REC if k[0] == u), key=lambda k: STEPS.index(k[1])):
            print(k[1], {x: (round(y, 2) if isinstance(y, float) else y) for x, y in REC[k].items()})
    outp = args.out or str(WORK / f"out_{args.n}_{args.rep}.json")
    Path(outp).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1)[:5000])
