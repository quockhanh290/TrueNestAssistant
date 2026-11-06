"""C4 — the broker's "Sửa căn" form: a 400 on "Lưu thay đổi" must always say WHY on the screen.

Spec: .coord/clientbot/salefix-spec.md C4. STATUS: the two real 400s (04/11 06:37 and 06:39 Calgary, tg:9bfa8e4636f0)
were NOT reproduced. webapp.log keeps only the status line, no body. Measured on main with a temporary database:
every single editable field answers 200 with a valid value, and answers 400 {error:'bad_field', field, fields[],
error_vi} with a bad one (webapp/api.py update_listing, lines 567-611), so the server always has a reason. The
silence must therefore be in the page: webapp/static/v2/forms.js onError (lines 422-433). A field error whose name
is not a rendered field ("stray", forms.js:354-369) is shown as UI.errorText({code: reason}), which drops the
server's error_vi; a 400 with no field falls to the same generic line with cfg.texts unset.

Measured with a route stub: three shapes already show the server's error_vi (green guards); a field error whose
name the form does not know shows only the generic "Giá trị này chưa được hỗ trợ..." and drops error_vi (red). The
fix: when an error cannot be put next to a field, show the server's error_vi in the banner.
"""
import pytest

from salefix_harness import *  # noqa: F401,F403
from salefix_harness import BROKER_TOKEN, L, app, phone, rw  # noqa: F401

SAYS = "LY DO RIENG 4471 cua may chu"

SHAPES = {
    # field is on the form: the reason belongs next to the field or in the banner
    "field_on_form": {"error": "bad_field", "field": "ward", "reason": "not_in_catalog",
                      "fields": [{"field": "ward", "reason": "not_in_catalog"}], "error_vi": SAYS},
    # field the form does not draw (photos picker / unknown): was dropped into a generic banner
    "field_not_on_form": {"error": "bad_field", "field": "photos", "reason": "invalid",
                          "fields": [{"field": "photos", "reason": "invalid"}], "error_vi": SAYS},
    "field_unknown_name": {"error": "bad_field", "field": "zz_other", "reason": "not_allowed",
                           "fields": [{"field": "zz_other", "reason": "not_allowed"}], "error_vi": SAYS},
    # 400 with no field at all (too_many photos, bad_expected, ...)
    "no_field": {"error": "bad_expected", "error_vi": SAYS},
}


def failing(body, seen):
    def hook(route):
        req = route.request
        if req.method == "PUT" and "/api/listing/" in req.url and not req.url.endswith("/status"):
            seen.append(req.url)
            route.fulfill(status=400, json=body)
            return True
        return False
    return hook


@pytest.mark.parametrize("shape", sorted(SHAPES))
def test_a_400_on_save_shows_the_servers_reason(app, rw, phone, shape):
    rid, _, _ = rw.scene()
    lid = rw.q("SELECT id FROM tg_listings WHERE broker_id=?", L)[0]["id"]
    seen = list()                                # filled by the failing() hook with every PUT it answered
    p = phone(tg=L, token=BROKER_TOKEN, hook=failing(SHAPES[shape], seen))
    p.page.goto(p.base + "/v2/listings/" + lid + "/edit", wait_until="domcontentloaded")
    p.wait('input[name="price_vnd"]')
    box = p.page.locator('input[name="price_vnd"]').first
    box.fill("12tr")
    box.dispatch_event("input")
    box.blur()                                   # the bottom button hides while a text box has focus (30/10 rule)
    p.tap(".actionbar[data-chrome] .actionbar__btn--main")
    p.page.wait_for_timeout(600)
    assert seen, "the save never sent the PUT"
    assert SAYS in p.page.inner_text("body"), \
        f"{shape}: the server said why but the screen did not show it: {p.page.inner_text('body')[:300]!r}"
