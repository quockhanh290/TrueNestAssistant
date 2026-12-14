"""Harness for SFIX acceptance (Opus round 0, 09/11/2026; R21: Codex must not edit).

Spec: _spec_sfix.md at the worktree root. Reuses the SLANG2 harness (-> SLANG -> RENTERUI1:
real webapp/server.py route, temporary DB per test, AI translator replaced by a local fake) and adds
one thing: the page opened in a real Chromium at 390px so the tests read what a tenant sees
(getComputedStyle, getBoundingClientRect, scrollWidth vs clientWidth), light and dark.
"""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_SLANG2 = _HERE.parent / "slang2"
if str(_SLANG2) not in sys.path:
    sys.path.insert(0, str(_SLANG2))

import slang2_harness as T  # noqa: E402
from slang2_harness import (FULL, Harness, get, listing, no_network,  # noqa: E402,F401
                            set_vn_clock, setup_broker)
import rui_harness as R  # noqa: E402

LANGS = ("vi", "en", "ko", "zh", "ru")

# A building name of ordinary length (17 letters): the list row must show it whole next to the
# longest status chip ("Не подтверждено", ru uncertain).
UNSURE = "Hilltop Riverside"


def build_world(h):
    """a 12.5M plain listing; u the same but status uncertain (long ru chip); b 14M.
    Eight comparables so the market line ("Median of N homes of the same district, bedrooms and type") shows."""
    a = listing("Azura Gold", price=12_500_000, **FULL)
    u = listing(UNSURE, price=9_500_000, status="uncertain", **FULL)
    b = listing("Monarchy Sky", price=14_000_000, **FULL)
    for i in range(8):
        R.listing(f"Comp{i}", price=11_000_000 + i * 600_000)
    return {"tokens": {"multi": R.share_page([a, u, b]), "single": R.share_page([a])},
            "ids": dict(a=a, u=u, b=b)}


def page_html(world, state, lang):
    status, html = get(world["tokens"][state], lang)
    assert status == 200, status
    assert f'<html lang="{lang}"' in html, "page not rendered in the requested language"
    return html


def measure(browser, token, lang, js, scheme="light", width=390, height=844, arg=None):
    """Open /s/<token>?lang= in Chromium through the real server, wait for fonts, run `js`."""
    with R.Web() as w:
        base = f"http://127.0.0.1:{w.srv.server_address[1]}"
        ctx = browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme)
        try:
            page = ctx.new_page()
            page.goto(f"{base}/s/{token}?lang={lang}")
            page.wait_for_load_state("networkidle")
            page.evaluate("() => document.fonts.ready.then(() => true)")
            return page.evaluate(js, arg) if arg is not None else page.evaluate(js)
        finally:
            ctx.close()


def first_family(css_font_family):
    return css_font_family.split(",")[0].strip().strip('"').strip("'")


# Text nodes of an element with the computed style of their parent.
JS_TEXT_NODES = """(sel) => {
  const root = document.querySelector(sel);
  if (!root) return null;
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), out = [];
  let n;
  while ((n = w.nextNode())) {
    if (!n.data.trim()) continue;
    const s = getComputedStyle(n.parentElement);
    out.push({t: n.data.trim(), fs: parseFloat(s.fontSize), ff: s.fontFamily, cls: n.parentElement.className});
  }
  return out;
}"""

# Every element between the main price number and <body> that paints a box of its own.
JS_PRICE_BOXES = """() => {
  const num = document.querySelector('.detail [data-q=main] .price .pn, .detail [data-q=main] .price')   /* SREDESIGN 07/12 (fbe29e86): flat .s2-pr block, number in .pn */;
  if (!num) return null;
  const out = [];
  // Computed colours come back as rgb()/rgba() OR, for color-mix() tokens, as color(srgb r g b / a).
  const alpha = c => { if (!c || c === 'transparent') return 0;
    let m = c.match(/rgba?\\(([^)]+)\\)/);
    if (m) { const p = m[1].split(',').map(Number); return p.length > 3 ? p[3] : 1; }
    m = c.match(/\\/\\s*([\\d.]+)\\s*\\)$/);
    return m ? Number(m[1]) : 1; };
  for (let el = num.parentElement; el && el !== document.body; el = el.parentElement) {
    const s = getComputedStyle(el);
    const border = ['Top', 'Right', 'Bottom', 'Left'].some(k => parseFloat(s['border' + k + 'Width']) > 0
                   && alpha(s['border' + k + 'Color']) > 0);
    const painted = alpha(s.backgroundColor) > 0 || border || s.boxShadow !== 'none';
    if (painted) out.push({cls: el.className || el.tagName, bg: s.backgroundColor,
                           radius: s.borderTopLeftRadius, border: border, shadow: s.boxShadow !== 'none'});
  }
  return out;
}"""

# Language switch buttons: font, and the font of ordinary body text for comparison.
JS_LANG_FONT = """() => {
  const items = [...document.querySelectorAll('.langsw .lang, .langsw a, .langsw button')];
  const body = getComputedStyle(document.body);
  return {body: body.fontFamily, items: items.map(el => { const s = getComputedStyle(el);
    return {t: el.textContent.trim(), ff: s.fontFamily, fs: parseFloat(s.fontSize)}; })};
}"""

# List rows: is the title cut, how wide is it, does the row overflow.
JS_ROWS = """() => [...document.querySelectorAll('a.lrow')].filter(r => r.offsetParent !== null).map(r => {
  const t = r.querySelector('.s2-lrow__n'), chip     /* SREDESIGN 07/12: title is .s2-lrow__n */  = r.querySelector('.chip');
  const tb = t.getBoundingClientRect(), cb = chip ? chip.getBoundingClientRect() : null;
  return {title: t.textContent.trim(), sw: t.scrollWidth, cw: t.clientWidth, w: Math.round(tb.width),
          lines: Math.round(tb.height / parseFloat(getComputedStyle(t).lineHeight || 20)),
          chip: chip ? chip.textContent.trim() : '', chip_w: cb ? Math.round(cb.width) : 0,
          chip_cut: chip ? chip.scrollWidth > chip.clientWidth + 1 : false,
          row_over: r.scrollWidth > r.clientWidth + 1,
          overlap: cb ? (tb.right > cb.left + 1 && tb.bottom > cb.top + 1 && tb.top < cb.bottom - 1) : false};
})"""

# Icon boxes of the detail rows: does the <use> point at a symbol that exists?
JS_ICON_BOXES = """() => [...document.querySelectorAll('.grow')].map(g => {
  const use = g.querySelector('.grow__ic use'), box = g.querySelector('.grow__ic');
  const href = use ? (use.getAttribute('href') || use.getAttribute('xlink:href')) : null;
  const target = href ? document.querySelector(href) : null;
  return {label: (g.querySelector('.grow__t') || {}).textContent, box: !!box, href: href,
          resolved: !!target, painted: target ? target.childElementCount > 0 : false};
})"""
