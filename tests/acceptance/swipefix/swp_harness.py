"""Shared harness for the SWIPEFIX acceptance tests (Opus, round 0, 08/11/2026).

Spec: .coord/swipefix/spec.md.  ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or
xfail anything in this folder; make the tests pass in product code (router.js / app2.css / ui2.js).
If a test looks wrong, stop and report file:line and the reason.

Real paths only: the real webapp server (webapp.server, DEV_MODE on, port 0), the real v2 JS in
headless Chromium at 390x844 with touch, a temporary SQLite file per test (never broker_bot.db).
Images are answered by Playwright with one tiny PNG so every list row has a real <img>.
Never import this file outside pytest (tests/conftest.py isolates the DB first).

The edge swipe is driven with real TouchEvent objects dispatched on the page, one touchmove per
animation frame (like a finger), and every frame is recorded by a requestAnimationFrame probe
(FRAME_PROBE) so the assertions read what each painted frame looked like.
"""
import base64
import pathlib
import sys
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BROKER = 7401
REAL_DB = str((pathlib.Path(r"D:\TrueNest\TrueNestAssistant") / "broker_bot.db").resolve()).lower()
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
VIEW = {"width": 390, "height": 844}
LIST_SCROLL = 900          # the list is scrolled this far before a row is opened

PARSED = {
    "price_vnd": 12_000_000, "primary_phone": "0905123456", "district": "Sơn Trà",
    "bedrooms": 2, "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
    "available_from": "2026-11-01", "min_lease_months": 6, "deposit_months": 1,
    "pet_policy": "allowed", "description": "Căn hộ sáng, ban công rộng.",
}


class World:
    def __init__(self, monkeypatch, path):
        from core import config
        import db
        from media import listing_photos
        self.db, self.path = db, path
        monkeypatch.setattr(config, "DB_PATH", path)
        assert str(pathlib.Path(config.DB_PATH).resolve()).lower() != REAL_DB
        monkeypatch.setenv("LISTING_AI", "0")
        monkeypatch.setenv("TRANSLATION_ENABLED", "0")
        db.init_db(path)
        db.get_or_create_broker(BROKER, username="swipe", display_name="Swipe", path=path)
        try:
            from db import settings
            settings._invalidate(path)
        except Exception:
            pass
        self.ids = []
        for i in range(24):
            p = dict(PARSED, price_vnd=10_000_000 + i * 250_000, building_name=f"Toà {i:02d}")
            self.ids.append(db.create_listing(BROKER, raw_text=f"Cho thuê căn {i} Sơn Trà 2PN",
                                              photos=listing_photos.add_entry(
                                                  [], web_url=f"https://img.swipefix.test/p{i:02d}.jpg"),
                                              parsed=p,
                                              status="submitted", path=path))


@pytest.fixture
def site(monkeypatch, tmp_path):
    w = World(monkeypatch, str(tmp_path / "swipefix.db"))
    import webapp.server as server
    monkeypatch.setattr(server, "DEV_MODE", True)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    w.base = f"http://127.0.0.1:{srv.server_address[1]}"
    yield w
    srv.shutdown()
    srv.server_close()


# Records one sample per animation frame.  `prev` = the list section (the page the swipe returns to),
# `cur` = the section being swiped away.  Rows are identified by [data-go^="/listings/"].
FRAME_PROBE = r"""
(() => {
  const W = window.__swp = { frames: [], added: 0, removed: 0, on: true };
  const list = document.querySelector('section.view[data-path="/listings"]');
  W.list = list;
  const row = list.querySelector('[data-go^="/listings/"]:nth-of-type(6)') || list.querySelectorAll('[data-go^="/listings/"]')[5];
  W.row = row; W.rowGo = row.getAttribute('data-go');
  const rowNow = () => list.querySelector('[data-go="' + W.rowGo + '"]');
  new MutationObserver(ms => { for (const m of ms) {
    m.addedNodes.forEach(n => { if (n.nodeType === 1) W.added += (n.tagName === 'IMG' ? 1 : 0) + n.querySelectorAll('img').length; });
    m.removedNodes.forEach(n => { if (n.nodeType === 1) W.removed += (n.tagName === 'IMG' ? 1 : 0) + n.querySelectorAll('img').length; });
  } }).observe(list, { childList: true, subtree: true });
  function vis(el) { return !!el && el.isConnected && !el.hidden && getComputedStyle(el).display !== 'none'; }
  function dim(el) {
    if (!vis(el)) return 0;
    const a = getComputedStyle(el, '::after');
    if (a.content === 'none' || a.content === 'normal' || a.display === 'none') return 0;
    return parseFloat(a.opacity) || 0;
  }
  function tick(t) {
    if (!W.on) return;
    const cur = W.cur && W.cur.isConnected ? W.cur : null;
    const views = [...document.querySelectorAll('section.view')].filter(vis);
    const pts = [[5, 120], [195, 420], [385, 800]];
    const covered = pts.every(([x, y]) => views.some(v => {
      const r = v.getBoundingClientRect();
      return x >= r.left && x < r.right && y >= r.top && y < r.bottom;
    }));
    const anims = document.getAnimations().filter(a => a.playState === 'running');
    W.frames.push({
      t: t, scrollY: window.scrollY,
      rowTop: vis(list) && rowNow() ? Math.round(rowNow().getBoundingClientRect().top * 10) / 10 : null,
      listPos: getComputedStyle(list).position, listVisible: vis(list),
      curLeft: cur && vis(cur) ? cur.getBoundingClientRect().left : null,
      curBg: cur ? getComputedStyle(cur).backgroundColor : null,
      dim: dim(list), covered: covered,
      hOverflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      anims: anims.length,
      transforms: [...document.querySelectorAll('section.view')].filter(v => vis(v) && getComputedStyle(v).transform !== 'none').length,
    });
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
})();
"""

# Drives a finger from x=8 to x=8+dx in `steps` frames, then lifts it.
SWIPE = r"""
async ({ dx, steps }) => {
  const W = window.__swp;
  const host = document.querySelector('section.view:not([hidden])');
  W.cur = host;
  const raf = () => new Promise(r => requestAnimationFrame(r));
  const y = 420;
  const mk = (x) => new Touch({ identifier: 7, target: host, clientX: x, clientY: y, pageX: x, pageY: y + scrollY });
  const fire = (type, x) => {
    const t = mk(x);
    host.dispatchEvent(new TouchEvent(type, { bubbles: true, cancelable: true, composed: true,
      touches: type === 'touchend' ? [] : [t], targetTouches: type === 'touchend' ? [] : [t], changedTouches: [t] }));
  };
  fire('touchstart', 8); await raf();
  for (let i = 1; i <= steps; i++) { fire('touchmove', 8 + dx * i / steps); await raf(); }
  W.liftAt = W.frames.length;
  fire('touchend', 8 + dx);
}
"""


def launch(p):
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport=VIEW, has_touch=True, is_mobile=True, device_scale_factor=2)
    page = ctx.new_page()
    images = []

    def _img(route):
        images.append(route.request.url)
        route.fulfill(status=200, content_type="image/png", body=PNG,
                      headers={"Cache-Control": "no-store"})
    page.route("**/*", lambda route: _img(route) if route.request.resource_type == "image"
               else route.continue_())
    return b, page, images


def open_list_then_detail(page, site, scroll=LIST_SCROLL):
    """Hub-free start: /v2/listings, scroll, tap the 6th row (real click -> App.go)."""
    page.goto(f"{site.base}/v2/listings?demo=1&broker_id={BROKER}", wait_until="networkidle")
    rows = page.locator('section.view[data-path="/listings"] [data-go^="/listings/"]')
    rows.nth(10).wait_for()
    imgs = page.locator('section.view[data-path="/listings"] img')
    assert imgs.count() >= 8, f"setup: list rows must carry real <img> thumbnails, got {imgs.count()}"
    page.evaluate("y => window.scrollTo(0, y)", scroll)
    page.wait_for_timeout(150)
    page.evaluate(FRAME_PROBE)
    before = page.evaluate("() => ({ y: scrollY, top: window.__swp.row.getBoundingClientRect().top,"
                           " go: window.__swp.rowGo })")
    assert abs(before["y"] - scroll) <= 2, f"setup: list must scroll to {scroll}, is {before['y']}"
    page.evaluate("() => window.__swp.row.click()")
    page.wait_for_function("() => location.pathname.startsWith('/v2/listings/') && location.pathname.split('/').length === 4")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(200)
    return before


def swipe_back(page, dx=150, steps=8, settle_ms=700):
    page.evaluate(SWIPE, {"dx": dx, "steps": steps})
    page.wait_for_timeout(settle_ms)
    page.evaluate("() => { window.__swp.on = false; }")
    return page.evaluate("() => ({ frames: window.__swp.frames, liftAt: window.__swp.liftAt,"
                         " added: window.__swp.added, removed: window.__swp.removed,"
                         " path: location.pathname, y: scrollY })")
