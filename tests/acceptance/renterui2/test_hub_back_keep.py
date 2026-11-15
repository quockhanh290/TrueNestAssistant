"""Hub /v2/me: Back from a sub page repaints only when the data changed (15/11/2026, Khanh 'Sua ngay').

Truoc: moi lan Back hub goi lai /api/renter/me roi thay ca innerHTML -> dong dau la phan tu moi, anh the can bi tao lai.
Sau: cung du lieu thi giu nguyen DOM; du lieu doi thi ve lai. Chay JS that trong Chromium voi may chu that."""
import json

from rui2_harness import ME_STATE, go
from rui2_harness import app, phone, rw  # noqa: F401  (fixtures)
from rui2_harness import booked

ROW = "[data-me-nav] [data-me-row]"


def _mark(p):
    p.page.evaluate("document.querySelector('[data-me-page] [data-me-row]').__same = 'mark'")


def _marked(p):
    return p.page.evaluate("(document.querySelector('[data-me-page] [data-me-row]') || {}).__same === 'mark'")


def _open_and_back(p, expect_me_calls=1):
    p.page.evaluate("document.querySelector('[data-me-nav] [data-go]').click()")
    p.page.wait_for_function("document.querySelector('[data-me-page]') && document.querySelector('[data-me-page]').offsetParent === null")
    with p.page.expect_response(lambda r: "/api/renter/me" in r.url and r.request.method == "GET"):
        p.page.go_back()
    p.page.wait_for_timeout(400)


def test_back_with_same_data_keeps_the_same_dom_nodes(app, rw, phone):
    booked(app, rw)
    p = phone()
    go(p, "/v2/me", ME_STATE.format("ready"))
    _mark(p)
    _open_and_back(p)
    assert p.page.evaluate("!!document.querySelector('[data-me-page]').offsetParent")
    assert _marked(p), "same data: the first hub row is still the same element after Back"
    p.page.evaluate("document.querySelector('[data-me-nav] [data-go]').click()")      # listeners still work after the skip
    p.page.wait_for_function("document.querySelector('[data-me-page]').offsetParent === null")


def test_back_with_changed_data_repaints(app, rw, phone):
    booked(app, rw)
    p = phone()
    go(p, "/v2/me", ME_STATE.format("ready"))
    first = p.page.inner_text("[data-me-nav] [data-me-row] small")

    def change(route):
        resp = route.fetch()
        body = resp.json()
        body["rows"][0]["sub"] = "DA DOI " + str(body["rows"][0].get("sub"))
        route.fulfill(response=resp, body=json.dumps(body))
    p.page.route("**/api/renter/me*", change)
    _mark(p)
    _open_and_back(p)
    assert "DA DOI" in p.page.inner_text("[data-me-nav] [data-me-row] small") and first not in ("DA DOI",)
    assert not _marked(p), "changed data: the page repaints"
    p.page.evaluate("document.querySelector('[data-me-nav] [data-go]').click()")      # new listeners work
    p.page.wait_for_function("document.querySelector('[data-me-page]').offsetParent === null")


def test_after_a_loading_state_the_same_ready_data_still_repaints(app, rw, phone):
    """Picking another request paints 'loading' then the (same) data: the skip must not leave the skeleton on screen."""
    booked(app, rw)
    p = phone()

    def two_requests(route):
        resp = route.fetch(url=route.request.url.split("?")[0])      # the picked id is unknown to the server: answer the first request
        body = resp.json()
        body["requests"] = [{"id": body["request"]["id"], "summary": "A"}, {"id": "rr:other000000", "summary": "B"}]
        route.fulfill(response=resp, body=json.dumps(body))
    p.page.route("**/api/renter/me*", two_requests)
    go(p, "/v2/me", ME_STATE.format("ready"))
    p.page.evaluate("document.querySelector('[data-request-picker]').click()")
    p.page.evaluate("document.querySelector('[data-request-option=\"rr:other000000\"]').click()")
    p.page.wait_for_timeout(800)
    assert p.page.evaluate("!!document.querySelector('[data-me-nav] [data-go]') && !document.querySelector('[data-skeleton]')")
