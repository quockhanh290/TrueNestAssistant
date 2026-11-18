"""RENTERFIX3 (17/11/2026): mini app khach, muc B7 cua bao cao di thu. Meaning only: ngon ngu theo khoa, so lan xuat hien,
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

from rui5_harness import L, RENTER_TG, T, app, phone, pick_homes, prod, rw  # noqa: E402,F401  (fixtures)
from cb3_harness import PHONES  # noqa: E402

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


# ---- B7: ghi chu o khoa ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("lang", LANGS)
def test_b7_locked_hours_say_why(app, rw, phone, lang):
    for uid, number in PHONES.items():
        rw.named_broker(uid, phone=number)
    rid, _, _ = rw.scene(lang=lang)
    pick_homes(app, rid, L, T)
    note = _texts(app, "schedule-texts", lang).get("schedule_locked_note", "")
    assert note.strip(), ("the schedule text set carries the reason", lang)
    p = phone(lang=lang)
    p.schedule(rid, "[data-schedule-state='ready']")
    status = p.page.evaluate("() => [...document.querySelectorAll('[data-slot-state]')].map(e => e.dataset.slotState)")
    assert "too_soon" in status, ("scene has hours inside the 4 hour notice", status)
    assert p.visible("[data-locked-note]"), "the locked hours have a reason on the page"
    assert p.text("[data-locked-note]").strip() == note.strip()
    assert "4" in note


def test_b7_note_text_differs_per_language(app):
    seen = {lang: _texts(app, "schedule-texts", lang).get("schedule_locked_note") for lang in LANGS}
    assert all(seen.values()), seen
    assert len(set(seen.values())) == 5, "five languages, five different sentences"
