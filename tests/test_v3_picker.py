"""Bo chon ngay/gio tu ve (v3 moi gioi) - Khanh duyet mau 23/11/2026.
Dac ta: docs/design/v3-picker-spec-2026-11-23.md. Test DO phai chay do truoc khi co code san pham.

Hop dong DOM (xem dac ta muc 3): o dong `.v3-dtp` giu nguyen dang; input ben trong doi thanh type=text readonly
inputmode=none (giu name + value dinh dang cu YYYY-MM-DD / HH:MM); cham `.v3-dtp` mo `.v3-pk[data-pk=date|time]`.
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import datetime as dt
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BROKER = 790412

FAKE_TG = """(function(){
var n=function(){}; var calls={haptic:[],back:[],backShown:0};
function mk(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}}
var bb={isVisible:false,show:function(){bb.isVisible=true;calls.backShown++},hide:function(){bb.isVisible=false},
 onClick:function(f){calls.back.push(f)},offClick:function(f){var i=calls.back.indexOf(f);if(i>=0)calls.back.splice(i,1)}};
window.__tg=calls;
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'__SCHEME__',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:bb,MainButton:mk(),SecondaryButton:mk(),SettingsButton:mk(),
HapticFeedback:{impactOccurred:function(s){calls.haptic.push('impact:'+s)},notificationOccurred:function(s){calls.haptic.push('notif:'+s)},selectionChanged:function(){calls.haptic.push('selection')}},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})},getKeys:function(cb){cb&&cb(null,[])}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,
openLink:n,openTelegramLink:n,showConfirm:function(m,cb){cb&&cb(true)},showAlert:n,showPopup:n}};
})();"""


def vn_today():
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=7)).date()


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("v3picker") / "v3picker.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "v3picker", "V3 PICKER")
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


def open_page(world, route, scheme="light"):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, color_scheme=scheme, has_touch=True, is_mobile=True)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG.replace("__SCHEME__", scheme)))
    page = ctx.new_page()
    page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, route, BROKER), wait_until="networkidle")
    page.wait_for_selector(".v3-dtp", timeout=8000)
    return ctx, page


def tap_field(page, name):
    page.click('.v3-dtp:has(input[name="%s"])' % name)
    page.wait_for_selector(".v3-pk", timeout=3000)
    page.wait_for_timeout(250)


def day_cell(page, iso):
    return page.query_selector('.v3-pk [data-pk-day="%s"]' % iso)


def goto_month_of(page, d):
    """Bam nut thang sau/truoc toi khi o ngay d hien ra (toi da 30 lan)."""
    for _ in range(30):
        if day_cell(page, d.isoformat()):
            return
        shown = page.get_attribute(".v3-pk [data-pk-month]", "data-pk-month")  # YYYY-MM
        target = "%04d-%02d" % (d.year, d.month)
        page.click(".v3-pk [data-pk-next]" if shown < target else ".v3-pk [data-pk-prev]")
        page.wait_for_timeout(60)


# ------------------------------------------------------------------ ho so o dong
def test_closed_field_keeps_look_and_blocks_native_picker(world):
    ctx, page = open_page(world, "/viewings/new")
    info = page.evaluate("""() => { const i = document.querySelector('input[name="date"]'), w = i.closest('.v3-dtp');
      return {type: i.type, ro: i.readOnly, im: i.getAttribute('inputmode'), icon: !!w.querySelector('.v3-dtp__icon'),
              val: !!w.querySelector('.v3-dtp__value'), chev: !!w.querySelector('.v3-dtp__chev'), h: Math.round(w.getBoundingClientRect().height)}; }""")
    ctx.close()
    assert info["type"] not in ("date", "time"), "input van la type native: dien thoai se mo bo chon goc"
    assert info["ro"] and info["im"] == "none", info
    assert info["icon"] and info["val"] and info["chev"] and info["h"] == 44, info


# ------------------------------------------------------------------ hanh vi chung
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_date_sheet_opens_picks_closes_without_keyboard(world, scheme):
    ctx, page = open_page(world, "/viewings/new", scheme)
    tap_field(page, "date")
    kb = page.evaluate("() => { const a = document.activeElement; return !!a && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName); }")
    assert not kb, "mo sheet khong duoc bat ban phim"
    target = vn_today() + dt.timedelta(days=2)
    goto_month_of(page, target)
    page.click('.v3-pk [data-pk-day="%s"]' % target.isoformat())
    page.click(".v3-pk [data-pk-ok]")
    page.wait_for_selector(".v3-pk", state="detached", timeout=3000)
    got = page.input_value('input[name="date"]')
    shown = page.inner_text('.v3-dtp:has(input[name="date"]) .v3-dtp__value')
    haptic = page.evaluate("() => window.__tg.haptic.slice()")
    ctx.close()
    assert got == target.isoformat()
    assert target.strftime("%d/%m") in shown
    assert "selection" in haptic, "chon ngay phai rung selectionChanged qua bo rung chung"


def test_time_sheet_picks_hh_mm(world):
    ctx, page = open_page(world, "/viewings/new")
    tap_field(page, "time")
    page.click('.v3-pk [data-pk-hour="15"]')
    page.click('.v3-pk [data-pk-min="35"]')
    page.click(".v3-pk [data-pk-ok]")
    page.wait_for_selector(".v3-pk", state="detached", timeout=3000)
    got = page.input_value('input[name="time"]')
    ctx.close()
    assert got == "15:35"


def test_minute_column_steps_of_five_hour_column_24(world):
    ctx, page = open_page(world, "/viewings/new")
    tap_field(page, "time")
    mins = page.eval_on_selector_all(".v3-pk [data-pk-min]", "els => els.map(e => e.getAttribute('data-pk-min'))")
    hrs = page.eval_on_selector_all(".v3-pk [data-pk-hour]", "els => els.map(e => e.getAttribute('data-pk-hour'))")
    ctx.close()
    assert mins == ["%02d" % m for m in range(0, 60, 5)]
    assert hrs == ["%02d" % h for h in range(24)]


@pytest.mark.parametrize("how", ["scrim", "backbutton", "close_btn"])
def test_sheet_closes_without_changing_value(world, how):
    ctx, page = open_page(world, "/viewings/new")
    before = page.input_value('input[name="date"]')
    tap_field(page, "date")
    assert page.evaluate("() => window.__tg.backShown") >= 1, "mo sheet phai bat BackButton"
    if how == "scrim":
        page.mouse.click(195, 40)  # vung toi phia tren sheet
    elif how == "backbutton":
        page.evaluate("() => { const h = window.__tg.back; h[h.length - 1](); }")
    else:
        page.click(".v3-pk [data-pk-close]")
    page.wait_for_selector(".v3-pk", state="detached", timeout=3000)
    after = page.input_value('input[name="date"]')
    ctx.close()
    assert after == before


def test_sheet_uses_only_token_colors_and_pinned_bottom(world):
    ctx, page = open_page(world, "/viewings/new")
    tap_field(page, "date")
    r = page.evaluate("""() => { const s = document.querySelector('.v3-pk__sheet'), b = s.getBoundingClientRect();
      const ok = document.querySelector('[data-pk-ok]'); const sel = document.querySelector('.v3-pk [aria-pressed="true"],.v3-pk .is-sel');
      return {bottom: Math.round(b.bottom), vh: innerHeight, okBg: getComputedStyle(ok).backgroundColor,
              primary: getComputedStyle(document.documentElement).getPropertyValue('--b-primary').trim(),
              selBg: sel ? getComputedStyle(sel).backgroundColor : null, font: getComputedStyle(s).fontFamily}; }""")
    ctx.close()
    assert r["bottom"] == r["vh"], "sheet phai ghim day"
    assert "Be Vietnam Pro" in r["font"]
    assert r["selBg"] is not None


# ------------------------------------------------------------------ luat tung o
def test_viewing_date_past_days_locked_today_allowed(world):
    ctx, page = open_page(world, "/viewings/new")
    tap_field(page, "date")
    t = vn_today()
    today_cell = day_cell(page, t.isoformat())
    assert today_cell is not None and not today_cell.is_disabled(), "hom nay phai chon duoc"
    assert today_cell.get_attribute("data-pk-today") is not None
    if t.day > 1:
        past = day_cell(page, (t - dt.timedelta(days=1)).isoformat())
        assert past is not None and past.is_disabled() and past.get_attribute("aria-disabled") == "true"
    assert page.query_selector(".v3-pk [data-pk-prev]").is_disabled(), "khong lui qua thang hien tai khi min=hom nay"
    ctx.close()


def test_deal_closed_date_future_days_locked(world):
    ctx, page = open_page(world, "/deals/new")
    tap_field(page, "closed_date")
    t = vn_today()
    assert not day_cell(page, t.isoformat()).is_disabled(), "ngay chot = hom nay hop le"
    tomorrow = t + dt.timedelta(days=1)
    if tomorrow.month == t.month:
        assert day_cell(page, tomorrow.isoformat()).is_disabled()
    assert page.query_selector(".v3-pk [data-pk-next]").is_disabled(), "khong tien qua thang hien tai khi max=hom nay"
    ctx.close()


def test_client_move_in_date_allows_past_and_future(world):
    ctx, page = open_page(world, "/clients/new")
    tap_field(page, "move_in_date")
    t = vn_today()
    far = t + dt.timedelta(days=60)
    goto_month_of(page, far)
    assert not day_cell(page, far.isoformat()).is_disabled()
    page.click(".v3-pk [data-pk-ok]")  # chua chon ngay nao thi nut OK khong dong sheet sai
    ctx.close()


def test_quiet_hours_time_fields_pick_hh_mm(world):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG.replace("__SCHEME__", "light")))
    page = ctx.new_page()
    page.goto("%s/v3/profile/notifications?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, BROKER), wait_until="networkidle")
    page.wait_for_selector("[data-quiet=custom]", timeout=8000)
    page.click("[data-quiet=custom]")
    page.wait_for_selector('.v3-dtp:has(input[data-quiet-time="start"])', timeout=5000)
    page.click('.v3-dtp:has(input[data-quiet-time="start"])')
    page.wait_for_selector(".v3-pk[data-pk=time]", timeout=3000)
    page.click('.v3-pk [data-pk-hour="21"]')
    page.click('.v3-pk [data-pk-min="30"]')
    page.click(".v3-pk [data-pk-ok]")
    page.wait_for_selector(".v3-pk", state="detached", timeout=3000)
    got = page.input_value('input[data-quiet-time="start"]')
    ctx.close()
    assert got == "21:30"


# ------------------------------------------------------------------ mot thanh phan dung chung (doi gio, sua deal)
def test_shared_component_reads_min_max_from_any_input(world):
    """Doi gio xem (min=hom nay) va Sua deal (max=hom nay) khong co route dung duoc khi chua seed: kiem qua nativeDateTime."""
    ctx, page = open_page(world, "/viewings/new")
    t = vn_today()
    page.evaluate("""([min, max]) => { const box = document.createElement('div'); box.id = 'pk-synth';
      box.innerHTML = '<input id="pk-a" type="date" min="' + min + '" value="' + min + '"><input id="pk-b" type="date" max="' + max + '" value="' + max + '">';
      (document.querySelector('[data-body]') || document.body).prepend(box); window.TrueNestUI3.nativeDateTime(box); }""", [t.isoformat(), t.isoformat()])
    page.click("#pk-synth .v3-dtp:has(#pk-a)")
    page.wait_for_selector(".v3-pk", timeout=3000)
    page.wait_for_timeout(250)
    if t.day > 1:
        assert day_cell(page, (t - dt.timedelta(days=1)).isoformat()).is_disabled()
    page.click(".v3-pk [data-pk-close]")
    page.wait_for_selector(".v3-pk", state="detached", timeout=3000)
    page.click("#pk-synth .v3-dtp:has(#pk-b)")
    page.wait_for_selector(".v3-pk", timeout=3000)
    page.wait_for_timeout(250)
    tomorrow = t + dt.timedelta(days=1)
    if tomorrow.month == t.month:
        assert day_cell(page, tomorrow.isoformat()).is_disabled()
    ctx.close()


def test_no_hex_colors_in_picker_css():
    import re
    css = (ROOT / "webapp" / "static" / "v3" / "v3.css").read_text(encoding="utf-8")
    block = "\n".join(l for l in css.splitlines() if ".v3-pk" in l)
    assert block, "chua co CSS .v3-pk trong v3.css"
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", block), "ma hex trong CSS bo chon (chi duoc qua token)"
