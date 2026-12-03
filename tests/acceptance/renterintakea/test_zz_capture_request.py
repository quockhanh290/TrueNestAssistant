"""RENTERINTAKE A capture (not a gate): 390px screenshots of the real v3 request edit screen. Needs RIA_CAPTURE=<dir>."""
import os
import pathlib
import sys

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("renterui5", "b8"):
    if str(_ACC / _sub) not in sys.path:
        sys.path.insert(0, str(_ACC / _sub))

import pytest  # noqa: E402

from rui5_harness import app, phone, rw  # noqa: E402,F401

OUT = os.environ.get("RIA_CAPTURE")
pytestmark = pytest.mark.skipif(not OUT, reason="capture tool")
DARK = "(() => { window.Telegram.WebApp.colorScheme = 'dark'; })();"


def _fields(rw):
    import datetime as dt
    move_in = (dt.date.fromtimestamp(rw.clock.t) + dt.timedelta(days=20)).isoformat()
    return {"min_price": 10_000_000, "max_price": 15_000_000, "accepted_bedrooms": [2], "bedrooms": 2,
            "areas": [{"name": "Sơn Trà", "district": "Sơn Trà", "ward": None}], "district": "Sơn Trà",
            "move_in": move_in, "lease_months": 12, "furnishing": "full", "pets": "allowed",
            "softreq_keys": ["near_beach", "quiet", "no_mold"]}


def _snap(p, name):
    p.page.screenshot(path=os.path.join(OUT, name + ".png"))


def _scroll_to(p, sel, offset=-80):
    p.page.evaluate("""([sel, off]) => { const e = document.querySelector(sel); if (!e) return;
        const sc = document.scrollingElement; sc.scrollTop = e.getBoundingClientRect().top + sc.scrollTop + off; }""",
                    [sel, offset])
    p.page.wait_for_timeout(400)


@pytest.mark.parametrize("lang,scheme", [("vi", "light"), ("vi", "dark"), ("en", "light")])
def test_capture_request(app, rw, phone, lang, scheme):
    os.makedirs(OUT, exist_ok=True)
    rid = rw.request(_fields(rw), lang=lang)
    p = phone(lang=lang)
    if scheme == "dark":
        p.page.add_init_script(DARK)
    p.page.goto(p.base + "/v3/request/" + rid, wait_until="domcontentloaded", timeout=45000)
    p.wait("[data-row='lease_months']", timeout=15000)
    p.page.wait_for_timeout(900)
    tag = f"{lang}-{scheme}"
    _snap(p, f"app-first-{tag}")
    _scroll_to(p, "[data-row='lease_months']")
    _snap(p, f"app-lease-{tag}")
    _scroll_to(p, "[data-row='softreq_keys']")
    _snap(p, f"app-wants-{tag}")
    p.page.evaluate("() => { const s = document.scrollingElement; s.scrollTop = s.scrollHeight; }")
    p.page.wait_for_timeout(400)
    _snap(p, f"app-end-{tag}")
    if lang == "vi" and scheme == "light":
        _scroll_to(p, "[data-row='property_type']", -120)
        _snap(p, "app-collapsed-vi-light")
        p.page.evaluate("() => document.querySelectorAll('[data-r3-more]').forEach(b => b.click())")
        p.page.wait_for_timeout(300)
        _scroll_to(p, "[data-row='property_type']", -120)
        _snap(p, "app-expanded-vi-light")
        _scroll_to(p, "[data-row='excluded_areas']", -120)
        _snap(p, "app-expanded-excl-vi-light")
    open(os.path.join(OUT, f"dom-{tag}.txt"), "w", encoding="utf-8").write(
        p.page.evaluate("() => { const n = String.fromCharCode(10); return [...document.querySelectorAll('[data-row]')].map(e => e.getAttribute('data-row') + ' | ' + e.innerText.split(n).join(' / ')).join(n) + n + 'overflowX=' + (document.documentElement.scrollWidth - innerWidth); }"))
