"""Khung anh dau man chi tiet can v3 (Khanh 23/11): anh trong le trang, bo goc bang the, ty le ~4:3, khong day so dien thoai khoi man dau.

Khuon nhu tests/test_v3_qa1.py (server that, DB tam, Chromium that, Telegram gia, 390x844).
Chay: python -m pytest tests/test_v3_hero_frame.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import re
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BROKER = 790424
SHOT_DIR = ROOT / "ui" / "mock-v3-broker-2026-11-23" / "code-hero"

FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'%SCHEME%',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,
openLink:n,openTelegramLink:n,showConfirm:function(m,cb){cb&&cb(true)},showAlert:n,isExpanded:true}}})();"""

OLD_RULES = (".v3-detail .tn-detail__hero{margin:0 -16px}"
             ".v3-detail .tn-detail__hero .tn-hero{border-radius:0;height:166px;aspect-ratio:auto}")

MEASURE = """() => {
  const r = s => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect();
    return {l: b.left, r: b.right, t: b.top, b: b.bottom, w: b.width, h: b.height}; };
  const page = document.querySelector('.v3-page'), cs = getComputedStyle(page);
  const hero = document.querySelector('.v3-detail .tn-detail__hero .tn-hero');
  const card = document.createElement('div'); card.style.borderRadius = 'var(--r-card)'; document.body.appendChild(card);
  const cardR = getComputedStyle(card).borderTopLeftRadius; card.remove();
  const imgs = [...document.querySelectorAll('.v3-detail .tn-gallery__track img')].map(i => i.getBoundingClientRect().width);
  const bar = [...document.querySelectorAll('.actionbar')].filter(e => e.offsetParent !== null || getComputedStyle(e).position === 'fixed')[0];
  return {page: r('.v3-page'), padL: parseFloat(cs.paddingLeft), padR: parseFloat(cs.paddingRight),
    wrap: r('.v3-detail .tn-detail__hero'), hero: r('.v3-detail .tn-detail__hero .tn-hero'),
    radius: getComputedStyle(hero).borderTopLeftRadius, cardR: cardR, imgW: imgs,
    price: r('.v3-detail .tn-dp .tn-num'), who: r('.v3-who'), bar: bar ? bar.getBoundingClientRect().top : null,
    pill: r('.v3-hero-st'), post: r('.v3-detail .tn-detail-contact')};
}"""


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("v3hero") / "v3hero.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "v3hero", "V3 Hero")
    db.update_broker(BROKER, name="Kevin Do", phone="0901234567", zalo="0901234567", status="active")
    full = {"price_vnd": 17_500_000, "bedrooms": 2, "bathrooms": 1, "district": "Sơn Trà", "property_type": "apartment",
            "area_m2": 70, "furnishing": "full", "pet_policy": "allowed", "street": "An Dương Vương",
            "primary_phone": "0905111222", "landlord_phone": "0905333444"}
    lid, _ = db.create_listing(BROKER, raw_text="2PN An Dương Vương 17.5tr", status="submitted", parsed=full, lenient=True)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], lid=lid, browser=browser)
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def _svg(color):
    return "data:image/svg+xml;utf8," + ("<svg xmlns='http://www.w3.org/2000/svg' width='800' height='450'><rect width='800' height='450' fill='%s'/></svg>" % color).replace("#", "%23")


def open_detail(world, scheme, photos=0):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                    device_scale_factor=1, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("%SCHEME%", scheme)))
    if photos:
        def with_photos(route):
            resp = route.fetch()
            d = resp.json()
            d["photos"] = [{"web_url": _svg(c)} for c in ("gray", "teal", "orange")[:photos]]
            route.fulfill(response=resp, body=json.dumps(d), content_type="application/json")
        ctx.route(re.compile(r"/api/listing/%s(\?|$)" % re.escape(world.lid)), with_photos)
    page = ctx.new_page()
    page.goto("%s/v3/listings/%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, world.lid, BROKER),
              wait_until="networkidle")
    page.wait_for_selector(".v3-who", timeout=8000)
    page.wait_for_timeout(500)
    page._ctx = ctx
    return page


def check(m, tag):
    content_l, content_r = m["page"]["l"] + m["padL"], m["page"]["r"] - m["padR"]
    assert abs(m["hero"]["l"] - content_l) < 0.6 and abs(m["hero"]["r"] - content_r) < 0.6, \
        "%s: khung anh phai nam tron trong le trang %s, do duoc %s" % (tag, (content_l, content_r), (m["hero"]["l"], m["hero"]["r"]))
    assert m["hero"]["w"] <= content_r - content_l + 0.6
    assert m["radius"] == m["cardR"] and float(m["radius"].replace("px", "")) > 0, "%s: goc %s khac the %s" % (tag, m["radius"], m["cardR"])
    ratio = m["hero"]["h"] / m["hero"]["w"]
    assert 0.66 <= ratio <= 0.76, "%s: ty le cao/rong %.3f ngoai 0.66-0.76" % (tag, ratio)
    assert m["pill"] and m["pill"]["l"] >= m["hero"]["l"] and m["pill"]["b"] <= m["hero"]["b"] + 0.5 and m["pill"]["r"] < m["hero"]["l"] + m["hero"]["w"] / 2, \
        "%s: nhan trang thai phai nam trong khung, goc duoi trai" % tag
    assert m["bar"] is not None, "khong thay nut day"
    assert m["price"]["b"] <= m["bar"] - 4, "%s: gia (day %.0f) bi nut day (dinh %.0f) che/day xuong" % (tag, m["price"]["b"], m["bar"])
    assert m["post"] and m["post"]["b"] <= m["bar"] - 4, "%s: dong So trong tin phai nam tren nut day" % tag
    assert m["who"]["b"] <= m["bar"] - 4, "%s: khoi so dien thoai (day %.0f) nam duoi nut day (dinh %.0f), phai thay ngay khung dau" % (tag, m["who"]["b"], m["bar"])


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_hero_framed_rounded_and_first_screen(world, scheme):
    page = open_detail(world, scheme)
    try:
        m = page.evaluate(MEASURE)
        check(m, scheme)
        SHOT_DIR.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SHOT_DIR / ("01-hero-%s.png" % ("s" if scheme == "light" else "d"))))
    finally:
        page._ctx.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_hero_gallery_every_photo_same_frame(world, scheme):
    page = open_detail(world, scheme, photos=3)
    try:
        m = page.evaluate(MEASURE)
        check(m, scheme + "/gallery")
        assert len(m["imgW"]) == 3 and all(abs(w - m["hero"]["w"]) < 0.6 for w in m["imgW"]), "moi anh phai rong bang khung: %s" % m["imgW"]
        assert page.evaluate("() => getComputedStyle(document.querySelector('.v3-detail .tn-hero')).overflow") == "hidden"
    finally:
        page._ctx.close()


def test_hero_test_can_fail_with_old_rules(world):
    """Chung minh test do duoc: chen lai hai luat cu bang the style trong trinh duyet thi phai do."""
    page = open_detail(world, "light")
    try:
        page.add_style_tag(content=OLD_RULES.replace("}", "}\n"))
        page.wait_for_timeout(200)
        m = page.evaluate(MEASURE)
        with pytest.raises(AssertionError) as ei:
            check(m, "old")
        assert "khung anh phai nam tron" in str(ei.value) or "goc" in str(ei.value)
        assert m["radius"] == "0px" and m["hero"]["w"] > m["page"]["w"] - m["padL"] - m["padR"] + 1
    finally:
        page._ctx.close()

def test_hero_skeleton_has_same_frame():
    src = (ROOT / "webapp" / "static" / "v3" / "pages-listings.js").read_text(encoding="utf-8")
    sk = src[src.index("function detailSkeleton"):]
    sk = sk[:sk.index("</div>")]
    assert "aspect-ratio:4/3" in sk and "var(--r-card)" in sk and "166, 'border-radius:14px'" not in sk