"""RENTERFIX3 (17/11/2026): mini app khach, muc B5 cua bao cao di thu. Meaning only: ngon ngu theo khoa, so lan xuat hien,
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


# ---- B5: 401 hub / offers: mot cau + mot nut ------------------------------------------------------------------------

def _sentences(p):
    return p.page.evaluate("""() => [...document.querySelectorAll('[data-state-block] h2, [data-state-block] p')]
        .filter(e => e.textContent.trim()).length""")


def test_b5_hub_401_one_sentence_one_button(app, rw, phone):
    rw.scene(lang="en")
    p = phone(lang="en")
    _force_401(p, r"/api/renter/me(\?.*)?$")
    p.page.goto(p.base + "/v2/me", wait_until="domcontentloaded")
    p.wait("[data-me-state='expired']")
    assert _sentences(p) == 1
    assert p.count("[data-state-block] button") == 1


def test_b5_offers_401_one_sentence_one_button(app, rw, phone):
    rid, _, _ = rw.scene(lang="en")
    p = phone(lang="en")
    _force_401(p, r"/api/renter/offers/[^/?]+(\?.*)?$")
    p.page.goto(p.base + "/v2/offers/" + rid, wait_until="domcontentloaded")
    p.wait("[data-offers-state='session']")
    assert _sentences(p) == 1
    assert p.count("[data-state-block] button") == 1


