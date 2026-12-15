"""PTYPE2 15/12: chup 390x844, sang + toi, o «Loai nha» tren form Tao nhu cau: TRUOC (JS cua commit e854b056) va SAU (code that).
Chay: python ui/ptype-chips-2026-12-15/shoot.py   Anh: ui/ptype-chips-2026-12-15/png/"""
import sys, os, re, json, threading, time, tempfile, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "webapp")); sys.path.insert(0, str(ROOT / "tests"))
import _layout  # noqa
from test_v3fix_post import FAKE_TG
from playwright.sync_api import sync_playwright
from core import config
import db, server

OLD = "e854b056"
out = Path(__file__).parent / "png"
out.mkdir(exist_ok=True)
config.DB_PATH = os.path.join(tempfile.mkdtemp(), "r.db")
server.DEV_MODE = True
db.init_db()
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]
pw = sync_playwright().start()
br = pw.chromium.launch(headless=True)


def old(path):
    return subprocess.run(["git", "show", OLD + ":" + path], cwd=ROOT, capture_output=True, check=True).stdout


def mk(scheme, before):
    ctx = br.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % scheme)))
    if before:
        ctx.route(re.compile(r"/v3/pages-r3-request\.js"), lambda r: r.fulfill(status=200, content_type="application/javascript", body=old("webapp/static/v3/pages-r3-request.js")))
        ctx.route(re.compile(r"/v2/forms\.js"), lambda r: r.fulfill(status=200, content_type="application/javascript", body=old("webapp/static/v2/forms.js")))

    def draft(route):
        from renter import renter_create
        body = renter_create.draft_page(777000111, time.time())
        body["lang"] = "vi"
        body["texts"] = renter_create._texts("vi")
        body["fields"].update({"max_price": 12000000, "accepted_bedrooms": [2], "areas": ["Sơn Trà"]})
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))
    ctx.route(re.compile(r"/api/renter/draft"), draft)
    return ctx


for scheme in ("light", "dark"):
    for before in (True, False):
        ctx = mk(scheme, before)
        page = ctx.new_page()
        page.on("console", lambda m: print("CONSOLE", m.text[:200]) if m.type == "error" else None)
        page.goto(base + "/v3/request/new?demo=1&lang=vi")
        page.wait_for_selector("[data-create-state=form]", timeout=15000)
        page.wait_for_timeout(1200)
        page.click("[data-create-more]")
        page.wait_for_timeout(400)
        sel = "[data-row=property_type]" if before else "[data-row=property_types]"
        tag = ("truoc" if before else "sau") + "-" + scheme
        page.evaluate("var r=document.querySelector('%s');r&&r.scrollIntoView({block:'center'})" % sel)
        page.wait_for_timeout(300)
        page.screenshot(path=str(out / (tag + ".png")))
        if before:
            page.click(sel + " button[data-v=house]")
            page.wait_for_timeout(200)
            page.screenshot(path=str(out / (tag + "-chon-1.png")))
        else:
            for kind in ("villa", "house"):
                page.click(sel + " button[data-v=%s]" % kind)
            page.wait_for_timeout(200)
            page.screenshot(path=str(out / (tag + "-chon-2.png")))
            pressed = page.evaluate("[].map.call(document.querySelectorAll('%s button[aria-pressed=true]'), b=>b.dataset.v)" % sel)
            print(tag, "pressed:", pressed)
            page.click(sel + " button[data-v=any]")
            print(tag, "after any:", page.evaluate("[].map.call(document.querySelectorAll('%s button[aria-pressed=true]'), b=>b.dataset.v)" % sel))
        ctx.close()
br.close()
pw.stop()
srv.shutdown()
