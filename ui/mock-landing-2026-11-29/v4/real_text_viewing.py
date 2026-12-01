"""Lay chu + anh THAT cho 2 demo lich xem: v1 (khach dat lich tu trang /s/ -> MG xac nhan -> lich) va v2 (nhac truoc buoi xem -> sau xem -> khach chot -> ghi giao dich).
Chu chay qua ham/handler that cua bot tren bo demo (scripts/dev/seed_demo.py). Ra: src/viewing_real.json (+ app_shots/vw/*.jpg khi co --shoot).
Chay: python real_text_viewing.py [--shoot]   (PYTHONIOENCODING=utf8)"""
import os, sys, json, tempfile, asyncio, datetime as dt, threading, io
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "webapp"), str(ROOT / "scripts" / "dev")]
import seed_demo
res = seed_demo.seed(os.path.join(tempfile.mkdtemp(prefix="vw"), "demo.db"), quiet=True)
from core import config as _config
_config.WEBAPP_URL = "https://truenest.vn"
_config.WEBAPP_UI = "v3"
import db
from db import vntime
A = 900000101
ids = res["ids"]
out = {"notes": []}


def arun(coro):
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(1) as ex:
        return ex.submit(asyncio.run, coro).result()


def rows_of(markup):
    if not markup:
        return []
    return [[(b.text) for b in r] for r in markup.inline_keyboard]


class Msg:
    message_id = 1


class FakeUser:
    id = A


class FakeQuery:
    def __init__(self, data):
        self.data, self.from_user, self.sent = data, FakeUser(), []
        self.message = Msg()

    async def answer(self, *a, **k):
        pass

    async def edit_message_text(self, text, reply_markup=None, parse_mode=None, **k):
        self.sent.append({"text": text, "rows": rows_of(reply_markup)})


class FakeUpdate:
    def __init__(self, q):
        self.callback_query, self.effective_user = q, FakeUser()


class Ctx:
    user_data = {}



SHOOT = "--shoot" in sys.argv
if SHOOT:
    import server
    from PIL import Image
    from playwright.sync_api import sync_playwright
    server.DEV_MODE = True
    OUT = Path(__file__).parent / "app_shots" / "vw"; OUT.mkdir(parents=True, exist_ok=True)
    srv = server.Server(("127.0.0.1", 0), server.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
    BASE = "http://127.0.0.1:%d" % srv.server_address[1]
    FAKE_TG = (Path(__file__).parent / "shoot_app_b1.py").read_text(encoding="utf-8").split('FAKE_TG = """', 1)[1].split('"""', 1)[0]
    _pw = sync_playwright().start(); _br = _pw.chromium.launch()

    def shoot(name, path, wait=2500, act=None):
        for scheme in ("light", "dark"):
            cx = _br.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=600 / 390, color_scheme=scheme)
            body_ = FAKE_TG.replace("%SCHEME%", scheme)
            cx.route("**/telegram-web-app.js", lambda r_, q_=None, body_=body_: r_.fulfill(status=200, content_type="application/javascript", body=body_))
            pg = cx.new_page()
            sep = "&" if "?" in path else "?"
            pg.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (BASE, path, sep, A), wait_until="domcontentloaded"); pg.wait_for_timeout(wait)
            if act:
                act(pg)
            im = Image.open(io.BytesIO(pg.screenshot(type="png"))).convert("RGB").resize((600, 1298), Image.LANCZOS)
            im.save(OUT / (name + ("-toi" if scheme == "dark" else "") + ".jpg"), "JPEG", quality=80); print("ok", name, scheme)
            cx.close()
else:
    def shoot(*a, **k):
        pass

# ---------- V1: khach thue (Ember) chon 2 can + gio ranh -> MG nhan tin moi -> mini app chon gio ----------
import time
from contextlib import closing
from db.core import connect
from db import renter as drenter
from renter import renter_text, renter_schedule
RTG = 777000111
now0 = time.time()
rid = drenter.create_request(RTG, "Anna Novak", {"district": "Hải Châu", "bedrooms": 2, "max_price": 14000000},
                             "2 phòng ngủ Hải Châu dưới 14tr", language="en", now=now0)
rid = rid if isinstance(rid, str) else (rid.get("id") if isinstance(rid, dict) else rid)
homes = [ids["L24"], ids["L13"]]
tomorrow = (vntime.now() + dt.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
slots = [(tomorrow + dt.timedelta(hours=h)).timestamp() for h in (9, 10, 15)]
drenter.add_contact_intents(rid, [A], now0)
with closing(connect()) as conn:
    for lid in homes:
        conn.execute("INSERT OR IGNORE INTO renter_shortlist(request_id,broker_id,listing_id,created_at) VALUES (?,?,?,?)", (rid, A, lid, now0))
    for sl in slots:
        conn.execute("INSERT OR IGNORE INTO renter_availability(request_id,slot_at) VALUES (?,?)", (rid, sl))
    conn.commit()
    lines = renter_schedule.broker_lines(conn, rid, A)
ask_text, several = renter_text.broker_ask_message(A, lines, len(homes))
out["invite"] = {"text": ask_text, "rows": [[renter_text.broker_viewing_text("button_homes", A, n=len(homes))],
                                            [renter_text.broker_viewing_text("button", A)]]}
out["ids"] = {"request": rid, "homes": homes}
shoot("pending", "/viewings?tab=pending")



# MG chon gio trong mini app -> lich + lien he khach hien ra (dung du lieu nen: viewing + intent da nha so)
cid = None
with closing(connect()) as conn:
    row = conn.execute("SELECT client_id FROM renter_contact_intents WHERE request_id=? AND broker_id=?", (rid, A)).fetchone()
    cid = row[0] if row else None
out["intent_client"] = cid
if not cid:
    cid = db.clients.create_client(A, name="Anna Novak", phone="0900000777") if hasattr(db, "clients") else ids["K02"]
vid = db.viewings.create_viewing(A, client_id=cid, client_name="Anna Novak", listing_ids=homes,
                                 scheduled_at=slots[0], status="scheduled")
with closing(connect()) as conn:
    conn.execute("UPDATE renter_contact_intents SET viewing_id=?, client_id=?, contact_released_at=?, status='confirmed' WHERE request_id=? AND broker_id=?",
                 (vid, cid, now0, rid, A))
    conn.commit()
out["ids"].update(viewing=vid, client=cid)
shoot("detail", "/viewings/%s" % vid)
shoot("list", "/viewings")
shoot("client", "/clients/%s" % cid)
shoot("outcome", "/viewings/%s/outcome" % vid)
from broker_clients import feat_viewings

# ---------- V2: nhac truoc + hoi sau xem + khach chot ----------
from reminders import feat_remind_viewings as frv
v = db.get_viewing(vid)
now = vntime.from_ts(v["scheduled_at"]) - dt.timedelta(minutes=30)
out["pre30"] = {"text": frv._pre30_text(v, now), "rows": rows_of(frv._pre30_markup(vid))}
after = vntime.from_ts(v["scheduled_at"]) + dt.timedelta(hours=1)
out["happened"] = {"text": frv._tn_happened_text(v, after), "rows": rows_of(frv._tn_happened_markup(vid))}
t, m = frv.home_question(v, 0, after)
out["home_question"] = {"text": t, "rows": rows_of(m)}
# renter debrief summary (text that _broker_summary queues): nhan do that cua bot
from renter import renter_debrief as rd, renter_text
labels = rd._labels("vi")
out["debrief_verdicts"] = labels["verdicts"]
out["debrief_tags"] = labels["tags"]

# MG bam "Chot" (handler that); can can viewing "truenest" -> thu, neu loi thi ghi chu
q2 = FakeQuery("dol:closed:%s:0" % vid)

try:
    arun(feat_viewings.vw_outcome_home(FakeUpdate(q2), Ctx()))
    out["closed"] = q2.sent[-1] if q2.sent else None
except Exception as exc:
    out["notes"].append("vw_outcome_home: " + repr(exc)[:200])
out["done_labels"] = frv.OUTCOME_DONE
# tin tong ket cua khach sau buoi xem (renter_debrief._broker_summary): cung ham chu + nhan that, ghep dong nhu ham do
_V, _T = labels["verdicts"], labels["tags"]
from renter import renter_offers
_hs = [renter_offers.safe_title(db.get_listing(h_)["parsed"], "vi") for h_ in homes]
_at = "09:00 02/12"
_lines = ["• %s — %s · %s" % (_hs[0], _V["may_close"], ", ".join([_T["bright"], _T["as_photos"]])),
          "• %s — %s · %s" % (_hs[1], _V["liked"], _T["quiet"])]
from renter.feat_renter_dispatch import CLIENT_APP_TEXT
out["debrief"] = {"text": renter_text.broker_viewing_text("debrief_summary", A, name="Anna", seen=2, total=2, at=_at) + chr(10) + chr(10).join(_lines),
                  "rows": [[CLIENT_APP_TEXT], [frv.OUTCOME_APP_TEXT if hasattr(frv, "OUTCOME_APP_TEXT") else "📱 Mở trong app"]]}

Path(__file__).parent.joinpath("src", "viewing_real.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print(json.dumps({k: out[k] for k in out if k not in ("debrief_tags",)}, ensure_ascii=False, indent=1, default=str)[:6000])

if SHOOT:
    _br.close(); _pw.stop()
