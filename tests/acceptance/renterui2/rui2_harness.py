"""RENTERUI2 acceptance harness (Opus round 0, 08/11/2026). Spec: _spec_renterui2.md (worktree root).

ACCEPTANCE FILES (rule R21): written before any code. Codex must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only. If a test looks wrong, stop and report it.

Worlds, server and phone come from the 2C harness (tests/acceptance/c2/c2_harness.py -> cb3 -> compare -> reqedit):
temporary SQLite file, fake bot, real threaded HTTP server signed with the renter bot token, Phone = the real mini app
(index.html + every v2 script) in headless Chromium at 390x844 with a fake Telegram.WebApp.

Main reference for "keep main" checks: commit MAIN_REF (main when RENTERUI2 round 0 was written). RENTERUI1 does not
touch pages-me.js or pages-offers.js, so their text at MAIN_REF is what main serves for these files.
"""
import pathlib
import re
import subprocess
import sys
from urllib.parse import urlparse

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("c2",):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from c2_harness import *  # noqa: E402,F401,F403
from c2_harness import (L, MAIN, ME, RENTER_TG, ROOT, ROW_ORDER, app, booked, get_me, me_ok, page_of,  # noqa: E402,F401
                        phone, prod, rw)
from compare_harness import BROKER_TOKEN  # noqa: E402,F401

MAIN_REF = "91ef1b2"
V2 = ROOT / "webapp" / "static" / "v2"
ME_STATE = "[data-me-page][data-me-state='{}']"
BAR = ".actionbar[data-chrome]"
BAR_BTN = ".actionbar[data-chrome] .actionbar__btn"
ACCENTS = ("blue", "orange", "purple", "red", "green", "teal")
# A colour value anywhere (after a space, ':', '(', ',', '=' or a quote: "border:1px solid #fff", "0 1px #000"), not a
# #id selector (followed by '{', '.', '[', '>' or ':'), not href="#x" / url(#x) fragments, not &#123; entities.
HEX = re.compile(r"""(?<![\w&/#])(?<!href=["'])(?<!url\()#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})"""
                 r"""(?![\w-])(?!\s*[{.\[>]|:[a-z-]+\s*[{,])""")
FUNC = re.compile(r"\b(?:rgba?|hsla?)\(")
# Mock-only data (P5): numbers and names that exist in UI/mock-renter-2026-11-08 but in no renter API.
MOCK_ONLY = ("17M", "17 tr", "17tr", "median", "trung vị", "+18%", "18%", "Kevin Do", "Anna", "Picked by",
             "Price check", "So giá", "Approximate area")
FIT = re.compile(r"\d\s*/\s*5\b")


def main_source(name):
    """The text of webapp/static/v2/<name> at MAIN_REF."""
    out = subprocess.run(["git", "show", f"{MAIN_REF}:webapp/static/v2/{name}"], cwd=str(ROOT),
                         capture_output=True, check=True)
    return out.stdout.decode("utf-8")


def serve_main(*names):
    """A Phone hook that answers /static/v2/<name> with the MAIN_REF text (to diff today's output against main)."""
    bodies = {name: main_source(name) for name in names}
    state = {"on": True}          # one Playwright per test (sync API): flip hook.state["on"] to serve today's file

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


def go(p, path, selector):
    p.page.goto(p.base + path, wait_until="domcontentloaded")
    p.wait(selector)


def rect(p, selector, index=0):
    loc = p.page.locator(selector)
    assert loc.count() > index, f"{selector} missing"
    return loc.nth(index).evaluate(
        "el => { const r = el.getBoundingClientRect(); return {top: r.top, bottom: r.bottom, left: r.left, right: r.right}; }")


def css(p, selector, prop, index=0):
    loc = p.page.locator(selector)
    assert loc.count() > index, f"{selector} missing"
    return loc.nth(index).evaluate("(el, prop) => getComputedStyle(el).getPropertyValue(prop)", prop)


def token(p, name, prop="background-color"):
    """The computed value of var(--name) on this page (a probe element; '' when the token is not defined)."""
    return p.page.evaluate("""([name, prop]) => {
        const d = document.createElement('div'); d.style.setProperty(prop, 'var(' + name + ')');
        document.body.appendChild(d); const v = getComputedStyle(d).getPropertyValue(prop); d.remove(); return v; }""",
                           [name, prop])


def accent_backgrounds(p):
    """Every background the B frame may give a price strip or a row icon: the 6 accents, their soft tints, primary."""
    names = [f"--acc-{a}" for a in ACCENTS] + [f"--acc-{a}-soft" for a in ACCENTS] + ["--c-primary"]
    values = {token(p, n) for n in names}
    values.discard("")
    values.discard("rgba(0, 0, 0, 0)")
    return values


def page_bg(p):
    """The colour the renter sees behind the cards: the first non-transparent background from the view up."""
    return p.page.evaluate("""() => {
        let el = document.querySelector('[data-me-page], [data-offers-page], [data-home-page]');
        while (el) { const c = getComputedStyle(el).backgroundColor;
          if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') return c; el = el.parentElement; }
        return ''; }""")


def bar_top(p):
    shown = p.visible(BAR)
    return rect(p, BAR, shown[0])["top"] if shown else 844


def back_visible(p):
    return p.page.evaluate("() => window.Telegram.WebApp.BackButton.visible")


def text_of(p, selector="body"):
    return p.page.locator(selector).first.inner_text()


def home_detail(app, rid, key, uid=None):
    status, body = app.call("GET", f"/api/renter/offers/{rid}/home/{key}", uid=uid or RENTER_TG)
    assert status == 200, (status, str(body)[:200])
    return body["home"]


def changed_since_base(paths):
    """Files in `paths` that differ between the branch base (merge-base with main) and the working tree."""
    base = subprocess.run(["git", "merge-base", "HEAD", "main"], cwd=str(ROOT), capture_output=True, text=True)
    ref = base.stdout.strip() or MAIN_REF
    out = subprocess.run(["git", "diff", "--name-only", ref, "--", *paths], cwd=str(ROOT), capture_output=True, text=True)
    return [line for line in out.stdout.splitlines() if line.strip()]
