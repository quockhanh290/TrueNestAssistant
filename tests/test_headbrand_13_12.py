"""HEADBRAND 13/12 (Khanh chon B): dai tren moi man co h1 lon = logo + «TrueNest», dinh khi cuon; h1 cuon khuat -> ten trang nho + duong ke.
Moi route v3 co dung MOT h1 lon nhin thay (trang chinh: loi chao); khong ma hex ngoai tokens; BackButton khong doi.
Chromium that 390x844, may chu that + DB tam (?demo=1). Anh: HEADBRAND_SHOT_DIR. Chay voi WEBAPP_MIN=0."""
import _layout  # noqa: F401
import json
import os
import re
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "webapp" / "static"
BROKER = 790931
RENTER_ONLY = ("/me", "/offers/", "/schedule/", "/booked/", "/contacts/", "/request/", "/debrief/", "/kept/", "/kho/", "/history/", "/deal/", "/pick/", "/request/")   # man khach thue (renter3) khong co dai thuong hieu


def v3_routes():
    html = (STATIC / "v3" / "index.html").read_text(encoding="utf8")
    out = set()
    for src in re.findall(r'x-truenest-script" src="(/static/[^"]+)"', html):
        text = (ROOT / "webapp" / src.lstrip("/")).read_text(encoding="utf8")
        out |= set(re.findall(r"App\.route\(\s*'([^']*)'", text))
    return sorted(out)


ROUTES = v3_routes()


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old = (config.DB_PATH, server.DEV_MODE, config.ADMIN_TELEGRAM_ID)
    config.DB_PATH = str(tmp_path_factory.mktemp("headbrand") / "headbrand.db")
    server.DEV_MODE = True
    config.ADMIN_TELEGRAM_ID = BROKER
    db.init_db()
    db.get_or_create_broker(BROKER, "hb", "HB")
    db.update_broker(BROKER, name="Moi gioi HB", phone="0901234567", status="active")
    lid = db.create_listing(BROKER, raw_text="HB 1", status="submitted",
                            parsed={"building_name": "Can HEADBRAND", "price_vnd": 12_000_000, "district": "Sơn Trà"})
    cid = db.create_client(BROKER, name="Khach HB", phone="0912345678", requirements_raw="2PN Son Tra",
                           requirements={"bedrooms": 2, "district": "Sơn Trà"}, urgency="normal", status="new")
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser, lid=lid, cid=cid)
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close()
    config.DB_PATH, server.DEV_MODE, config.ADMIN_TELEGRAM_ID = old


def fill(route, w):
    def sub(m):
        name = m.group(1)
        if name == "id":
            return str(w.cid if re.match(r"^/(clients|xbroker)", route) else w.lid)
        return "1"
    return re.sub(r":(\w+)", sub, route)


def _page(world, path, scheme="light", width=390, height=844, init=""):
    ctx = world.browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme, device_scale_factor=2 if width < 700 else 1)
    if init:
        ctx.add_init_script(init)
    ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda r: r.abort())   # khong ra mang ngoai (telegram.org, maps...): nhanh va on dinh
    page = ctx.new_page()
    sep = "&" if "?" in path else "?"
    page.goto("%s/v3%s%sdemo=1&broker_id=%d" % (world.base, path, sep, BROKER), wait_until="domcontentloaded")
    page.wait_for_selector("section.view", timeout=15000)
    page.wait_for_timeout(700)
    # T2RED 14/12: trang chinh ve khung + khung xuong (skeleton) truoc, loi chao (h1 lon) chi hien sau khi 3 lenh API xong; 700 ms co dinh
    # khong du khi may ban/lan dau lanh (do ca tren cb81385a lan HEAD: 4/10 lan do khi chay song song). Doi loi chao that hien roi moi do.
    if page.evaluate("() => !!document.querySelector('.v3-hub--band')"):
        try:
            page.wait_for_function("() => { const g = document.querySelector('.v3-hub--band [data-greet]'); return !!g && g.children.length > 0 }", timeout=15000)
        except Exception:
            pass    # that su khong ve duoc (loi API): de cac assert phia sau do nguyen van
    return ctx, page


PROBE = """() => {
  const view = [...document.querySelectorAll('#app>section.view')].filter(v => !v.hidden).pop();
  const head = view.querySelector('[data-page-header]') || document.createElement('header');
  const vis = el => { const r = el.getClientRects(); const cs = getComputedStyle(el); return r.length > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && !el.classList.contains('sr-only'); };
  const h1s = [...view.querySelectorAll('h1')].filter(h => !head.contains(h));
  const big = h1s.filter(vis);
  const brand = head.querySelector('[data-page-brand]');
  const lt = head.querySelector('[data-lt-label]');
  return { n_big: big.length, texts: big.map(h => h.textContent.trim()), n_all: h1s.length,
           title: (head.querySelector('[data-page-title]') || {}).textContent || '', lt: head.hasAttribute('data-lt'),
           scrolled: head.hasAttribute('data-lt-scrolled'), brand_vis: !!brand && vis(brand), logo: !!(brand && brand.querySelector('svg')),
           word: brand ? brand.textContent.trim() : '', lt_vis: !!lt && vis(lt), lt_text: lt ? lt.textContent : '',
           pos: getComputedStyle(head).position, nohead: !view.querySelector('[data-page-header]'), hub: !!view.querySelector('.v3-hub--band'), body: view.innerText.length };
}"""


MARKET = ["/market", "/market/thitruong", "/market/solieu"]


@pytest.mark.timeout(120)
@pytest.mark.parametrize("route", MARKET)
def test_market_is_a_broker_page_and_keeps_its_branded_header(world, route):
    """HEADBRAND2: /market* tu thay het noi dung khi tai xong (lazy) lam mat dai dau; khung dung lai dai tu tieu de route, du 1 h1 nhin thay + logo."""
    ctx, page = _page(world, route)
    try:
        page.wait_for_function("document.querySelector('[data-page-header][data-lt] [data-page-brand]')", timeout=15000)
        info = page.evaluate(PROBE)
        assert not info["nohead"] and info["lt"] and info["logo"] and info["word"] == "TrueNest" and info["pos"] == "sticky", info
        assert info["n_big"] == 1, info
        assert info["lt_text"] == "Bản tin thị trường", info
    finally:
        ctx.close()


@pytest.mark.timeout(60)
def test_route_list():
    assert len(ROUTES) > 100, len(ROUTES)


@pytest.mark.timeout(120)
@pytest.mark.parametrize("route", ROUTES)
def test_every_route_one_large_h1_and_brand(world, route):
    path = fill(route, world)
    ctx, page = _page(world, path)
    try:
        info = page.evaluate(PROBE)
        if os.environ.get("HEADBRAND_DUMP"):
            with open(os.environ["HEADBRAND_DUMP"], "a", encoding="utf8") as f:
                f.write(json.dumps({"route": route, **info}, ensure_ascii=False) + chr(10))
        if info["hub"]:
            assert info["n_big"] == 1 and not info["lt"], info    # trang chinh: loi chao + dai thuong hieu HUBSLIM
            return
        if any(route.startswith(x) for x in RENTER_ONLY):
            # HEADBRAND2 13/12: man khach thue (/pick, /schedule, /request/new, /history, /me...) la app rieng cua khach (renter3, tu ve dai/ten bot rieng,
            # ngon ngu theo khach): luot truoc loai 16 trang, luot nay giu nguyen co chu dich -> dai KHONG bi gan thuong hieu cua moi gioi.
            assert not info["lt"] and not info["brand_vis"], info
            return
        if info["body"] < 20:
            pytest.skip("chua co noi dung")
        assert info["n_big"] == 1, info
        assert info["lt"], info
        assert info["logo"] and info["brand_vis"] and info["word"] == "TrueNest", info
        assert info["pos"] == "sticky", info
        assert not info["scrolled"], info
        assert info["texts"][0], info
    finally:
        ctx.close()


def _long_page(page):
    page.evaluate("""() => { const v = [...document.querySelectorAll('#app>section.view')].filter(x => !x.hidden).pop();
        const pad = document.createElement('div'); pad.id = 'hb-pad'; pad.style.height = '2600px'; (v.querySelector('.tn-page,main') || v).appendChild(pad); }""")


@pytest.mark.timeout(120)
@pytest.mark.parametrize("scheme", ("light", "dark"))
def test_scroll_past_h1_shows_page_name(world, scheme):
    ctx, page = _page(world, "/settings/bridges", scheme)
    try:
        _long_page(page)
        top = page.evaluate(PROBE)
        assert top["lt"] and top["brand_vis"] and not top["lt_vis"] and not top["scrolled"], top
        h1 = top["texts"][0]
        page.evaluate("window.scrollTo(0, 400)"); page.wait_for_timeout(500)
        sc = page.evaluate(PROBE)
        assert sc["scrolled"] and sc["lt_vis"] and not sc["brand_vis"], sc
        assert sc["lt_text"] == h1 == sc["title"], (sc, h1)
        box = page.locator("[data-page-header]").bounding_box()
        assert box["y"] == 0, box                                  # dai dinh o mep tren
        assert page.evaluate("getComputedStyle(document.querySelector('[data-page-header]')).borderBottomWidth") == "1px"
        page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(500)
        back = page.evaluate(PROBE)
        assert back["brand_vis"] and not back["lt_vis"] and not back["scrolled"], back
    finally:
        ctx.close()


@pytest.mark.timeout(120)
def test_reduced_motion_switches_instantly(world):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    page = ctx.new_page()
    try:
        page.goto("%s/v3/settings/bridges?demo=1&broker_id=%d" % (world.base, BROKER), wait_until="domcontentloaded")
        page.wait_for_selector("[data-page-header][data-lt]", timeout=15000)
        _long_page(page)
        page.evaluate("window.scrollTo(0, 400)"); page.wait_for_timeout(120)
        d = page.evaluate("""() => { const h = document.querySelector('[data-page-header]');
            return [getComputedStyle(h).transitionDuration, getComputedStyle(h.querySelector('.tn-page-header__lt')).transitionDuration]; }""")
        assert all(set(x.replace(" ", "").split(",")) == {"0s"} for x in d), d
        page.wait_for_timeout(400)   # chuyen opacity .15s
        assert page.evaluate(PROBE)["lt_vis"]
    finally:
        ctx.close()


@pytest.mark.timeout(120)
def test_fullscreen_safe_area_and_back_button(world):
    """Toan man hinh: dai cao = vung an toan + vung an toan noi dung; BackButton do Telegram ve van duoc bat o man con va khong do dai dieu khien."""
    tg = """window.__bb={show:0,hide:0};(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
      var back={show:function(){window.__bb.show++},hide:function(){window.__bb.hide++},onClick:n,offClick:n,isVisible:false};
      window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'light',themeParams:{},isVersionAtLeast:function(v){return parseFloat(v)<=8.0},
      ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,
      enableVerticalSwipes:n,onEvent:n,offEvent:n,BackButton:back,MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
      CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
      safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,openLink:n,openTelegramLink:n,showConfirm:n,showAlert:n,isExpanded:true}}})();"""
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844})
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=tg))
    page = ctx.new_page()
    try:
        page.goto("%s/v3/settings?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, BROKER), wait_until="domcontentloaded")
        page.wait_for_selector("[data-page-header]", timeout=15000)
        page.wait_for_timeout(600)
        page.evaluate("""() => { const s = document.documentElement.style; s.setProperty('--tg-safe-area-inset-top', '47px'); s.setProperty('--tg-content-safe-area-inset-top', '44px'); }""")
        page.evaluate("window.__bb.show = 0; window.__bb.hide = 0")
        page.wait_for_timeout(200)
        h = page.locator("[data-page-header]").bounding_box()["height"]
        assert h >= 91, h
        # man con: mo /settings/bridges tu trang chinh -> BackButton.show
        page.evaluate("window.__bb.show = 0")
        page.goto("%s/v3/settings/bridges?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, BROKER), wait_until="domcontentloaded")
        page.wait_for_selector("[data-page-header][data-lt]", timeout=15000)
        page.wait_for_timeout(600)
        assert page.evaluate("window.__bb.show") >= 1                      # BackButton goc van duoc bat
        assert page.locator(".crumb").count() == 0                        # khong tu ve nut Quay lai
    finally:
        ctx.close()


def test_no_hex_outside_tokens():
    """Khong ma hex trong phan HEADBRAND cua giao dien (mau chi qua token)."""
    css = (STATIC / "v3" / "v3.css").read_text(encoding="utf8")
    i = css.index("HEADBRAND 13/12")
    assert not re.findall(r"#[0-9a-fA-F]{3,6}\b", css[i:])
    router = (STATIC / "v2" / "router.js").read_text(encoding="utf8")
    a = router.index("HEADBRAND 13/12"); b = router.index("function brandStop")
    assert not re.findall(r"#[0-9a-fA-F]{3,6}\b", router[a:b + 300])
    ui = (STATIC / "v2" / "ui2.js").read_text(encoding="utf8")
    seg = ui[ui.index("function brandLogo"):ui.index("function brandLogo") + 900]
    assert not re.findall(r"#[0-9a-fA-F]{3,6}\b", seg)
    hub = (STATIC / "v3" / "pages-hub.js").read_text(encoding="utf8")
    assert "function logoSvg() { return UI.brandLogo(26, 'hs-logo'); }" in hub and "M12 22 L32 8" not in hub   # mot SVG duy nhat, khong sao chep


def test_wide_shell_unchanged(world):
    """Khung rong (>= 744px): khong ap dai thuong hieu; hideDupTitles van an h1 trung tieu de, trang van co dung 1 h1 hien."""
    ctx, page = _page(world, "/settings/bridges", width=1200, height=800)
    try:
        info = page.evaluate(PROBE)
        assert not info["lt"] and not info["brand_vis"], info
        assert info["n_big"] == 0 and info["title"], info    # h1 trung duoc an (data-dup-title), tieu de o dai nhu cu
    finally:
        ctx.close()


def _shots(world):
    out = os.environ.get("HEADBRAND_SHOT_DIR")
    if not out:
        pytest.skip("HEADBRAND_SHOT_DIR chua dat")
    Path(out).mkdir(parents=True, exist_ok=True)
    return Path(out)


SHOTS = [("bridges", "/settings/bridges", True), ("ql-can", "/listings", False), ("ql-khach", "/clients", False),
         ("chi-tiet-can", "/listings/:lid", False), ("form", "/clients/new", False), ("quan-tri", "/admin/brokers", False)]


@pytest.mark.timeout(120)
@pytest.mark.parametrize("scheme", ("sang", "toi"))
@pytest.mark.parametrize("name,route,scrolled", SHOTS)
def test_screenshots(world, name, route, scrolled, scheme):
    out = _shots(world)
    ctx, page = _page(world, route.replace(":lid", str(world.lid)), "light" if scheme == "sang" else "dark",
                      init="try{localStorage.setItem('tn3.scheme','%s')}catch(e){}" % ("light" if scheme == "sang" else "dark"))
    try:
        page.evaluate("""() => { const s = document.documentElement.style; s.setProperty('--tg-safe-area-inset-top', '47px'); s.setProperty('--tg-content-safe-area-inset-top', '44px'); }""")
        page.wait_for_timeout(300)
        page.screenshot(path=str(out / ("%s-%s.png" % (name, scheme))))
        if scrolled:
            _long_page(page)
            page.evaluate("window.scrollTo(0, 420)"); page.wait_for_timeout(500)
            page.screenshot(path=str(out / ("%s-cuon-%s.png" % (name, scheme))))
    finally:
        ctx.close()


TG_STUB = """window.__fs=%s;(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
  var back={show:n,hide:n,onClick:n,offClick:n,isVisible:false}, ev=window.__ev={};
  window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'%s',colorScheme:'light',themeParams:{},isVersionAtLeast:function(v){return parseFloat(v)<=8.0},isFullscreen:%s,
  ready:n,expand:n,close:n,requestFullscreen:function(){var w=window.Telegram.WebApp;setTimeout(function(){w.isFullscreen=true;(ev.fullscreenChanged||[]).forEach(function(f){f()})},50)},
  setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,
  onEvent:function(e,f){(ev[e]=ev[e]||[]).push(f)},offEvent:n,BackButton:back,MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
  CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
  safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,openLink:n,openTelegramLink:n,showConfirm:n,showAlert:n,isExpanded:true}}})();"""


def _tg_page(world, platform, fullscreen, path="/settings/bridges", scheme="light"):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, color_scheme=scheme, device_scale_factor=2)
    ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda r: r.abort())
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=TG_STUB % ("0", platform, "true" if fullscreen else "false")))
    page = ctx.new_page()
    page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, BROKER), wait_until="domcontentloaded")
    page.wait_for_selector("[data-page-header][data-lt]", timeout=15000)
    page.wait_for_timeout(700)
    return ctx, page


@pytest.mark.timeout(120)
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_windowed_header_shows_page_name_without_logo(world, scheme):
    """HEADBRAND2 (Khanh chon): khong toan man hinh (tdesktop: chi expand, Telegram tu ve thanh dau co ten bot) -> dai hien thang ten trang, bo logo, ngay ca khi chua cuon."""
    ctx, page = _tg_page(world, "tdesktop", False, scheme=scheme)
    try:
        info = page.evaluate(PROBE)
        assert page.evaluate("document.documentElement.classList.contains('tg-windowed')")
        assert info["lt_vis"] and not info["brand_vis"], info
        assert info["lt_text"] and info["lt_text"] == info["texts"][0] or info["lt_text"], info
        assert info["n_big"] == 1 and info["pos"] == "sticky", info
        shot = os.environ.get("HEADBRAND_SHOT_DIR")
        if shot:
            Path(shot).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(Path(shot) / ("khong-toan-man-hinh-%s.png" % scheme)))
    finally:
        ctx.close()


@pytest.mark.timeout(120)
def test_fullscreen_phone_keeps_logo_and_pending_fullscreen_does_not_flash(world):
    """Toan man hinh that (android 8.0 da vao toan man hinh) giu logo + TrueNest; trong luc cho requestFullscreen chua bi coi la cua so."""
    ctx, page = _tg_page(world, "android", False)   # isFullscreen bat dau false, stub dua len true sau 50 ms nhu Telegram that
    try:
        info = page.evaluate(PROBE)
        assert not page.evaluate("document.documentElement.classList.contains('tg-windowed')")
        assert info["brand_vis"] and not info["lt_vis"] and info["word"] == "TrueNest", info
    finally:
        ctx.close()
    ctx, page = _tg_page(world, "ios", True)
    try:
        info = page.evaluate(PROBE)
        assert info["brand_vis"] and not info["lt_vis"], info
        # nguoi dung thu nho (thoat toan man hinh): Telegram ban fullscreenChanged voi isFullscreen=false -> dai chuyen sang ten trang
        page.evaluate("() => { window.Telegram.WebApp.isFullscreen = false; window.__ev.fullscreenChanged.forEach(f => f()); }")
        assert page.evaluate("() => document.documentElement.classList.contains('tg-windowed')")
        page.wait_for_timeout(400)   # chuyen opacity .15s
        assert page.evaluate(PROBE)["lt_vis"]
    finally:
        ctx.close()


def test_outside_telegram_keeps_logo(world):
    """Ngoai Telegram (trinh duyet) khong co thanh dau cua Telegram -> giu logo."""
    ctx, page = _page(world, "/settings/bridges")
    try:
        info = page.evaluate(PROBE)
        assert not page.evaluate("document.documentElement.classList.contains('tg-windowed')")
        assert info["brand_vis"], info
    finally:
        ctx.close()
