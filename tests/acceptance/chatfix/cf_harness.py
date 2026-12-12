"""CHATFIX harness (rule R21: Codex must not edit this file).

Runs real bot<->broker conversations through the e2e fake Telegram layer
(scripts/e2e/fake_telegram.py BotLayer via runner.Simulation, temp DB under the
e2e run dir) in ONE child process, the same way .coord/chatshots/rec.py
recorded the evidence c01..c13. The child never touches broker_bot.db
(runner.safety_check refuses it).

Each scenario returns:
  events: [{"d": "me"|"bot", "kind", "text", "rows": [[label]], "data": [[callback_data]]}]
  state:  facts read from the temp DB after the conversation
  error:  traceback text when the scenario itself could not be built
A scenario that cannot be built raises RuntimeError in the test (an ERROR,
not a FAILED), so a red test is always an AssertionError about behaviour.
"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.environ.get("CF_ROOT") or os.getcwd())
_TMP = tempfile.mkdtemp(prefix="chatfix_")

DRIVER = r'''
import json, os, sys, traceback
ROOT = sys.argv[1]; NAMES = json.loads(sys.argv[2])
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ["LISTING_AI"] = "0"
os.environ["E2E_FAMILY"] = "Q"
from scripts.e2e import runner
runner.safety_check()
runner.load_corpus = lambda *a, **k: {}

FULLPOST = ("Cho thuê căn hộ 2PN view biển Sơn Trà, 65m2, full nội thất, 2 WC, cho nuôi thú cưng, "
            "trống ngay, cọc 1 tháng, thuê tối thiểu 6 tháng. Giá 12tr/tháng. LH 0901234567")
NOPRICE = "Cho thuê căn hộ 2PN Sơn Trà, 65m2, full nội thất, 2 WC, trống ngay. LH 0901234567"
NODISTRICT = ("Cho thuê căn hộ 2PN, 65m2, full nội thất, 2 WC, cho nuôi thú cưng, trống ngay, "
              "cọc 1 tháng, thuê tối thiểu 6 tháng. Giá 12tr/tháng. LH 0901234567")
CHAT = "Hôm nay trời đẹp quá, đi cà phê không?"
SALE = "Bán nhà mặt tiền đường Nguyễn Văn Linh 5 tầng, giá 18 tỷ, sổ hồng chính chủ. LH 0905555666"
JOB = "Tuyển nhân viên sale bất động sản lương 15tr + hoa hồng. Gửi CV qua zalo 0905555666"
JOB2 = "Công ty BĐS cần tuyển gấp 5 chuyên viên tư vấn, thu nhập 20-30 triệu/tháng, nộp hồ sơ qua email hr@abc.vn"
SAVE = "✅ Đúng rồi, lưu tin"


def kb(markup):
    rows, data = [], []
    for row in getattr(markup, "inline_keyboard", None) or []:
        rows.append([b.text for b in row])
        data.append([getattr(b, "callback_data", None) or "" for b in row])
    return rows, data


class Rec:
    def __init__(self, uid=880500, tier="free"):
        self.sim = runner.Simulation()
        self.bot = self.sim.bot
        self.uid = uid
        self.events = []
        self.cur = 0
        self.closers = []
        import db
        if tier is not None:
            db.get_or_create_broker(uid, f"sim-{uid}", "Sim Môi giới")
            db.update_broker(uid, tier=tier, pronoun="anh")
            db.set_broker_phone(uid, "0900000001")
        self.cm = self.bot.session(); self.cm.__enter__()

    def close(self):
        for c in reversed(self.closers):
            try: c()
            except Exception: pass
        try: self.cm.__exit__(None, None, None)
        except Exception: pass

    def _collect(self):
        for m in self.bot.outbox[self.cur:]:
            k = m.get("kind")
            rows, data = kb(m.get("markup"))
            self.events.append({"d": "bot", "kind": "alert" if k == "alert" else ("edit" if k == "edit" else "msg"),
                                "text": m.get("text", "") or "", "rows": rows, "data": data})
        self.cur = len(self.bot.outbox)

    def _in(self, kind, text, fwd=None):
        self._collect()
        ev = {"d": "me", "kind": kind, "text": text}
        if fwd: ev["fwd"] = fwd
        self.events.append(ev)

    def say(self, text):
        self._in("text", text); self.bot.text(self.uid, text); self._collect()
    def fwd(self, text, title="Kênh Cho Thuê Đà Nẵng", mid=7):
        from scripts.e2e.fake_telegram import origin_channel
        self._in("text", text, title); self.bot.fwd_text(self.uid, text, origin_channel(title, mid)); self._collect()
    def photo(self, fid="p1"):
        self._in("photo", ""); self.bot.photo(self.uid, fid); self._collect()
    def fwdphoto(self, caption, fid="p1", title="Kênh Cho Thuê Đà Nẵng", mid=7):
        from scripts.e2e.fake_telegram import origin_channel
        self._in("photo", caption, title)
        self.bot.fwd_photo(self.uid, fid, caption=caption, origin=origin_channel(title, mid))
        self.bot.advance(0.3); self._collect()
    def tap(self, label):
        self._in("tap", label); self.bot.tap_label(self.uid, label, start=0); self._collect()
    def tap_like(self, sub):
        for item in reversed(self.bot.outbox):
            for row in getattr(item.get("markup"), "inline_keyboard", None) or []:
                hits = [b for b in row if sub in b.text]
                if hits:
                    return self.tap(hits[0].text)
        raise RuntimeError("không có nút chứa %r" % sub)
    def tap_data(self, data):
        self._in("tap", data); self.bot.tap(self.uid, data); self._collect()
    def flush(self):
        self.bot.flush_buffers(self.uid); self._collect()
        if any("Đủ rồi, xử lý đi" in b for e in self.events[-3:] for r in e.get("rows", []) for b in r):
            self.tap("✅ Đủ rồi, xử lý đi")
    def cmd(self, name):
        import bot as botmod
        from scripts.e2e.fake_telegram import MessageUpdate
        self._in("text", "/" + name)
        ctx = self.bot.ctx(self.uid); ctx.args = []
        fn = {"start": botmod.cmd_start, "menu": botmod.cmd_menu, "help": botmod.cmd_help}.get(name)
        if fn is None:
            from broker_clients import feat_clients; from broker_clients import feat_viewings; from account import feat_premium; from reminders import feat_notify
            fn = {"clients": feat_clients.cmd_clients, "viewings": feat_viewings.cmd_viewings,
                  "premium": feat_premium.cmd_premium, "thongbao": feat_notify.cmd_thongbao}[name]
        self.bot.run(fn(MessageUpdate(self.bot.message(self.uid, text="/" + name)), ctx)); self._collect()
    def mark(self):
        self._collect(); return len(self.events)


def _listings_sql(uid):
    import db
    out = []
    for l in db.list_broker_listings(uid, limit=200):
        if l.get("status") == "deleted":
            continue
        p = l.get("parsed") or {}
        ph = l.get("photo_file_ids") or []
        if isinstance(ph, str):
            try: ph = json.loads(ph)
            except Exception: ph = []
        out.append({"id": l["id"], "status": l.get("status"), "price_vnd": p.get("price_vnd"),
                    "district": p.get("district"), "photos": len(ph)})
    return out


S = {}
def sc(fn):
    S[fn.__name__] = fn; return fn

# ---- A: price -------------------------------------------------------------
@sc
def a1_negative():
    r = Rec(); r.fwdphoto(NOPRICE); m = r.mark(); r.say("-5 triệu")
    return r, {"mark": m, "listings": _listings_sql(r.uid)}
@sc
def a1_negative_word():
    r = Rec(); r.fwdphoto(NOPRICE); m = r.mark(); r.say("giá -5tr")
    return r, {"mark": m, "listings": _listings_sql(r.uid)}
@sc
def a1_positive():
    r = Rec(); r.fwdphoto(NOPRICE); m = r.mark(); r.say("13tr")
    return r, {"mark": m, "listings": _listings_sql(r.uid)}
@sc
def a1_shared_rule():
    # the shared reader the mini app uses (db.validate via update_listing_field)
    import db
    r = Rec(); r.fwdphoto(NOPRICE)
    lid = _listings_sql(r.uid)[0]["id"]
    out = {}
    for v in ("-5 triệu", "-5000000", "13tr"):
        try:
            db.update_listing_field(lid, "price_vnd", v, changed_by="broker"); out[v] = "ok"
        except db.FieldError as exc:
            out[v] = "FieldError:" + str(getattr(exc, "reason", ""))
    return r, {"shared": out}
@sc
def a2_noprice_summary():
    r = Rec(); r.fwdphoto(NOPRICE)
    return r, {"listings": _listings_sql(r.uid)}
@sc
def a2_withprice_summary():
    r = Rec(); r.fwdphoto(FULLPOST)
    return r, {}
@sc
def a2_noprice_save():
    r = Rec(); r.fwdphoto(NOPRICE); m = r.mark(); r.tap(SAVE)
    return r, {"mark": m, "listings": _listings_sql(r.uid)}
@sc
def a3_save_then_price():
    # PRICEMSG (Khanh 11/11): tap save, bot asks the price, broker types it; other fields still missing.
    # PRICEFIRST (Khanh 12/12) + DEFAULTS1 L1: after the price comes the one-time defaults question;
    # the broker taps «Không dùng mặc định» (mark2), then the missing-field message follows.
    r = Rec(); r.fwdphoto(NOPRICE); r.tap(SAVE); m = r.mark(); r.say("13tr")
    m2 = r.mark(); r.tap_like("Không dùng mặc định")
    return r, {"mark": m, "mark2": m2, "listings": _listings_sql(r.uid)}
@sc
def a3_only_price_missing():
    # price is the only missing required field: the answer saves the listing
    r = Rec(); r.fwdphoto(FULLPOST.replace(" Giá 12tr/tháng.", "")); r.tap(SAVE); m = r.mark(); r.say("13tr")
    return r, {"mark": m, "listings": _listings_sql(r.uid)}

# ---- B: extra messages ----------------------------------------------------
@sc
def b1_district():
    r = Rec(); r.fwdphoto(NODISTRICT); r.tap(SAVE); m = r.mark(); r.tap("Sơn Trà")
    return r, {"mark": m, "listings": _listings_sql(r.uid)}
@sc
def b2_dupupdate():
    r = Rec(); r.fwdphoto(FULLPOST, "first", mid=1); r.tap(SAVE)
    r.fwdphoto(FULLPOST, "second", mid=2); m = r.mark(); r.tap_like("Cập nhật tất cả")  # DUPUPDATE2 L3 label
    return r, {"mark": m, "listings": _listings_sql(r.uid)}
@sc
def b2_newpost_guard():
    r = Rec(); r.fwdphoto(FULLPOST)
    return r, {}

# ---- C: English words ------------------------------------------------------
@sc
def c_paste_then_photo():
    r = Rec(); r.say(FULLPOST); r.photo("p1"); r.flush()
    return r, {}
@sc
def c_fwd_text_then_photo():
    r = Rec(); r.fwd(FULLPOST); r.photo("late-1"); r.flush()
    return r, {}
@sc
def c_menus():
    r = Rec(uid=880001, tier=None)
    for c in ("menu", "clients", "viewings", "premium", "thongbao", "help"):
        r.cmd(c)
    r.say(CHAT)
    return r, {}

# ---- D ---------------------------------------------------------------------
# one fresh broker per message: three refusals in an hour turn into a spam
# strike message, which would hide the reply under test.
@sc
def d1_chat():
    r = Rec(); r.say(CHAT)
    from intake import parser as P
    verdicts = {k: list(P.intake_verdict(v)) for k, v in
                (("chat", CHAT), ("sale", SALE), ("job", JOB), ("job2", JOB2), ("full", FULLPOST))}
    return r, {"verdicts": verdicts}
@sc
def d1_chat_fwd():
    r = Rec(); r.fwd(CHAT)
    return r, {}
@sc
def d1_sale():
    r = Rec(); r.fwd(SALE)
    return r, {}
@sc
def d1_job():
    r = Rec(); r.fwd(JOB)
    return r, {}
@sc
def d1_job_typed():
    r = Rec(); r.say(JOB2)
    return r, {}
# ---- DUTDIEM (Khanh 11/11 "làm cho dứt điểm") ---------------------------------
def _spam_events(uid):
    import db
    with db.connect() as c:
        return [dict(x) for x in c.execute(
            "SELECT event_type FROM spam_events WHERE broker_id = ?", (uid,)).fetchall()]
@sc
def e1_job_typed_x3():
    r = Rec(uid=880771); m = r.mark()
    for _ in range(3): r.say(JOB2)
    return r, {"mark": m, "spam": _spam_events(r.uid)}
@sc
def e1_sale_typed_x3():
    r = Rec(uid=880772); m = r.mark()
    for _ in range(3): r.say(SALE)
    return r, {"mark": m, "spam": _spam_events(r.uid)}
@sc
def e2_rental_promo():
    r = Rec(); r.fwdphoto("Cho thuê căn studio full nội thất đường Võ Nguyên Giáp, Sơn Trà, 35m2. "
                          "Giá 7tr/tháng, khuyến mãi còn 5tr tháng đầu. LH 0901234567")
    return r, {}
@sc
def e2_rental_job_word():
    r = Rec(); r.fwdphoto("Cho thuê căn hộ 2PN Hải Châu 10tr/tháng, 70m2, full nội thất, gần trung tâm "
                          "giới thiệu việc làm, tiện đi lại. LH 0901234567")
    return r, {}
@sc
def d1_rental_guard():
    r = Rec(); r.fwdphoto("Cho thuê căn hộ 2PN Hải Châu 10tr/tháng, 70m2, full nội thất, gần khu công nghiệp, "
                          "phù hợp người đi làm văn phòng. LH 0901234567")
    return r, {}
@sc
def d2_pick():
    r = Rec(uid=880001, tier=None)
    from scripts.e2e.scenarios.r import Env
    e = Env(r.sim); e.__enter__(); r.closers.append(lambda: e.__exit__(None, None, None))
    d = r.sim.seed["district"]
    r.cmd("clients"); r.tap("Thêm thao tác"); r.tap("Thêm khách"); r.tap_data("clients:addmode:paste")
    r.say(f"Khách Lan, 2 phòng ngủ, {d}, ngân sách 13 triệu, dọn vào 01/12, liên hệ 0901234567")
    r.tap_data("clients:pasteok"); r.tap("➡️ Bỏ qua, tìm luôn")
    m1 = r.mark(); r.tap("1. Gửi cho khách")
    m2 = r.mark()
    # tick a second home on the same picker
    second = None
    for ev in reversed(r.events):
        if ev["d"] == "bot":
            for row in ev["rows"]:
                for lab in row:
                    if lab.startswith("⬜"):
                        second = lab; break
                if second: break
            break
    if second:
        r.tap(second)
    return r, {"m1": m1, "m2": m2, "second": second}


out = {}
for name in NAMES:
    r = None
    try:
        r, state = S[name]()
        r._collect()
        out[name] = {"events": r.events, "state": state, "error": ""}
    except Exception:
        out[name] = {"events": r.events if r else [], "state": {}, "error": traceback.format_exc(limit=6)}
    finally:
        if r: r.close()
print("RESULT=" + json.dumps(out, ensure_ascii=False, default=str))
'''

ALL = ["a1_negative", "a1_negative_word", "a1_positive", "a1_shared_rule",
       "a2_noprice_summary", "a2_withprice_summary", "a2_noprice_save", "a3_save_then_price", "a3_only_price_missing",
       "b1_district", "b2_dupupdate", "b2_newpost_guard",
       "c_paste_then_photo", "c_fwd_text_then_photo", "c_menus",
       "d1_chat", "d1_chat_fwd", "d1_sale", "d1_job", "d1_job_typed", "d1_rental_guard",
       "e1_job_typed_x3", "e1_sale_typed_x3", "e2_rental_promo", "e2_rental_job_word",
       "d2_pick"]

_cache = {}


def _run_all():
    if "all" not in _cache:
        path = os.path.join(_TMP, "driver.py")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(DRIVER)
        env = {k: v for k, v in os.environ.items() if k != "BOT_DB_PATH"}
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", LISTING_AI="0")
        p = subprocess.run([sys.executable, path, ROOT, json.dumps(ALL)], cwd=ROOT, env=env,
                           capture_output=True, text=True, encoding="utf-8", timeout=900)
        line = next((x for x in p.stdout.splitlines() if x.startswith("RESULT=")), None)
        if not line:
            raise RuntimeError("driver không chạy được: " + (p.stderr or p.stdout)[-2000:])
        _cache["all"] = json.loads(line[len("RESULT="):])
    return _cache["all"]


def scenario(name):
    res = _run_all()[name]
    if res["error"]:
        raise RuntimeError(f"không dựng được kịch bản {name}:\n{res['error']}")
    return res


def bot_after(res, mark=0):
    """Bot outputs (messages + edits, not toasts) after event index `mark`."""
    return [e for e in res["events"][mark:] if e["d"] == "bot" and e["kind"] != "alert"]


def all_bot(res):
    return bot_after(res, 0)


def buttons(evs):
    out = []
    for e in evs:
        for row_l, row_d in zip(e.get("rows") or [], e.get("data") or []):
            out += list(zip(row_l, row_d))
    return out
