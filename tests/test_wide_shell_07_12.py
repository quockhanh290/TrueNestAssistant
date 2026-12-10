"""WIDE-SHELL 07/12/2026 — test chap nhan khung man lon mini app moi gioi v3.
Dac ta: docs/design/v3-wide-shell-spec-2026-12-07.md (Opus viet, Codex KHONG sua tep nay).
Moi so do: rail, chia o list/detail, nut chinh o dau o detail, BackButton, <= 2 cham, trang moi tu vao khung,
khach khong co khung, 390 khong co khung, TGFIX so ca chuoi truy van."""
import _layout  # reorg: topic dirs on sys.path
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

pytestmark = pytest.mark.timeout(120)

# BackButton gia ghi lai trang thai show/hide vao window.__back de test doc.
FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n}};
window.__back=null;window.__backCb=null;
var BB={show:function(){window.__back=true},hide:function(){window.__back=false},onClick:function(f){window.__backCb=f},offClick:function(){window.__backCb=null}};
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'tdesktop',colorScheme:'light',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:BB,MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:900,viewportStableHeight:900,openLink:n,openTelegramLink:n,showConfirm:n,showAlert:n,isExpanded:true}}})();"""

# Nut chinh cua chi tiet can tuy trang thai can (pages-listings.js buttons(): thieu truong -> Bo sung, nhap -> Dang tin).
DETAIL_MAIN = ("Gửi khách", "Bổ sung thông tin", "Đăng tin")

RAIL_ROOTS = ["/viewings", "/dashboard", "/listings", "/clients", "/profile", "/settings"]


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("wideshell") / "wideshell.db")
    server.DEV_MODE = True
    db.init_db()
    bid = 790711
    db.get_or_create_broker(bid, "wideshell", "WIDE SHELL")
    db.update_broker(bid, name="Moi gioi rong", phone="0901234567", status="active")
    empty = 790712
    db.get_or_create_broker(empty, "wideempty", "WIDE EMPTY")
    db.update_broker(empty, name="Moi gioi trong", phone="0901234568", status="active")
    ids = []
    for i, (name, price) in enumerate([("Can WIDE A", 12_000_000), ("Can WIDE B", 9_000_000), ("Can WIDE C", 15_000_000)]):
        ids.append(db.create_listing(bid, raw_text="WIDE %d" % i, status="submitted",
                                     parsed={"building_name": name, "price_vnd": price, "district": "Sơn Trà"}))
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], bid=bid, ids=ids, empty=empty)
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        yield b
        b.close()


def _open(browser, world, path, width, height=900, query="", broker=None, init=""):
    ctx = browser.new_context(viewport={"width": width, "height": height})
    ctx.route("**/telegram-web-app.js", lambda r, *_: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG))
    if init:
        ctx.add_init_script(init)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("PE " + str(e)[:200]))
    page.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and errs.append(m.text[:200]))
    page.goto("%s/v3%s?demo=1&broker_id=%d%s#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, broker or world.bid, query),
              wait_until="networkidle")
    page.wait_for_timeout(500)
    return page, errs


def _pane(page, name):
    """View dang hien o o `name` (list/detail/main), hoac None."""
    return page.evaluate("""(n)=>{var v=[...document.querySelectorAll('#app>section.view[data-pane="'+n+'"]')].filter(e=>!e.hidden&&e.offsetParent!==null);
      return v.length?{path:v[0].getAttribute('data-path'),x:v[0].getBoundingClientRect().left,w:v[0].getBoundingClientRect().width,count:v.length}:null}""", name)


def _rail(page):
    return page.evaluate("""()=>{var r=document.querySelector('#app>aside.dk-rail');if(!r||r.offsetParent===null)return null;
      var b=r.getBoundingClientRect();return {w:b.width,x:b.left,
      items:[...r.querySelectorAll('a.dk-rail__item[data-go]')].map(a=>({to:a.getAttribute('data-go'),cur:a.getAttribute('aria-current'),
        label:(a.querySelector('.dk-rail__label')||{}).offsetParent?true:false}))}}""")


def _first_row(page):
    return page.locator('section.view[data-pane="list"] a.v3-lr').first


# ---- 1. khung bat/tat theo kho ----

@pytest.mark.parametrize("width", [1024, 1440])
def test_rail_present_with_all_sections(browser, world, width):
    page, errs = _open(browser, world, "/listings", width)
    assert page.evaluate("document.documentElement.getAttribute('data-shell')") == "wide"
    rail = _rail(page)
    assert rail and rail["x"] == 0
    tos = [i["to"] for i in rail["items"]]
    for r in RAIL_ROOTS:
        assert r in tos, (r, tos)
    cur = [i["to"] for i in rail["items"] if i["cur"] == "page"]
    assert cur == ["/listings"]
    assert errs == []
    page.context.close()


def test_rail_has_home_first_and_brand_goes_home(browser, world):
    """HUBCHIP 10/12: muc «Trang chinh» dau rail (aria-current o '/'), logo bam duoc ve '/'."""
    page, errs = _open(browser, world, "/listings", 1024)
    rail = _rail(page)
    assert rail["items"][0]["to"] == "/" and rail["items"][0]["cur"] is None, rail["items"][:2]
    assert page.evaluate("document.querySelector('#app>aside.dk-rail .dk-brand').getAttribute('data-go')") == "/"
    page.locator('#app>aside.dk-rail .dk-brand').click()
    page.wait_for_timeout(600)
    cur = [i["to"] for i in _rail(page)["items"] if i["cur"] == "page"]
    assert cur == ["/"], cur
    assert errs == []
    page.context.close()


def test_rail_narrows_at_1024_keeps_labels_and_expands_at_1440(browser, world):
    """§14.2 (Khanh 07/12 tren may that): rail hep 900-1199 van co chu duoi bieu tuong."""
    page, _ = _open(browser, world, "/listings", 1024)
    narrow = _rail(page)
    assert narrow["w"] <= 100 and all(i["label"] for i in narrow["items"]), narrow
    page.set_viewport_size({"width": 1440, "height": 900})
    page.wait_for_timeout(300)
    wide = _rail(page)
    assert wide["w"] >= 200 and all(i["label"] for i in wide["items"])
    page.context.close()


@pytest.mark.parametrize("width", [390, 743])
def test_no_shell_below_744(browser, world, width):
    page, _ = _open(browser, world, "/listings", width)
    assert page.evaluate("document.documentElement.getAttribute('data-shell')") in (None, "")
    assert _rail(page) is None
    assert page.locator("[data-pane]").count() == 0
    page.context.close()


def test_resize_across_900_keeps_views_and_toggles_shell(browser, world):
    page, _ = _open(browser, world, "/listings", 1440)
    _first_row(page).click()
    page.wait_for_timeout(500)
    n_views = page.locator("#app>section.view").count()
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(300)
    assert page.evaluate("document.documentElement.getAttribute('data-shell')") in (None, "")
    assert _rail(page) is None
    assert page.locator("#app>section.view").count() == n_views   # khong dung lai view
    page.set_viewport_size({"width": 1440, "height": 900})
    page.wait_for_timeout(300)
    assert _pane(page, "detail")["path"].startswith("/listings/")
    page.context.close()


# ---- 2. chia o list | detail ----

@pytest.mark.parametrize("width", [1024, 1440])
def test_list_alone_auto_opens_first_row(browser, world, width):
    """§12.2 (Khanh 07/12): danh sach dung mot minh -> tu mo dong dau, khong them lich su."""
    page, errs = _open(browser, world, "/listings", width)
    page.wait_for_selector('section.view[data-pane="detail"]', timeout=5000)
    page.wait_for_timeout(400)
    first = page.locator('section.view[data-pane="list"] a.v3-lr').first.get_attribute("data-go")
    assert _pane(page, "list")["path"] == "/listings"
    assert _pane(page, "detail")["path"] == first
    assert not page.locator('#app>.dk-empty[data-pane="detail"]').is_visible()
    # Chromium dem history.length = 2 ngay sau goto dau tien (do 07/12), nen so voi
    # cung trang o 390px (khong khung, khong tu mo): tu mo dong dau khong duoc them muc lich su.
    ctrl, _ = _open(browser, world, "/listings", 390)
    ctrl.wait_for_timeout(400)
    assert page.evaluate("history.length") == ctrl.evaluate("history.length")
    ctrl.context.close()
    assert errs == []
    page.context.close()


def test_empty_list_shows_placeholder(browser, world):
    page, _ = _open(browser, world, "/listings", 1440, broker=world.empty)
    page.wait_for_timeout(800)
    assert _pane(page, "list")["path"] == "/listings"
    assert _pane(page, "detail") is None
    empty = page.locator('#app>.dk-empty[data-pane="detail"]')
    assert empty.is_visible() and "Chọn một mục" in empty.inner_text()
    page.context.close()


@pytest.mark.parametrize("width", [1024, 1440])
def test_deep_link_detail_mounts_parent_list(browser, world, width):
    """§12.1: mo thang /listings/:id -> o list /listings duoc dung ben duoi, BackButton an."""
    page, _ = _open(browser, world, "/listings/%s" % world.ids[1], width)
    page.wait_for_timeout(800)
    assert _pane(page, "list")["path"] == "/listings"
    assert _pane(page, "detail")["path"] == "/listings/%s" % world.ids[1]
    assert _pane(page, "main") is None
    assert page.evaluate("window.__back") is False
    page.context.close()


def test_detail_header_shows_page_title_not_app_name(browser, world):
    page, _ = _open(browser, world, "/listings/%s" % world.ids[0], 1440)
    page.wait_for_timeout(800)
    title = page.locator('section.view[data-pane="detail"] .tn-page-header').inner_text()
    assert "TrueNest" not in title.split("\n")[0]
    page.context.close()


@pytest.mark.parametrize("path", ["/settings", "/profile"])
def test_single_pane_content_width_capped(browser, world, path):
    """§12.4: noi dung o main/detail toi da 880px."""
    page, _ = _open(browser, world, path, 1440)
    page.wait_for_timeout(800)
    w = page.evaluate("""()=>{var v=[...document.querySelectorAll('#app>section.view[data-pane]')].filter(e=>!e.hidden).pop();
      var kids=[...v.children].filter(e=>!e.classList.contains('tn-page-header'));
      return Math.max(...kids.map(e=>e.getBoundingClientRect().width))}""")
    assert w <= 881, w
    page.context.close()


def test_grid_list_style_widens_list_pane(browser, world):
    page, _ = _open(browser, world, "/listings", 1440, init="localStorage.setItem('tn3.list','luoi');")
    page.wait_for_timeout(800)
    assert _pane(page, "list")["w"] >= 540
    page.context.close()


def test_hub_finishes_loading_at_1440(browser, world):
    page, _ = _open(browser, world, "/", 1440)
    page.wait_for_function("""()=>!document.querySelector('#app>section.view:not([hidden]) [aria-label="Đang tải"]')""", timeout=5000)
    page.context.close()


@pytest.mark.parametrize("width", [1024, 1440])
def test_row_click_opens_detail_right_and_keeps_list(browser, world, width):
    page, errs = _open(browser, world, "/listings", width)
    _first_row(page).click()
    page.wait_for_selector('section.view[data-pane="detail"]', timeout=4000)
    page.wait_for_timeout(400)
    lst, det, rail = _pane(page, "list"), _pane(page, "detail"), _rail(page)
    assert lst["path"] == "/listings" and det["path"].startswith("/listings/")
    assert rail["w"] <= lst["x"] + 1 < det["x"]            # rail | list | detail tu trai sang phai
    assert lst["count"] == 1 and det["count"] == 1
    assert not page.locator('#app>.dk-empty[data-pane="detail"]').is_visible()
    assert errs == []
    page.context.close()


def test_clicking_other_row_replaces_detail_not_stacks(browser, world):
    page, _ = _open(browser, world, "/listings", 1440)
    page.wait_for_selector('section.view[data-pane="detail"]', timeout=5000)
    rows = page.locator('section.view[data-pane="list"] a.v3-lr')
    first = _pane(page, "detail")["path"]
    rows.nth(1).click(); page.wait_for_timeout(500)
    second = _pane(page, "detail")["path"]
    assert first != second
    assert page.locator("#app>section.view").count() == 2      # list + 1 chi tiet, khong chong
    assert page.evaluate("window.__back") is False
    page.context.close()


def test_same_row_twice_is_noop(browser, world):
    page, _ = _open(browser, world, "/listings", 1440)
    _first_row(page).click(); page.wait_for_timeout(500)
    before = page.locator("#app>section.view").count()
    _first_row(page).click(); page.wait_for_timeout(500)
    assert page.locator("#app>section.view").count() == before
    page.context.close()


def test_subpage_of_detail_keeps_section_list(browser, world):
    """/listings/:id/edit: o list van la /listings, o detail la form."""
    page, _ = _open(browser, world, "/listings", 1440)
    _first_row(page).click(); page.wait_for_timeout(500)
    page.locator('section.view[data-pane="detail"] [data-go$="/edit"]').first.click()
    page.wait_for_timeout(700)
    assert _pane(page, "list")["path"] == "/listings"
    assert _pane(page, "detail")["path"].endswith("/edit")
    page.context.close()


def test_page_without_child_route_fills_main(browser, world):
    page, _ = _open(browser, world, "/dashboard", 1440)
    main = _pane(page, "main")
    assert main and main["path"] == "/dashboard"
    assert _pane(page, "list") is None and not page.locator("#app>.dk-empty").is_visible()
    page.context.close()


# ---- 3. nut hanh dong chinh o dau o detail ----

@pytest.mark.parametrize("width", [1024, 1440])
def test_action_buttons_sit_in_detail_header(browser, world, width):
    page, _ = _open(browser, world, "/listings", width)
    _first_row(page).click()
    page.wait_for_selector('section.view[data-pane="detail"] .actionbar', timeout=4000)
    info = page.evaluate("""()=>{var v=document.querySelector('section.view[data-pane="detail"]');var bar=v.querySelector('.actionbar');
      var hdr=bar.closest('.tn-page-header');var bb=bar.getBoundingClientRect(),vb=v.getBoundingClientRect();
      return {inHeader:!!hdr,pos:getComputedStyle(bar).position,top:bb.top-vb.top,inside:bb.left>=vb.left-1&&bb.right<=vb.right+1,
        padBottom:v.classList.contains('view--has-actionbar'),labels:[...bar.querySelectorAll('button')].map(b=>b.textContent.trim())}}""")
    assert info["inHeader"] and info["pos"] != "fixed"
    assert info["top"] < 140 and info["inside"]
    assert not info["padBottom"]
    assert any(m in t for t in info["labels"] for m in DETAIL_MAIN), info["labels"]
    # o list khong bao gio co nut
    assert page.locator('section.view[data-pane="list"] .actionbar').count() == 0
    page.context.close()


def test_action_bar_stays_at_bottom_on_phone(browser, world):
    page, _ = _open(browser, world, "/listings/%s" % world.ids[0], 390, 844)
    page.wait_for_selector(".actionbar", timeout=4000)
    pos = page.evaluate("getComputedStyle(document.querySelector('.actionbar')).position")
    assert pos == "fixed"
    page.context.close()


# ---- 4. BackButton ----

def test_back_only_when_deeper_than_direct_detail(browser, world):
    """§12.3: L + chi tiet con truc tiep = an Back; vao /edit = hien Back; Back ve chi tiet = an lai."""
    page, _ = _open(browser, world, "/listings", 1440)
    page.wait_for_selector('section.view[data-pane="detail"]', timeout=5000)
    page.wait_for_timeout(300)
    assert page.evaluate("window.__back") is False
    page.locator('section.view[data-pane="detail"] [data-go$="/edit"]').first.click()
    page.wait_for_timeout(700)
    assert page.evaluate("window.__back") is True
    page.evaluate("window.__backCb && window.__backCb()")
    page.wait_for_timeout(700)
    assert _pane(page, "detail")["path"].count("/") == 2
    assert page.evaluate("window.__back") is False
    page.context.close()


def test_no_crumb_fallback_when_wide(browser, world):
    page, _ = _open(browser, world, "/listings", 1440)
    _first_row(page).click(); page.wait_for_timeout(500)
    assert page.locator('section.view[data-pane="detail"] .crumb').count() == 0
    page.context.close()


# ---- 5. menu trai dieu huong ----

def test_rail_click_resets_stack(browser, world):
    page, _ = _open(browser, world, "/listings", 1440)
    _first_row(page).click(); page.wait_for_timeout(500)
    page.locator('aside.dk-rail a.dk-rail__item[data-go="/clients"]').click()
    page.wait_for_timeout(700)
    assert page.locator("#app>section.view").count() <= 2       # gốc mục + (tự mở) chi tiết đầu
    assert _pane(page, "list")["path"] == "/clients"
    cur = [i["to"] for i in _rail(page)["items"] if i["cur"] == "page"]
    assert cur == ["/clients"]
    assert page.evaluate("window.__back") is False
    page.context.close()


def test_hub_hides_nav_block_when_wide(browser, world):
    page, _ = _open(browser, world, "/", 1440)
    assert _rail(page) is not None
    nav = page.locator("section.view [data-nav]")
    assert nav.count() == 0 or not nav.first.is_visible()
    page.context.close()


# ---- 6. <= 2 cham tu trang chinh ----

@pytest.mark.parametrize("width", [1024, 1440])
def test_two_taps_to_listing_detail_with_send_action(browser, world, width):
    page, _ = _open(browser, world, "/", width)
    page.locator('aside.dk-rail a.dk-rail__item[data-go="/listings"]').click()   # cham 1
    page.wait_for_selector('section.view[data-pane="list"] a.v3-lr', timeout=4000)
    _first_row(page).click()                                                    # cham 2
    page.wait_for_selector('section.view[data-pane="detail"] .actionbar button', timeout=4000)
    bar = page.locator('section.view[data-pane="detail"] .actionbar').inner_text()
    assert any(m in bar for m in DETAIL_MAIN), bar
    page.context.close()


def test_one_tap_to_dashboard(browser, world):
    page, _ = _open(browser, world, "/", 1440)
    page.locator('aside.dk-rail a.dk-rail__item[data-go="/dashboard"]').click()
    page.wait_for_timeout(700)
    assert _pane(page, "main")["path"] == "/dashboard"
    page.context.close()


# ---- 7. trang moi tu vao khung (khong sua tung trang) ----

def test_new_route_enters_shell_without_page_changes(browser, world):
    page, errs = _open(browser, world, "/listings", 1440)
    page.evaluate("""()=>{var A=window.TrueNestApp;
      A.route('/zzwide','ZZ',function(ctx){ctx.el.insertAdjacentHTML('beforeend','<a class="v3-lr" data-go="/zzwide/7" href="#">zz row</a>');return {}});
      A.route('/zzwide/:id','ZZ chi tiet',function(ctx){ctx.el.insertAdjacentHTML('beforeend','<p class="zz-det">det '+ctx.params.id+'</p>');
        return {buttons:function(){return {main:{text:'Lam ZZ',onClick:function(){}}}}}});
      A.go('/zzwide')}""")
    page.wait_for_timeout(800)
    assert _pane(page, "list")["path"] == "/zzwide"            # tu mo dong dau (§12.2)
    assert _pane(page, "detail")["path"] == "/zzwide/7"
    assert "Lam ZZ" in page.locator('section.view[data-pane="detail"] .tn-page-header .actionbar').inner_text()
    assert errs == []
    page.context.close()


# ---- 8. pham vi: khach / cong / admin khong co khung ----

# ADMINWIDE 07/12 (Khanh duyet bo mau 17 anh): /admin* CO khung man lon rieng (menu cap hai); do tests/test_adminwide_07_12.py kiem. Ban goc co them "/admin".
@pytest.mark.parametrize("path", ["/me", "/terms"])
def test_no_shell_on_renter_gate_admin(browser, world, path):
    page, _ = _open(browser, world, path, 1440)
    assert page.evaluate("document.documentElement.getAttribute('data-shell')") in (None, "")
    assert _rail(page) is None
    page.context.close()


# ---- 9. TGFIX 33a394dc: cung path khac query van mo; cung path cung query thi khong ----

def test_tgfix_query_string_still_compared(browser, world):
    page, _ = _open(browser, world, "/listings", 1440)
    page.evaluate("window.TrueNestApp.go('/listings?status=rented')")
    page.wait_for_timeout(500)
    n1 = page.locator("#app>section.view").count()
    page.evaluate("window.TrueNestApp.go('/listings?status=rented')")
    page.wait_for_timeout(500)
    assert page.locator("#app>section.view").count() == n1
    assert "status=rented" in page.url
    page.context.close()


# ---- 10. khong mau hex / khong doc nen tang ngoai lop boc trong tep moi ----

def test_new_files_obey_grep_gates():
    root = Path(__file__).resolve().parents[1] / "webapp" / "static" / "v3"
    import re
    for name in ("shell3.js", "shell3.css"):
        src = (root / name).read_text(encoding="utf-8")
        assert not re.search(r"#[0-9a-fA-F]{3,6}\b", src), name
        assert "window.Telegram" not in src and "location." not in src and "fetch(" not in src and "matchMedia" not in src, name
    css = (root / "shell3.css").read_text(encoding="utf-8")
    rules = [r.strip() for r in re.split(r"}", re.sub(r"/\*.*?\*/", "", css, flags=re.S)) if "{" in r]
    for r in rules:
        sel = r.split("{")[-2 if r.count("{") > 1 else 0].strip()
        if sel.startswith("@") or not sel:
            continue
        for part in sel.split(","):
            assert 'html[data-shell="wide"]' in part, part


# ---- 11. §13 (Khanh duyet anh 07/12): 5 cho lech sau vong anh r4 ----

def test_dashboard_uses_wide_column_at_1440(browser, world):
    """§13.1: Dashboard 1440 rong toi 1120px, khong dung o ~824px."""
    page, _ = _open(browser, world, "/dashboard", 1440)
    page.wait_for_timeout(1200)
    w = page.evaluate("""()=>{var v=[...document.querySelectorAll('#app>section.view[data-pane]')].filter(e=>!e.hidden).pop();
      var kids=[...v.children].filter(e=>!e.classList.contains('tn-page-header'));
      return Math.max(...kids.map(e=>e.getBoundingClientRect().width))}""")
    assert 1000 <= w <= 1121, w
    page.context.close()


def test_listing_detail_two_columns_follow_pane_width(browser, world):
    """§13.2: hai cot chi tiet can tinh theo be rong o chi tiet, khong theo cua so.
    Kieu luoi o 1440 lam o chi tiet hep (~640px) -> mot cot: khoi gia nam duoi anh."""
    page, _ = _open(browser, world, "/listings", 1440, init="localStorage.setItem('tn3.list','luoi');")
    page.wait_for_selector('section.view[data-pane="detail"] .tn-dh', timeout=5000)
    page.wait_for_timeout(600)
    r = page.evaluate("""()=>{var d=document.querySelector('section.view[data-pane="detail"]:not([hidden])');
      var h=d.querySelector('.tn-hero').getBoundingClientRect(), p=d.querySelector('.tn-dh').getBoundingClientRect();
      return {heroBottom:h.bottom, priceTop:p.top, paneW:d.getBoundingClientRect().width}}""")
    assert r["paneW"] < 760, r
    assert r["priceTop"] >= r["heroBottom"] - 1, r
    page.context.close()
    # kieu chat o 1440 (o chi tiet rong) van giu hai cot
    page, _ = _open(browser, world, "/listings", 1440)
    page.wait_for_selector('section.view[data-pane="detail"] .tn-dh', timeout=5000)
    page.wait_for_timeout(600)
    r = page.evaluate("""()=>{var d=document.querySelector('section.view[data-pane="detail"]:not([hidden])');
      var h=d.querySelector('.tn-hero').getBoundingClientRect(), p=d.querySelector('.tn-dh').getBoundingClientRect();
      return {heroRight:h.right, priceLeft:p.left}}""")
    assert r["priceLeft"] >= r["heroRight"] - 1, r
    page.context.close()


@pytest.mark.parametrize("width", [1024, 1440])
def test_open_row_is_marked_current(browser, world, width):
    """§13.3: dong dang mo o o chi tiet duoc danh dau aria-current va to nen khac dong thuong."""
    page, _ = _open(browser, world, "/listings", width)
    page.wait_for_selector('section.view[data-pane="detail"]', timeout=5000)
    page.wait_for_timeout(500)
    r = page.evaluate("""()=>{var det=document.querySelector('section.view[data-pane="detail"]:not([hidden])').getAttribute('data-path');
      var rows=[...document.querySelectorAll('section.view[data-pane="list"]:not([hidden]) [data-go]')].filter(a=>a.getAttribute('data-go').split('?')[0]===det);
      var cur=[...document.querySelectorAll('section.view[data-pane="list"]:not([hidden]) [data-go][aria-current]')];
      var other=[...document.querySelectorAll('section.view[data-pane="list"]:not([hidden]) a.v3-lr')].find(a=>a.getAttribute('data-go')!==det);
      return {n:rows.length, cur:cur.map(a=>a.getAttribute('data-go')), det:det,
        bgCur: rows.length?getComputedStyle(rows[0]).backgroundColor:'', bgOther: other?getComputedStyle(other).backgroundColor:''}}""")
    assert r["n"] >= 1 and r["cur"] == [r["det"]], r
    assert r["bgCur"] != r["bgOther"], r
    # bam dong khac -> dau chuyen sang dong moi
    page.locator('section.view[data-pane="list"] a.v3-lr').nth(1).click()
    page.wait_for_timeout(600)
    cur = page.evaluate("""()=>[...document.querySelectorAll('section.view[data-pane="list"]:not([hidden]) [data-go][aria-current]')].map(a=>a.getAttribute('data-go'))""")
    det = _pane(page, "detail")["path"]
    assert cur == [det], (cur, det)
    page.context.close()


@pytest.mark.parametrize("path,label", [("/listings", "Quản lý căn"), ("/clients", "Quản lý khách")])
def test_list_pane_title_matches_rail_label(browser, world, path, label):
    """§13.4: dau o danh sach ghi dung ten muc tren menu trai."""
    page, _ = _open(browser, world, path, 1440)
    page.wait_for_timeout(800)
    t = page.locator('section.view[data-pane="list"]:not([hidden]) .tn-page-header').inner_text().split("\n")[0].strip()
    assert t == label, t
    page.context.close()


@pytest.mark.parametrize("path", ["/dashboard", "/settings", "/viewings"])
def test_page_title_not_repeated_below_pane_header(browser, world, path):
    """§13.4: ten man khong lap lai lan hai (h1 lon) ngay duoi dau o."""
    page, _ = _open(browser, world, path, 1440)
    page.wait_for_timeout(1500)
    r = page.evaluate("""()=>{var out=[];document.querySelectorAll('#app>section.view[data-pane]:not([hidden])').forEach(v=>{
      var hd=v.querySelector('.tn-page-header'); if(!hd) return; var t=hd.innerText.split('\\n')[0].trim();
      var dup=[...v.querySelectorAll('h1,h2')].filter(h=>!hd.contains(h)&&h.offsetParent!==null&&h.innerText.trim()===t);
      if(dup.length) out.push(t)}); return out}""")
    assert r == [], r
    page.context.close()


def test_marked_head_actions_move_into_detail_header_when_wide(browser, world):
    """§13.5: khoi [data-head-actions] cua trang chi tiet nam trong dau o khi khung wide; 390 giu nguyen trong than."""
    script = """()=>{var A=window.TrueNestApp;
      A.route('/zzhead','ZZ',function(ctx){ctx.el.insertAdjacentHTML('beforeend','<a class="v3-lr" data-go="/zzhead/3" href="#">zz</a>');return {}});
      A.route('/zzhead/:id','ZZ chi tiet',function(ctx){ctx.el.insertAdjacentHTML('beforeend','<div class="zz-body"><p>det</p><div data-head-actions><button type="button" class="zz-act">Doi gio</button></div></div>');return {}});
      A.go('/zzhead/3')}"""
    page, errs = _open(browser, world, "/listings", 1440)
    page.evaluate(script)
    page.wait_for_timeout(800)
    inside = page.evaluate("""()=>{var b=document.querySelector('section.view[data-path="/zzhead/3"]:not([hidden]) .zz-act');
      return !!b && !!b.closest('.tn-page-header')}""")
    assert inside
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(600)
    back = page.evaluate("""()=>{var b=document.querySelector('section.view[data-path="/zzhead/3"] .zz-act');
      return !!b && !b.closest('.tn-page-header') && !!b.closest('.zz-body')}""")
    assert back
    assert errs == []
    page.context.close()


# ---- §14: loi Khanh bao tren may that 07/12 ----

_INSETS = ("document.documentElement.style.setProperty('--tg-safe-area-inset-top','24px');"
           "document.documentElement.style.setProperty('--tg-content-safe-area-inset-top','46px');")


@pytest.mark.parametrize("width", [1024, 1440])
def test_shell_clears_telegram_top_buttons(browser, world, width):
    """§14.1: rail va dau cac o nam duoi vung an toan tren (nut Dong / ... cua Telegram)."""
    page, _ = _open(browser, world, "/listings", width)
    page.evaluate(_INSETS)
    page.wait_for_timeout(300)
    tops = page.evaluate("""()=>[...document.querySelectorAll('#app>aside.dk-rail,#app>section.view[data-pane]')]
      .filter(e=>!e.hidden&&e.offsetParent!==null).map(e=>e.getBoundingClientRect().top)""")
    assert len(tops) >= 3 and min(tops) >= 70, tops
    bottom = page.evaluate("document.querySelector('#app>section.view[data-pane=\"list\"]').getBoundingClientRect().bottom")
    assert bottom <= page.viewport_size["height"] + 1, bottom
    page.context.close()


def test_single_pane_content_centered_at_1440(browser, world):
    """§14.3: noi dung mot o can giua, khong don trai; tieu de thang mep noi dung."""
    page, _ = _open(browser, world, "/settings", 1440)
    page.wait_for_timeout(800)
    m = page.evaluate("""()=>{var v=[...document.querySelectorAll('#app>section.view[data-pane="main"]')].filter(e=>!e.hidden)[0];
      var pb=v.getBoundingClientRect();var k=[...v.children].filter(e=>!e.classList.contains('tn-page-header'))
        .map(e=>e.getBoundingClientRect()).filter(r=>r.width>0).sort((a,b)=>b.width-a.width)[0];
      var t=v.querySelector('.tn-page-header .tn-page-header__title').getBoundingClientRect();
      return {l:k.left-pb.left,r:pb.right-k.right,kl:k.left,tl:t.left}}""")
    assert abs(m["l"] - m["r"]) <= 20 and m["l"] > 100, m
    assert abs(m["tl"] - m["kl"]) <= 24, m
    page.context.close()


# ---- §15: iPad doc 744-899, menu o thanh day (Khanh duyet 07/12) ----

@pytest.mark.parametrize("width,height", [(744, 1133), (820, 1180)])
def test_portrait_ipad_has_bottom_menu_and_list_detail(browser, world, width, height):
    page, errs = _open(browser, world, "/listings", width, height=height)
    page.evaluate("document.documentElement.style.setProperty('--tg-safe-area-inset-bottom','20px')")
    page.wait_for_timeout(300)
    assert page.evaluate("document.documentElement.getAttribute('data-shell')") == "wide"
    rail = _rail(page)
    assert rail and rail["x"] == 0 and rail["w"] >= width - 1, rail
    assert all(i["label"] for i in rail["items"]), rail
    box = page.evaluate("""()=>{var r=document.querySelector('#app>aside.dk-rail').getBoundingClientRect();
      var a=document.querySelector('#app').getBoundingClientRect();
      var it=document.querySelector('#app>aside.dk-rail a.dk-rail__item').getBoundingClientRect();return {top:r.top,bottom:r.bottom,itemBottom:it.bottom,app:a.bottom}}""")
    # thanh day ghim day khung app (cao theo viewportStableHeight), khong theo cua so
    assert abs(box["bottom"] - box["app"]) <= 1 and box["app"] <= height + 1 and box["top"] > box["app"] - 120, box
    assert box["itemBottom"] <= box["app"] - 20, box      # chua vung an toan duoi
    assert 338 <= _pane(page, "list")["w"] <= 342
    det = _pane(page, "detail")
    assert det and det["x"] >= 339 and det["path"].startswith("/listings/")
    assert errs == []
    page.context.close()


def test_portrait_bottom_menu_hides_while_typing(browser, world):
    page, _ = _open(browser, world, "/clients/new", 820, height=1180)
    page.wait_for_timeout(500)
    assert _rail(page) is not None
    page.locator("section.view:not([hidden]) input").first.focus()
    page.wait_for_timeout(200)
    assert _rail(page) is None
    page.context.close()


def test_portrait_rail_back_to_side_at_1024(browser, world):
    page, _ = _open(browser, world, "/listings", 1024, height=1366)
    rail = _rail(page)
    assert rail and rail["w"] <= 100 and page.evaluate("document.querySelector('#app>aside.dk-rail').getBoundingClientRect().height") > 1000
    page.context.close()
