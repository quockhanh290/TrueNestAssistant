"""RENTERUI2 picture gate body (closing round only). Not collected by a normal pytest run (no test_ prefix); run it
through shots_check.py, which gives it a fresh BOT_DB_PATH. R21: do not edit.

The worlds need pytest fixtures (monkeypatch, tmp_path) from the 2C/compare harness, so pytest is only the runner
here; nothing below is an acceptance assertion. Every failed check is written to RUI2_SHOTS_OUT/fails.json.
Ideas from UI/mock-renter-2026-11-08/tools/check.py (b-c-d-g), applied to the real mini app at 390x844.
"""
import json
import os
import pathlib

import pytest

from rui2_harness import BAR, BAR_BTN, ME_STATE, back_visible, bar_top, booked, css, page_bg, page_of, rect
from rui2_harness import app, phone, rw  # noqa: F401  (fixtures)

OUT = pathlib.Path(os.environ.get("RUI2_SHOTS_OUT", "rui2_shots"))
DARK = "window.Telegram.WebApp.colorScheme = 'dark';"


def _fail(name, msg):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "fails.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    data.append({"screen": name, "fail": msg})
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _checks(p, name, theme, has_bar):
    OUT.mkdir(parents=True, exist_ok=True)
    p.page.wait_for_timeout(600)
    p.page.screenshot(path=str(OUT / f"{name}-{theme}.png"))
    if p.count("[data-q='main']") != 1:
        _fail(name, f"{theme}: C1 expected one [data-q=main], got {p.count('[data-q=main]')}")
    else:
        bottom = rect(p, "[data-q='main']")["bottom"]
        if bottom > bar_top(p):
            _fail(name, f"{theme}: C1 main answer bottom {bottom} below the bar/frame {bar_top(p)}")
    bars, buttons = len(p.visible(BAR)), len(p.visible(BAR_BTN))
    if bars > 1 or buttons > 2 or (not has_bar and bars):
        _fail(name, f"{theme}: C2 bars={bars} buttons={buttons}")
    if p.page.evaluate("() => document.documentElement.scrollWidth") > 390:
        _fail(name, f"{theme}: C6 sideways scroll")
    price = p.page.locator("[data-q='main'] [data-price], [data-q='main'][data-price]")
    if price.count() and "Space Grotesk" not in price.first.evaluate("el => getComputedStyle(el).fontFamily"):
        _fail(name, f"{theme}: C5 price font is not Space Grotesk")
    if "Be Vietnam Pro" not in css(p, "body", "font-family"):
        _fail(name, f"{theme}: C5 body font is not Be Vietnam Pro")
    return page_bg(p)


def _outside(p):
    seen = []
    p.page.on("request", lambda r: seen.append(r.url) if not r.url.startswith(p.base) and
              "maps.googleapis.com" not in r.url and "telegram.org" not in r.url else None)
    return seen


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_shots_hub(app, rw, phone, theme):
    booked(app, rw)
    p = phone()
    if theme == "dark":
        p.page.add_init_script(DARK)
    out = _outside(p)
    p.page.goto(p.base + "/v2/me", wait_until="domcontentloaded")
    p.wait(ME_STATE.format("ready"))
    bg = _checks(p, "s6-hub", theme, has_bar=False)
    if back_visible(p):
        _fail("s6-hub", f"{theme}: Back visible on the hub")
    (OUT / f"bg-hub-{theme}.txt").write_text(bg, encoding="utf-8")
    if out:
        _fail("s6-hub", f"{theme}: C4 outside requests {out[:3]}")


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_shots_offers_and_detail(app, rw, phone, theme):
    rid, _, _ = rw.scene()
    key = page_of(app, rid)["homes"][0]["key"]
    p = phone()
    if theme == "dark":
        p.page.add_init_script(DARK)
    out = _outside(p)
    p.open(rid)
    p.wait("[data-view='list']")
    _checks(p, "s7-offers", theme, has_bar=True)
    p.tick(key)
    p.page.screenshot(path=str(OUT / f"s7-offers-{theme}-picked.png"))
    p.open(rid, tail="/home/" + key, wait=False)
    p.wait("[data-home-page]")
    _checks(p, "s7b-home", theme, has_bar=True)
    if out:
        _fail("s7", f"{theme}: C4 outside requests {out[:3]}")


@pytest.mark.parametrize("state", ["loading", "empty", "error", "expired"])
def test_shots_hub_states(app, rw, phone, state):
    kw = {}
    if state != "empty":
        rw.scene()
    if state == "loading":
        kw["hook"] = lambda r: "/api/renter/me" in r.request.url
    if state == "error":
        kw["hook"] = lambda r: "/api/renter/me" in r.request.url and (r.abort() or True)
    if state == "expired":
        kw["token"] = "000000:not-the-renter-bot"
    p = phone(**kw)
    p.page.goto(p.base + "/v2/me", wait_until="domcontentloaded")
    p.wait(ME_STATE.format(state))
    OUT.mkdir(parents=True, exist_ok=True)
    p.page.wait_for_timeout(400)
    p.page.screenshot(path=str(OUT / f"s6-hub-light-{state}.png"))
