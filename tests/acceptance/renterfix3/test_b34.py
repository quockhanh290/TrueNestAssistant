"""RENTERFIX3 (17/11/2026): mini app khach, muc B3 cua bao cao di thu. Meaning only: ngon ngu theo khoa, so lan xuat hien,
khong ghim nguyen cau. Worlds + phone tu harness RENTERUI5 (-> c2 -> cb3), man hinh that 390px trong Chromium.
"""
import pathlib
import re
import sys
import urllib.request

_HERE = pathlib.Path(__file__).resolve().parent
_P = str(_HERE.parent / "renterui5")
if _P not in sys.path:
    sys.path.insert(0, _P)

import pytest  # noqa: E402

from rui5_harness import RENTER_TG, app, phone, prod, rw  # noqa: E402,F401  (fixtures)

VI_MARK = re.compile(r"[ăâđêôơưĂÂĐÊÔƠƯạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]")
LANGS = ("en", "vi", "ru", "zh", "ko")


def _texts(app, feature, lang):
    status, body = app.call("GET", f"/api/renter/{feature}/{lang}", uid=RENTER_TG)
    assert status == 200, (status, str(body)[:200])
    return body["texts"]


def _force_401(p, pattern):
    p.page.route(re.compile(pattern), lambda route: route.fulfill(
        status=401, content_type="application/json", body='{"error":"unauthorized"}'))


def _body(p):
    return p.page.locator("body").inner_text()


# ---- B3 + B4: hub ---------------------------------------------------------------------------------------------------

HUB_READY = "[data-me-page][data-me-state='ready']"


def test_b3_hub_has_at_most_two_doors_to_offers_and_keeps_the_count(app, rw, phone):
    rid, _, _ = rw.scene(lang="en")
    p = phone(lang="en")
    p.page.goto(p.base + "/v2/me", wait_until="domcontentloaded")
    p.wait(HUB_READY)
    doors = p.page.evaluate("() => [...document.querySelectorAll('[data-go^=\"/offers/\"]')].length")
    assert doors <= 2, f"{doors} entries to the same Offers page on the hub"
    assert p.count("[data-me-row='offers'] .me-count") == 1, "the offers row keeps its number badge"


def test_b4_hub_hides_a_zero_count(app, rw, phone):
    rid, _, _ = rw.scene(lang="en")
    p = phone(lang="en")
    p.page.goto(p.base + "/v2/me", wait_until="domcontentloaded")
    p.wait(HUB_READY)
    p.page.evaluate("""() => { const c = document.querySelector("[data-me-row='schedule'] .me-count"); if (c) c.remove(); }""")
    status, me = app.call("GET", "/api/renter/me", uid=RENTER_TG)
    sched = [r for r in me["rows"] if r["kind"] == "schedule"][0]
    assert sched["count"] in (0, None), "scene has no schedule yet"
    p2 = phone(lang="en")
    p2.page.goto(p2.base + "/v2/me", wait_until="domcontentloaded")
    p2.wait(HUB_READY)
    shown = p2.page.evaluate("""() => [...document.querySelectorAll('.me-count')].map(e => e.textContent.trim())""")
    assert "0" not in shown, ("a zero badge says nothing", shown)


