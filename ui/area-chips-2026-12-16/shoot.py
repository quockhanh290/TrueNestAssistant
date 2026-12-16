"""AREACHIPS 16/12: chup 390x844, sang + toi, bo mau cl, o «Khu vuc (quan)» cua form Sua khach (code that, API khach gia theo hinh may chu).
Chay: python ui/area-chips-2026-12-16/shoot.py   Anh: ui/area-chips-2026-12-16/png/"""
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
BROKER = 886077
db.get_or_create_broker(BROKER, 'areachips', 'Areachips')
db.update_broker(BROKER, name='Kevin Do', phone='0901234567', status='active')
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]
pw = sync_playwright().start()
br = pw.chromium.launch(headless=True)

BASE = {"id": "c1", "name": "Chị Lan", "phone": "0905111222", "budget_min": 10000000, "budget_max": 18000000,
        "accepted_bedrooms": [2], "ward": "", "property_type": "apartment", "move_in_date": "2026-12-20", "pets": "",
        "lease_months": 12, "urgency": "normal", "status": "searching", "status_vi": "Đang tìm", "closed": False,
        "notes_list": [], "statuses": [{"status": "searching", "label": "Đang tìm"}]}
CASES = {
    "1-ba-khu": dict(BASE, district="Hải Châu", accepted_areas=["Hải Châu", "Sơn Trà", "Thanh Khê"]),
    "3-mot-quan": dict(BASE, district="Ngũ Hành Sơn", accepted_areas=[]),
    "4-chua-co-khu": dict(BASE, district="", accepted_areas=[]),
}


def shot(scheme, name, client, lang="vi", remove=None):
    ctx = br.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % scheme)))
    ctx.route(re.compile(r"/api/client/c1([?].*)?$"), lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(client, ensure_ascii=False)))
    ctx.add_init_script("localStorage.setItem('tn3.lang','%s')" % lang)
    page = ctx.new_page()
    page.on("console", lambda m: print("CONSOLE", m.text[:200]) if m.type == "error" else None)
    page.goto(base + "/v3/clients/c1/edit?demo=1&broker_id=%d&lang=%s#tgWebAppData=x&tgWebAppVersion=8.0" % (BROKER, lang))
    try:
        page.wait_for_selector("[data-row=accepted_areas]", timeout=15000)
    except Exception:
        print(page.url); print(page.inner_text("body")[:500].encode("ascii", "replace").decode()); raise
    page.wait_for_timeout(1000)
    if remove:
        page.click("[data-row=accepted_areas] button[data-v='%s']" % remove)
        page.wait_for_timeout(200)
    page.evaluate("var r=document.querySelector('[data-row=accepted_areas]');r&&r.scrollIntoView({block:'center'})")
    page.wait_for_timeout(300)
    page.screenshot(path=str(out / ("%s-%s.png" % (name, scheme))))
    print(name, scheme, "pressed:", page.evaluate("[].map.call(document.querySelectorAll('[data-row=accepted_areas] button[aria-pressed=true]'), b=>b.dataset.v)"))
    ctx.close()


def shot_new(scheme, name, pick):
    """AREACHIPS2: form «Them khach» (code that), bam cac chip quan trong `pick` roi chup o Khu vuc."""
    ctx = br.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % scheme)))
    page = ctx.new_page()
    page.on("console", lambda m: print("CONSOLE", m.text[:200]) if m.type == "error" else None)
    page.goto(base + "/v3/clients/new?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % BROKER)
    page.wait_for_selector("[data-row=accepted_areas]", timeout=15000)
    page.wait_for_timeout(1000)
    for d in pick:
        page.click("[data-row=accepted_areas] button[data-v='%s']" % d)
        page.wait_for_timeout(200)
    page.evaluate("var r=document.querySelector('[data-row=accepted_areas]');r&&r.scrollIntoView({block:'center'})")
    page.wait_for_timeout(300)
    page.screenshot(path=str(out / ("%s-%s.png" % (name, scheme))))
    print(name, scheme, "pressed:", page.evaluate("[].map.call(document.querySelectorAll('[data-row=accepted_areas] button[aria-pressed=true]'), b=>b.dataset.v)"))
    ctx.close()


for scheme in ("light", "dark"):
    shot(scheme, "6-khu-nao-cung-duoc", CASES["4-chua-co-khu"])
    shot(scheme, "8-en-any-area", CASES["4-chua-co-khu"], lang="en")
    shot_new(scheme, "7-them-khach-hai-khu", ["Hải Châu", "Sơn Trà"])
    shot(scheme, "1-ba-khu", CASES["1-ba-khu"])
    shot(scheme, "2-bo-mot-chip", CASES["1-ba-khu"], remove="Sơn Trà")
    shot(scheme, "3-mot-quan", CASES["3-mot-quan"])
    shot(scheme, "4-chua-co-khu", CASES["4-chua-co-khu"])
    shot(scheme, "5-en-ba-khu", CASES["1-ba-khu"], lang="en")
br.close(); pw.stop(); srv.shutdown()
