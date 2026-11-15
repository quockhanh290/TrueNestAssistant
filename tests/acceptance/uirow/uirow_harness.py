"""Shared harness for the UIROW acceptance tests (Opus, round 0, 08/11/2026).

Spec: .coord/uirow/spec.md. ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or
xfail anything in this folder; make the tests pass in product code. If a test looks wrong, stop
and report file:line and the reason.

Real path (rule R7): the real webapp server (webapp/server.py Server + Handler, in a thread on
port 0, signed initData) on a fresh temporary SQLite file seeded through db.* (never broker_bot.db),
and the real v2 mini app in headless Chromium. Telegram is a stub (same shape as
.coord/rowheight/stub.js) whose safeAreaInset / contentSafeAreaInset drive platform.js exactly as
the Telegram client does: "inset" = 59 + 48 (iPhone, measured 08/11), "none" = 0 + 0.
Never import this file outside pytest (tests/conftest.py isolates the DB before config loads).
"""
import hashlib
import hmac
import json
import os
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
for p in (ROOT, os.path.join(ROOT, "webapp"), os.path.join(ROOT, "tests", "acceptance", "multi")):
    if p not in sys.path:
        sys.path.insert(0, p)

from core import config  # noqa: E402
import db  # noqa: E402
from mt_harness import Harness  # noqa: E402
from urllib.parse import urlencode  # noqa: E402

TOKEN = "uirow-test-token"


def signed_init_data(uid, token=TOKEN):
    """Real Telegram initData signature (same as .coord/rowheight/measure.py): admin screens refuse ?demo=1."""
    d = {"auth_date": str(int(time.time())), "query_id": "AAH_uirow",
         "user": json.dumps({"id": uid, "first_name": "T", "language_code": "vi"}, separators=(",", ":"))}
    chk = chr(10).join(f"{k}={v}" for k, v in sorted(d.items()))
    sec = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    d["hash"] = hmac.new(sec, chk.encode(), hashlib.sha256).hexdigest()
    return urlencode(d)

BROKER = 9411
WIDTHS = (430, 390)
SCHEMES = ("dark", "light")
INSETS = {"inset": (59, 48), "none": (0, 0)}
# Every configuration the owner asked for (430 and 390, dark and light) with and without the
# Telegram insets: 8 sweeps over every route.
CONFIGS = [(w, s, i) for w in WIDTHS for s in SCHEMES for i in INSETS]
HEIGHT = 844

# Broker mini app routes measured in .coord/rowheight/measure.md (renter /me excluded: own frame).
ROUTES = ["/", "/admin", "/admin/broker", "/admin/renter", "/admin/money", "/admin/system",
          "/admin/log", "/canxem", "/listings", "/listings/{L}", "/listings/{L}/clients",
          "/listings/{L}/post", "/clients", "/clients/{C}", "/clients/{C}/matches", "/profile",
          "/profile/notifications", "/settings", "/settings/post", "/dashboard", "/viewings",
          "/deals", "/shares", "/tools", "/tools/templates", "/tools/marketing", "/help",
          "/xbroker", "/send/clients"]

STUB = r"""
(() => {
  const btn = () => ({ _h: [], visible: false, onClick(f) { this._h.push(f); }, offClick(f) { this._h = this._h.filter(x => x !== f); },
    show() { this.visible = true; }, hide() { this.visible = false; }, setText() {}, setParams() {}, enable() {}, disable() {},
    showProgress() {}, hideProgress() {} });
  window.Telegram = { WebApp: {
    initData: __INIT__, initDataUnsafe: {}, version: '8.0', platform: 'ios', colorScheme: '__SCHEME__',
    isVersionAtLeast: () => true, ready() {}, expand() {}, requestFullscreen() {}, exitFullscreen() {},
    onEvent() {}, offEvent() {}, setHeaderColor() {}, setBackgroundColor() {}, setBottomBarColor() {},
    enableClosingConfirmation() {}, disableClosingConfirmation() {}, enableVerticalSwipes() {}, disableVerticalSwipes() {},
    showConfirm(m, cb) { cb(true); }, showAlert(m, cb) { if (cb) cb(); }, showPopup(p, cb) { if (cb) cb('ok'); },
    openTelegramLink() {}, openLink() {}, close() {}, shareMessage() {},
    HapticFeedback: { impactOccurred() {}, notificationOccurred() {}, selectionChanged() {} },
    BackButton: btn(), MainButton: btn(), SecondaryButton: btn(), SettingsButton: btn(),
    safeAreaInset: { top: __TOP__, right: 0, bottom: 0, left: 0 }, contentSafeAreaInset: { top: __CTOP__, right: 0, bottom: 0, left: 0 },
    viewportHeight: 844, viewportStableHeight: 844 } };
})();
"""

# One measurement of the visible view. Pure reading, no layout change.
MEASURE_JS = r"""
() => {
 const vs = [...document.querySelectorAll('section.view')].filter(v => !v.hidden);
 const view = vs[vs.length - 1];
 const out = {path: location.pathname, busy: !!(view && view.querySelector('[role=status][aria-label="Đang tải"],.tn-skb')),
              vh: innerHeight, text: view ? view.innerText.replace(/\s+/g, ' ').slice(0, 160) : ''};
 const box = e => { const r = e.getBoundingClientRect(); return {x: r.left, y: r.top, w: r.width, h: r.height}; };
 // section title colour token, resolved in this theme
 const probe = document.createElement('span'); probe.style.color = 'var(--c-section-title)'; document.body.appendChild(probe);
 out.secToken = getComputedStyle(probe).color; probe.remove();
 out.crumbs = view ? view.querySelectorAll('.crumb').length : -1;
 out.backVisible = !!(window.Telegram && Telegram.WebApp.BackButton.visible);
 // 1-2: header
 const h = view && view.querySelector('[data-page-header]');
 if (h) {
   const t = h.querySelector('[data-page-title]') || h.querySelector('.tn-page-header__title');
   const hc = getComputedStyle(h), tc = t ? getComputedStyle(t) : null, tr = t ? t.getBoundingClientRect() : null;
   const hit = tr ? document.elementFromPoint(tr.left + tr.width / 2, tr.top + tr.height / 2) : null;
   out.hdr = {txt: t ? t.textContent.trim() : '', box: box(h), tbox: tr ? box(t) : null, hasTitleClass: !!(t && t.classList.contains('tn-page-header__title')),
     hit: hit ? (hit.tagName + '.' + String(hit.className).slice(0, 40)) : null, hitInTitle: !!(hit && t && (hit === t || t.contains(hit))),
     font: hc.font, color: tc ? tc.color : '', tfs: tc ? tc.fontSize : '', tfw: tc ? tc.fontWeight : '', tff: tc ? tc.fontFamily : '',
     hh: Math.round(h.getBoundingClientRect().height), first: view.firstElementChild === h,
     count: view.querySelectorAll('[data-page-header]').length};
 } else out.hdr = null;
 out.noHeaderClass = !!(view && view.classList.contains('view--no-header'));
 // 3: rows
 const IN = '.tn-row, .adm-row--single, .tn-page--hub .tn-cr';
 const OUTSEL = '.tn-lr, .cx-row, .tn-cr.tn-who, .tn-row--time, .tn-r';
 const textInfo = e => {
   const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); const rects = []; let n;
   while ((n = w.nextNode())) {
     if (!n.textContent.trim()) continue;
     const p = n.parentElement; if (!p || p.closest('.sr-only')) continue;
     const cs = getComputedStyle(p); if (cs.display === 'none' || cs.visibility === 'hidden') continue;
     // a preview cell that clamps on purpose (line-clamp / overflow hidden below the row) is not the row cutting text
     let clamp = false;
     for (let a = p; a && a !== e; a = a.parentElement) { const ac = getComputedStyle(a);
       if (ac.webkitLineClamp !== 'none' && ac.webkitLineClamp !== '' || ac.overflowY === 'hidden' || ac.overflow === 'hidden') { clamp = true; break; } }
     if (clamp) continue;
     const rg = document.createRange(); rg.selectNodeContents(n);
     for (const r of rg.getClientRects()) if (r.width > 0 && r.height > 0) rects.push({t: r.top, b: r.bottom, c: (r.top + r.bottom) / 2});
   }
   rects.sort((a, b) => a.c - b.c); let lines = 0, last = -1e9;
   for (const r of rects) { if (r.c - last > 8) lines++; last = r.c; }
   return {rects, lines};
 };
 const rowInfo = e => {
   const r = e.getBoundingClientRect(), cs = getComputedStyle(e), ti = textInfo(e);
   let tall = 0;
   for (const x of e.querySelectorAll('svg,img,.tn-avatar,.tn-tile,.tn-th,button,input,.tn-badge,.tn-pill')) {
     if (x.closest('svg') && x.tagName.toLowerCase() !== 'svg') continue;
     const xr = x.getBoundingClientRect(); if (xr.height > tall) tall = xr.height;
   }
   const lb = e.querySelector('.tn-row__lb');
   return {cls: String(e.className).slice(0, 70), txt: e.textContent.trim().replace(/\s+/g, ' ').slice(0, 30), h: +r.height.toFixed(2),
     lines: ti.lines, tall: +tall.toFixed(1), mh: cs.minHeight, ch: cs.height, pt: cs.paddingTop, pb: cs.paddingBottom,
     sh: e.scrollHeight, cl: e.clientHeight,
     textOut: ti.rects.filter(q => q.t < r.top - 0.5 || q.b > r.bottom + 0.5).length,
     lbOver: lb ? lb.scrollHeight - lb.clientHeight : 0};
 };
 const vis = e => { const r = e.getBoundingClientRect(); return r.height > 0 && r.width > 0 && !e.closest('[role=status]'); };
 // listing detail fact grid (rows in a cluster right after a .tn-subhead): data table, keeps 44 (Khanh 08/11)
 const isFact = e => { const g = e.closest('.tn-rows'); return !!(g && g.previousElementSibling && g.previousElementSibling.classList.contains('tn-subhead')); };
 out.rows = view ? [...view.querySelectorAll(IN)].filter(vis).filter(e => !e.matches(OUTSEL) && !isFact(e)).map(rowInfo) : [];
 out.outRows = view ? [...new Set([...view.querySelectorAll(OUTSEL + ', .tn-subhead + .tn-rows .tn-row')])].filter(vis).filter(e => e.matches(OUTSEL) || isFact(e)).map(e => Object.assign(rowInfo(e), {kind: isFact(e) ? 'fact' :
     e.matches('.tn-lr') ? 'tn-lr' : e.matches('.cx-row') ? 'cx-row' : e.matches('.tn-who') ? 'tn-who' : e.matches('.tn-row--time') ? 'tn-row--time' : 'tn-r'})) : [];
 // 4: section titles
 out.secs = view ? [...view.querySelectorAll('.tn-sec')].filter(vis).map(e => { const c = getComputedStyle(e);
   return {txt: e.textContent.trim().slice(0, 30), fs: c.fontSize, fw: c.fontWeight, color: c.color, ff: c.fontFamily}; }) : [];
 // hub fits one screen: bottom of the last navigation row
 const nav = view ? [...view.querySelectorAll('[data-nav] .tn-row, .tn-row--nav')] : [];
 out.lastNavBottom = nav.length ? Math.round(nav[nav.length - 1].getBoundingClientRect().bottom + scrollY) : null;
 return out;
}
"""

# Make the label of the first in-scope menu row on the page long (3+ lines at 390) and measure it.
LONG_JS = r"""
(sel) => {
 const vs = [...document.querySelectorAll('section.view')].filter(v => !v.hidden); const view = vs[vs.length - 1];
 const e = [...view.querySelectorAll(sel)].find(x => x.getBoundingClientRect().height > 0 && x.querySelector('.tn-row__lb'));
 if (!e) return null;
 const lb = e.querySelector('.tn-row__lb');
 const sub = lb.querySelector('.tn-row__sub');
 lb.firstChild && lb.firstChild.nodeType === 3 ? (lb.firstChild.textContent = 'Dòng chữ rất dài để kiểm dòng tự cao thêm khi nhãn xuống hàng nhiều lần mà không bị cắt chữ ở đáy dòng') :
   lb.insertAdjacentText('afterbegin', 'Dòng chữ rất dài để kiểm dòng tự cao thêm khi nhãn xuống hàng nhiều lần mà không bị cắt chữ ở đáy dòng');
 const r = e.getBoundingClientRect(), lr = lb.getBoundingClientRect();
 const rg = document.createRange(); rg.selectNodeContents(lb); const rs = [...rg.getClientRects()].filter(q => q.height > 0);
 const bottom = Math.max(...rs.map(q => q.bottom)), top = Math.min(...rs.map(q => q.top));
 return {cls: String(e.className).slice(0, 60), h: r.height, lbH: lr.height, textTop: top - r.top, textBottom: bottom - r.top,
         sh: e.scrollHeight, cl: e.clientHeight, lbOver: lb.scrollHeight - lb.clientHeight, sub: !!sub};
}
"""


class Site:
    """Seeded DB + real server in a thread + one Chromium. Module scoped (one sweep per config)."""

    def __init__(self, tmp_path):
        import pytest
        self.mp = pytest.MonkeyPatch()
        self.h = Harness(self.mp, tmp_path)
        self.mp.setattr(config, "ADMIN_TELEGRAM_ID", BROKER)
        self.ids = self._seed()
        import server
        self.mp.setattr(server, "BOT_TOKEN", TOKEN)
        from playwright.sync_api import sync_playwright
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()
        self.base = "http://127.0.0.1:%s" % self.srv.server_address[1]
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(headless=True)

    def _seed(self):
        h = self.h
        h.broker(BROKER)
        # no photo file ids: a photo would make the server call api.telegram.org (getFile)
        lids = [h.listing(BROKER, f"URTOA{i}", price=9_000_000.0 + i * 500_000, photos=False) for i in range(3)]
        db.create_listing(BROKER, status="draft", photo_file_ids=[],
                          raw_text="Cho thue can ho 2PN Son Tra", parsed={"district": "Sơn Trà", "bedrooms": 2.0},
                          missing_fields=["price_vnd", "bathrooms"])
        cid = h.client(BROKER, name="Lan")
        db.create_viewing(BROKER, client_id=cid, client_name="Lan", listing_ids=[lids[0]],
                          scheduled_at=time.time() + 86400)
        return {"L": lids[0], "C": cid}

    def routes(self):
        return [r.replace("{L}", self.ids["L"]).replace("{C}", self.ids["C"]) for r in ROUTES]

    def page(self, width, scheme, inset, browser=None):
        top, ctop = INSETS[inset]
        ctx = (browser or self.browser).new_context(viewport={"width": width, "height": HEIGHT}, color_scheme=scheme,
                                       has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        pg.set_default_timeout(8000)
        pg.add_init_script(STUB.replace("__SCHEME__", scheme).replace("__TOP__", str(top)).replace("__CTOP__", str(ctop))
                         .replace("__INIT__", json.dumps(signed_init_data(BROKER))))
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(self.base) else r.abort())
        return pg

    def open(self, pg, path):
        pg.goto(f"{self.base}/v2{path}", wait_until="networkidle")
        for _ in range(20):          # wait out skeletons (role=status "Đang tải")
            pg.wait_for_timeout(150)
            if not pg.evaluate("() => !!document.querySelector('section.view:not([hidden]) [role=status][aria-label=\"Đang tải\"]')"):
                break
        pg.wait_for_timeout(250)

    def sweep(self, width, scheme, inset, browser=None):
        pg = self.page(width, scheme, inset, browser)
        res = {}
        try:
            for path in self.routes():
                try:
                    self.open(pg, path)
                    res[path] = pg.evaluate(MEASURE_JS)
                except Exception as exc:  # noqa: BLE001 - recorded, asserted by the tests
                    res[path] = {"err": str(exc)[:160]}
        finally:
            pg.context.close()
        return res

    def sweep_many(self, cfgs, workers=8):
        """Sweeps for several configurations at once. A sweep spends ~90% of its time waiting for page loads
        and settle timers, so the configurations run in threads, each with its own Playwright + Chromium
        (a sync Playwright object belongs to one thread). Every sweep is the same sweep() as before."""
        from concurrent.futures import ThreadPoolExecutor
        from playwright.sync_api import sync_playwright

        def one(cfg):
            with sync_playwright() as pw:
                br = pw.chromium.launch(headless=True)
                try:
                    return cfg, self.sweep(*cfg, browser=br)
                finally:
                    br.close()
        with ThreadPoolExecutor(max_workers=max(1, min(workers, len(cfgs)))) as ex:
            return dict(ex.map(one, list(cfgs)))

    def long_label(self, width, scheme, inset, path, sel):
        pg = self.page(width, scheme, inset)
        try:
            self.open(pg, path)
            return pg.evaluate(LONG_JS, sel)
        finally:
            pg.context.close()

    def close(self):
        try:
            self.browser.close()
            self.pw.stop()
        finally:
            self.srv.shutdown()
            self.srv.server_close()
            self.thread.join(timeout=5)
            self.mp.undo()


def dump(obj):
    return json.dumps(obj, ensure_ascii=False)[:1500]
