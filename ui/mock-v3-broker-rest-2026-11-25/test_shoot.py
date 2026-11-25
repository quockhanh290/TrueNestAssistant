"""Chup anh 390x844 cua CODE v3 hien co cho 7 route chua co mau (xin Khanh duyet 25/11).

Khong phai test cong kiem: chi chup. Server that + DB tam (khung, ho so, tuy chon), con API cua 7 man
thi chan bang Playwright va tra du lieu gia theo hinh may chu (lay tu tests/test_v3_n2.py, test_v3_n3.py,
lam day them anh/ten). Anh can: anh that trong ui/mock-renter-2026-11-08/_base/img.
Chay: python -m pytest ui/mock-v3-broker-rest-2026-11-25/test_shoot.py -q -p no:cacheprovider
"""
import json
import re
import sys
import threading
import time
import zlib
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / __import__("os").environ.get("V3REST_OUT", "png")  # png-sua: anh sau khi sua 7 cho
IMG_DIR = ROOT / "ui" / "mock-renter-2026-11-08" / "_base" / "img"
IMGS = sorted(p for p in IMG_DIR.glob("*.jpg") if p.stat().st_size > 30_000)  # bo anh mau phang (l5, l6)
BROKER = 790425
LOG = []

FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'%SCHEME%',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,
openLink:n,openTelegramLink:n,showConfirm:function(m,cb){cb&&cb(true)},showAlert:n,isExpanded:true}}})();"""

NOW = int(time.time())


def img(name):
    return "https://img.test/%s.jpg" % name


def photos(name, k=1):
    return [{"thumbnail": img("%s-%d" % (name, i)), "web_url": img("%s-%d" % (name, i))} for i in range(k)]


# ---- Khach + can: gieo vao DB tam, may chu that tra du lieu ------------------------------------
LISTINGS = [  # (khoa, chu tin, parsed)
    ("l1", "2PN Hồ Xuân Hương 10.5tr", {"price_vnd": 10_500_000, "bedrooms": 2, "bathrooms": 2, "district": "Sơn Trà",
                                         "street": "Hồ Xuân Hương", "property_type": "apartment", "area_m2": 72, "furnishing": "full"}),
    ("l2", "2PN Võ Nguyên Giáp 11.8tr", {"price_vnd": 11_800_000, "bedrooms": 2, "bathrooms": 1, "district": "Sơn Trà",
                                          "street": "Võ Nguyên Giáp", "property_type": "apartment", "area_m2": 68, "furnishing": "full"}),
    ("l3", "2PN Ngô Quyền 9.5tr", {"price_vnd": 9_500_000, "bedrooms": 2, "bathrooms": 1, "district": "Sơn Trà",
                                    "street": "Ngô Quyền", "property_type": "apartment", "area_m2": 60, "furnishing": "basic"}),
    ("l4", "2PN Phạm Văn Đồng 12tr", {"price_vnd": 12_000_000, "bedrooms": 2, "bathrooms": 2, "district": "Sơn Trà",
                                       "street": "Phạm Văn Đồng", "property_type": "apartment", "area_m2": 80, "furnishing": "full"}),
    ("l5", "Studio Nguyễn Văn Linh 7tr", {"price_vnd": 7_000_000, "bedrooms": 1, "bathrooms": 1, "district": "Hải Châu",
                                           "street": "Nguyễn Văn Linh", "property_type": "studio", "area_m2": 35, "furnishing": "full"}),
    ("l6", "3PN Mỹ Khê hồ bơi 24tr", {"price_vnd": 24_000_000, "bedrooms": 3, "bathrooms": 3, "district": "Sơn Trà",
                                       "street": "Võ Văn Kiệt", "property_type": "villa", "area_m2": 160, "furnishing": "full"}),
]
CLIENT_SEED = [  # (khoa, ten, so, muc gap, trang thai, yeu cau, ghi chu)
    ("c1", "Nguyễn Thị Lan", "0905111222", "urgent", "new",
     {"min_price": 8_000_000, "max_price": 12_000_000, "bedrooms": 2, "district": "Sơn Trà", "property_type": "apartment",
      "move_in_date": "2026-12-01", "lease_months": 12}, "Khách thích tầng cao, cần chỗ để xe máy."),
    ("c2", "Trần Văn Minh", "", "normal", "new", {"max_price": 8_000_000, "bedrooms": 1, "district": "Hải Châu"}, ""),
    ("c4", "David Kim", "0935777888", "normal", "sent", {"max_price": 25_000_000, "bedrooms": 3, "district": "Sơn Trà"}, ""),
    ("c5", "Phạm Thu Thảo", "0914222333", "normal", "new",
     {"max_price": 15_000_000, "bedrooms": 3, "district": "Ngũ Hành Sơn", "property_type": "house"}, ""),
    ("c3", "Lê Thị Hoa", "0905333444", "normal", "cancelled", {"max_price": 10_000_000, "bedrooms": 2, "district": "Sơn Trà"}, ""),
]
MATCH_EMPTY = {"items": [], "total": 0, "empty_state": "no_match", "empty_title": "Chưa có căn khớp", "stale_count": 0}

# ---- Can xem -----------------------------------------------------------------------------------
CX_ITEMS = [
    {"kind": "draft", "id": "d1", "group": "draft", "title": "Nháp 2PN Sơn Trà", "sub": "Thiếu giá thuê", "received_at": NOW - 600,
     "expires_at": None, "photo_count": 3, "thumb": img("d1")},
    {"kind": "dup", "id": "u1", "group": "dup", "title": "Tin trùng 2PN Mỹ Khê", "sub": "Giống căn #L5", "received_at": NOW - 1200,
     "expires_at": NOW + 86400 * 2, "photo_count": 0, "thumb": ""},
    {"kind": "hold", "id": "h1", "group": "hold", "title": "Bài chờ ảnh An Thượng", "sub": "", "received_at": NOW - 300,
     "expires_at": NOW + 7200, "photo_count": 1, "thumb": img("h1")},
    {"kind": "photohold", "id": "p1", "group": "photohold", "title": "4 ảnh chờ chữ", "sub": "", "received_at": NOW - 60,
     "expires_at": NOW + 7200, "photo_count": 4, "thumb": img("p1")},
    {"kind": "stray", "id": "s1", "group": "straypick", "title": "Ảnh lạc Hải Châu", "sub": "", "received_at": NOW - 90,
     "expires_at": NOW + 7200, "photo_count": 2, "thumb": img("s1")},
]
CX_DETAIL = {
    "draft": {"id": "d1", "kind": "draft", "group": "draft", "title": "Nháp 2PN Sơn Trà", "expires_at": None,
              "missing": [{"field": "price_vnd", "label": "Giá thuê"}], "thumbs": [img("d1-%d" % i) for i in range(3)],
              "raw_text": "Cho thuê căn 2PN đường Hồ Hán Thương, Sơn Trà, full nội thất, gần biển.",
              "form": "/listings/d1/edit"},
    "dup": {"id": "u1", "kind": "dup", "group": "dup", "title": "Tin trùng 2PN Mỹ Khê", "expires_at": NOW + 86400 * 2,
            "new": {"raw_text": "Cho thuê 2PN Mỹ Khê 12tr, full nội thất", "thumbs": [img("u1-0")], "photo_count": 1, "date_label": "25/11"},
            "old": {"id": "L5", "kind": "listing"},
            "olds": [{"id": "L5", "kind": "listing", "status_label": "Còn trống", "diff_count": 1, "same_count": 3,
                      "raw_text": "Cho thuê 2PN Mỹ Khê 13tr", "thumbs": [img("L5-0")], "photo_count": 1, "date_label": "10/11",
                      "fields": {"price_vnd": 13000000},
                      "rows": [{"key": "price_vnd", "label": "Giá", "new": 12000000, "old": 13000000, "differs": True, "group": "diff"}]}]},
    "hold": {"id": "h1", "kind": "hold", "group": "hold", "title": "Bài chờ ảnh An Thượng", "expires_at": NOW + 7200,
             "raw_text": "Cho thuê căn hộ 2PN An Thượng 12tr, ban công, máy giặt riêng", "thumbs": [img("h1-0")],
             "photo_count": 1, "fields": {"price_vnd": 12000000}, "labels": {"price_vnd": "Giá thuê"}},
    "photohold": {"id": "p1", "kind": "photohold", "group": "photohold", "title": "4 ảnh chờ chữ", "expires_at": NOW + 7200,
                  "photo_count": 4, "thumbs": [img("p1-%d" % i) for i in range(4)]},
    "stray": {"id": "s1", "kind": "stray", "group": "straypick", "title": "Ảnh lạc Hải Châu", "expires_at": NOW + 7200,
              "photo_count": 2, "thumbs": [img("s1-1"), img("s1-2")], "candidates": []},
}
CX_IDS = {k: v["id"] for k, v in CX_DETAIL.items()}

# (so, ten tep, duong dan, API chinh (regex), du lieu (None = may chu that tra), du lieu rong)
# {c1} {l1} {l2}: id that sau khi gieo DB. Khach + can + khop: may chu that; chi them anh vao can.
SCREENS = [
    ("01", "khach-danh-sach", "/clients", r"/api/clients$", None, {"clients": []}),
    ("02", "khach-chi-tiet", "/clients/{c1}", r"/api/client/[^/]+$", None, None),
    ("03", "can-hop-voi-khach", "/clients/{c1}/matches", r"/api/send/listings", None, MATCH_EMPTY),
    ("04", "khach-hop-voi-can", "/listings/{l1}/clients", r"/api/listing/[^/]+/clients$", None, {"items": [], "count": 0}),
    ("05", "chon-khach-de-gui", "/send/clients?ids={l1},{l2}", r"/api/send/clients", None, {"clients": []}),
    ("06", "can-xem-danh-sach", "/canxem", r"/api/canxem$", {"items": CX_ITEMS, "count": 5}, {"items": [], "count": 0}),
] + [("07%s" % chr(ord("a") + i), "can-xem-%s" % k, "/canxem/%s/%s" % (k, CX_IDS[k]), r"/api/canxem/%s/%s$" % (k, CX_IDS[k]), CX_DETAIL[k], None)
     for i, k in enumerate(("draft", "dup", "hold", "photohold", "stray"))]

@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    sys.path.insert(0, str(ROOT))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("v3rest") / "v3rest.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "v3rest", "V3 Rest")
    db.update_broker(BROKER, name="Môi giới Thử", phone="0901234567", zalo="0901234567", status="active")
    ids = {}
    for key, raw, parsed in LISTINGS:
        lid, _ = db.create_listing(BROKER, raw_text=raw, status="submitted", photo_file_ids=["fake-%s-%d" % (key, i) for i in range(3)],
                                   parsed=dict(parsed, primary_phone="0905000111"), lenient=True)
        ids[key] = lid
    for key, name, phone, urg, status, req, notes in CLIENT_SEED:
        cid = db.create_client(BROKER, name=name, phone=phone, requirements=req, urgency=urg, status=status,
                               requirements_raw="")
        if notes:
            db.update_client(cid, notes=notes)
        ids[key] = cid
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    lid_keys = {str(ids[k]): k for k, _, _ in LISTINGS}
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser, ids=ids, lid_keys=lid_keys)
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev
    (OUT / "api-log.txt").write_text("\n".join(LOG), encoding="utf-8")


def add_photos(d, lid_keys):
    """Can trong DB tam khong co anh: them anh vao moi dict can (theo id) ma may chu tra ve."""
    if isinstance(d, list):
        for x in d:
            add_photos(x, lid_keys)
    elif isinstance(d, dict):
        key = lid_keys.get(str(d.get("id")))
        if key and ("price_vnd" in d or "title_plain" in d or "photos" in d or "photo" in d):
            d["photos"] = photos(key, 3)
            d["photo"] = img(key + "-0")
            d["photo_count"] = 3
        for v in d.values():
            add_photos(v, lid_keys)


def open_page(world, scheme, path, main_re, reply, mode):
    path = path.format(**{k: v for k, v in world.ids.items()})
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                    device_scale_factor=2, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("%SCHEME%", scheme)))

    def photo(route):
        name = route.request.url.rsplit("/", 1)[-1]
        route.fulfill(status=200, content_type="image/jpeg", body=IMGS[zlib.crc32(name.encode()) % len(IMGS)].read_bytes())
    ctx.route("https://img.test/**", photo)
    held = []

    def api(route):
        p = route.request.url.split("?", 1)[0].split("127.0.0.1", 1)[-1].split("/", 1)[-1]
        p = "/" + p
        if re.search(main_re, p):
            LOG.append("%s %s MAIN %s" % (path, mode, p))
            if mode == "loading":
                held.append(route); return
            if mode == "error":
                route.abort("failed"); return
            if mode == "401":
                route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}'); return
            if reply is not None:
                route.fulfill(status=200, content_type="application/json", body=json.dumps(reply)); return
        if re.search(r"/api/(listings?|send/listings|client)", p) and route.request.method == "GET":
            resp = route.fetch()
            try:
                d = resp.json()
            except Exception:
                route.fulfill(response=resp); return
            LOG.append("%s %s REAL %s %s" % (path, mode, resp.status, p))
            add_photos(d, world.lid_keys)
            route.fulfill(response=resp, body=json.dumps(d), content_type="application/json"); return
        LOG.append("%s %s PASS %s" % (path, mode, p))
        route.continue_()
    ctx.route(re.compile(r"/api/"), api)
    page = ctx.new_page()
    sep = "&" if "?" in path else "?"
    page.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, sep, BROKER),
              wait_until="domcontentloaded")
    page.wait_for_timeout(1800 if mode != "loading" else 900)
    page._ctx = ctx
    return page


def shot(world, num, name, path, main_re, reply, scheme, mode):
    page = open_page(world, scheme, path, main_re, reply, mode)
    try:
        OUT.mkdir(parents=True, exist_ok=True)
        tag = {"data": "", "empty": "-rong", "loading": "-dang-tai", "error": "-loi-mang", "401": "-het-phien"}[mode]
        page.screenshot(path=str(OUT / ("%s-%s%s-%s.png" % (num, name, tag, "sang" if scheme == "light" else "toi"))))
    finally:
        page._ctx.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("scr", SCREENS, ids=[s[1] for s in SCREENS])
def test_data(world, scr, scheme):
    num, name, path, main_re, reply, _ = scr
    shot(world, num, name, path, main_re, reply, scheme, "data")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_matches_two_picked(world, scheme):
    """Can hop voi khach sau khi cham chon 2 can: hien nut day Gui."""
    num, name, path, main_re, reply, _ = SCREENS[2]
    page = open_page(world, scheme, path, main_re, reply, "data")
    try:
        boxes = page.locator("button[data-pick]")
        LOG.append("pick candidates %d" % boxes.count())
        for i in range(min(2, boxes.count())):
            boxes.nth(i).click()
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT / ("03b-%s-da-chon-2-%s.png" % (name, "sang" if scheme == "light" else "toi"))))
    finally:
        page._ctx.close()


STATE_SCREENS = [s for s in SCREENS if s[0] in ("01", "02", "03", "04", "05", "06", "07a")]


@pytest.mark.parametrize("mode", ["empty", "loading", "error", "401"])
@pytest.mark.parametrize("scr", STATE_SCREENS, ids=[s[1] for s in STATE_SCREENS])
def test_states(world, scr, mode):
    num, name, path, main_re, reply, empty = scr
    if mode == "empty":
        if empty is None:
            pytest.skip("man chi tiet khong co trang thai rong")
        reply = empty
    shot(world, num, name, path, main_re, reply, "light", mode)
