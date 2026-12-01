"""Chup 4-5 man mini app (code v3 that, server that + DB tam) cho demo landing b1.
Ra: app_shots/app-b1{a,b,c,d,e}[-toi].jpg, 600x1298 (390x844 x 1.5385), JPEG q80.
Chay: PYTHONIOENCODING=utf-8 python ui/mock-landing-2026-11-29/v4/shoot_app_b1.py
Khong phai test; khong sua ma san pham. Anh ngoai (img.test) duoc doi sang tep that trong ui/mock-renter-2026-11-08/_base/img.
"""
import io, os, sys, tempfile, threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "webapp")]
IMG_DIR = ROOT / "ui" / "mock-renter-2026-11-08" / "_base" / "img"
OUT = Path(__file__).resolve().parent / "app_shots"
OUT.mkdir(parents=True, exist_ok=True)
PHOTOS = ["l2-2", "l3-2", "l4-1", "l3-1"]
BROKER = 790425
W, H, SCALE = 390, 844, 600 / 390

from core import config
import db
import server
from PIL import Image
from playwright.sync_api import sync_playwright

config.DB_PATH = os.path.join(tempfile.mkdtemp(prefix="b1shots"), "b1.db")
config.WEBAPP_URL = "https://app.truenest.example"
server.DEV_MODE = True
db.init_db()
db.get_or_create_broker(BROKER, "demo", "Demo")
db.update_broker(BROKER, name="Hoàng Anh", display_name="Hoàng Anh", phone="0905123456", zalo="0905123456", status="active")
lid, _ = db.create_listing(
    BROKER, raw_text="Cho thuê căn hộ 2PN Sơn Trà, 65m², full nội thất, 12tr/tháng, gần biển Mỹ Khê",
    status="submitted",
    photos=[{"id": "p%d" % i, "web_url": "https://img.test/%s.jpg" % n} for i, n in enumerate(PHOTOS)],
    parsed={"price_vnd": 12_000_000, "bedrooms": 2, "bathrooms": 2, "district": "Sơn Trà", "street": "Võ Nguyên Giáp",
            "property_type": "apartment", "area_m2": 65, "furnishing": "full", "primary_phone": "0905123456",
            "available_from": "2026-11-20", "min_lease_months": 6, "deposit_months": 1, "pet_policy": "allowed",
            "floor_number": 12, "electricity_price": 3500, "water_price": 100000},
    lenient=True)
from db import listing_rules
print("missing:", listing_rules.critical_missing_fields(db.get_listing(lid)))
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d" % srv.server_address[1]

FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'%SCHEME%',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,
openLink:n,openTelegramLink:n,showConfirm:function(m,cb){cb&&cb(true)},showAlert:n,isExpanded:true}}})();"""
CLIP = "try{Object.defineProperty(navigator,'clipboard',{value:{writeText:function(){return Promise.resolve()}},configurable:true})}catch(e){}"


def ctx_for(br, scheme, tg=True):
    ctx = br.new_context(viewport={"width": W, "height": H}, has_touch=True, is_mobile=True,
                         device_scale_factor=SCALE, color_scheme=scheme)
    ctx.add_init_script(CLIP)
    if tg:
        ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                                 body=FAKE_TG.replace("%SCHEME%", scheme)))

    def photo(route):
        name = route.request.url.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        route.fulfill(status=200, content_type="image/jpeg", body=(IMG_DIR / (name + ".jpg")).read_bytes())
    ctx.route("https://img.test/**", photo)
    return ctx


def save(page, name, scheme):
    png = page.screenshot(type="png")
    im = Image.open(io.BytesIO(png)).convert("RGB")
    if im.size != (600, 1298):
        im = im.resize((600, 1298), Image.LANCZOS)
    fn = OUT / (name + ("-toi" if scheme == "dark" else "") + ".jpg")
    im.save(fn, "JPEG", quality=80)
    print("ok", fn.name, im.size, fn.stat().st_size)


def goto(page, path):
    sep = "&" if "?" in path else "?"
    page.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (BASE, path, sep, BROKER),
              wait_until="domcontentloaded")
    page.wait_for_timeout(2200)


def scroll_end(page):
    page.evaluate("""()=>{window.scrollTo(0,1e6);document.querySelectorAll('*').forEach(e=>{if(e.scrollHeight>e.clientHeight+40&&/(auto|scroll)/.test(getComputedStyle(e).overflowY))e.scrollTop=1e6})}""")
    page.wait_for_timeout(600)


from db import copylink
token = None
with sync_playwright() as p:
    br = p.chromium.launch()
    for scheme in ("light", "dark"):
        ctx = ctx_for(br, scheme)
        pg = ctx.new_page()
        goto(pg, "/listings?ids=%s" % lid); save(pg, "app-b1a", scheme)
        goto(pg, "/listings/%s" % lid); save(pg, "app-b1b", scheme)
        pg.locator("[data-copy-link]").first.evaluate("e=>e.scrollIntoView({block:'center'})"); pg.wait_for_timeout(600)
        save(pg, "app-b1c", scheme)
        # anh dai (cuon muot trong demo): trang chi tiet dung het chieu cao, an thanh nut day; luu vi tri cuon cua b1c
        y1 = pg.evaluate("()=>window.scrollY||document.scrollingElement.scrollTop||0")
        for el in ("[data-copy-link]",):
            pass
        sh = pg.evaluate("()=>Math.max(document.documentElement.scrollHeight,document.body.scrollHeight)")
        pg.evaluate("()=>{document.querySelectorAll('*').forEach(e=>{const s=getComputedStyle(e);if(s.position==='fixed'&&e.getBoundingClientRect().bottom>=innerHeight-4)e.style.visibility='hidden'})}")
        pg.set_viewport_size({"width": W, "height": int(sh)}); pg.wait_for_timeout(2500); sh2 = pg.evaluate("()=>Math.max(document.documentElement.scrollHeight,document.body.scrollHeight)"); print("sh", sh, sh2)
        pg.evaluate("()=>window.scrollTo(0,0)")
        y1 = pg.evaluate("()=>{const r=document.querySelector('[data-copy-link]').getBoundingClientRect();return Math.max(0,r.top+scrollY+r.height/2-%d/2)}" % H)
        png = pg.screenshot(type="png"); tim = Image.open(io.BytesIO(png)).convert("RGB")
        tw = 600; th = round(tim.size[1] * tw / tim.size[0]); tim = tim.resize((tw, th), Image.LANCZOS)
        tim.save(OUT / ("app-b1t" + ("-toi" if scheme == "dark" else "") + ".jpg"), "JPEG", quality=78)
        import json as _j
        (OUT / ("tall-toi.json" if scheme == "dark" else "tall.json")).write_text(_j.dumps({"h": th, "y1": round(y1 * tw / W), "page": int(sh)}), encoding="utf-8")
        print("tall", tim.size, "y1", y1, "page", sh)
        pg.set_viewport_size({"width": W, "height": H}); pg.wait_for_timeout(300)
        if pg.locator("[data-copy-link]").count():
            pg.locator("[data-copy-link]").first.click(); pg.wait_for_timeout(500); save(pg, "app-b1d", scheme)
        else:
            print("KHONG co nut data-copy-link")
        if token is None:
            r = copylink.listing_link(BROKER, lid)
            print("link:", r.get("ok"), r.get("url"), r.get("refusal"))
            token = r["token"]
        ctx.close()
        ctx = ctx_for(br, scheme, tg=False)
        pg = ctx.new_page()
        pg.goto("%s/s/%s?lang=vi" % (BASE, token), wait_until="domcontentloaded")
        pg.wait_for_timeout(2200)
        save(pg, "app-b1e", scheme)
        ctx.close()
    br.close()
srv.shutdown()
