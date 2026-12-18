"""ADMINWIDE 07/12/2026: Quan tri o man lon (Khanh duyet 17 anh ui/mock-admin-wide-2026-12-07).

Chromium that, server.py that (DB tam, DEV_MODE), /api/admin/* tra du lieu gia (tests/_adminwide_fake.py).
Moi so do: menu cap hai 19 muc + «Ve app», muc hien hanh to, danh sach + chi tiet canh nhau, dai nhom kho o iPad doc,
3 nut cham cap ghim day ti le da duyet, 390px khong co menu trai, bon trang thai o khung rong."""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import re
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

import _adminwide_fake as fake  # noqa: E402
from test_v3fix_post import FAKE_TG  # noqa: E402

pytestmark = pytest.mark.timeout(120)
ADMIN = 790993

# shell3.js ADMIN_NAV: dung 19 muc, thu tu nhu ui/mock-admin-wide-2026-12-07/README.md («Them 17/12»).
MENU = [("/admin", "Tổng quan"), ("/admin/ops", "Nhật ký vận hành"), ("/admin/brokers", "Danh sách môi giới"), ("/admin/pilot", "Nhóm thử nghiệm"),
        ("/admin/support", "Yêu cầu hỗ trợ môi giới"), ("/admin/timeline", "Dòng thời gian"), ("/admin/switch", "Công tắc khẩn cấp"), ("/admin/money", "Tiền & gói"),
        ("/admin/pay", "Thanh toán & khuyến mãi"), ("/admin/broker", "Môi giới"), ("/admin/renter", "Khách thuê"), ("/admin/match", "Ghép khách với môi giới"),
        ("/admin/quiet", "Giờ yên lặng"), ("/admin/khoreview", "Chấm cặp danh mục"), ("/admin/bridge", "Cầu Zalo và WhatsApp"), ("/admin/spam", "Chống spam & giới hạn"),
        ("/admin/aibudget", "AI: ngân sách"), ("/admin/aiuse", "AI: lượt dùng"), ("/admin/log", "Nhật ký thay đổi")]
SHORT = {"/admin/ops": "Nhật ký", "/admin/brokers": "DS môi giới", "/admin/pilot": "Thử nghiệm", "/admin/support": "Hỗ trợ", "/admin/timeline": "Thời gian",
         "/admin/switch": "Khẩn cấp", "/admin/pay": "Thanh toán", "/admin/broker": "Cài MG", "/admin/match": "Ghép khách", "/admin/quiet": "Yên lặng", "/admin/khoreview": "Kho",
         "/admin/bridge": "Cầu", "/admin/spam": "Giới hạn", "/admin/aibudget": "AI ngân sách", "/admin/aiuse": "AI lượt", "/admin/log": "Thay đổi"}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "webapp"))
    from core import config, group_gate
    import db
    import server
    import api_admin

    old = (config.DB_PATH, server.DEV_MODE, config.ADMIN_TELEGRAM_ID, group_gate.enabled)
    config.DB_PATH = str(tmp_path_factory.mktemp("adminwide") / "adminwide.db")
    server.DEV_MODE = True
    config.ADMIN_TELEGRAM_ID = ADMIN
    group_gate.enabled = lambda: False
    db.init_db()
    db.get_or_create_broker(ADMIN, "adminwide", "Khanh")
    settings = api_admin.get_settings_api(ADMIN, True)[0]
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser, settings=settings)
    browser.close()
    pw.stop()
    srv.shutdown()
    config.DB_PATH, server.DEV_MODE, config.ADMIN_TELEGRAM_ID, group_gate.enabled = old


def open_admin(world, path, width, height=800, mode="ok"):
    ctx = world.browser.new_context(viewport={"width": width, "height": height}, has_touch=width < 640, is_mobile=width < 640)
    tg = re.sub(r"viewportHeight:\d+,viewportStableHeight:\d+", "viewportHeight:%d,viewportStableHeight:%d" % (height, height), FAKE_TG).replace("colorScheme:'light'", "colorScheme:'dark'")
    ctx.route("**/telegram-web-app.js", lambda r, *_: r.fulfill(status=200, content_type="application/javascript", body=tg))
    fake.install(ctx, world.settings, mode)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("PE " + str(e)[:200]))
    page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, ADMIN),
              wait_until="domcontentloaded" if mode == "hang" else "networkidle")
    page.wait_for_timeout(900)
    return page, errs


def rail(page):
    return page.evaluate("""()=>{var r=document.querySelector('#app>aside.dk-rail');if(!r||r.offsetParent===null)return null;
      var b=r.getBoundingClientRect(), vis=function(e){return !!e&&e.offsetParent!==null&&getComputedStyle(e).display!=='none'};
      var items=[...r.querySelectorAll('a.dk-rail__item[data-adm]')];
      var back=r.querySelector('a.dk-rail__item[data-adm-back]');
      var cur=items.filter(a=>a.getAttribute('aria-current')==='page');
      var bg=function(a){return a?getComputedStyle(a).backgroundColor:''};
      return {w:b.width,x:b.left,h:b.height,scrollH:r.scrollHeight,
        items:items.map(a=>({to:a.getAttribute('data-go'),label:a.querySelector('.dk-rail__label').textContent.trim(),short:a.querySelector('.dk-rail__short').textContent.trim(),
          labelVis:vis(a.querySelector('.dk-rail__label')),shortVis:vis(a.querySelector('.dk-rail__short')),cur:a.getAttribute('aria-current')})),
        back:back?{label:back.textContent.trim(),go:back.getAttribute('data-go'),vis:vis(back)}:null,
        curBg:bg(cur[0]),otherBg:bg(items.find(a=>a.getAttribute('aria-current')!=='page')),
        curTo:cur.map(a=>a.getAttribute('data-go')), brand:(r.querySelector('.dk-brand__t b')||{}).textContent}}""")


def pane(page, name):
    return page.evaluate("""(n)=>{var v=[...document.querySelectorAll('#app>section.view[data-pane="'+n+'"]')].filter(e=>!e.hidden&&getComputedStyle(e).display!=='none');
      if(!v.length)return null;var b=v[0].getBoundingClientRect();return {path:v[0].getAttribute('data-path'),x:b.left,w:b.width,h:b.height,bottom:b.bottom,text:v[0].innerText}}""", name)


# ---- 1. menu cap hai o moi man Quan tri ----

@pytest.mark.parametrize("width", [1280, 820])
@pytest.mark.parametrize("path", [m[0] for m in MENU])
def test_second_level_menu_on_every_admin_screen(world, width, path):
    page, errs = open_admin(world, path, width)
    r = rail(page)
    assert r, "khong co menu trai ở " + path
    assert r["brand"] == "Quản trị"
    assert [(i["to"], i["label"]) for i in r["items"]] == MENU  # dung 19 muc, dung thu tu, dung chu
    assert r["back"] and r["back"]["label"] == "Về trang chính" and r["back"]["go"] == "/" and r["back"]["vis"]
    assert r["curTo"] == [path], r["curTo"]  # dung 1 muc hien hanh = trang dang mo
    assert r["curBg"] != r["otherBg"] and r["curBg"] not in ("rgba(0, 0, 0, 0)", "transparent")  # muc hien hanh duoc to nen
    if width >= 1200:
        assert r["w"] >= 230 and all(i["labelVis"] and not i["shortVis"] for i in r["items"])
    else:
        assert r["w"] <= 100 and all(i["shortVis"] and not i["labelVis"] for i in r["items"])
        for i in r["items"]:
            assert i["short"] == SHORT.get(i["to"], i["label"]), i  # nhan ngan da duyet nguyen van trong README
    assert not [e for e in errs if "PE" in e], errs
    page.context.close()


def test_menu_scrolls_by_itself_at_1280x800(world):
    # Khanh 10/12: muc cao >= 44px, chu 14px => 19 muc khong con vua 800px; menu tu cuon (overflow-y:auto, cao bang khung nhin), trang khong cuon theo.
    page, _ = open_admin(world, "/admin", 1280, 800)
    r = rail(page)
    assert r["h"] <= 800 and r["scrollH"] > r["h"], r
    assert page.evaluate("getComputedStyle(document.querySelector('#app>aside.dk-rail')).overflowY") == "auto"
    assert page.evaluate("document.documentElement.scrollHeight-innerHeight") <= 1
    assert page.evaluate("Math.min(...[...document.querySelectorAll('#app>aside.dk-rail a.dk-rail__item')].map(a=>a.getBoundingClientRect().height))") >= 44
    page.context.close()


def test_menu_fits_1180px_high_at_820_without_scroll(world):
    page, _ = open_admin(world, "/admin", 820, 1180)
    r = rail(page)
    assert r["scrollH"] <= r["h"] + 2, r
    page.context.close()


@pytest.mark.parametrize("sub,active", [("/admin/khostock", "/admin/khoreview"), ("/admin/reviews", "/admin/match"), ("/admin/zalo", "/admin/bridge"), ("/admin/tiers", "/admin/money")])
def test_sub_pages_highlight_their_menu_item(world, sub, active):
    page, _ = open_admin(world, sub, 1280)
    assert rail(page)["curTo"] == [active]
    page.context.close()


def test_menu_click_switches_page_and_highlight(world):
    page, _ = open_admin(world, "/admin", 1280)
    page.click('#app>aside.dk-rail a[data-go="/admin/pilot"]')
    page.wait_for_timeout(700)
    assert rail(page)["curTo"] == ["/admin/pilot"]
    assert pane(page, "list")["path"] == "/admin/pilot"
    page.click('#app>aside.dk-rail a[data-go="/admin/money"]')
    page.wait_for_timeout(700)
    assert rail(page)["curTo"] == ["/admin/money"]
    assert pane(page, "list") is None and pane(page, "main")["path"] == "/admin/money"
    page.context.close()


def test_ve_app_returns_to_main_menu(world):
    page, _ = open_admin(world, "/admin/brokers", 1280)
    page.click('#app>aside.dk-rail a[data-adm-back]')
    page.wait_for_timeout(900)
    assert page.evaluate("document.querySelectorAll('#app>aside.dk-rail a[data-adm]').length") == 0
    assert page.evaluate("document.documentElement.hasAttribute('data-admin')") is False
    items = page.evaluate("[...document.querySelectorAll('#app>aside.dk-rail a.dk-rail__item[data-go]')].map(a=>a.getAttribute('data-go'))")
    assert "/dashboard" in items and "/listings" in items
    page.context.close()


def test_overview_row_opens_group_page_inside_shell(world):
    page, _ = open_admin(world, "/admin", 1280)
    page.click('section.view[data-pane="main"] a[data-go="/admin/money"]')
    page.wait_for_timeout(700)
    assert pane(page, "main")["path"] == "/admin/money" and rail(page)["curTo"] == ["/admin/money"]
    assert page.evaluate("document.querySelectorAll('#app>section.view[data-pane]').length") == 1
    page.context.close()


# ---- 2. danh sach + chi tiet canh nhau ----

@pytest.mark.parametrize("width,railw,listw", [(1280, 240, 400), (820, 96, 340)])
@pytest.mark.parametrize("path,list_path,detail_prefix", [("/admin/brokers", "/admin/brokers", "/admin/brokers/"), ("/admin/pilot", "/admin/pilot", "/admin/pilot/"),
                                                            ("/admin/ops", "/admin/ops", "/admin/ops/"), ("/admin/timeline", "/admin/timeline", "/admin/timeline/")])
def test_list_and_detail_side_by_side(world, width, railw, listw, path, list_path, detail_prefix):
    page, _ = open_admin(world, path, width)
    r, lst, det = rail(page), pane(page, "list"), pane(page, "detail")
    assert lst and det, (lst, det)
    assert lst["path"] == list_path and det["path"].startswith(detail_prefix), det["path"]
    assert abs(r["w"] - railw) <= 1 and abs(lst["w"] - listw) <= 1, (r["w"], lst["w"])
    assert r["x"] < lst["x"] < det["x"] and abs(det["x"] - (lst["x"] + lst["w"])) <= 1  # ba cot canh nhau
    assert det["w"] > 380
    page.context.close()


def test_broker_row_click_changes_detail_without_new_history(world):
    page, _ = open_admin(world, "/admin/brokers", 1280)
    first = pane(page, "detail")["path"]
    page.click('section.view[data-pane="list"] a.adm-brokers__row >> nth=2')
    page.wait_for_timeout(900)
    det = pane(page, "detail")
    assert det["path"] != first and det["path"] == "/admin/brokers/9102", det["path"]
    assert "Trần Quang Vinh" in det["text"]
    assert page.evaluate("""()=>[...document.querySelectorAll('section.view[data-pane="list"] a[aria-current="true"]')].map(a=>a.getAttribute('data-go'))""") == ["/admin/brokers/9102"]
    assert page.evaluate("history.length") <= 2  # thay chi tiet bang replace
    page.context.close()


def test_broker_detail_two_columns_and_row_title_at_1280(world):
    page, _ = open_admin(world, "/admin/brokers", 1280)
    cols = page.evaluate("""()=>{var c=document.querySelector('section.view[data-pane="detail"] .adm-brokers__cols');var l=c.querySelector('.adm-brokers__l').getBoundingClientRect();
      var t=c.querySelector('.adm-brokers__o5').getBoundingClientRect();return {lx:l.left,tx:t.left,lw:l.width}}""")
    assert cols["tx"] > cols["lx"] + cols["lw"] - 1  # lien he/xem tiep ben trai, so lieu ben phai
    title = page.evaluate("document.querySelector('section.view[data-pane=\"list\"] [data-page-title]').textContent")
    assert title == "Danh sách môi giới"
    page.context.close()


def test_broker_detail_single_column_at_820(world):
    page, _ = open_admin(world, "/admin/brokers", 820, 1180)
    cols = page.evaluate("""()=>{var c=document.querySelector('section.view[data-pane="detail"] .adm-brokers__cols');var l=c.querySelector('.adm-brokers__o4').getBoundingClientRect();
      var t=c.querySelector('.adm-brokers__o5').getBoundingClientRect();return {lb:l.bottom,tt:t.top,lx:l.left,tx:t.left}}""")
    assert cols["tt"] >= cols["lb"] - 1 and abs(cols["tx"] - cols["lx"]) <= 2, cols  # xep doc: so lieu duoi lien he
    page.context.close()


def test_overview_columns(world):
    p1, _ = open_admin(world, "/admin", 1280)
    assert p1.evaluate("getComputedStyle(document.querySelector('[data-adm-hub]')).columnCount") == "3"
    assert p1.evaluate("document.querySelector('[data-adm-hub]').scrollWidth<=document.querySelector('[data-adm-hub]').clientWidth+1")
    p1.context.close()
    p2, _ = open_admin(world, "/admin", 820, 1180)
    assert p2.evaluate("getComputedStyle(document.querySelector('[data-adm-hub]')).columnCount") == "2"
    p2.context.close()


def test_ops_tab_label_short_in_wide_only(world):
    page, _ = open_admin(world, "/admin/ops", 1280)
    # mau anh 08: «Tin gui Khanh»; ten truy cap giu nguyen. Nhan nguyen ven nam trong DOM (390px khong doi).
    w = page.evaluate("""()=>{var b=document.querySelector('section.view[data-pane="list"] [data-tab="sent"]');return {text:b.textContent,after:getComputedStyle(b,'::before').content,fs:getComputedStyle(b).fontSize,
      right:b.getBoundingClientRect().right,box:b.closest('section').getBoundingClientRect().right}}""")
    assert w["text"] == "Tin đã gửi cho Khanh" and "Tin gửi Khanh" in w["after"] and w["fs"] == "0px" and w["right"] <= w["box"] + 1
    page.context.close()


# ---- 3. Kho: dai nhom o iPad doc, 3 nut day ----

def test_kho_820_strip_replaces_list_column(world):
    page, _ = open_admin(world, "/admin/khoreview", 820, 1180)
    assert pane(page, "list") is None  # cot nhom an
    strip = page.evaluate("""()=>{var s=document.querySelector('section.view[data-pane="detail"] [data-qs]');var b=s.getBoundingClientRect();
      return {text:s.innerText.replace(/\\s+/g,' '),visible:s.offsetParent!==null&&b.height>20,btns:[...s.querySelectorAll('button')].map(x=>x.disabled)}}""")
    assert strip["visible"] and strip["text"].startswith("Nhóm 1/5"), strip
    assert strip["btns"] == [True, False]  # nhom dau: ‹ tat, › bam duoc
    det = pane(page, "detail")
    assert det["x"] <= 98  # hai tin co ca khung rong, chi con menu 96px
    page.click('section.view[data-pane="detail"] [data-qs] button >> nth=1')
    page.wait_for_timeout(900)
    assert pane(page, "detail")["path"] == "/admin/khoreview/k1a/k1b"
    assert "Nhóm 2/5" in page.evaluate("document.querySelector('[data-qs]').innerText.replace(/\\s+/g,' ')")
    page.context.close()


def test_kho_1280_has_group_column_and_no_strip(world):
    page, _ = open_admin(world, "/admin/khoreview", 1280)
    lst, det = pane(page, "list"), pane(page, "detail")
    assert lst and det and abs(lst["w"] - 400) <= 1
    assert page.evaluate("document.querySelectorAll('section.view[data-pane=\"list\"] .v3-adm-gr').length") == 5
    assert page.evaluate("getComputedStyle(document.querySelector('[data-qs]')).display") == "none"
    cur = page.evaluate("""()=>[...document.querySelectorAll('section.view[data-pane="list"] [aria-current="true"]')].map(a=>a.getAttribute('data-pair'))""")
    assert cur == ["k0a|k0b"], cur  # nhom dang cham duoc danh dau
    page.click('section.view[data-pane="list"] .v3-adm-gr__b >> nth=2')
    page.wait_for_timeout(900)
    assert pane(page, "detail")["path"] == "/admin/khoreview/k2a/k2b"
    page.context.close()


@pytest.mark.parametrize("width,height", [(1280, 800), (820, 1180)])
def test_pair_three_buttons_docked_with_approved_proportions(world, width, height):
    page, _ = open_admin(world, "/admin/khoreview", width, height)
    r = page.evaluate("""()=>{var d=document.querySelector('section.view[data-pane="detail"]');var bar=d.querySelector(':scope>.actionbar');var db=d.getBoundingClientRect();
      var bb=bar.getBoundingClientRect();var bt=[...bar.querySelectorAll('button')].map(b=>({t:b.textContent.trim(),w:b.getBoundingClientRect().width,cls:b.className}));
      return {barBottom:bb.bottom,paneBottom:db.bottom,barTop:bb.top,paneTop:db.top,bt:bt,inHeader:!!d.querySelector('.tn-page-header .actionbar'),vh:innerHeight}}""")
    assert [b["t"] for b in r["bt"]] == ["Bỏ qua", "Khác căn", "Cùng căn"], r
    assert abs(r["barBottom"] - r["paneBottom"]) <= 2 and r["barBottom"] <= r["vh"] + 1  # ghim day o chi tiet, khong bi cat
    assert not r["inHeader"]
    w = [b["w"] for b in r["bt"]]
    assert w[0] < w[1] * 0.6 and abs(w[1] - w[2]) <= 2  # Bo qua hep, Khac can = Cung can (da duyet 21/11)
    page.context.close()


def test_pair_buttons_still_work_in_wide_shell(world):
    page, _ = open_admin(world, "/admin/khoreview", 1280)
    page.click('section.view[data-pane="detail"] > .actionbar button:has-text("Cùng căn")')
    page.wait_for_timeout(900)
    assert pane(page, "detail")["path"].endswith("/merge")
    page.context.close()


# ---- 4. 390px khong doi ----

@pytest.mark.parametrize("path", ["/admin", "/admin/brokers", "/admin/khoreview", "/admin/ops", "/admin/pilot", "/admin/timeline", "/admin/money"])
def test_no_left_menu_at_390(world, path):
    page, _ = open_admin(world, path, 390, 844)
    assert page.evaluate("document.documentElement.getAttribute('data-shell')") in (None, "")
    assert page.evaluate("document.documentElement.hasAttribute('data-admin')") is False
    assert rail(page) is None and page.locator("aside.dk-rail").count() == 0 and page.locator("[data-pane]").count() == 0
    assert page.evaluate("[...document.querySelectorAll('.v3-adm-qs')].every(e=>getComputedStyle(e).display==='none')")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.context.close()


def test_no_left_menu_at_743(world):
    page, _ = open_admin(world, "/admin/brokers", 743, 900)
    assert rail(page) is None and page.locator("[data-pane]").count() == 0
    page.context.close()


# ---- 5. bon trang thai o khung rong ----

def test_brokers_empty_state_wide(world):
    page, _ = open_admin(world, "/admin/brokers", 1280, mode="empty")
    lst = pane(page, "list")
    assert lst and "Chưa có môi giới nào" in lst["text"]
    assert page.locator("#app>.dk-empty").is_visible() and rail(page)
    page.context.close()


def test_brokers_error_state_wide_retry(world):
    page, _ = open_admin(world, "/admin/brokers", 1280, mode="error")
    lst = pane(page, "list")
    assert lst and "Thử lại" in lst["text"]
    assert page.locator('section.view[data-pane="list"] [role="alert"]').count() >= 1
    assert rail(page)["curTo"] == ["/admin/brokers"]
    page.context.close()


def test_session_expired_state_wide(world):
    page, _ = open_admin(world, "/admin/ops", 1280, mode="401")
    t = page.locator("body").inner_text()
    assert "hết hạn" in t.lower() or "đăng nhập" in t.lower(), t[:400]
    assert rail(page)  # menu van hien, trang trong o hien man 401
    page.context.close()


def test_kho_empty_queue_wide(world):
    page, _ = open_admin(world, "/admin/khoreview", 1280, mode="empty")
    lst = pane(page, "list")
    assert lst and "Không còn cặp nào chờ chấm" in lst["text"]
    page.context.close()


def test_kho_empty_queue_820_not_blank(world):
    page, _ = open_admin(world, "/admin/khoreview", 820, 1180, mode="empty")
    lst = pane(page, "list")
    assert lst and "Không còn cặp nào chờ chấm" in lst["text"]  # khong co chi tiet thi khong an danh sach
    page.context.close()


def test_skeleton_visible_while_loading_wide(world):
    page, _ = open_admin(world, "/admin/brokers", 1280, mode="hang")
    assert page.locator('section.view[data-pane="list"] [aria-label="Đang tải"]').count() >= 1
    assert page.locator("#app>aside.dk-rail").count() == 1 and rail(page)["curTo"] == ["/admin/brokers"]
    page.context.close()


# ---------------------------------------------------------------- lượt 2: sửa lệch mẫu (cham cap / ops / pilot / dong MG)
def test_pair_photo_strip_three_tiles_and_common_tag_wide(world):
    page, _ = open_admin(world, "/admin/khoreview", 1280)
    r = page.evaluate("""()=>{var ph=document.querySelector('.v3-adm-pc__ph');var bs=[...ph.querySelectorAll('button')].map(b=>{var r=b.getBoundingClientRect();return {w:r.width,h:r.height,x:r.x,y:r.y}});
      var tag=ph.querySelector('.v3-adm-pc__tag');var ch=[...document.querySelectorAll('.v3-adm-cmp__cols .v3-adm-ch')].map(e=>e.textContent.trim());
      return {bs:bs,tag:tag&&getComputedStyle(tag).display!=='none'&&tag.textContent,ch:ch}}""")
    assert len(r["bs"]) == 3 and r["bs"][0]["w"] > 1.7 * r["bs"][1]["w"], r      # ô lớn trái + 2 ô nhỏ
    assert r["bs"][1]["x"] == r["bs"][2]["x"] and r["bs"][2]["y"] > r["bs"][1]["y"], r  # hai ô nhỏ xếp dọc
    assert r["tag"] == "Ảnh chung", r
    assert len(r["ch"]) >= 3 and any("đăng 02/11" in c for c in r["ch"]), r          # đầu cột bảng ghi môi giới + tuổi tin
    page.context.close()


def test_pair_photo_strip_unchanged_at_390(world):
    page, _ = open_admin(world, "/admin/khoreview/k1a/k1b", 390, 844)
    r = page.evaluate("""()=>{var ph=document.querySelector('.v3-adm-pc__ph');if(!ph)return null;var vis=e=>getComputedStyle(e).display!=='none';
      return {btn:[...ph.querySelectorAll('button')].filter(vis).length,tag:[...ph.querySelectorAll('.v3-adm-pc__tag,.v3-adm-pc__n,.v3-adm-pc__more')].filter(vis).length,
              ch:[...document.querySelectorAll('.v3-adm-ch')].filter(vis).length}}""")
    assert r == {"btn": 2, "tag": 0, "ch": 0}, r   # 390: van 2 anh, khong nhan phu, khong dong phu o dau cot
    page.context.close()


@pytest.mark.parametrize("path", ["/admin/ops", "/admin/pilot"])
def test_ops_pilot_detail_two_ordered_columns_at_1280(world, path):
    page, _ = open_admin(world, path, 1280)
    r = page.evaluate("""()=>{var d=document.querySelector('section.view[data-pane="detail"]');var cols=[...d.querySelectorAll('.adm-ops__col,.adm-pilot__col')];
      return cols.map(c=>({x:c.getBoundingClientRect().x,t:[...c.querySelectorAll('.adm-ops__sech>span:first-child,.adm-brokers__sec')].map(e=>e.textContent.trim())}))}""")
    assert len(r) == 2 and r[0]["x"] < r[1]["x"], r
    if path == "/admin/ops":
        assert r[0]["t"][0].startswith("Tin đã gửi") and "Diễn biến" in r[0]["t"], r
        assert r[1]["t"][0] == "Chi tiết kỹ thuật" and "Sự kiện liên quan" in r[1]["t"], r
    else:
        assert r[0]["t"] == ["Từng việc cần thử"], r
        assert any(t.startswith("Bot đã trả lời") for t in r[1]["t"]), r
    page.context.close()


def test_broker_row_tier_on_second_line_not_cut_at_820(world):
    page, _ = open_admin(world, "/admin/brokers", 820, 1180)
    r = page.evaluate("""()=>{var e=[...document.querySelectorAll('section.view[data-pane="list"] .adm-brokers__tr')].filter(x=>x.textContent.trim()==='Premium')[0];
      var p=e.getBoundingClientRect(), l=e.closest('.adm-brokers__line');return {shown:getComputedStyle(l).display,clipped:e.scrollWidth>e.clientWidth+1,w:p.width}}""")
    assert r["shown"] == "block" and not r["clipped"] and r["w"] > 40, r
    page.context.close()


def test_rail_brand_is_real_logo_not_letter_t(world):
    """LOGO 07/12: o chu «T» gia da duoc thay bang logo Rc (svg 36px, 4 duong ve, mau qua token)."""
    for path in ("/admin/brokers", "/"):
        page, _ = open_admin(world, path, 1280)
        r = page.evaluate("""()=>{var m=document.querySelector('.dk-brand .dk-mark');if(!m)return null;var b=m.getBoundingClientRect();
          return {tag:m.tagName.toLowerCase(),paths:m.querySelectorAll('path').length,text:m.textContent.trim(),w:Math.round(b.width),h:Math.round(b.height),fill:getComputedStyle(m.querySelector('.bm-bg')).fill}}""")
        assert r and r["tag"] == "svg" and r["paths"] == 4 and r["text"] == "" and (r["w"], r["h"]) == (36, 36) and r["fill"].startswith("rgb"), (path, r)
        page.context.close()
