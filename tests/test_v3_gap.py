"""Khoang cach luoi o so lieu -> dong ke duoi (Khanh 23/11: Loi dinh the o /profile)."""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import re
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
V3CSS = ROOT / "webapp" / "static" / "v3" / "v3.css"

FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'__SCHEME__',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,openLink:n,openTelegramLink:n,showConfirm:n,showAlert:n,isExpanded:true}}})();"""

BROKER = 790411
EXPECT_GAP = 20  # .tn-sec inherits margin-top:20px; v3.css does not override it on /profile.


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("v3gap") / "v3gap.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "v3gap", "V3 GAP")
    db.update_broker(BROKER, name="Kevin Do", phone="0901234567", status="active")
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser)
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


JS_GAPS = """() => [...document.querySelectorAll('.v3-tiles')].map(t => { const n = t.nextElementSibling;
  if (!n) return null; const a = t.getBoundingClientRect(), b = n.getBoundingClientRect();
  return {next: (n.className || n.tagName).toString().slice(0, 40), text: n.textContent.trim(),
    gap: Math.round((b.top - a.bottom) * 10) / 10}; })"""


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_profile_tiles_gap_to_next_row(world, scheme):
    """/profile: lưới ô số liệu cách tiêu đề nhóm "Điểm uy tín" kế tiếp, không dính thẻ."""
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, color_scheme=scheme, has_touch=True, is_mobile=True)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG.replace('__SCHEME__', scheme)))
    page = ctx.new_page()
    page.goto("%s/v3/profile?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, BROKER), wait_until="networkidle")
    page.wait_for_selector(".v3-tiles", timeout=6000)
    page.wait_for_timeout(300)
    gaps = [g for g in page.evaluate(JS_GAPS) if g]
    ctx.close()
    assert gaps, "khong thay .v3-tiles"
    assert all(g["text"] == "Điểm uy tín" for g in gaps), gaps
    assert all(g["gap"] > 0 for g in gaps), gaps
    assert all(g["gap"] == EXPECT_GAP for g in gaps), gaps


def test_css_tiles_followed_by_rows_have_margin():
    css = V3CSS.read_text(encoding="utf-8")
    assert re.search(r"\.v3-tiles\s*\+\s*\.tn-rows[^{]*\{[^}]*margin-top:\s*12px", css), "thieu luat .v3-tiles + .tn-rows {margin-top:12px}"


def test_css_hub_client_age_never_wraps():
    """Dong 'Khach can can' tren trang chinh: chu 'hom nay' o cot phai khong xuong dong khi ten khach dai (QA 20, tai phat sau QA1)."""
    css = V3CSS.read_text(encoding="utf-8")
    assert re.search(r"\.v3-cr__l1\s+\.v3-mono\s*\{[^}]*white-space:\s*nowrap", css)
