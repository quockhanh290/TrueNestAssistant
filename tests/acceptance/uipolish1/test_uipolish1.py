"""UIPOLISH1 acceptance (written by Claude; rule R21: Codex must not edit it).

Spec: _task_uipolish1.md (worktree TrueNestSMALL). Base: main e53122c.
Copy this file to tests/acceptance/uipolish1/ before round 1.
Real path: the real single page app in headless Chromium (390 x 844) against the real
webapp/server.py, stub Telegram.WebApp, no network, temp DB (harness of tests/acceptance/multi).

Three groups, all measured on geometry / DOM, never on whole sentences:
  1. test_gap_*    blocks stacked in a page body keep >= 10px between them (10 screens).
  2. test_clock_*  an opaque layer of height --safe-top is fixed above the page content.
  3. test_photo_*  Sua can: thumbnail 404 falls back to web_url; both broken -> placeholder;
                   delete control is a ~24px circle with a legible x, touch target >= 32px.
Plus test_hex_*: app2.css has no hex colour.

Guard tests (green on main, kept so a fix cannot regress them):
  test_clock_zero_safe_top_no_cover, test_clock_title_does_not_move, test_photo_thumb_ok_uses_thumb,
  test_photo_delete_still_works, test_hex_css_has_no_hex_colour.
"""
import base64
import os
import pathlib
import re
import sys
import tempfile
import time
import uuid

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="uipolish1_"), "t.db"))

import pytest  # noqa: E402


def _find_root():
    here = pathlib.Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "bot.py").exists() and (parent / "locations.py").exists():
            return parent
    raise RuntimeError("repo root not found")


ROOT = _find_root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))

import db  # noqa: E402
from mt_harness import Harness, Mini, VIEW  # noqa: E402

pytest.importorskip("playwright.sync_api")
V2 = ROOT / "webapp" / "static" / "v2"
GAP_MIN = 10
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(broker, safe_top=0, route_hook=None):
        m = Mini(h, broker, route_hook=route_hook)
        if safe_top:
            m.page.add_init_script(
                "(() => { const w = window.Telegram.WebApp;"
                " w.safeAreaInset = {top: %d, right: 0, bottom: 0, left: 0}; })();" % safe_top)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def seed(h, uid=7701):
    """One broker with listings, a client, an upcoming viewing and a deal (every screen has data)."""
    me = h.broker(uid)
    ids = h.listings(me, 4)
    h.set_status(h.listing(me, "RENTEDX"), "rented")
    cid = h.client(me)
    db.create_viewing(me, client_id=cid, client_name="Lan", listing_ids=[str(ids[0])],
                      scheduled_at=time.time() + 3600)
    db.create_deal(me, client_id=cid, client_name="Lan", listing_id=ids[0], commission_vnd=5000000)
    return me, ids, cid


def load(m, path):
    m.open(path)
    try:
        m.page.wait_for_function(
            "() => !document.querySelector('.view:not([hidden]) [aria-label=\"Đang tải\"]')", timeout=4000)
    except Exception:  # noqa: BLE001 - measured anyway
        pass
    m.settle(500)


# ------------------------------------------------------------------ 1. stuck blocks
BLOCK_SEL = (".tn-card, .tn-rows, .tn-list, .tn-lc, .tn-search, .tn-sq, .tn-chips, .tn-tiles, "
             ".tn-btn, .tn-note, .tn-empty, .tn-chart, .tn-photo-picker")

GAPS_JS = r"""(sel) => {
  const v = document.querySelector('.view:not([hidden])');
  const vis = (e) => {
    const r = e.getBoundingClientRect();
    if (r.height < 2 || r.width < 2) return false;
    for (let p = e; p && p !== v.parentElement; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (s.display === 'none' || s.visibility === 'hidden' || s.position === 'fixed' || s.position === 'sticky') return false;
    }
    return true;
  };
  const standaloneBtn = (e) => !e.matches('.tn-btn') || (e.parentElement && getComputedStyle(e.parentElement).display === 'block');
  const blocks = Array.from(v.querySelectorAll(sel)).filter((e) => {
    if (!vis(e) || !standaloneBtn(e)) return false;
    const up = e.parentElement && e.parentElement.closest(sel);
    return !(up && v.contains(up) && standaloneBtn(up) && vis(up));
  });
  const label = (e) => e.tagName.toLowerCase() + '.' + String(e.className).trim().split(/\s+/).slice(0, 3).join('.') +
    '[' + (e.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 24) + ']';
  const rect = (e) => { const r = e.getBoundingClientRect(); return {top: r.top + scrollY, bottom: r.bottom + scrollY, left: r.left, right: r.right}; };
  const out = [], n = blocks.length;
  for (const b of blocks) {
    const rb = rect(b);
    let best = null;
    for (const a of blocks) {
      if (a === b) continue;
      const ra = rect(a);
      if (ra.bottom > rb.top + 1) continue;                       // not above b (or side by side)
      if (Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left) < 4) continue;
      if (!best || ra.bottom > best.r.bottom) best = {a, r: ra};
    }
    if (best) out.push({above: label(best.a), below: label(b), gap: Math.round((rb.top - best.r.bottom) * 10) / 10});
  }
  return {n, pairs: out};
}"""


def assert_gaps(m, what):
    res = m.page.evaluate(GAPS_JS, BLOCK_SEL)
    assert res["n"] >= 1, f"{what}: found no block on {m.path()}; fixture/selectors broken"
    bad = [p for p in res["pairs"] if p["gap"] < GAP_MIN - 0.5]
    assert not bad, (f"{what}: {len(bad)} block pair(s) closer than {GAP_MIN}px: " +
                     "; ".join(f"{p['above']} -> {p['below']} = {p['gap']}px" for p in bad))


PAGES = [
    ("hub", "/"),
    ("dashboard", "/dashboard"),
    ("listings", "/listings"),
    ("clients", "/clients"),
    ("detail", "/listings/{lid}"),
    ("edit", "/listings/{lid}/edit"),
    ("settings", "/settings"),
    ("profile", "/profile"),
    ("viewings", "/viewings"),
    ("deals", "/deals"),
]


@pytest.mark.parametrize("name,path", PAGES, ids=[p[0] for p in PAGES])
def test_gap_no_blocks_stuck(h, mini, name, path):
    me, ids, _ = seed(h)
    m = mini(me)
    load(m, path.format(lid=ids[0]))
    assert_gaps(m, f"GAP_{name}")


def test_gap_today_card_and_stat_tiles(h, mini):
    """Dashboard: the 'Hôm nay' group and the stat grid right below it."""
    me, ids, _ = seed(h)
    m = mini(me)
    load(m, "/dashboard")
    r = m.page.evaluate("""() => {
      const v = document.querySelector('.view:not([hidden])');
      const sec = Array.from(v.querySelectorAll('.tn-sec')).find((e) => /Hôm nay/.test(e.innerText));
      if (!sec) return {err: 'no Hôm nay heading'};
      const rows = sec.nextElementSibling;
      if (!rows) return {err: 'nothing after the heading'};
      const tiles = v.querySelector('.tn-tiles');
      if (!tiles) return {err: 'no stat grid'};
      const a = rows.getBoundingClientRect(), t = tiles.getBoundingClientRect();
      if (t.top < a.bottom - 1) return {err: 'stat grid is not below the Hôm nay block'};
      return {gap: t.top - a.bottom, headGap: a.top - sec.getBoundingClientRect().bottom};
    }""")
    assert "err" not in r, r
    assert r["gap"] >= GAP_MIN - 0.5, f"Hôm nay block touches the stat tiles: gap {r['gap']}px (need >= {GAP_MIN})"
    assert r["headGap"] <= 12, f"heading must stay attached to its block: {r['headGap']}px"


def test_gap_choose_to_send_button_and_group_above(h, mini):
    """Căn hộ: the 'Chọn để gửi' button and the group above it (and the search bar below it)."""
    me, ids, _ = seed(h)
    m = mini(me)
    load(m, "/listings")
    r = m.page.evaluate("""() => {
      const v = document.querySelector('.view:not([hidden])');
      const btn = Array.from(v.querySelectorAll('button, a')).find((e) => /Chọn để gửi/.test(e.innerText));
      if (!btn) return {err: 'no Chọn để gửi button'};
      const b = btn.getBoundingClientRect();
      const above = Array.from(v.querySelectorAll('.tn-rows, .tn-card')).filter((e) => e.getBoundingClientRect().bottom <= b.top + 1)
        .sort((x, y) => y.getBoundingClientRect().bottom - x.getBoundingClientRect().bottom)[0];
      const below = v.querySelector('.tn-search');
      return {above: above ? b.top - above.getBoundingClientRect().bottom : null,
              below: below ? below.getBoundingClientRect().top - b.bottom : null};
    }""")
    assert "err" not in r, r
    assert r["above"] is not None, "no group above the Chọn để gửi button"
    assert r["above"] >= GAP_MIN - 0.5, f"Chọn để gửi touches the group above it: {r['above']}px"
    assert r["below"] is not None and r["below"] >= GAP_MIN - 0.5, f"Chọn để gửi touches the search bar below: {r['below']}px"


def test_gap_synthetic_unlike_blocks_get_gap(h, mini):
    """Not a per-screen patch: unlike adjacent blocks injected into the body of any page get the gap."""
    me, ids, _ = seed(h)
    m = mini(me)
    load(m, "/settings")
    res = m.page.evaluate("""() => {
      const host = document.querySelector('.view:not([hidden]) .tn-page');
      const box = document.createElement('div');
      box.innerHTML = '<div class="tn-card"><p>a</p></div><div class="tn-tiles"><div class="tn-card tn-nt"><p>b</p></div></div>' +
        '<div class="tn-rows"><a class="tn-row">c</a></div><button class="tn-btn tn-btn--soft">d</button><div class="tn-rows"><a class="tn-row">e</a></div>';
      host.appendChild(box);
      const q = (i) => box.children[i].getBoundingClientRect();
      return [q(1).top - q(0).bottom, q(2).top - q(1).bottom, q(3).top - q(2).bottom, q(4).top - q(3).bottom];
    }""")
    assert all(g >= GAP_MIN - 0.5 for g in res), f"unlike adjacent blocks injected into a page body: gaps {res}"


# ------------------------------------------------------------------ 2. top zone (clock) cover
SAFE = 47
COVER_JS = """(arg) => {
  const probe = document.createElement('i'); probe.style.background = 'var(--c-bg)'; document.body.appendChild(probe);
  const bg = getComputedStyle(probe).backgroundColor; probe.remove();
  const fixedUp = (e) => { for (let p = e; p; p = p.parentElement) if (getComputedStyle(p).position === 'fixed') return p; return null; };
  const res = {bg, samples: []};
  for (const x of [8, 195, 380]) for (const y of [1, arg.safe / 2, arg.safe - 1]) {
    const e = document.elementFromPoint(x, y);
    const f = e && fixedUp(e);
    if (!f) { res.samples.push({x, y, hit: e ? e.tagName.toLowerCase() + '.' + String(e.className).slice(0, 40) : null, fixed: false}); continue; }
    const r = f.getBoundingClientRect(), cs = getComputedStyle(f);
    res.samples.push({x, y, fixed: true, top: r.top, height: r.height, width: r.width, bg: cs.backgroundColor,
                      z: cs.zIndex, cls: String(f.className).slice(0, 40)});
  }
  const below = document.elementFromPoint(195, arg.safe + 3);
  const bf = below && fixedUp(below);
  res.belowFixed = !!(bf && bf.getBoundingClientRect().top <= 0 && bf.getBoundingClientRect().bottom > arg.safe + 3);
  res.scrollY = window.pageYOffset;
  return res;
}"""

COVER_PAGES = [("hub-no-header", "/"), ("dashboard-header", "/dashboard"),
               ("edit-long-header", "/listings/{lid}/edit"), ("listings-long-header", "/listings")]


@pytest.mark.parametrize("scheme", ["dark", "light"])
@pytest.mark.parametrize("name,path", COVER_PAGES, ids=[p[0] for p in COVER_PAGES])
def test_clock_cover_over_scrolled_content(h, mini, name, path, scheme):
    me, ids, _ = seed(h)
    m = mini(me, safe_top=SAFE)
    load(m, path.format(lid=ids[0]))
    m.page.evaluate("(s) => document.documentElement.setAttribute('data-scheme', s)", scheme)
    m.page.evaluate("""() => { const p = document.querySelector('.view:not([hidden]) .tn-page');
      const sp = document.createElement('div'); sp.style.height = '1600px'; p.appendChild(sp); window.scrollTo(0, 400); }""")
    m.settle(250)
    r = m.page.evaluate(COVER_JS, {"safe": SAFE})
    assert r["scrollY"] >= 100, f"fixture: page must be scrolled, scrollY={r['scrollY']}"
    for s in r["samples"]:
        assert s["fixed"], f"{name}/{scheme}: nothing fixed covers ({s['x']},{s['y']}) while scrolled; content shows there: {s.get('hit')}"
        assert abs(s["top"]) <= 0.6, f"cover must start at the very top: {s}"
        assert abs(s["height"] - SAFE) <= 1, f"cover height must equal safe-top {SAFE}: {s}"
        assert s["width"] >= 388, f"cover must span the whole width: {s}"
        assert s["bg"] == r["bg"], f"cover must be opaque var(--c-bg) {r['bg']} ({scheme}): {s}"
        z = s["z"]
        assert z != "auto" and 0 < int(z) < 200, f"cover z-index must sit above content and below sheets (--z-sheet 200): {s}"
    assert not r["belowFixed"], "the cover must stop at safe-top, not swallow page content below it"


def test_clock_zero_safe_top_no_cover(h, mini):
    """Outside Telegram (safe-top 0) no fixed layer occupies the top. Guard (green on main)."""
    me, ids, _ = seed(h)
    m = mini(me)
    for path in ("/", "/dashboard", "/listings"):
        load(m, path)
        m.page.evaluate("""() => { const p = document.querySelector('.view:not([hidden]) .tn-page');
          const sp = document.createElement('div'); sp.style.height = '1600px'; p.appendChild(sp); window.scrollTo(0, 300); }""")
        m.settle(200)
        r = m.page.evaluate("""() => {
          const out = [];
          for (const x of [8, 195, 380]) for (const y of [1, 20, 40]) {
            const e = document.elementFromPoint(x, y);
            for (let p = e; p; p = p.parentElement) if (getComputedStyle(p).position === 'fixed') { out.push({x, y, cls: String(p.className)}); break; }
          }
          return {out, safe: getComputedStyle(document.documentElement).getPropertyValue('--safe-top').trim()};
        }""")
        assert not r["out"], f"safe-top {r['safe']}: a fixed layer sits at the top on {path}: {r['out']}"


# measured on main e53122c at scroll 0: (path, safe) -> title top, .tn-page top, first content top
PINS_JS = """() => {
  const v = document.querySelector('.view:not([hidden])');
  const t = v.querySelector('[data-page-title]');
  const page = v.querySelector('.tn-page');
  const first = page && page.querySelector('.tn-sec, .tn-card, .tn-rows, .tn-tiles, .tn-greet, .tn-btn, .tn-fr, fieldset');
  const top = (e) => e ? Math.round(e.getBoundingClientRect().top * 10) / 10 : null;
  return {title: top(t), page: top(page), first: top(first), y: window.pageYOffset};
}"""
PINS = {
    ("/", 0): {"title": None, "page": 44, "first": 44},
    ("/", SAFE): {"title": None, "page": 47, "first": 47},
    ("/dashboard", 0): {"title": 10, "page": 44, "first": 76},
    ("/dashboard", SAFE): {"title": 35, "page": 47, "first": 79},
    ("/listings/{lid}/edit", 0): {"title": 10, "page": 44, "first": 92},
    ("/listings/{lid}/edit", SAFE): {"title": 35, "page": 47, "first": 95},
}


@pytest.mark.parametrize("safe", [0, SAFE])
@pytest.mark.parametrize("path", ["/", "/dashboard", "/listings/{lid}/edit"])
def test_clock_title_does_not_move(h, mini, path, safe):
    """At scroll 0 the title and first content stay where main puts them. Green on main, guards the fix."""
    me, ids, _ = seed(h)
    m = mini(me, safe_top=safe)
    load(m, path.format(lid=ids[0]))
    got = m.page.evaluate(PINS_JS)
    assert got["y"] == 0
    want = PINS.get((path, safe))
    assert want is not None, f"no pin recorded for {(path, safe)}: measured {got}"
    for k in ("title", "page", "first"):
        if want[k] is None:
            assert got[k] is None, f"{path} safe={safe}: {k} appeared: {got}"
        else:
            assert got[k] is not None and abs(got[k] - want[k]) <= 1, \
                f"{path} safe={safe}: {k} moved: want {want[k]}, got {got[k]} ({got})"


# ------------------------------------------------------------------ 3. Sua can: photos
def photo_listing(h, me, n=3):
    lid = h.listing(me, "PHOTOS", photos=False)
    names = []
    for _ in range(n):
        name = uuid.uuid4().hex + ".jpg"
        names.append(name)
        assert db.add_photo_url(lid, "/media/" + name)
    return lid, names


class Media:
    """route_hook: serve /media/*.jpg (png bytes) and/or 404 the *.thumb.jpg; count every request."""

    def __init__(self, thumb_ok=False, full_ok=True):
        self.thumb_ok, self.full_ok = thumb_ok, full_ok
        self.thumb_hits, self.full_hits = {}, {}

    def __call__(self, route):
        parts = route.request.url.split("?")[0].split("/media/")
        if len(parts) < 2:
            return False
        name = parts[1]
        if name.endswith(".thumb.jpg"):
            self.thumb_hits[name] = self.thumb_hits.get(name, 0) + 1
            ok = self.thumb_ok
        else:
            self.full_hits[name] = self.full_hits.get(name, 0) + 1
            ok = self.full_ok
        if ok:
            route.fulfill(status=200, body=PNG, content_type="image/png")
        else:
            route.fulfill(status=404, body="not found", content_type="text/plain")
        return True


IMG_STATE_JS = """() => {
  const v = document.querySelector('.view:not([hidden])');
  const items = Array.from(v.querySelectorAll('.tn-photo-picker__item'));
  return items.map((it) => {
    const img = it.querySelector('img');
    const visImg = !!img && (() => { const r = img.getBoundingClientRect(), s = getComputedStyle(img);
      return r.width > 1 && r.height > 1 && s.display !== 'none' && s.visibility !== 'hidden' && parseFloat(s.opacity) > 0; })();
    const ph = it.querySelector('.tn-photo-picker__placeholder');
    const phVis = !!ph && ph.getBoundingClientRect().height > 1 && getComputedStyle(ph).display !== 'none';
    return {img: !!img, visImg, complete: img ? img.complete : null, nw: img ? img.naturalWidth : null,
            src: img ? img.getAttribute('src') : null, ph: phVis, phText: ph ? ph.innerText.trim() : ''};
  });
}"""


def open_edit(h, mini, thumb_ok, full_ok, n=3):
    me = h.broker(7702)
    lid, names = photo_listing(h, me, n)
    media = Media(thumb_ok, full_ok)
    m = mini(me, route_hook=media)
    m.open(f"/listings/{lid}/edit")
    m.wait(".tn-photo-picker__item", "photo tiles")
    m.settle(1500)
    return m, media, lid, names


def test_photo_thumb_404_falls_back_to_original(h, mini):
    m, media, lid, names = open_edit(h, mini, thumb_ok=False, full_ok=True)
    st = m.page.evaluate(IMG_STATE_JS)
    assert len(st) == 3, st
    for i, s in enumerate(st):
        assert s["img"] and s["visImg"] and s["nw"] and s["nw"] > 0, f"photo {i + 1} is broken though the original loads: {s}"
        assert s["src"] and not s["src"].endswith(".thumb.jpg"), f"photo {i + 1} did not fall back to web_url: {s}"
    for name in names:
        assert media.thumb_hits.get(name + ".thumb.jpg", 0) >= 1, "the thumbnail should be tried first (spec: prefer thumbnail)"
        assert 1 <= media.full_hits.get(name, 0) <= 3, f"original fetched {media.full_hits.get(name)} times (once, no loop)"
        assert media.thumb_hits[name + ".thumb.jpg"] <= 3, f"thumbnail retried {media.thumb_hits[name + '.thumb.jpg']} times"
    before = (dict(media.thumb_hits), dict(media.full_hits))
    m.settle(1500)
    assert (dict(media.thumb_hits), dict(media.full_hits)) == before, "requests keep coming: retry loop"


def test_photo_both_broken_shows_placeholder_not_broken_img(h, mini):
    m, media, lid, names = open_edit(h, mini, thumb_ok=False, full_ok=False)
    st = m.page.evaluate(IMG_STATE_JS)
    assert len(st) == 3, st
    for i, s in enumerate(st):
        assert not s["visImg"], f"photo {i + 1}: a broken <img> is still displayed (browser broken-image icon/alt text): {s}"
        assert s["ph"] and s["phText"], f"photo {i + 1}: the placeholder text area must show instead: {s}"
    before = (dict(media.thumb_hits), dict(media.full_hits))
    m.settle(1500)
    assert (dict(media.thumb_hits), dict(media.full_hits)) == before, "requests keep coming: retry loop"
    for name in names:
        assert media.full_hits.get(name, 0) <= 3, f"original fetched {media.full_hits.get(name)} times: loop"


def test_photo_thumb_ok_uses_thumb(h, mini):
    """Guard: a loading thumbnail is shown as before and the original is not fetched needlessly."""
    m, media, lid, names = open_edit(h, mini, thumb_ok=True, full_ok=True)
    st = m.page.evaluate(IMG_STATE_JS)
    assert all(s["visImg"] and s["nw"] > 0 and s["src"].endswith(".thumb.jpg") for s in st), st
    assert not media.full_hits, f"original fetched although thumbnails load: {media.full_hits}"


DEL_JS = r"""() => {
  const v = document.querySelector('.view:not([hidden])');
  const btn = v.querySelector('[data-photo-remove]');
  const r = btn.getBoundingClientRect();
  const alpha = (c) => { const m = c.match(/[\d.]+/g) || []; return m.length === 4 ? parseFloat(m[3]) : (c === 'transparent' ? 0 : 1); };
  const cands = [];
  const add = (el, pseudo, label) => {
    const cs = getComputedStyle(el, pseudo);
    if (pseudo && (cs.content === 'none' || cs.content === 'normal')) return;
    const b = el.getBoundingClientRect();
    const w = pseudo ? parseFloat(cs.width) : b.width, hh = pseudo ? parseFloat(cs.height) : b.height;
    const rad = parseFloat(cs.borderTopLeftRadius) || 0;
    cands.push({label, w, h: hh, bg: cs.backgroundColor, bgAlpha: alpha(cs.backgroundColor), radius: rad,
                round: rad >= Math.min(w, hh) / 2 - 0.5});
  };
  add(btn, null, 'button'); add(btn, '::before', 'button::before'); add(btn, '::after', 'button::after');
  btn.querySelectorAll('*').forEach((c) => { add(c, null, c.tagName.toLowerCase()); add(c, '::before', c.tagName + '::before'); add(c, '::after', c.tagName + '::after'); });
  const svg = btn.querySelector('svg');
  let gfs = parseFloat(getComputedStyle(btn).fontSize);
  const walker = document.createTreeWalker(btn, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) { if (/[×xX✕]/.test(n.nodeValue)) { gfs = parseFloat(getComputedStyle(n.parentElement).fontSize); break; } }
  return {box: {w: r.width, h: r.height}, cands, hasSvg: !!svg, svgW: svg ? svg.getBoundingClientRect().width : 0,
          glyph: (btn.textContent || '').replace(/\s+/g, ''), glyphFs: gfs};
}"""


def test_photo_delete_control_is_24px_circle_with_legible_x(h, mini):
    m, media, lid, names = open_edit(h, mini, thumb_ok=False, full_ok=True)
    d = m.page.evaluate(DEL_JS)
    assert d["box"]["w"] >= 31.5 and d["box"]["h"] >= 31.5, f"touch target must stay >= 32px: {d['box']}"
    circles = [c for c in d["cands"] if c["bgAlpha"] > 0.2 and 22 <= c["w"] <= 28 and 22 <= c["h"] <= 28 and c["round"]]
    assert circles, ("no visible ~24px circle (22..28px, filled, round) on the delete control; candidates: " +
                     str([(c["label"], round(c["w"]), round(c["h"]), c["bg"], c["round"]) for c in d["cands"]]))
    assert (d["hasSvg"] and d["svgW"] >= 10) or d["glyphFs"] >= 16, \
        f"the x glyph must be legible (font >= 16px or an svg >= 10px): font {d['glyphFs']}, svg {d['svgW']}"
    assert d["hasSvg"] or re.search(r"[×xX✕]", d["glyph"]), f"a clear x glyph is required: {d['glyph']!r}"


def test_photo_delete_still_works(h, mini):
    """Guard (green on main): tapping delete removes exactly that photo on the server."""
    m, media, lid, names = open_edit(h, mini, thumb_ok=False, full_ok=True)
    assert len(db.get_listing(lid)["photos"]) == 3
    btns = m.page.locator(f"{VIEW} [data-photo-remove]")
    assert btns.count() == 3
    btns.nth(1).click()
    m.settle(600)
    assert m.page.locator(f"{VIEW} .tn-photo-picker__item").count() == 2, "tile must disappear"
    left = [e.get("web_url") for e in db.get_listing(lid)["photos"]]
    assert len(left) == 2 and "/media/" + names[1] not in left, f"server still holds the deleted photo: {left}"


# ------------------------------------------------------------------ hex scan
def test_hex_css_has_no_hex_colour():
    css = (V2 / "app2.css").read_text(encoding="utf-8")
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"url\([^)]*\)", "url()", css)
    hits = [m.group(0) for m in re.finditer(r"#[0-9a-fA-F]{3,8}\b", css)]
    assert not hits, f"hex colour(s) in app2.css: {hits[:8]}"
