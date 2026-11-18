"""RENTERFIX3 (17/11/2026): mini app khach, muc B2 cua bao cao di thu. Meaning only: ngon ngu theo khoa, so lan xuat hien,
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


# ---- B2: /s/ token sai theo ngon ngu trinh duyet --------------------------------------------------------------------

def _share(app, path, accept=None):
    req = urllib.request.Request(f"http://127.0.0.1:{app.port}{path}")
    if accept:
        req.add_header("Accept-Language", accept)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode("utf-8")


@pytest.mark.parametrize("lang", ("en", "ru", "ko", "zh"))
def test_b2_wrong_share_token_follows_browser_language(app, rw, lang):
    text = prod("webapp.share_text")
    status, html = _share(app, "/s/no-such-token", accept=f"{lang}-XX,{lang};q=0.9")
    assert status == 404
    assert text.text(lang, "r_state_nf_title") in html, ("heading in the browser language", lang)
    assert f'lang="{lang}"' in html


def test_b2_explicit_lang_beats_header_and_no_hint_stays_vietnamese(app, rw):
    text = prod("webapp.share_text")
    _, html = _share(app, "/s/no-such-token?lang=ko", accept="en-US")
    assert text.text("ko", "r_state_nf_title") in html
    _, html = _share(app, "/s/no-such-token")
    assert text.text("vi", "r_state_nf_title") in html


