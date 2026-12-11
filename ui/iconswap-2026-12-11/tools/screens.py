"""Chup vai man that 390px (bo cl sang) tu DB tam. Dung: screens.py <repo> <out_dir> <tag>   (tag = truoc | sau)"""
import os, pathlib, sys, tempfile, threading
REPO, OUT, TAG = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
_tmp = tempfile.mkdtemp(prefix="iconswap_")
os.environ["BOT_DB_PATH"] = os.path.join(_tmp, "s.db")
os.environ["GROUPGATE_ENABLED"] = "0"
for p in (REPO, REPO / "webapp"):
    sys.path.insert(0, str(p))
from core import config  # noqa
assert os.path.abspath(config.DB_PATH).startswith(os.path.abspath(_tmp))
import db  # noqa
import server  # noqa
server.DEV_MODE = True
from db import gate as _gate  # noqa
_gate.feature_refusal = lambda *a, **k: None   # man /m/ can goi Premium: bo cong de chup
FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.__links=[];window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'light',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,
openLink:function(u){},openTelegramLink:function(u){},showConfirm:function(m,cb){cb&&cb(true)},showAlert:n,isExpanded:true}}})();"""
BROKER = 7101
db.init_db()
db.get_or_create_broker(BROKER, "iconswap", "Shots")
db.update_broker(BROKER, display_name="Tran Minh Khoa", phone="0905123456", zalo="0905123456", status="active")


def lst(name, price, status="submitted"):
    lid = db.create_listing(BROKER, status=status, raw_text=name, missing_fields=[], parsed={
        "district": "Son Tra", "building_name": name, "bedrooms": 2.0, "bathrooms": 2.0, "area_m2": 70.0,
        "price_vnd": price, "property_type": "apartment", "floor_number": 9, "furnishing": "full",
        "amenities": ["Ho boi", "Thang may", "Phong gym", "Bai do xe", "Ban cong", "Wifi"], "description": "Can ho sang, gan bien. " * 8})
    db.update_listing(lid, photo_urls=[f"/media/{lid}-{i}.jpg" for i in range(4)])
    return lid


a, b = lst("Azura", 9e6), lst("Monarchy", 12.5e6)
tok_detail = db.create_share_page(BROKER, [b])
tok_list = db.create_share_page(BROKER, [a, b])
from db import broker_page as _bp  # noqa
_bp.get_or_create_page(BROKER)
slug = _bp.get_page(BROKER)["slug"]
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]
q = "?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % BROKER
SCREENS = [("s-chi-tiet", f"/s/{tok_detail}"), ("m-trang-moi-gioi", f"/m/{slug}"),
           ("v3-cai-dat", f"/v3/settings{q}"), ("v3-chi-tiet-can", f"/v3/listings/{b}{q}")]
from playwright.sync_api import sync_playwright  # noqa
OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for scheme in ("light", "dark"):
        ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme=scheme, is_mobile=True, has_touch=True)
        ctx.route("**/telegram-web-app.js", lambda r, s=scheme: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % s)))
        ctx.route("**/media/**", lambda r: r.fulfill(status=200, content_type="image/svg+xml", body='<svg xmlns="http://www.w3.org/2000/svg" width="4" height="3"><rect width="4" height="3" fill="#8a8678"/></svg>'))
        for name, path in SCREENS:
            pg = ctx.new_page()
            try:
                pg.goto(base + path, wait_until="domcontentloaded")
                pg.wait_for_timeout(3500)
                pg.screenshot(path=str(OUT / f"{name}-{TAG}-{scheme}.png"))
                print(name, scheme, "ok", pg.url[:50])
            except Exception as e:
                print(name, scheme, "LOI", str(e)[:150])
            pg.close()
    br.close()

