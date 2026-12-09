"""RFORM5 09/12: do thoi gian tu luc mo form «Tao nhu cau» toi luc ban do Google hien (che do dynamic), co do tre mang MO PHONG.
Mang gia lap: moi /api/renter/* tre LAT ms (mac dinh 150), gmap-near.js tre LAT ms, script Google (gia) tre GM ms (mac dinh 500).
Chay: python ui/rform5-2026-12-09/measure_map.py [truoc|sau]   (truoc: ORIG=<thu muc chua ban goc>)
KHONG phai so do tren may that: khong co khoa Google that trong moi truong nay."""
import sys, os, re, json, asyncio, threading, time, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "webapp")); sys.path.insert(0, str(ROOT / "tests"))
import _layout  # noqa
from test_v3fix_post import FAKE_TG
from playwright.async_api import async_playwright
from core import config
import db, server

LAT = int(os.environ.get("LAT", "150")) / 1000
GM = int(os.environ.get("GM", "500")) / 1000
config.DB_PATH = os.path.join(tempfile.mkdtemp(), "m.db")
server.DEV_MODE = True
db.init_db()
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]
FAKE_GMAPS = ("(function(){function L(){return {remove:function(){}}}window.google={maps:{Map:function(el,o){this.addListener=L;this.fitBounds=function(){};"
              "var r=document.createElement('div');r.className='gm-style';r.style.cssText='position:absolute;inset:0;background:#cde';el.appendChild(r)},"
              "Marker:function(){this.addListener=L;this.setMap=function(){};this.setPosition=function(){}},Circle:function(){this.setMap=function(){};this.setCenter=function(){};"
              "this.setRadius=function(){};this.getBounds=function(){return {}}},SymbolPath:{CIRCLE:0}}};setTimeout(function(){window.__tnGmapReady&&window.__tnGmapReady()},5)})();")


async def main(tag):
    from renter import renter_create, renter_text
    log = []
    DRAFT = renter_create.draft_page(777000111, time.time()); DRAFT["lang"] = "en"; DRAFT["texts"] = renter_create._texts("en")   # tinh san: tinh trong luc do thi chan vong lap su kien
    async with async_playwright() as pw:
        br = await pw.chromium.launch(headless=True)
        ctx = await br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, color_scheme="dark")
        await ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'dark'")))

        async def gm(r):
            log.append(("google js requested", time.time()))
            await asyncio.sleep(GM)
            await r.fulfill(status=200, content_type="application/javascript", body=FAKE_GMAPS)
        await ctx.route(re.compile(r"maps\.googleapis\.com/maps/api/js"), gm)

        async def gscript(r):
            log.append(("gmap-near.js requested", time.time()))
            resp = await r.fetch()
            await asyncio.sleep(LAT)
            await r.fulfill(response=resp)
        await ctx.route(re.compile(r"/v3/gmap-near\.js"), gscript)

        async def api(r):
            p = r.request.url.split("?", 1)[0]
            name = p.split("/api/renter/")[-1]
            log.append(("api " + name + " requested", time.time()))
            await asyncio.sleep(LAT)
            if name == "near/mapmode":
                body = {"mode": "dynamic", "key": "K", "center": [16.04, 108.2]}
            elif name == "draft":
                body = DRAFT
            elif name.startswith("texts"):
                body = {"texts": renter_create._texts("en")}
            else:
                body = {}
            await r.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))
        await ctx.route(re.compile(r"/api/renter/"), api)
        if os.environ.get("ORIG"):
            d = Path(os.environ["ORIG"])
            await ctx.route(re.compile(r"/v3/renter3\.css"), lambda r: r.fulfill(status=200, content_type="text/css", body=(d / "renter3.orig.css").read_text(encoding="utf-8")))
            await ctx.route(re.compile(r"/v3/pages-r3-request\.js"), lambda r: r.fulfill(status=200, content_type="application/javascript", body=(d / "pages-r3-request.orig.js").read_text(encoding="utf-8")))
        page = await ctx.new_page()
        if os.environ.get("ALLREQ"):
            page.on("request", lambda rq: log.append(("req " + rq.url.split("?")[0].replace(base, ""), time.time())))
        await page.add_init_script("window.__m=[];new MutationObserver(function(){var e=document.querySelector('[data-create-state]');var v=e&&e.getAttribute('data-create-state');if(v!==window.__lv){window.__lv=v;window.__m.push([v,Math.round(performance.now())])}}).observe(document,{subtree:true,childList:true,attributes:true})")
        t0 = time.time()
        await page.goto(base + "/v3/request/new?demo=1", wait_until="commit")
        await page.wait_for_selector("[data-create-state=form]", timeout=20000)
        t_form = time.time() - t0
        await page.wait_for_selector("[data-near-gmap-slot] .gm-style", timeout=20000)
        t_map = time.time() - t0
        if os.environ.get("ALLREQ"): print("states", await page.evaluate("window.__m"))
        await br.close()
    print("[%s] LAT=%dms GM=%dms (mo phong)  form hien: %.2fs  ban do hien: %.2fs  (ban do sau form: %.2fs)" % (tag, LAT * 1000, GM * 1000, t_form, t_map, t_map - t_form))
    for name, t in log:
        print("   +%.2fs %s" % (t - t0, name))

asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "sau"))
srv.shutdown()
