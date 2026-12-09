"""RFREE 09/12: chup 390px toi, vi + en, o «Yeu cau khac» tren form Tao nhu cau (code that, may chu that + DB tam).
Chay: python ui/rfree-2026-12-09/shoot_rfree.py     Anh: ui/rfree-2026-12-09/png/  (so voi mau 02/08 trong ui/mock-rfree-2026-12-09/)
Trang thai tu choi: POST /api/renter/request tra 400 field free_text bang cau ma may chu that tra (renter_text), vi
may chu that can AI de phan loai ma moi truong nay khong cau hinh khoa."""
import sys, os, re, json, threading, time, tempfile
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
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]
PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360f8cfc0000003010100c9fe92ef0000000049454e44ae426082")
pw = sync_playwright().start()
br = pw.chromium.launch(headless=True)
POSTS = []
SAMPLE = {"vi": "Viết cho mình bài thơ về biển", "en": "Write me a poem about the sea"}


def mk(lang):
    ctx = br.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2, color_scheme="dark")
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'dark'")))
    ctx.route(re.compile(r"/near-map\.png"), lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))

    def near(route):
        p = route.request.url.split("?", 1)[0]
        if p.endswith("/api/renter/near/map"):
            return route.fulfill(status=200, content_type="application/json", body=json.dumps({"map": {"url": "/near-map.png", "m_per_pct": 118}}))
        route.continue_()
    ctx.route(re.compile(r"/api/renter/near"), near)

    def draft(route):
        from renter import renter_create
        body = renter_create.draft_page(777000111, time.time())
        body["lang"] = lang
        body["texts"] = renter_create._texts(lang)
        body["fields"].update({"max_price": 12000000, "accepted_bedrooms": [2], "areas": ["Sơn Trà"]})
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))
    ctx.route(re.compile(r"/api/renter/draft"), draft)

    def create(route):
        from renter import renter_text
        text = renter_text.get("edit_free_offtopic", lang)
        route.fulfill(status=400, content_type="application/json", body=json.dumps(
            {"error": "bad_field", "reason": "invalid", "errors": [{"field": "free_text", "code": "offtopic", "text": text}],
             "fields": [{"field": "free_text", "code": "offtopic", "reason": "offtopic", "text": text, "error_vi": text}],
             "text": text}, ensure_ascii=False))
    ctx.route(re.compile(r"/api/renter/request(\?|$)"), lambda r: create(r) if r.request.method == "POST" else r.continue_())
    return ctx


for lang in ("vi", "en"):
    ctx = mk(lang)
    page = ctx.new_page()
    page.on("request", lambda rq: POSTS.append(rq.method + " " + rq.url.split("?")[0][-30:]) if rq.method == "POST" else None)
    page.on("console", lambda m: print("CONSOLE", m.text[:200]) if m.type == "error" else None)
    page.goto(base + "/v3/request/new?demo=1&lang=" + lang)
    page.wait_for_selector("[data-create-state=form]", timeout=15000)
    page.wait_for_timeout(1200)
    page.click("[data-create-more]")
    page.wait_for_timeout(400)
    page.evaluate("document.querySelector('[data-row=free_text]').scrollIntoView({block:'center'})")
    page.wait_for_timeout(300)
    page.screenshot(path=str(out / ("A-" + lang + "-empty.png")))
    print(lang, "label:", page.evaluate("document.querySelector('[data-row=free_text] .tn-fr__lb').textContent"),
          "| placeholder:", page.evaluate("document.querySelector('[data-row=free_text] textarea').placeholder"),
          "| counter:", page.evaluate("document.querySelector('[data-free-count]').textContent"),
          "| maxlength:", page.evaluate("document.querySelector('[data-row=free_text] textarea').maxLength"),
          "| note:", page.evaluate("document.querySelector('[data-hint=free_text]').textContent"),
          "| scrollW:", page.evaluate("document.documentElement.scrollWidth"))
    page.fill("[data-row=free_text] textarea", SAMPLE[lang])
    print(lang, "counter after typing:", page.evaluate("document.querySelector('[data-free-count]').textContent"))
    page.evaluate("document.querySelector('[data-row=free_text]').scrollIntoView({block:'center'})")
    page.screenshot(path=str(out / ("A-" + lang + "-typed.png")))
    page.evaluate("window.scrollTo(0,0)")
    try:
        page.click("[data-form-main], .actionbar button, [data-action=main]", timeout=3000)
    except Exception as e:
        print("send click failed", str(e)[:80])
    page.wait_for_timeout(900)
    print(lang, "banner:", page.evaluate("[...document.querySelectorAll('[role=alert]')].map(e=>e.textContent.slice(0,90)+'|h='+e.hidden).join(' ;; ')"), "| posts:", POSTS)
    page.evaluate("var r=document.querySelector('[data-row=free_text]');r&&r.scrollIntoView({block:'center'})")
    page.wait_for_timeout(300)
    print(lang, "error shown:", page.evaluate("(e=>e?e.textContent+' hidden='+e.hidden:'none')(document.querySelector('[data-err=free_text]'))"))
    page.screenshot(path=str(out / ("A-" + lang + "-refused.png")))
    ctx.close()
br.close()
pw.stop()
srv.shutdown()
