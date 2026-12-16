"""STATUSROW 16/12: chup 390x844, sang + toi, bo mau cl, dong «Tinh trang ›» o chi tiet can v3 (code that, API khach gia theo hinh may chu).
Chay: python ui/statusrow-2026-12-16/shoot.py   Anh: ui/statusrow-2026-12-16/png/"""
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

out = Path(__file__).parent / "png"
out.mkdir(exist_ok=True)
config.DB_PATH = os.path.join(tempfile.mkdtemp(), "r.db")
server.DEV_MODE = True
db.init_db()
BROKER = 886078
db.get_or_create_broker(BROKER, 'statusrow', 'Statusrow')
db.update_broker(BROKER, name='Kevin Do', phone='0901234567', status='active')
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]
pw = sync_playwright().start()
br = pw.chromium.launch(headless=True)

from test_v3_n2fix import detail
import test_v3_n2 as n2

REPORT = {"locked": False, "cold": False, "range": "30d", "tips": [], "tiles": {k: {"value": v} for k, v in
          (("sent", 14), ("views", 62), ("contacts", 5), ("viewings", 2), ("deals", 0), ("truenest", 1))}}   # gia du lieu: temp DB khong co can L1 nen API that tra loi
FOLLOWUP = {"ok": True, "ask_renter": [{"request_id": "r1", "name": "Chị Lan"}], "ask_renter_text_vi": "Có phải khách Chị Lan thuê căn này không ạ?",
            "open_viewings": [{"id": "v1", "scheduled_at": "2026-12-18T09:00:00", "client_name": "Anh Tuấn", "status_label": "Đã hẹn"}],
            "viewings_head_vi": "⚠️ Căn này còn 1 lịch xem sắp tới:", "viewings_ask_vi": "Căn đã cho thuê. Anh/chị có muốn hủy các lịch xem này không ạ? Em chưa hủy lịch hay thông báo cho khách."}


def shot(scheme, name, status, lang="vi", refresh=False, tap=None, width=390):
    d = detail(status=status, missing_required=[])["/api/listing/L1"]
    d = dict(d, id="L1", landlord_phone="0905123123", landlord_name="Anh Minh", phone="0905123123", needs_refresh=refresh)
    ctx = br.new_context(viewport={"width": width, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % scheme)))
    ctx.route(re.compile(r"/api/listing/L1([?].*)?$"), lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(d, ensure_ascii=False)))
    ctx.route(re.compile(r"/api/listing/L1/report"), lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(REPORT)))
    ctx.route(re.compile(r"/api/listing/L1/status"), lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(FOLLOWUP)))
    ctx.add_init_script("localStorage.setItem('tn3.lang','%s')" % lang)
    page = ctx.new_page()
    page.on("console", lambda m: print("CONSOLE", m.text[:200]) if m.type == "error" else None)
    page.goto(base + "/v3/listings/L1?demo=1&broker_id=%d&lang=%s#tgWebAppData=x&tgWebAppVersion=8.0" % (BROKER, lang))
    page.wait_for_selector("[data-status-chips]", timeout=15000)
    page.wait_for_timeout(1200)
    box = page.evaluate("(()=>{var r=document.querySelector('[data-status-chips]').getBoundingClientRect();return [Math.round(r.top),Math.round(r.bottom)]})()")
    print(name, scheme, "chips y:", box, "report error:", page.evaluate("!!document.querySelector('[data-lr-error]')"))
    if tap:
        page.click("[data-st-chip=%s]" % tap)
        page.wait_for_timeout(800)
    else:
        page.evaluate("document.querySelector('[data-status-chips]').scrollIntoView({block:'center'})")
        page.wait_for_timeout(300)
    if width < 390:
        print("overlap check", page.evaluate("(()=>{var r=document.querySelector('[data-status-chips]'),t=r.querySelector('.tn-r__t').getBoundingClientRect(),w=r.querySelector('.v3-sw').getBoundingClientRect();return {titleRight:Math.round(t.right),swLeft:Math.round(w.left),swW:Math.round(w.width),warnH:Math.round(r.querySelector('[data-st-warn]').getBoundingClientRect().height),clipped:[].some.call(r.querySelectorAll('.v3-sw button'),b=>b.scrollWidth>b.clientWidth)}})()"))
    page.screenshot(path=str(out / ("%s-%s.png" % (name, scheme))))
    ctx.close()


for scheme in ("light", "dark"):
    shot(scheme, "1-con-trong", "submitted")
    shot(scheme, "2-can-lam-moi", "submitted", refresh=True)
    shot(scheme, "3-da-thue", "rented")
    shot(scheme, "4-sau-cham-da-thue", "submitted", tap="rented")
    shot(scheme, "5-en", "submitted", lang="en")
shot("light", "6-360-can-lam-moi-en", "submitted", lang="en", refresh=True, width=360)
shot("light", "6-360-can-lam-moi-vi", "submitted", refresh=True, width=360)
br.close(); pw.stop(); srv.shutdown()
