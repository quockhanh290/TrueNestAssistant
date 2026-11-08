"""SWIPEFIX2 acceptance tests: the swipe-back preview must have the same box as the page in flow (viewport 430 > --app-max 420),
and the previous page must be fully in place (title included) in the frame the slide ends.

Red on 8f4c32c: preview left:0;right:0 is 430 wide, in flow it is 420 wide (centered, left 5).
"""
import pytest

import swp_harness
from swp_harness import FRAME_PROBE, SWIPE, launch, open_list_then_detail, site  # noqa: F401

pw = pytest.importorskip("playwright.sync_api")

RECT = "() => { const r = window.__swp.list.getBoundingClientRect(); return { left: r.left, width: r.width }; }"
TITLE = ("() => { const n = window.__swp.list.querySelector('[data-page-title]');"
         " return n ? n.textContent : null; }")

# Touch down + moves, no lift: leaves the preview showing.
HOLD = r"""
async ({ dx, steps }) => {
  const W = window.__swp;
  const host = document.querySelector('section.view:not([hidden])');
  W.cur = host;
  const raf = () => new Promise(r => requestAnimationFrame(r));
  const mk = (x) => new Touch({ identifier: 7, target: host, clientX: x, clientY: 420, pageX: x, pageY: 420 + scrollY });
  const fire = (type, x) => { const t = mk(x);
    host.dispatchEvent(new TouchEvent(type, { bubbles: true, cancelable: true, composed: true,
      touches: type === 'touchend' ? [] : [t], targetTouches: type === 'touchend' ? [] : [t], changedTouches: [t] })); };
  W.fire = fire;
  fire('touchstart', 8); await raf();
  for (let i = 1; i <= steps; i++) { fire('touchmove', 8 + dx * i / steps); await raf(); }
}
"""

# After lift: per frame, record whether the list is back in flow and its title text.
LIFT = r"""
() => { const W = window.__swp; W.after = []; W.liftT = performance.now(); W.fire('touchend', 158); }
"""


def _run(site, safe=None):
    with pw.sync_playwright() as p:
        b, page, images = launch(p)
        try:
            page.set_viewport_size({"width": 430, "height": 844})
            open_list_then_detail(page, site)
            if safe:
                page.evaluate("s => { document.documentElement.style.setProperty('--tg-safe-area-inset-left', s + 'px');"
                              " document.documentElement.style.setProperty('--tg-safe-area-inset-right', s + 'px'); }", safe)
            # baseline: the list box when it is in flow (hide detail through the real stack is not needed:
            # measure after a full plain back, then come forward again is costly; use a clone of the box rules instead)
            page.evaluate(HOLD, {"dx": 100, "steps": 6})
            mid = page.evaluate(RECT)
            pos = page.evaluate("() => getComputedStyle(window.__swp.list).position")
            page.evaluate("""() => { window.__swp.titles = []; const l = window.__swp.list;
              const tick = () => { if (!window.__swp.rec) return; window.__swp.titles.push({ pos: getComputedStyle(l).position,
                hidden: l.hidden, title: (l.querySelector('[data-page-title]')||{}).textContent,
                t: performance.now(), path: location.pathname, fixedGone: !l.classList.contains('view--swipe-preview') });
                requestAnimationFrame(tick); }; window.__swp.rec = true; requestAnimationFrame(tick); }""")
            page.evaluate(LIFT)
            page.wait_for_timeout(800)
            page.evaluate("() => { window.__swp.rec = false; }")
            flow = page.evaluate(RECT)
            titles = page.evaluate("() => window.__swp.titles")
            lift_t = page.evaluate("() => window.__swp.liftT")
            return {"mid": mid, "flow": flow, "pos": pos, "titles": titles, "lift_t": lift_t}
        finally:
            b.close()


@pytest.mark.parametrize("safe", [None, 12])
def test_preview_box_equals_in_flow_box(site, safe):
    r = _run(site, safe)
    assert r["pos"] == "fixed", f"setup: preview must be position:fixed, is {r['pos']}"
    dl = abs(r["mid"]["left"] - r["flow"]["left"]); dw = abs(r["mid"]["width"] - r["flow"]["width"])
    assert dl <= .5 and dw <= .5, (
        f"SWIPEFIX2: preview box left={r['mid']['left']} width={r['mid']['width']} but in flow "
        f"left={r['flow']['left']} width={r['flow']['width']} (safe={safe}); the page re-lays out (shrinks) after the slide.")


def test_title_present_when_page_returns_to_flow(site):
    r = _run(site)
    t = r["titles"]
    first = next((i for i, f in enumerate(t) if not f["fixedGone"]) if False else (i for i, f in enumerate(t) if f["fixedGone"]), None)
    assert first is not None, "setup: preview class never removed"
    f = t[first]
    assert f["title"] and f["title"].strip(), f"SWIPEFIX2: title empty in the first in-flow frame: {f}"
    assert all(x["title"] == f["title"] for x in t[:first + 1] if x["title"]), "title changed between preview and flow"
    assert t[0]["title"] == f["title"], f"title in preview {t[0]['title']!r} differs from in flow {f['title']!r}"


def test_swap_happens_when_the_slide_ends(site):
    """The swap (and with it the title) must land within one frame of the 160 ms slide, not at the 220 ms fallback or later."""
    r = _run(site)
    first = next(f for f in r["titles"] if f["fixedGone"])
    delay = first["t"] - r["lift_t"]
    print("SWAP_DELAY_MS", round(delay, 1))
    assert delay <= 200, f"SWIPEFIX2: the page swap came {delay:.0f} ms after lift (slide is 160 ms); waits for the fallback timer"
