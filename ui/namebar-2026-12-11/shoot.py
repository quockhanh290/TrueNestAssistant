"""NAMEBAR 11/12: chup man that 390px tu DB tam (bo cl, sang + toi).
Dung (tu goc repo): python -X utf8 ui/namebar-2026-12-11/shoot.py ui/namebar-2026-12-11
Man: Cai dat > Bai dang (Free khoa cong tac logo, Premium mo), man soan bai co dai anh + «Tai ca».
Them: anh co dai ten that do may chu ve (kem + trong) qua dung API /api/namedphoto/<token>."""
import os
import pathlib
import sys
import tempfile
import threading
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else REPO / "ui" / "namebar-2026-12-11")
_tmp = tempfile.mkdtemp(prefix="namebar_shot_")
os.environ["BOT_DB_PATH"] = os.path.join(_tmp, "s.db")
os.environ["PHOTO_DIR"] = os.path.join(_tmp, "photos")
os.environ["GROUPGATE_ENABLED"] = "0"
for p in (REPO, REPO / "webapp"):
    sys.path.insert(0, str(p))
from core import config  # noqa: E402
assert os.path.abspath(config.DB_PATH).startswith(os.path.abspath(_tmp))
import db  # noqa: E402
import server  # noqa: E402
from media import photos  # noqa: E402
server.DEV_MODE = True
server.BOT_TOKEN = "123456:namebar-shot"
FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'light',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,
downloadFile:function(o,cb){window.__dl=(window.__dl||[]).concat([o]);cb&&cb(true)},
openLink:function(u){},openTelegramLink:function(u){},showConfirm:function(m,cb){cb&&cb(true)},showAlert:n,isExpanded:true}}})();"""
FREE, PREM = 7201, 7202
db.init_db()
os.makedirs(photos.get_photo_dir(), exist_ok=True)
for uid, name in ((FREE, "Nguyễn Thị Ánh Tuyết"), (PREM, "Trần Minh Khoa")):
    db.get_or_create_broker(uid, "nb%d" % uid, name)
    db.update_broker(uid, display_name=name, phone="0905123456", status="active")
db.set_tier(PREM, "premium")
SRC = [REPO / "ui/mock-dupcompare-2026-11-12/img/3137fef3_0.jpg", REPO / "ui/mock-dupcompare-2026-11-12/img/fa57ae3f_0.jpg"]


def listing(uid):
    lid = db.create_listing(uid, status="submitted", raw_text="Azura 2PN", missing_fields=[], parsed={
        "district": "Sơn Trà", "building_name": "Azura", "bedrooms": 2.0, "price_vnd": 12_500_000, "property_type": "apartment"})
    import uuid
    for src in SRC:
        name = uuid.uuid4().hex + ".jpg"
        (pathlib.Path(photos.get_photo_dir()) / name).write_bytes(src.read_bytes())
        db.add_photo_url(lid, "/media/" + name)
    db.save_post(lid, "Cho thuê căn hộ Azura 2PN, Sơn Trà. Giá 12,5 triệu/tháng.", "vi")
    return lid


lf, lp = listing(FREE), listing(PREM)
from db import broker_page  # noqa: E402
broker_page.get_or_create_page(PREM)
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]


def q(uid):
    return "?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % uid


SCREENS = [("01-cai-dat-bai-dang-free", "/v3/settings/post" + q(FREE), 1400),
           ("02-cai-dat-bai-dang-premium", "/v3/settings/post" + q(PREM), 1400),
           ("03-soan-bai-anh-kem-bai", "/v3/listings/%s/post" % lf + q(FREE), 844)]
from playwright.sync_api import sync_playwright  # noqa: E402
OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for scheme in ("light", "dark"):
        ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme=scheme, is_mobile=True, has_touch=True)
        ctx.route("**/telegram-web-app.js", lambda r, s=scheme: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % s)))
        for name, path, h in SCREENS:
            pg = ctx.new_page()
            pg.set_viewport_size({"width": 390, "height": h})
            pg.goto(base + path, wait_until="domcontentloaded")
            pg.wait_for_timeout(3500)
            pg.screenshot(path=str(OUT / f"{name}-{scheme}.png"))
            if name.startswith("03") and scheme == "light":
                pg.click("[data-named-all]")
                pg.wait_for_timeout(1500)
                dl = pg.evaluate("window.__dl || []")
                print("downloadFile goi:", [d.get("file_name") for d in dl])
                for i, d in enumerate(dl[:2], 1):
                    data = urllib.request.urlopen(d["url"]).read()        # cung URL Telegram se tai, khong header
                    (OUT / f"04-anh-tai-ve-free-kem-{i}.jpg").write_bytes(data)
            print(name, scheme, "ok")
            pg.close()
    br.close()
# Premium, kieu trong, logo tat: anh do may chu ve qua dung API
db.update_post_settings(PREM, {"photo_namebar_style": "trong", "photo_namebar_brand": False})
from webapp import photo_namebar as N  # noqa: E402
for i, it in enumerate(N.listing_items(PREM, lp, server.BOT_TOKEN), 1):
    (OUT / f"05-anh-tai-ve-premium-trong-tat-logo-{i}.jpg").write_bytes(urllib.request.urlopen(base + it["url"]).read())
db.update_post_settings(PREM, {"photo_namebar_brand": True})
for i, it in enumerate(N.listing_items(PREM, lp, server.BOT_TOKEN), 1):
    (OUT / f"06-anh-tai-ve-premium-trong-co-logo-{i}.jpg").write_bytes(urllib.request.urlopen(base + it["url"]).read())
for i, it in enumerate(N.listing_items(FREE, lf, server.BOT_TOKEN), 1):
    (OUT / f"04-anh-tai-ve-free-kem-{i}.jpg").write_bytes(urllib.request.urlopen(base + it["url"]).read())
from db import namebar  # noqa: E402
print("dem luot tai:", namebar.download_counts(30))
