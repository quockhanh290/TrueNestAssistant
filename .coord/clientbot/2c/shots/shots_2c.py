"""Temp: 390px screenshots of 2C screens (fake data, harness DB in this folder). Run: pytest this file."""
import os, pathlib
OUT = pathlib.Path(__file__).resolve().parent
os.environ["BOT_DB_PATH"] = str(OUT / "shots_test.db")
import sys
sys.path.insert(0, str(OUT.parents[3] / "tests" / "acceptance" / "c2"))
from c2_harness import *  # noqa
from c2_harness import MAIN, app, booked, rw, phone  # noqa

DARK = "window.Telegram.WebApp.colorScheme = 'dark';"
ME = "[data-me-page][data-me-state='{}']"

def snap(p, name, scheme):
    if scheme == "dark":
        p.page.add_init_script(DARK)
        p.page.reload(wait_until="domcontentloaded"); p.page.wait_for_timeout(900)
    p.page.wait_for_timeout(400)
    p.page.screenshot(path=str(OUT / f"{name}-{scheme}-first.png"))
    p.page.screenshot(path=str(OUT / f"{name}-{scheme}-full.png"), full_page=True)
    info = p.page.evaluate("() => ({sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight, bottom: !!document.querySelector('.actionbar__btn--main')})")
    print("INFO", name, scheme, info)

def go(p, path, sel):
    p.page.goto(p.base + path, wait_until="domcontentloaded"); p.wait(sel)

import pytest
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_ready(app, rw, phone, scheme):
    s = booked(app, rw)
    p = phone()
    if scheme == "dark": p.page.add_init_script(DARK)
    go(p, "/v2/me", ME.format("ready")); snap(p, "me", "light" if scheme == "light" else "dark") if False else None
    p.page.wait_for_timeout(500)
    p.page.screenshot(path=str(OUT / f"me-{scheme}-first.png")); p.page.screenshot(path=str(OUT / f"me-{scheme}-full.png"), full_page=True)
    print("INFO me", scheme, p.page.evaluate("() => ({sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight, bottom: !!document.querySelector('.actionbar__btn--main')})"))
    go(p, "/v2/me/privacy", "[data-privacy-page]"); p.page.wait_for_timeout(500)
    p.page.screenshot(path=str(OUT / f"privacy-{scheme}-first.png")); p.page.screenshot(path=str(OUT / f"privacy-{scheme}-full.png"), full_page=True)
    print("INFO privacy", scheme, p.page.evaluate("() => ({sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight})"))
    go(p, "/v2/offers/" + s.rid.replace(":", "%3A"), "[data-offers-page]"); p.page.wait_for_timeout(700)
    p.page.screenshot(path=str(OUT / f"offers-{scheme}-first.png")); p.page.screenshot(path=str(OUT / f"offers-{scheme}-full.png"), full_page=True)
    print("INFO offers", scheme, p.page.evaluate("() => ({sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight})"))
    if scheme == "light":
        # skip on a booked broker's home
        keys = p.page.evaluate("() => [...document.querySelectorAll('[data-skip-home]')].map(b => b.getAttribute('data-skip-home'))")
        before = p.text("body")
        statuses = []
        p.page.on("response", lambda r: statuses.append((r.status, r.url)) if "/skip" in r.url else None)
        for k in keys:
            p.page.locator(f"[data-skip-home='{k}']").first.click(); p.page.wait_for_timeout(500)
            if any(st == 409 for st, _ in statuses): break
        print("SKIPRESP", statuses, "toast-like:", p.page.evaluate("() => !!document.querySelector('.toast,[role=alert],[data-toast]')"))
        p.page.screenshot(path=str(OUT / "offers-skip409-light.png"))

def test_states(app, rw, phone):
    rw.scene()
    for state, kw in (("loading", dict(hook=lambda r: "/api/renter/me" in r.request.url)),
                      ("expired", dict(token="000000:not-the-renter-bot"))):
        for scheme in ("light", "dark"):
            p = phone(**kw)
            if scheme == "dark": p.page.add_init_script(DARK)
            go(p, "/v2/me", ME.format(state)); p.page.wait_for_timeout(400)
            p.page.screenshot(path=str(OUT / f"me-{state}-{scheme}-first.png")); p.close()
    def hook(route):
        if "/api/renter/me" in route.request.url: route.abort(); return True
        return False
    for scheme in ("light", "dark"):
        p = phone(hook=hook)
        if scheme == "dark": p.page.add_init_script(DARK)
        go(p, "/v2/me", ME.format("error")); p.page.wait_for_timeout(400)
        p.page.screenshot(path=str(OUT / f"me-error-{scheme}-first.png")); p.close()

def test_empty(app, rw, phone):
    for scheme in ("light", "dark"):
        p = phone()
        if scheme == "dark": p.page.add_init_script(DARK)
        go(p, "/v2/me", ME.format("empty")); p.page.wait_for_timeout(400)
        p.page.screenshot(path=str(OUT / f"me-empty-{scheme}-first.png")); p.close()
