"""Chu THAT cho landing v5 (STORYBOARD.md): MG gui 3 can cho Emma -> khach /s/ dat lich -> MG xac nhan -> nhac 30' -> hoi sau xem ->
khach chon -> da ki HD -> hoa hong. Chay qua ham/handler that tren bo demo (scripts/dev/seed_demo.py); khong sua ma san pham.
Ra: src/v5_real.json + src/s_page_en.html.  Chay: PYTHONIOENCODING=utf-8 python real_text_v5.py"""
import os, sys, json, tempfile, asyncio, copy, datetime as dt, concurrent.futures
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "webapp"), str(ROOT / "scripts" / "dev")]
import seed_demo
from core import config as _config
_config.WEBAPP_URL = "https://truenest.vn"
_config.WEBAPP_UI = "v3"
import db, api, share
from db import vntime
B = 900000101
res = seed_demo.seed(os.path.join(tempfile.mkdtemp(prefix="v5"), "demo.db"), quiet=True)
ids = res["ids"]
EMMA = ids["K01"]
db.update_broker(B, pronoun="anh")   # MG B xung anh (cai dat that cua broker)
out = {"notes": []}
note = out["notes"].append


def arun(coro):
    with concurrent.futures.ThreadPoolExecutor(1) as ex:
        return ex.submit(asyncio.run, coro).result()


def rows_of(markup):
    if not markup:
        return []
    return [[b.text for b in r] for r in markup.inline_keyboard]


def full_rows(markup):
    if not markup:
        return []
    return [[{"text": b.text, "cb": getattr(b, "callback_data", None), "url": getattr(b, "url", None),
              "web_app": getattr(getattr(b, "web_app", None), "url", None)} for b in r] for r in markup.inline_keyboard]


class Msg:
    message_id = 1
    chat_id = B

    def __init__(self, sink):
        self.sink = sink

    async def reply_text(self, text, reply_markup=None, parse_mode=None, **k):
        self.sink.append({"text": text, "rows": rows_of(reply_markup)})


class FakeUser:
    id = B


class FakeQuery:
    def __init__(self, data, sink):
        self.data, self.from_user, self.sink = data, FakeUser(), sink
        self.message = Msg(sink)

    async def answer(self, *a, **k):
        pass

    async def edit_message_text(self, text, reply_markup=None, parse_mode=None, **k):
        self.sink.append({"text": text, "rows": rows_of(reply_markup), "full": full_rows(reply_markup)})


class FakeUpdate:
    def __init__(self, q=None, message=None):
        self.callback_query, self.effective_user, self.message = q, FakeUser(), message


class FakeBot:
    def __init__(self, sink):
        self.sink = sink

    async def send_message(self, chat_id=None, text=None, reply_markup=None, parse_mode=None, *a, **k):
        if text is None and a:
            text = a[0]
        self.sink.append({"chat_id": chat_id, "text": text, "rows": rows_of(reply_markup), "full": full_rows(reply_markup)})


class Ctx:
    def __init__(self, sink):
        self.user_data = {}
        self.bot = FakeBot(sink)


def press(handler, data, ctx, sink):
    arun(handler(FakeUpdate(FakeQuery(data, sink)), ctx))
    return sink[-1] if sink else None


# ---------- 0. can moi Coral Bay Suites 1204 ----------
base = db.get_listing(ids["L24"]); p = copy.deepcopy(base["parsed"])
p.update(unit_number="1204", floor_number=12.0, price_vnd=12_500_000.0)
_cl = db.create_listing(B, raw_text="Coral Bay Suites 1204, Sơn Trà, 2PN view biển. Giá 12.5tr. LH 0900000101",
                        status="submitted", photos=list(base.get("photos") or [])[:5], parsed=p, lenient=True)
NEW = _cl[0] if isinstance(_cl, (tuple, list)) else _cl
note("Can moi Coral Bay 1204 = nhan ban L24 (tang 12, 12,5tr) qua db.create_listing, giong v4/real_text_m1en.py (khong qua forward that).")

# ---------- 1. match_screen: api.send_listings (cung nguon pages-matches.js) ----------
d, st = api.send_listings(B, EMMA)
assert st == 200 and d.get("ok"), d
c = d["client"]


def fmt_m(v):
    return ("%g" % (v / 1e6)).replace(".", ",") + "tr"


tags = list(c.get("bedroom_choice_labels") or [])
lo, hi = c.get("budget_min") or 0, c.get("budget_max") or 0
if lo and hi:
    tags.append(fmt_m(lo).replace("tr", "") + " – " + fmt_m(hi) + "/tháng")
for k in ("district", "ward"):
    if c.get(k):
        tags.append(c[k])
if c.get("property_type"):
    tags.append({"apartment": "Căn hộ", "studio": "Studio", "house": "Nhà phố", "villa": "Biệt thự", "room": "Phòng trọ"}.get(c["property_type"], c["property_type"]))
sug = [str(x) for x in d["suggested_ids"]]
by = {it["id"]: it for it in d["items"]}
SUG3 = sug[:3]
out["match_screen"] = {
    "client": c["name"], "needTags": tags,
    "needTags_note": "dung lai needTags() cua pages-matches.js bang python; kiem tay dinh dang gia (UI.fmtPrice la JS)",
    "total_matched": d["matched_count"], "section_title": "%d căn hợp" % d["matched_count"],
    "best_button": "Chọn 3 căn hợp nhất", "bottom_button": "Gửi 3 căn cho %s" % c["name"],
    "suggested_ids": SUG3, "new_listing_in_suggested": NEW in SUG3,
    "rows": [{"id": it["id"], "title": it["title"], "price_vnd": it["price_vnd"], "district": it.get("district"), "ward": it.get("ward"),
              "match_score": it.get("match_score"), "fit_note": it.get("fit_note"), "sent_label_vi": it.get("sent_label_vi"),
              "availability": (it.get("availability") or {}).get("label")} for it in d["items"] if it.get("matched")],
}
from db import listing_rules


def L(i):
    it = by[i]; pr = db.get_listing(i)["parsed"]
    ph = (it.get("photos") or [{}])[0]
    return {"id": i, "title": it["title"], "display_name": listing_rules.listing_display_name(pr),
            "price_vnd": it["price_vnd"], "price_text": api._fmt_price(it["price_vnd"]), "district": it.get("district"), "ward": it.get("ward"),
            "street": it.get("street"), "building": it.get("building_name"), "bedrooms": it.get("bedrooms"), "bathrooms": it.get("bathrooms"),
            "area_m2": it.get("area_m2"), "floor": pr.get("floor_number"), "photo": ph.get("web_url") or it.get("photo"),
            "fit_note": it.get("fit_note")}


out["listings"] = [L(i) for i in SUG3]
note("3 can = suggested_ids that tu api.send_listings (matching), khong chon tay; Coral Bay moi %s nam trong 3." % ("CO" if NEW in SUG3 else "KHONG"))

# ---------- 2. share: api.prepare_share (patch _telegram_api) ----------
rec = {}


def fake_tg(method, payload):
    rec["method"], rec["payload"] = method, payload
    return {"id": "demo-prepared-id", "expiration_date": 1900000000}, None


api._telegram_api = fake_tg
order = [NEW] + [x for x in SUG3 if x != NEW] if NEW in SUG3 else SUG3  # can dau = can cho anh dai dien trong tin
# man Xem lai (/send/review) goi api.send_preview truoc khi gui: chu loi nhan, mau tin, tom tat khach
pv, st = api.send_preview(B, order, client_id=EMMA, lang="en")
assert st == 200, pv
out["review"] = pv
pr_, st = api.prepare_share(B, order, client_id=EMMA, lang="en")
assert st == 200, pr_
token = pr_["token"]
conf, cst = api.confirm_prepared_share(B, token)
out["share"] = {"order": order, "token": token, "url": pr_["url"], "prepare_response": pr_, "confirm": conf, "telegram_method": rec["method"],
                "result": rec["payload"]["result"], "options": {k: v for k, v in rec["payload"].items() if k != "result"}}
note("prepare_share chi lay anh/gia cua CAN DAU trong danh sach; caption = '<title> · <gia>' (title tieng Viet 'Căn cho <ten khach>').")

# ---------- 3. s_page_en: render_share_page that ----------
htm, hst = share.render_share_page(token, "en")
(HERE / "src").mkdir(exist_ok=True)
(HERE / "src" / "s_page_en.html").write_text(htm, encoding="utf-8")
from html.parser import HTMLParser


class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.skip = 0; s.t = []; s.tables = []; s.row = None; s.cell = None; s.intable = False

    def handle_starttag(s, tag, a):
        if tag in ("script", "style"): s.skip += 1
        if tag == "table": s.intable = True; s.tables.append([])
        if tag == "tr" and s.intable: s.row = []; s.tables[-1].append(s.row)
        if tag in ("td", "th") and s.row is not None: s.cell = []
        if not s.skip:
            for k, v in a:
                if k in ("placeholder", "aria-label", "alt", "title") and v: s.t.append("[%s] %s" % (k, v))

    def handle_endtag(s, tag):
        if tag in ("script", "style"): s.skip -= 1
        if tag in ("td", "th") and s.cell is not None: s.row.append(" ".join("".join(s.cell).split())); s.cell = None
        if tag == "table": s.intable = False

    def handle_data(s, dd):
        if s.skip: return
        d2 = " ".join(dd.split())
        if d2:
            s.t.append(d2)
            if s.cell is not None: s.cell.append(dd + " ")


pp = P(); pp.feed(htm)
from share_text import TEXT
en = TEXT["en"]
out["s_page_en"] = {
    "status": hst, "html_file": "src/s_page_en.html", "visible_text_in_order": pp.t, "compare_table_rows": pp.tables,
    "selected_title": en.get("selected", "").format(n=3), "text_en_dict": dict(en),
    "note": "visible_text_in_order = chu thay duoc/placeholder trong HTML that cua render_share_page(token,'en'); text_en_dict = share_text.TEXT['en'] day du de tra khoa.",
}

# ---------- 4. booking qua /s/<token>/book ----------
tomorrow = (vntime.now() + dt.timedelta(days=1)).date()
bk = {"listing_id": NEW, "name": "Emma Wilson", "phone": "0900000201", "contact_channel": "telegram",
      "preferred_date": tomorrow.isoformat(), "band": "morning", "note": ""}
bres, bst = share.handle_booking(token, bk, client_ip="203.0.113.7")
assert bst == 200, bres
vid = bres["viewing_id"]
queued = [n for n in db.pop_unsent_notifications(100) if n["ntype"] == "booking_created"]
payload = queued[-1]["payload"]
from reminders import feat_notify
sink = []
arun(feat_notify.notify_new_booking(Ctx(sink), B, {**payload, "token": token}))
sent = sink[-1]
out["booking"] = {"request": bk, "response": bres, "preferred_date": tomorrow.isoformat(), "queued_payload": payload,
                  "notify": {"text": sent["text"], "rows": sent["rows"], "full": sent["full"]}}
note("Tin Daisy = feat_notify.notify_new_booking that voi payload y hang queue booking_created (db.pop_unsent_notifications) va bot gia.")

from broker_clients import feat_viewings
cfh = next((b["cb"] for r in sent["full"] for b in r if (b["cb"] or "").startswith("vw:cfh:09:")), None)
cb = cfh or "vw:cf:" + vid
sink2 = []
op = cb.split(":")[1]
arun(feat_viewings._vw_card_action(FakeQuery(cb, sink2), Ctx(sink2), B, op, cb[len("vw:" + op + ":"):]))
v = db.get_viewing(vid)
out["booking"]["confirm_callback"] = cb
out["booking"]["confirmed"] = {"text": sink2[-1]["text"], "rows": sink2[-1]["rows"], "viewing_status": v.get("status"),
                               "scheduled_at": v.get("scheduled_at"), "scheduled_vn": vntime.from_ts(v["scheduled_at"]).strftime("%H:%M %d/%m/%Y")}
note("Bam Xac nhan goi feat_viewings._vw_card_action (ham that duoi handler vw:cf/vw:cfh), khong qua dispatcher bot.py.")

# ---------- 5. pre30 ----------
from reminders import feat_remind_viewings as frv
now30 = vntime.from_ts(v["scheduled_at"]) - dt.timedelta(minutes=30)
out["pre30"] = {"text": frv._pre30_text(v, now30), "rows": rows_of(frv._pre30_markup(vid))}

# ---------- 6. feedback ----------
from db import deal_outcome
after = vntime.from_ts(v["scheduled_at"]) + dt.timedelta(hours=1)
out["feedback"] = {"is_truenest_viewing": deal_outcome.is_truenest_viewing(vid, B),
                   "text": frv._feedback_text(v, after), "rows": rows_of(frv._feedback_markup(vid))}
sink3 = []
r3 = press(feat_viewings.vw_liked, "vw:liked:" + vid, Ctx(sink3), sink3)
out["feedback"]["liked"] = {"text": r3["text"], "rows": r3["rows"]}

# ---------- 7. congrats ----------
from broker_clients import feat_sendclient, feat_clients
db.record_sent_listings(EMMA, list(order))
sinkc = []
ctxc = Ctx(sinkc)
r = press(feat_sendclient.s2c_followup, "send2client:followup:" + EMMA, ctxc, sinkc)
out["congrats"] = {"choice_path": "send2client:followup:<client> -> send2client:chose:<lid> -> send2client:chooselater:<lid> (handler that)",
                   "followup": {"text": r["text"], "rows": r["rows"]}}
r = press(feat_sendclient.s2c_chose, "send2client:chose:" + NEW, ctxc, sinkc)
out["congrats"]["chose"] = {"text": r["text"], "rows": r["rows"]}
r = press(feat_sendclient.s2c_choose_later, "send2client:chooselater:" + NEW, ctxc, sinkc)
out["congrats"]["chooselater"] = {"text": r["text"], "rows": r["rows"]}
cl = db.get_client(EMMA, broker_id=B)
out["congrats"]["client_choice"] = cl.get("client_choice"); out["congrats"]["status_before"] = cl.get("status")
sp = []
r = press(feat_clients.client_status_picker, "client:status:%s" % EMMA, ctxc, sp)
out["congrats"]["status_picker"] = {"text": r["text"], "rows": r["rows"]}
r = press(feat_clients.client_status_picker, "client:status:%s:p:1" % EMMA, ctxc, sp)
out["congrats"]["status_picker_p1"] = {"text": r["text"], "rows": r["rows"]}
sp2 = []
ctxd = Ctx(sp2); ctxd.user_data = ctxc.user_data
r = press(feat_clients.client_set_status, "client:setstatus:%s:contracted" % EMMA, ctxd, sp2)
out["congrats"]["set_status_reply"] = {"text": r["text"], "rows": r["rows"]}
out["congrats"]["prompt_commission"] = [{"text": m["text"], "rows": m["rows"]} for m in sp2 if m.get("chat_id") == B]
out["congrats"]["adding_deal_state"] = dict(ctxd.user_data.get("adding_deal") or {})

# ---------- 8. deal_saved ----------
from broker_clients import feat_deals
sd = []
ad = ctxd.user_data.get("adding_deal")
out["deal_saved"] = {"typed": "12500000", "typed_note": "LOI MG (nguoi go); phan duoi la chu bot tra"}
if ad:
    ctxe = Ctx(sd); ctxe.user_data = ctxd.user_data
    ok = arun(feat_deals._handle_add_deal(FakeUpdate(None, Msg(sd)), ctxe, ad, "12500000"))
    out["deal_saved"]["handled"] = ok
    out["deal_saved"]["replies"] = [{"text": m["text"], "rows": m.get("rows")} for m in sd if not m.get("chat_id")]
    out["deal_saved"]["bot_sends"] = [{"text": m["text"], "rows": m["rows"]} for m in sd if m.get("chat_id")]
else:
    note("khong co adding_deal sau set_status contracted: khong chay duoc buoc 8")

note("Khach go SDT 0900000201 = so trong ho so Emma (seed) de tin bao, tin xac nhan, tin nhac 30 phut cung mot so.")
note("feedback: is_truenest_viewing=False vi lich dat tu /s/ khong co renter_contact_intent -> di nhanh 'Khach phan ung the nao a?'. Ben MG xung anh: db.update_broker(pronoun='anh') truoc khi chay.")
note("congrats: s2c_followup phan trang 2 can/trang, can Coral Bay moi o trang 1; 'chose' hoi gio xem roi bam chooselater (chua co gio). Trang thai Emma truoc do 'viewed' (seed); doi sang 'contracted' qua client:setstatus that.")
note("deal_saved: tin 2 'Khoan nay khong tinh phi san a' do demo broker khong thuoc dien thu phi; neu landing khong can thi bo dong nay. bot_sends rong = luong khong co tin chu dong.")
note("s_page_en: chuoi 'Request sent' + 'The agent will contact you to confirm the exact time. Nothing is booked until then.' nam trong HTML ban dau (hien bang JS sau Send); 'Compare 3 homes' va bang so sanh co trong HTML that.")
note("KHONG dung duoc qua ham that: man mini app (so 1,2 trong STORYBOARD) chi co chu JS v3 (pages-matches.js/pages-post3.js); chu o day la du lieu API + needTags dung lai bang python; hop chon Telegram la UI Telegram.")
(HERE / "src" / "v5_real.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print(json.dumps({k: out[k] for k in out if k not in ("s_page_en",)}, ensure_ascii=False, indent=1, default=str)[:12000])
