"""RENTERUI3 acceptance harness (Opus round 0, 09/11/2026). Spec: _spec_renterui3.md (worktree root).

ACCEPTANCE FILES (rule R21): written before any code. Codex must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only. If a test looks wrong, stop and report it.

Worlds, server and phone come from the RENTERUI2 harness (-> 2C -> compare -> reqedit): temporary SQLite file, fake
bot, real threaded HTTP server, Phone = the real mini app in headless Chromium at 390x844 with a fake Telegram.WebApp.
Scene = compare sample D (rw.scene()): five homes, four brokers; fit a 5, c 5, b 4, d 4, e 4; cheapest b; largest c.

Base for "keep" checks: RUI2_REF = the RENTERUI2 code this lane starts from (branch renterui2, pre-gate). When the
RENTERUI2 gate changes pages-offers.js and this branch is rebased, the coordinator updates RUI2_REF (one line).
"""
import pathlib
import subprocess
import sys
from urllib.parse import urlparse

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("renterui2", "c2", "compare"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from rui2_harness import *  # noqa: E402,F401,F403
from rui2_harness import (BAR, BAR_BTN, FIT, MOCK_ONLY, ROOT, accent_backgrounds, app, page_bg, page_of,  # noqa: E402,F401
                          phone, prod, rect, rw, text_of, token)

RUI2_REF = "c6e81c8"
COMPARE = "[data-view='compare']"
# Row kinds of a column, in order (spec section 4). "negotiate" only when the API sends offer_row_negotiate.
ROWS = ("price", "fit", "size", "rooms", "deposit", "furnishing", "pets", "available")
LABEL_KEY = {"price": "offer_row_price", "fit": "offer_row_fit", "size": "offer_row_size", "rooms": "offer_row_rooms",
             "deposit": "offer_row_deposit", "furnishing": "offer_row_furnishing", "pets": "offer_row_pets",
             "available": "offer_row_available", "negotiate": "offer_row_negotiate"}
# The API marks best only for these three (renter_offers.offers_page "best"); row kind -> best list name.
BEST_OF = {"price": "price", "fit": "fit", "size": "area"}


def fill(template, **slots):
    out = template
    for key, value in slots.items():
        out = out.replace("{" + key + "}", str(value))
    return out


def fit_label(home):
    return home["fit_text"] + (" · " + home["fit_reason_text"] if home.get("fit_reason_text") else "")


def row_value(home, kind):
    return {"price": home["price_text"], "fit": fit_label(home), "size": home["area_text"],
            "rooms": home["rooms_text"], "deposit": home["deposit_text"], "furnishing": home["furnishing_text"],
            "pets": home["pet_text"], "available": home["available_text"],
            "negotiate": home.get("cheaper_short") or "—"}[kind]


def active(page):
    return [h for h in page["homes"] if not h.get("skipped")]


def open_compare(app, rw, phone, scheme="light", lang="vi", before=None):
    """Sample D, the renter opens Offers and switches to Compare. `before(rw, ids)` changes the world first."""
    rid, _, ids = rw.scene(lang=lang)
    if before:
        before(rw, ids)
    page = page_of(app, rid)
    p = phone(lang=lang)
    p.page.add_init_script(f"window.Telegram.WebApp.colorScheme = '{scheme}';")
    p.open(rid)
    p.wait("[data-view='list']")
    p.to_view("compare")
    p.wait(COMPARE)
    p.page.wait_for_timeout(150)
    got = p.page.evaluate("() => document.documentElement.getAttribute('data-scheme')")
    assert got == scheme, ("control: the page follows the requested scheme", scheme, got)
    return rid, page, p


COLS_JS = """() => {
  const clear = c => !c || c === 'transparent' || /^rgba\\(.*,\\s*0\\)$/.test(c);
  const box = el => { const r = el.getBoundingClientRect(); return {top: r.top, bottom: r.bottom, left: r.left, right: r.right, width: r.width, height: r.height}; };
  const txt = el => el ? el.innerText.replace(/\\s+/g, ' ').trim() : null;
  const view = document.querySelector("[data-view='compare']");
  if (!view) return null;
  return [...view.querySelectorAll('[data-compare-col]')].map(col => {
    const cs = getComputedStyle(col);
    const photo = col.querySelector('img, [data-photo-empty]');
    const price = col.querySelector('[data-price]');
    const pick = col.querySelector('[data-select-home]');
    return {
      key: col.getAttribute('data-compare-col'), box: box(col), text: txt(col),
      bg: clear(cs.backgroundColor) ? '' : cs.backgroundColor, radius: parseFloat(cs.borderTopLeftRadius) || 0,
      photo: photo ? box(photo) : null,
      price: price ? {text: txt(price), bg: getComputedStyle(price).backgroundColor, font: getComputedStyle(price).fontFamily, box: box(price)} : null,
      pick: pick ? {box: box(pick), pressed: pick.getAttribute('aria-pressed'), key: pick.getAttribute('data-select-home')} : null,
      status: txt(col.querySelector('[data-home-status]')),
      rows: [...col.querySelectorAll('[data-row]')].map(r => ({
        kind: r.getAttribute('data-row'), label: txt(r.querySelector('[data-row-label]')),
        value: txt(r.querySelector('[data-row-value]')), best: r.hasAttribute('data-best'),
        inner_best: r.querySelectorAll('[data-best]').length,
        bg: clear(getComputedStyle(r).backgroundColor) ? '' : getComputedStyle(r).backgroundColor,
        svg: r.querySelectorAll('svg').length })),
    };
  });
}"""


def cols(p):
    got = p.page.evaluate(COLS_JS)
    assert got is not None, "the compare view is missing"
    return got


def ref_source(ref, path):
    out = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=str(ROOT), capture_output=True, check=True)
    return out.stdout.decode("utf-8")


def serve_ref(ref, *names):
    """A Phone hook that answers /static/v2/<name> with the text at `ref`; flip hook.state['on'] for today's file."""
    bodies = {name: ref_source(ref, "webapp/static/v2/" + name) for name in names}
    state = {"on": True}

    def hook(route):
        if not state["on"]:
            return False
        path = urlparse(route.request.url).path
        for name, body in bodies.items():
            if path.endswith("/static/v2/" + name):
                route.fulfill(status=200, body=body, content_type="application/javascript; charset=utf-8")
                return True
        return False
    hook.state = state
    return hook


def changed_since(ref):
    out = subprocess.run(["git", "diff", "--name-only", ref], cwd=str(ROOT), capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return [line for line in out.stdout.splitlines() if line.strip()]
