"""PENDSKIP lượt 2: chụp màn Cần xem v3 (390x844, scale 2) có mục «Để sau lúc HH:MM».

Máy chủ thật + DB tạm: gieo 3 căn nháp thiếu trường, để sau câu hỏi của một căn bằng sổ pending_asks thật,
trang gọi /api/canxem thật (review_queue.list_items). Bốn trạng thái (đang tải, rỗng, lỗi mạng, hết phiên 401)
chặn /api/canxem bằng Playwright.  Chạy: python ui/pendskip-canxem-2026-12-04/shoot.py  (ra png/)
"""
import os
import re
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "png"
BROKER = 790426
sys.path.insert(0, str(ROOT / "webapp"))
sys.path.insert(0, str(ROOT))

FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'%SCHEME%',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,
openLink:n,openTelegramLink:n,showConfirm:function(m,cb){cb&&cb(true)},showAlert:n,isExpanded:true}}})();"""

DRAFTS = [  # (chữ bài, parsed) - thiếu quận + phòng tắm / thiếu giá ...
    ("Cho thuê căn hộ 2PN Luxury 12tr", {"price_vnd": 12_000_000, "bedrooms": 2, "property_type": "apartment",
                                         "furnishing": "full", "primary_phone": "0905123456"}),
    ("Studio Sunrise Home 6tr", {"price_vnd": 6_000_000, "bedrooms": 1, "property_type": "studio",
                                 "primary_phone": "0905123456"}),
    ("Nhà 3PN Riverside 25tr", {"price_vnd": 25_000_000, "bedrooms": 3, "district": "Sơn Trà",
                                "property_type": "house", "primary_phone": "0905123456"}),
]


def seed():
    import db
    from db import pending_asks
    db.init_db()
    db.get_or_create_broker(BROKER, "pendskip", "PENDSKIP")
    db.update_broker(BROKER, name="Môi giới Thử", phone="0901234567", status="active", pronoun="anh")
    ids = []
    for i, (raw, parsed) in enumerate(DRAFTS):
        lid, _ = db.create_listing(BROKER, raw_text=raw, status="draft", parsed=parsed, lenient=True)
        ids.append(lid)
        time.sleep(0.01)
    ask = pending_asks.open_ask(BROKER, "field", "Căn ở quận/khu vực nào ạ?\nCăn có mấy phòng tắm ạ?",
                                ref_id=ids[0], detail={"fields": ["district", "bathrooms"], "post": DRAFTS[0][0]},
                                asked_at=time.time() - 3600)
    pending_asks.mark_skipped(ask, "button")
    return ids


def main():
    tmp = tempfile.mkdtemp(prefix="pendskip-shoot-")
    from core import config
    config.DB_PATH = os.path.join(tmp, "shoot.db")
    import server
    server.DEV_MODE = True
    seed()
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % srv.server_address[1]
    from playwright.sync_api import sync_playwright
    OUT.mkdir(exist_ok=True)
    shots = [("01-can-xem-de-sau", "data", s) for s in ("light", "dark")] + [
        ("02-dang-tai", "loading", "light"), ("03-rong", "empty", "light"),
        ("04-loi-mang", "error", "light"), ("05-het-phien-401", "401", "light")]
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, mode, scheme in shots:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                      device_scale_factor=2, color_scheme=scheme)
            tg = FAKE_TG.replace("%SCHEME%", scheme)
            def tg_js(route):
                route.fulfill(status=200, content_type="application/javascript", body=tg)
            ctx.route("**/telegram-web-app.js", tg_js)
            held = []

            def api(route):   # one parameter: Playwright passes the request to a second one
                if re.search(r"/api/canxem(\?|$)", route.request.url):
                    if mode == "loading":
                        held.append(route); return
                    if mode == "error":
                        route.abort("failed"); return
                    if mode == "401":
                        route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}'); return
                    if mode == "empty":
                        route.fulfill(status=200, content_type="application/json", body='{"items":[],"count":0}'); return
                route.continue_()
            ctx.route(re.compile(r"/api/"), api)
            page = ctx.new_page()
            page.goto("%s/v3/canxem?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (base, BROKER),
                      wait_until="domcontentloaded")
            page.wait_for_timeout(900 if mode == "loading" else 1800)
            f = OUT / ("%s-%s.png" % (name, "sang" if scheme == "light" else "toi"))
            page.screenshot(path=str(f))
            if mode == "data":
                print("label:", page.locator(".cx-later").all_inner_texts())
            ctx.close()
            print("ok", f.name)
        browser.close()
    srv.shutdown()


if __name__ == "__main__":
    main()
