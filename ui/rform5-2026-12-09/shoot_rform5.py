"""RFORM5 09/12: chup 390px toi, vi + en, cac man khach thue da sua. Chay: python ui/rform5-2026-12-09/shoot_rform5.py [truoc|sau]
Bien moi truong: GM_DELAY (ms tre script Google Maps gia), MAPMODE=static|dynamic, DBG=1 (in console)."""
import sys, os, re, json, threading, time, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "webapp")); sys.path.insert(0, str(ROOT / "tests"))
import _layout  # noqa
from test_v3fix_post import FAKE_TG
from playwright.sync_api import sync_playwright
from core import config
import db, server

tag = sys.argv[1] if len(sys.argv) > 1 else "sau"
out = Path(__file__).parent / tag
out.mkdir(exist_ok=True)
config.DB_PATH = os.path.join(tempfile.mkdtemp(), "r.db")
server.DEV_MODE = True
db.init_db()
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]
GM_DELAY = int(os.environ.get("GM_DELAY", "0"))
FAKE_GMAPS = ("(function(){function L(){return {remove:function(){}}}window.google={maps:{Map:function(el,o){this.addListener=L;"
              "this.fitBounds=function(){};var r=document.createElement('div');r.className='gm-style';r.style.cssText='position:absolute;inset:0;background:#cde';"
              "el.appendChild(r)},Marker:function(){this.addListener=L;this.setMap=function(){};this.setPosition=function(){}},"
              "Circle:function(){this.setMap=function(){};this.setCenter=function(){};this.setRadius=function(){};this.getBounds=function(){return {}}},"
              "SymbolPath:{CIRCLE:0}}};setTimeout(function(){window.__tnGmapReady&&window.__tnGmapReady()},20)})();")
PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360f8cfc0000003010100c9fe92ef0000000049454e44ae426082")
pw = sync_playwright().start()
br = pw.chromium.launch(headless=True)


def mk(lang, mode):
    ctx = br.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2, color_scheme="dark")
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'dark'")))

    def gm(r):
        time.sleep(GM_DELAY / 1000)
        r.fulfill(status=200, content_type="application/javascript", body=FAKE_GMAPS)
    ctx.route(re.compile(r"maps\.googleapis\.com/maps/api/js"), gm)
    ctx.route(re.compile(r"/near-map\.png"), lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))

    def api(route):
        p = route.request.url.split("?", 1)[0]
        if p.endswith("/api/renter/near/mapmode") and mode == "dynamic":
            return route.fulfill(status=200, content_type="application/json", body=json.dumps({"mode": "dynamic", "key": "K", "center": [16.04, 108.2]}))
        if p.endswith("/api/renter/near/map"):
            return route.fulfill(status=200, content_type="application/json", body=json.dumps({"map": {"url": "/near-map.png", "m_per_pct": 118}}))
        route.continue_()
    ctx.route(re.compile(r"/api/renter/near"), api)

    def me(route):
        from renter import renter_text
        body = {"lang": lang, "server_lang": lang, "texts": renter_text.hub_texts(lang), "request": None, "requests": [], "today": [], "rows": [],
                "privacy": None, "renter_name": None, "offers_card": None, "profile_path": None, "sponsored": None, "sponsored_texts": {}}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))
    ctx.route(re.compile(r"/api/renter/me"), me)

    def draft(route):
        from renter import renter_create
        body = renter_create.draft_page(777000111, time.time())
        body["lang"] = lang
        body["texts"] = renter_create._texts(lang)
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))
    ctx.route(re.compile(r"/api/renter/draft"), draft)
    if os.environ.get("ORIG"):   # ORIG=<thu muc chua renter3.orig.css + pages-r3-request.orig.js>: dung ban truoc khi sua de do "truoc"
        d = Path(os.environ["ORIG"])
        ctx.route(re.compile(r"/v3/renter3\.css"), lambda r: r.fulfill(status=200, content_type="text/css", body=(d / "renter3.orig.css").read_text(encoding="utf-8")))
        ctx.route(re.compile(r"/v3/pages-r3-request\.js"), lambda r: r.fulfill(status=200, content_type="application/javascript", body=(d / "pages-r3-request.orig.js").read_text(encoding="utf-8")))
    return ctx


if __name__ == "__main__":
    for lang in ("en", "vi"):
        ctx = mk(lang, os.environ.get("MAPMODE", "static"))
        page = ctx.new_page()
        page.on("console", lambda m: print("CONSOLE", m.text[:150]) if os.environ.get("DBG") else None)
        page.goto(base + "/v3/me?demo=1&lang=" + lang)
        page.wait_for_selector("[data-me-state]", timeout=15000)
        page.wait_for_timeout(800)
        page.screenshot(path=str(out / ("me-empty-" + lang + ".png")))
        page.click("[data-me-row=privacy]")
        page.wait_for_timeout(1200)
        print(lang, "after privacy click ->", page.evaluate("location.pathname+location.search+location.hash"),
              page.evaluate("document.body.innerText.slice(0,200)").replace("\n", " | "))
        page.screenshot(path=str(out / ("privacy-" + lang + ".png")))
        page.goto(base + "/v3/request/new?demo=1&lang=" + lang)
        page.wait_for_selector("[data-create-state=form]", timeout=15000)
        page.wait_for_timeout(1500)
        page.screenshot(path=str(out / ("form-top-" + lang + ".png")))
        print(lang, "chips ngan sach: tops", page.evaluate("[...document.querySelectorAll('[data-create-quick] button')].map(b=>Math.round(b.getBoundingClientRect().top))"),
              "scrollW/clientW", page.evaluate("(e=>[e.scrollWidth,e.clientWidth])(document.querySelector('[data-create-quick]'))"))
        print(lang, "chips phong ngu: tops", page.evaluate("[...document.querySelectorAll('[data-row=accepted_bedrooms] .seg > button')].map(b=>Math.round(b.getBoundingClientRect().top))"))
        print(lang, "padding trai (the ngan sach / phong ngu)", page.evaluate("['max_price','accepted_bedrooms'].map(n=>{var r=document.querySelector('[data-row='+n+']').getBoundingClientRect(),i=document.querySelector('[data-row='+n+'] input,[data-row='+n+'] .seg button').getBoundingClientRect();return Math.round(i.left-r.left)})"))
        page.click("[data-create-more]")
        page.wait_for_timeout(400)
        print(lang, "khoi More: nhan Toi thieu =", page.evaluate("document.querySelector('[data-row=min_price] .tn-fr__lb').textContent"),
              "| radius than", page.evaluate("getComputedStyle(document.querySelector('[data-create-more-body]')).borderRadius"),
              "| khe giua the va than", page.evaluate("Math.round(document.querySelector('[data-create-more-body]').getBoundingClientRect().top-document.querySelector('[data-create-more]').getBoundingClientRect().bottom)"),
              "| min_price rong/than", page.evaluate("(a=>[Math.round(a.querySelector('input').getBoundingClientRect().width),Math.round(a.closest('.tn-fg').getBoundingClientRect().width)])(document.querySelector('[data-row=min_price]'))"))
        page.evaluate("document.querySelector('[data-create-more]').scrollIntoView({block:'start'});window.scrollBy(0,-70)")
        page.wait_for_timeout(300)
        page.screenshot(path=str(out / ("form-more-" + lang + ".png")))
        page.evaluate("window.scrollTo(0,document.body.scrollHeight)")
        page.wait_for_timeout(300)
        page.screenshot(path=str(out / ("form-bottom-" + lang + ".png")))
        ctx.close()
    br.close()
    pw.stop()
    srv.shutdown()
