import pathlib
import sys

sys.path.insert(0, "tests/acceptance/salefix")
from salefix_harness import *  # noqa
from salefix_harness import L, RENTER_TG, app, phone, rw  # noqa

OUT = pathlib.Path(__file__).resolve().parent.parent / ".coord" / "renterclose-2026-11-29"
STUB = "(function(){var W=window.Telegram.WebApp; W.showConfirm=function(m,cb){window.__confirmMsg=m; window.__cb=cb;};})()"


def _open(phone, rid, scheme):
    p = phone()
    p.page.set_viewport_size({"width": 390, "height": 844})
    p.page.emulate_media(color_scheme=scheme)
    p.go("/v3/request/" + rid, "[data-request-close]")
    return p


def test_shots(app, rw, phone):
    OUT.mkdir(parents=True, exist_ok=True)
    rid = rw.request(lang="en", bridge=False)
    for scheme in ("light", "dark"):
        p = _open(phone, rid, scheme)
        p.page.screenshot(path=str(OUT / ("1-form-%s.png" % scheme)))
        p.page.locator("[data-request-close]").scroll_into_view_if_needed()
        p.page.screenshot(path=str(OUT / ("2-close-button-%s.png" % scheme)))
    p = _open(phone, rid, "light")
    p.page.evaluate(STUB)
    p.page.locator("[data-request-close]").scroll_into_view_if_needed()
    p.page.locator("[data-request-close]").click()
    p.page.wait_for_timeout(500)
    (OUT / "3-confirm-text.txt").write_text(str(p.page.evaluate("window.__confirmMsg")), encoding="utf-8")
    p.page.screenshot(path=str(OUT / "3-confirm-asked.png"))
    p.page.route("**/api/renter/request/*/close", lambda r: r.fulfill(status=500, body="{}"))
    p.page.evaluate("window.__cb(true)")
    p.page.wait_for_timeout(800)
    p.page.screenshot(path=str(OUT / "4-error.png"))
    p.page.unroute("**/api/renter/request/*/close")
    p.page.locator("[data-request-close]").click()
    p.page.wait_for_timeout(300)
    p.page.evaluate("window.__cb(true)")
    p.page.wait_for_selector("[data-request-state='edit_closed']", timeout=8000)
    p.page.screenshot(path=str(OUT / "5-closed.png"))
