"""RENTERFIX4 capture (not a gate): 390px light+dark screenshots of the fixed screens. Needs RENTERFIX4_CAPTURE=<dir>."""
import json
import os
import pathlib
import sys

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("renterui5", "b8"):
    if str(_ACC / _sub) not in sys.path:
        sys.path.insert(0, str(_ACC / _sub))

import pytest  # noqa: E402

from rui5_harness import HOUR, answer, app, booked, end_closed, phone, prod, rw  # noqa: E402,F401

OUT = os.environ.get("RENTERFIX4_CAPTURE")
pytestmark = pytest.mark.skipif(not OUT, reason="capture tool")
DARK = "(() => { window.Telegram.WebApp.colorScheme = 'dark'; })();"


def _shoot(make, name, path, ready, lang="en", patch=None):
    for scheme in ("light", "dark"):
        p = make(lang=lang)
        if scheme == "dark":
            p.page.add_init_script(DARK)
        if patch:
            p.page.route("**/api/renter/me*", patch)
        p.page.goto(p.base + path, wait_until="domcontentloaded")
        p.wait(ready, timeout=9000)
        p.page.wait_for_timeout(700)
        os.makedirs(OUT, exist_ok=True)
        p.page.screenshot(path=os.path.join(OUT, f"{name}_{lang}_{scheme}.png"))


def test_capture_kept(app, rw, phone):
    s = booked(app, rw, lang="en")
    rw.clock.t = s.slot + 2 * HOUR
    answer(app, s, ["liked", "disliked"])
    end_closed(rw, s.rid)
    _shoot(phone, "kept", "/v2/kept/" + s.rid, "[data-kept-page][data-kept-state='ready']")


def test_capture_review(app, rw, phone):
    from b8_harness import web_done
    s = web_done(app, rw)
    _shoot(phone, "debrief_review", "/v2/debrief/" + s.rid, "[data-review-step]")


@pytest.mark.parametrize("lang", ["en", "ru"])
def test_capture_hub(app, rw, phone, lang):
    booked(app, rw, lang=lang)
    money = prod("renter.renter_text").money

    def patch(route):
        resp = route.fetch()
        body = resp.json()
        body["offers_card"]["price_text"] = money(10.5, lang, short=True) + " - " + money(12.5, lang, short=True)
        body["offers_card"]["count"] = 5
        route.fulfill(response=resp, body=json.dumps(body))
    _shoot(phone, "a_hub", "/v2/me", "[data-offers-card]", lang=lang, patch=patch)
