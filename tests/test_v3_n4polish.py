"""UI v3 N4 polish (23/11/2026): test chap nhan, viet DO truoc khi co code.

Dac ta: docs/design/v3-n4polish-spec-2026-11-23.md (hop dong P1-P6). Form F4 /clients/new, F5 /clients/:id/edit,
F6 /viewings/new, F7 /deals/new, F8 /profile/edit chay THAT trong Chromium (playwright) qua server.py that, Telegram
gia (BackButton goc, khong co "Trang truoc"), khung 390x844, bo mau mac dinh cl sang. Moi luat mau/khoang cach do bang
getComputedStyle va so voi gia tri token da giai (phan tu do dat style=var(--token)), khong so ma hex.

Hanh vi KHONG doi (bo body gui API, validate, 409, dirty, nut day) do tests/test_v3_n4a.py + test_v3_n4b.py giu;
tep nay chi them mot test bat bien nhe (go tat '14tr' trong o tien van ra 14.000.000).

TEP CHAP NHAN: nguoi code khong sua, doi ten, skip hay xfail test trong tep nay; sua code san pham (v3/ chi them CSS
trong v3.css va boc DOM trong forms3.js / pages-forms-client.js / pages-forms-more.js / ui3.js).

Chay: python -m pytest tests/test_v3_n4polish.py -q
"""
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
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'light',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,openLink:n,openTelegramLink:n,showConfirm:n,showAlert:n,isExpanded:true}}})();"""

BROKER = 790411
CLIENT_NAME = "Nguyen Minh Anh N4P"
PAGES = {"F4": "/clients/new", "F5": "/clients/{cid}/edit", "F6": "/viewings/new", "F7": "/deals/new", "F8": "/profile/edit"}
REQUIRED = {"F4": ["name"], "F5": ["name"], "F6": ["date", "time"], "F7": ["commission_amount"], "F8": ["name", "phone"]}
MONEY_UNIT = {"F4": "đ/tháng", "F5": "đ/tháng", "F7": "đ"}

# Gia tri token da giai: tao phan tu do trong .v3-page, dat thuoc tinh = var(--token), doc computed.
JS_TOK = r"""(n) => { const host = document.querySelector('.v3-page') || document.body; const d = document.createElement('div');
  d.style.cssText = 'position:absolute;left:-999px;top:0;width:10px;height:10px;background-color:var(' + n + ');color:var(' + n + ');box-shadow:var(' + n + ');border-top-left-radius:var(' + n + ')';
  host.appendChild(d); const c = getComputedStyle(d);
  const r = {bg: c.backgroundColor, color: c.color, shadow: c.boxShadow, radius: c.borderTopLeftRadius}; d.remove(); return r; }"""

JS_VISIBLE = r"""function vis(e){ if (!e) return false; const r = e.getBoundingClientRect(); const c = getComputedStyle(e);
  return r.width > 0 && r.height > 0 && c.visibility !== 'hidden' && c.display !== 'none'; }
function rect(e){ const r = e.getBoundingClientRect(); return {l: r.left, t: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height}; }
const body = document.querySelector('.v3-form [data-body]');
const fieldSel = '.tn-fr input:not([type=checkbox]):not([type=hidden]):not([type=file]):not([type=radio]), .tn-fr select, .tn-fr textarea';
"""


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("n4polish") / "n4polish.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "n4polish", "N4 POLISH")
    db.update_broker(BROKER, name="Kevin Do", phone="0901234567", zalo="0901234567", status="active")
    cid = db.create_client(BROKER, name=CLIENT_NAME, phone="0912345678",
                           requirements={"min_price": 8_000_000, "max_price": 22_000_000, "district": "Sơn Trà"})
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], cid=cid, browser=browser)
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


_CACHE = {}


def _page(world, key):
    """Mo form trong Telegram gia, cho khung form v3 ve xong. Moi form mot trang, dung lai giua cac test chi doc."""
    if key in _CACHE:
        return _CACHE[key]
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("PE " + str(e)[:200]))
    path = PAGES[key].format(cid=world.cid)
    page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, BROKER),
              wait_until="networkidle")
    page.wait_for_selector(".v3-page.v3-form [data-body] .tn-fr", timeout=6000)
    page.wait_for_timeout(300)
    assert errs == [], errs
    _CACHE[key] = page
    return page


def _fresh(world, key):
    _CACHE.pop(key, None)
    return _page(world, key)


def _tok(page, name):
    return page.evaluate(JS_TOK, name)


# ---------------------------------------------------------------------------------------------------- P1 tieu de nhom
@pytest.mark.parametrize("key", list(PAGES))
def test_p1_group_title_inside_card(world, key):
    page = _page(world, key)
    res = page.evaluate("() => {" + JS_VISIBLE + r"""
      const out = [...body.querySelectorAll('.tn-sec')].filter(s => vis(s) && !s.closest('.tn-fg, .tn-card')).map(s => s.textContent.trim());
      const cards = [...body.querySelectorAll('.tn-fg')].filter(c => vis(c) && !c.querySelector('[data-paste-text]'));
      const bad = [];
      cards.forEach((c, i) => {
        const t = c.firstElementChild;
        if (!t || !t.matches('.v3-fg__t')) { bad.push(i + ': phan tu dau khong phai .v3-fg__t'); return; }
        const cs = getComputedStyle(t), tr = rect(t), cr = rect(c);
        if (!t.textContent.trim()) bad.push(i + ': tieu de rong');
        if (parseInt(cs.fontWeight, 10) < 600) bad.push(i + ': font-weight ' + cs.fontWeight);
        if (parseFloat(cs.fontSize) > 15) bad.push(i + ': font-size ' + cs.fontSize);
        if (tr.t < cr.t || tr.b > cr.b || tr.l < cr.l || tr.r > cr.r) bad.push(i + ': tieu de ra ngoai the');
      });
      return {out: out, n: cards.length, bad: bad}; }""")
    assert res["n"] >= 1
    assert res["out"] == [], "tieu de nhom con nam NGOAI the: %s" % res["out"]
    assert res["bad"] == [], res["bad"]


# ---------------------------------------------------------------------------------------------------- P2 o nhap
@pytest.mark.parametrize("key", list(PAGES))
def test_p2_field_box_token_no_divider(world, key):
    page = _page(world, key)
    want_bg = _tok(page, "--b-surface-2")["bg"]
    want_r = _tok(page, "--r-field")["radius"]
    res = page.evaluate("() => {" + JS_VISIBLE + r"""
      const bad = []; let n = 0;
      [...body.querySelectorAll(fieldSel)].filter(vis).forEach(el => {
        n++;
        const box = el.closest('.tn-money-unit') || el, cs = getComputedStyle(box), nm = el.name || el.getAttribute('data-paste-text') !== null && 'paste' || el.tagName;
        if (cs.backgroundColor !== WANT_BG) bad.push(nm + ': nen ' + cs.backgroundColor);
        if (cs.borderTopLeftRadius !== WANT_R) bad.push(nm + ': bo goc ' + cs.borderTopLeftRadius);
        const row = el.closest('.tn-fr'), lb = row && row.querySelector('.tn-fr__lb');
        if (lb && vis(lb) && rect(lb).b > rect(box).t + 1) bad.push(nm + ': nhan khong nam tren o');
      });
      [...body.querySelectorAll('.tn-fr')].filter(vis).forEach(row => {
        const b = getComputedStyle(row, '::before');
        if (b.content !== 'none' && parseFloat(b.borderTopWidth) > 0) bad.push((row.getAttribute('data-row') || '?') + ': con ke phan cach ' + b.borderTopWidth);
        if (parseFloat(getComputedStyle(row).borderTopWidth) > 0) bad.push((row.getAttribute('data-row') || '?') + ': vien tren hang');
      });
      return {n: n, bad: bad}; }""".replace("WANT_BG", repr(want_bg)).replace("WANT_R", repr(want_r)))
    assert res["n"] >= 1
    assert res["bad"] == [], res["bad"]


# ---------------------------------------------------------------------------------------------------- P3 dau * bat buoc
@pytest.mark.parametrize("key", list(PAGES))
def test_p3_required_star_only(world, key):
    page = _page(world, key)
    red = _tok(page, "--b-urgent")["color"]
    res = page.evaluate("(req) => {" + JS_VISIBLE + r"""
      const words = [], w = document.createTreeWalker(document.querySelector('.v3-form'), NodeFilter.SHOW_TEXT);
      while (w.nextNode()) { const t = w.currentNode.textContent.trim(); if (/^(không )?bắt buộc$/i.test(t) && vis(w.currentNode.parentElement)) words.push(t); }
      const stars = [...body.querySelectorAll('.v3-req')].filter(vis);
      const per = {};
      req.forEach(n => { const lb = body.querySelector('[data-row="' + n + '"] .tn-fr__lb'); const s = lb && lb.querySelector('.v3-req');
        per[n] = s ? {text: s.textContent.trim(), color: getComputedStyle(s).color, inLabel: rect(s).l >= rect(lb).l && rect(s).r <= rect(lb).r} : null; });
      return {words: words, nstars: stars.length, per: per}; }""", REQUIRED[key])
    assert res["words"] == [], "con chu 'bat buoc/khong bat buoc': %s" % res["words"]
    for n, s in res["per"].items():
        assert s is not None, "truong bat buoc %s thieu .v3-req trong nhan" % n
        assert s["text"] == "*" and s["inLabel"], s
        assert s["color"] == red, "%s: mau * %s, token --b-urgent = %s" % (n, s["color"], red)
    assert res["nstars"] == len(REQUIRED[key]), "so dau * = %d, so truong bat buoc = %d" % (res["nstars"], len(REQUIRED[key]))


# ---------------------------------------------------------------------------------------------------- P4 hau to tien
@pytest.mark.parametrize("key", list(MONEY_UNIT))
def test_p4_money_suffix_inside_field(world, key):
    page = _page(world, key)
    chip_bg = _tok(page, "--b-surface-2")["bg"]
    res = page.evaluate("() => {" + JS_VISIBLE + r"""
      return [...body.querySelectorAll('input[data-money]')].filter(vis).map(el => {
        const box = el.closest('.tn-money-unit'), row = el.closest('.tn-fr'), lb = row.querySelector('.tn-fr__lb');
        const u = box && box.querySelector('.v3-unit');
        const br = box ? rect(box) : rect(el), ur = u && vis(u) ? rect(u) : null;
        const chips = ['tr', 'k'].map(k => { const b = row.querySelector('[data-money-unit="' + k + '"]'); if (!b || !vis(b)) return null;
          const r = rect(b), cs = getComputedStyle(b);
          return {cls: b.classList.contains('v3-chip'), bg: cs.backgroundColor, overlap: !(r.r <= br.l || r.l >= br.r || r.b <= br.t || r.t >= br.b)}; });
        return {name: el.name, label: lb ? lb.textContent : '', unit: u ? u.textContent.trim() : null,
          inside: !!ur && ur.l >= br.l && ur.r <= br.r + 0.5 && ur.t >= br.t && ur.b <= br.b + 0.5, right: !!ur && ur.l > br.l + br.w / 2, chips: chips};
      }); }""")
    assert res, "khong thay o tien"
    for m in res:
        assert m["unit"] == MONEY_UNIT[key], "%s: hau to %r, can %r" % (m["name"], m["unit"], MONEY_UNIT[key])
        assert m["inside"] and m["right"], "%s: hau to phai nam trong o, nua phai" % m["name"]
        assert "(đồng" not in m["label"], "%s: nhan con '(dong...)': %s" % (m["name"], m["label"])
        for c in m["chips"]:
            assert c is not None, "%s: chip tr/k phai GIU (MONEY2 muc 11)" % m["name"]
            assert c["cls"] and c["bg"] == chip_bg and not c["overlap"], "%s: chip tr/k %s" % (m["name"], c)


@pytest.mark.parametrize("key", ["F4"])
def test_p4_money_shorthand_still_works(world, key):
    """Bat bien: go tat '14tr' van ra 14.000.000 (luat tien v2). Xanh ca truoc va sau polish."""
    page = _fresh(world, key)
    page.fill('input[name="budget_max"]', "14tr")
    page.locator('input[name="name"]').focus()
    page.wait_for_timeout(100)
    assert page.input_value('input[name="budget_max"]') == "14.000.000"
    _CACHE.pop(key, None)


# ---------------------------------------------------------------------------------------------------- P5 chip chon
@pytest.mark.parametrize("key,click", [("F4", '[data-v="2"]'), ("F5", '[data-v="male"]'), ("F7", None), ("F8", '[data-v="anh"]')])
def test_p5_select_chips_one_style(world, key, click):
    page = _fresh(world, key)
    if click:
        page.locator(".v3-form .seg " + click).first.click()
        page.wait_for_timeout(100)
    on_bg, on_fg, off_bg = _tok(page, "--b-primary")["bg"], _tok(page, "--b-on-primary")["color"], _tok(page, "--b-surface-2")["bg"]
    res = page.evaluate("() => {" + JS_VISIBLE + r"""
      return [...body.querySelectorAll('.seg button[data-v], [data-none]')].filter(vis).map(b => { const cs = getComputedStyle(b);
        return {t: b.textContent.trim(), on: b.getAttribute('aria-pressed') === 'true', cls: b.classList.contains('v3-chip'), bg: cs.backgroundColor, fg: cs.color}; }); }""")
    _CACHE.pop(key, None)
    assert res, "khong thay chip"
    assert any(c["on"] for c in res), "can it nhat mot chip dang chon de do"
    bad = [c for c in res if not c["cls"]]
    assert bad == [], "chip chon chua dung lop chung .v3-chip: %s" % [c["t"] for c in bad]
    for c in res:
        if c["on"]:
            assert (c["bg"], c["fg"]) == (on_bg, on_fg), "chip dang chon %s: %s/%s, can %s/%s" % (c["t"], c["bg"], c["fg"], on_bg, on_fg)
        else:
            assert c["bg"] == off_bg, "chip chua chon %s: nen %s, can %s" % (c["t"], c["bg"], off_bg)


# ---------------------------------------------------------------------------------------------------- P6 nhe
@pytest.mark.parametrize("key", list(PAGES))
def test_p6_card_shadow_and_gap(world, key):
    page = _page(world, key)
    shadow = _tok(page, "--b-shadow")["shadow"]
    res = page.evaluate("() => {" + JS_VISIBLE + r"""
      const cards = [...body.querySelectorAll('.tn-fg')].filter(vis);
      return {shadows: cards.map(c => getComputedStyle(c).boxShadow), gaps: cards.slice(1).map((c, i) => Math.round(rect(c).t - rect(cards[i]).b))}; }""")
    assert res["shadows"] and all(s == shadow for s in res["shadows"]), "bong the %s, token --b-shadow = %s" % (res["shadows"], shadow)
    assert all(12 <= g <= 16 for g in res["gaps"]), "khoang cach giua the (px): %s, can 12-16" % res["gaps"]


@pytest.mark.parametrize("key", list(PAGES))
def test_p6_short_placeholders(world, key):
    page = _page(world, key)
    res = page.evaluate("() => {" + JS_VISIBLE + r"""
      return [...body.querySelectorAll('input[placeholder], textarea[placeholder]')].filter(vis).map(e => [e.name || 'paste', e.placeholder]).filter(p => p[1]); }""")
    bad = [p for p in res if p[1].startswith("Ví dụ") or len(p[1]) > 24]
    assert bad == [], "placeholder dai / mo dau 'Vi du': %s" % bad


def test_p6_date_time_native_icon_hidden():
    css = V3CSS.read_text(encoding="utf-8")
    rules = re.findall(r"([^{}]*::-webkit-calendar-picker-indicator[^{}]*)\{([^}]*)\}", css)
    ok = [sel for sel, decl in rules if ".v3-form" in sel and re.search(r"opacity\s*:\s*0(?![.\d])", decl)
          and re.search(r"position\s*:\s*absolute", decl)]
    assert ok, "v3.css can luat .v3-form ...::-webkit-calendar-picker-indicator{opacity:0;position:absolute;...} (an icon, cham ca o van mo lich)"


def test_p6_f5_no_duplicate_name_line(world):
    page = _page(world, "F5")
    res = page.evaluate("(nm) => {" + JS_VISIBLE + r"""
      return [...body.querySelectorAll('p, div')].filter(e => vis(e) && !e.closest('.tn-fg, .tn-card') && !e.querySelector('*') && e.textContent.trim() === nm).length; }""",
                        CLIENT_NAME)
    assert res == 0, "F5 con dong xam lap ten khach tren the dau"
