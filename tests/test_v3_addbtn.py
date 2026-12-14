"""V3 nut Them can (23/11/2026): bam nut + o Quan ly can ([data-addrow]) va 'Them can dau tien' o hub phai mo form Dang can moi.
EMPTYCODE 13/12: nut + tron nay thanh dong «+ Them can» (data-addrow) dau nhom Quan ly can. Khanh bao tren staging nut + khong chay; may cuc bo (chuot + cham, co/khong Telegram gia) deu chay, nen test nay khoa hanh vi
de loi tai phat bi bat ngay. Moi lan bam do pageerror, console error, URL va tieu de form."""
import _layout  # reorg: topic dirs on sys.path
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n}};
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'light',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:47,bottom:34,left:0,right:0},contentSafeAreaInset:{top:56,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,openLink:n,openTelegramLink:n,showConfirm:n,showAlert:n,isExpanded:true}}})();"""

HIT = ("(b)=>{var t=document.elementFromPoint(b.x+b.width/2,b.y+b.height/2);"
       "return !!(t&&t.closest('[data-addrow]'))}")


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("addbtn") / "addbtn.db")
    server.DEV_MODE = True
    db.init_db()
    full, empty = 790201, 790202
    db.get_or_create_broker(full, "addfull", "ADD FULL")
    db.get_or_create_broker(empty, "addempty", "ADD EMPTY")
    for b in (full, empty):
        db.update_broker(b, name="Moi gioi %d" % b, phone="0901234567", status="active")
    db.create_listing(full, raw_text="ADDBTN 1", status="submitted",
                      parsed={"building_name": "Can ADDBTN", "price_vnd": 12_000_000, "district": "Sơn Trà"})
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], full=full, empty=empty)
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def _open(browser, world, path, broker, touch, tg):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=touch, is_mobile=touch)
    if tg:
        ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("PE " + str(e)[:200]))
    page.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and errs.append(m.text[:200]))
    page.goto("%s/v3%s?demo=1&broker_id=%d%s" % (world.base, path, broker, "#tgWebAppData=x&tgWebAppVersion=8.0" if tg else ""),
              wait_until="networkidle")
    page.wait_for_timeout(600)
    return page, errs


def _assert_form_opened(page, errs):
    page.wait_for_url("**/v3/listings/new?*", timeout=4000)
    page.wait_for_selector("[name=price_vnd]", timeout=4000)
    assert "Đăng căn mới" in page.inner_text("#app")
    assert errs == []


def _press(loc, touch):
    loc.tap() if touch else loc.click()


@pytest.mark.parametrize("touch", [False, True])
@pytest.mark.parametrize("tg", [False, True])
def test_plus_button_on_listings_opens_form(world, touch, tg):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page, errs = _open(browser, world, "/listings", world.full, touch, tg)
        btn = page.locator("[data-addrow]").first
        assert btn.is_visible()
        box = btn.bounding_box()
        assert box["width"] >= 40 and box["height"] >= 40
        assert page.evaluate(HIT, box), "nut + bi phan tu khac che"
        _press(btn, touch)
        _assert_form_opened(page, errs)
        browser.close()


@pytest.mark.parametrize("touch", [False, True])
def test_first_listing_link_on_empty_hub_and_list_opens_form(world, touch):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for path in ("/", "/listings"):
            page, errs = _open(browser, world, path, world.empty, touch, True)
            link = page.locator("[data-go='/listings/new']").locator("visible=true").first
            _press(link, touch)
            _assert_form_opened(page, errs)
        browser.close()


def test_plus_button_works_again_after_back_and_after_select_mode(world):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page, errs = _open(browser, world, "/listings", world.full, True, True)
        for _ in range(2):
            page.locator("[data-addrow]").first.tap()
            _assert_form_opened(page, errs)
            page.go_back()
            page.wait_for_url("**/v3/listings?*", timeout=4000)
            page.wait_for_selector("[data-addrow]", timeout=4000)
        page.locator("[data-select-start]").tap()
        page.wait_for_timeout(300)
        assert page.locator("[data-addrow]").first.is_hidden()
        page.get_by_role("button", name="Hủy").first.tap()
        page.wait_for_timeout(300)
        assert page.locator("[data-addrow]").first.is_visible()
        page.locator("[data-addrow]").first.tap()
        _assert_form_opened(page, errs)
        browser.close()
