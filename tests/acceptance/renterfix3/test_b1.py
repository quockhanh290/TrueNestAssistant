"""RENTERFIX3 (17/11/2026): mini app khach, muc B1 cua bao cao di thu. Meaning only: ngon ngu theo khoa, so lan xuat hien,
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


# ---- B1: Lich 401 theo ngon ngu khach ----------------------------------------------------------------------------

@pytest.mark.parametrize("lang", LANGS)
def test_b1_schedule_401_uses_renter_language(app, rw, phone, lang):
    rid, _, _ = rw.scene(lang=lang)
    hub = _texts(app, "texts", f"hub-{lang}")
    p = phone(lang=lang)
    _force_401(p, r"/api/renter/schedule/[^/?]+(\?.*)?$")
    p.page.goto(p.base + "/v2/schedule/" + rid, wait_until="domcontentloaded")
    p.wait("[data-schedule-state='session']")
    text = _body(p)
    assert hub["hub_expired"] in text, ("expired sentence in the renter language", lang, text)
    assert "@truenest_bot" not in text
    if lang != "vi":
        assert not VI_MARK.search(text), ("Vietnamese left on a non-Vietnamese renter screen", lang, text)


