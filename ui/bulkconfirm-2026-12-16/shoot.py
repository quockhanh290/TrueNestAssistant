"""BULKCONFIRM 16/12: ANH CODE THAT «xac nhan nhieu can mot luc» o Quan ly can v3 (/v3/listings).
Chay giao dien that tren server that (webapp/server.py); chi API du lieu duoc gia bang route cua playwright
(GET /api/listings, GET /api/send/listings, POST /api/listings/bulk_status). Khong chen DOM gia.
Chay: python ui/bulkconfirm-2026-12-16/shoot.py   Anh: ui/bulkconfirm-2026-12-16/png-real/"""
import sys, os, re, json, threading, tempfile
os.environ["GROUPGATE_ENABLED"] = "0"
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "webapp")); sys.path.insert(0, str(ROOT / "tests"))
import _layout  # noqa
from test_v3fix_post import FAKE_TG
from playwright.sync_api import sync_playwright
from core import config
import db, server

out = Path(__file__).parent / "png-real"
out.mkdir(exist_ok=True)
config.DB_PATH = os.path.join(tempfile.mkdtemp(), "r.db")
server.DEV_MODE = True
db.init_db()
BROKER = 886079
db.get_or_create_broker(BROKER, 'bulkconfirm', 'Bulkconfirm')
db.update_broker(BROKER, name='Kevin Do', phone='0901234567', status='active')
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]
pw = sync_playwright().start()
br = pw.chromium.launch(headless=True)

# (id, duong, quan, gia tr, phong, m2, can xac nhan, tuoi ngay)
ROWS = [(1, "Võ Nguyên Giáp", "Sơn Trà", 14, 2, 70, True, 32), (2, "Hồ Nghinh", "Sơn Trà", 9, 1, 45, False, 3),
        (3, "An Thượng 4", "Ngũ Hành Sơn", 12, 2, 62, True, 21), (4, "Nguyễn Văn Thoại", "Sơn Trà", 8, 1, 38, False, 6),
        (5, "Trần Phú", "Hải Châu", 18, 3, 95, True, 40), (6, "Lê Đình Lý", "Thanh Khê", 7, 1, 35, False, 1),
        (7, "Phạm Văn Đồng", "Sơn Trà", 11, 2, 55, True, 15), (8, "Châu Thị Vĩnh Tế", "Ngũ Hành Sơn", 10, 2, 58, False, 9)]


def listing_body(state):
    its = []
    for (i, st, q, g, bd, m2, attn, age) in ROWS:
        cur = state.get(i)   # None | 'confirmed' | 'rented'
        a = attn and cur is None
        its.append({"id": i, "title": "%s, %s" % (st, q), "street": st, "district": q, "price": "%dtr" % g, "price_vnd": g * 1000000, "bedrooms": bd,
                    "bedroom_label": "%d PN" % bd, "area_m2": m2, "bathrooms": 1, "status": "rented" if cur == "rented" else "submitted", "photo_count": 0,
                    "photos": [], "photo_urls": [], "photo_thumb_urls": [], "needs_refresh": a, "attn": a, "soon": False,
                    "age_days": 0 if cur == "confirmed" else age})
    n = sum(1 for x in its if x["attn"])
    return {"items": its, "total": len(its), "limit": 50, "offset": 0, "listing_total": len(its), "status_counts": {"submitted": len(its)},
            "status_group_counts": {"open": len(its)}, "chip_counts": {"soon": 0, "attn": n}, "filter_groups": {}}


def open_page(scheme, lang, width, state, followups=False):
    ctx = br.new_context(viewport={"width": width, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2, color_scheme=scheme)
    tg = FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=tg))
    ctx.route(re.compile(r"/api/listings([?].*)?$"), lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(listing_body(state), ensure_ascii=False)))
    ctx.route(re.compile(r"/api/send/listings"), lambda r: r.fulfill(status=200, content_type="application/json",
              body=json.dumps({"items": [{"id": x[0]} for x in ROWS], "max_listings": 5, "stale_ids": [], "stale_count": 0})))

    def bulk(route):
        body = json.loads(route.request.post_data or "{}")
        res = []
        for i in body["ids"]:
            state[int(i)] = "rented" if body["action"] == "rented" else "confirmed"
            r = {"id": i, "ok": True}
            if body["action"] == "rented" and int(i) in (1, 3):
                r["followup"] = {"ask_renter": [{"request_id": 9, "name": "Chị Lan"}], "open_viewings": [],
                                 "ask_renter_text_vi": "Có phải khách Chị Lan thuê căn này không ạ?", "viewings_head_vi": "", "viewings_ask_vi": ""}
            res.append(r)
        route.fulfill(status=200, content_type="application/json", body=json.dumps({"results": res}))
    ctx.route(re.compile(r"/api/listings/bulk_status"), bulk)
    ctx.add_init_script("localStorage.setItem('tn3.lang','%s')" % lang)
    page = ctx.new_page()
    page.on("console", lambda m: print("CONSOLE", m.text[:200]) if m.type == "error" and "Failed to load" not in m.text else None)
    page.goto(base + "/v3/listings?demo=1&broker_id=%d&lang=%s#tgWebAppData=x&tgWebAppVersion=8.0" % (BROKER, lang))
    page.wait_for_selector(".v3-lr", timeout=15000)
    page.wait_for_timeout(900)
    return ctx, page


def clip_report(page, tag):
    print(tag, page.evaluate("""()=>{var c=document.getElementById('chips').getBoundingClientRect(),b=document.querySelector('[data-q=flag][data-v=attn]').getBoundingClientRect();
      var bt=[].map.call(document.querySelectorAll('.actionbar__btn'),function(e){var r=document.createRange();r.selectNodeContents(e);return e.textContent.trim()+' lines:'+r.getClientRects().length+' cut:'+(e.scrollWidth>e.clientWidth);});
      return {chipRow:[Math.round(c.left),Math.round(c.right)],chip:[Math.round(b.left),Math.round(b.right)],bar:bt};}"""))


def shot(n, name, scheme, lang="vi", width=390):
    state = {}
    ctx, page = open_page(scheme, lang, width, state)
    page.click("[data-q=flag][data-v=attn]"); page.wait_for_timeout(500)
    if n >= 2:
        page.click("[data-select-all]"); page.wait_for_selector(".v3-lr--pick"); page.wait_for_timeout(500)
    if n == 4:
        page.click(".actionbar__btn--main"); page.wait_for_selector(".toast"); page.wait_for_timeout(400)
    if n == 5:
        page.click(".actionbar__btn--secondary"); page.wait_for_selector("[role=dialog]"); page.wait_for_timeout(500)
    page.wait_for_timeout(300)
    clip_report(page, "%s %s %s %d" % (name, scheme, lang, width))
    f = "%s-%s-%s%s.png" % (name, scheme, lang, "" if width == 390 else "-%d" % width)
    page.screenshot(path=str(out / f))
    ctx.close()


NAMES = {1: "1-chip-can-xac-nhan", 2: "2-da-chon-tat-ca", 4: "4-thong-bao-xong", 5: "5-hoi-theo-sau-1-tren-2"}
for scheme in ("light", "dark"):
    for n in (1, 2, 4, 5):
        shot(n, NAMES[n], scheme)
for n in (1, 2):
    shot(n, NAMES[n], "light", lang="en")
shot(2, NAMES[2], "light", lang="en", width=360)
br.close(); pw.stop(); srv.shutdown()
