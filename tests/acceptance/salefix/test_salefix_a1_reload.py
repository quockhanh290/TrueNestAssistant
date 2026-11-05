"""A1 — a 502 on one static file must never leave a blank page (tunnel drops about 2% of requests)."""
from salefix_harness import *  # noqa: F401,F403
from salefix_harness import app, phone, rw, stage  # noqa: F401

FILE = "/static/v2/pages-schedule.js"


def failing(times, seen):
    """Hook that answers 502 to the first `times` requests of FILE and counts every request of it."""
    def hook(route):
        if FILE in route.request.url:
            seen.append(route.request.url)
            if len(seen) <= times[0]:
                route.fulfill(status=502, body="Bad gateway", content_type="text/html")
                return True
        return False
    return hook


def test_two_502_then_ok_opens_the_page(app, rw, phone):
    s = stage(app, rw)
    seen = []
    p = phone(hook=failing([2], seen))
    p.go("/v2/schedule/" + s.rid, "[data-schedule-page]")
    assert len(seen) == 3, f"{FILE} was asked {len(seen)} times; two failures then one success means 3"
    assert p.count("[data-load-error]") == 0 or not p.visible("[data-load-error]")


def test_three_502_show_the_error_screen_then_retry_works(app, rw, phone):
    s = stage(app, rw)
    seen, times = [], [3]
    p = phone(hook=failing(times, seen))
    p.page.goto(p.base + "/v2/schedule/" + s.rid, wait_until="domcontentloaded")
    p.wait("[data-load-error]", timeout=8000)
    assert len(seen) == 3, f"expected 1 request + 2 retries, saw {len(seen)}"
    words = p.page.inner_text("[data-load-error]").strip()
    assert len(words) >= 10, f"the error screen must say something, got {words!r}"
    assert p.visible("[data-load-retry]"), "the error screen needs a Retry button"
    times[0] = 0                                     # the tunnel is back
    p.tap("[data-load-retry]")
    p.wait("[data-schedule-page]", timeout=8000)


def test_body_is_never_blank_while_failing(app, rw, phone):
    s = stage(app, rw)
    seen = []
    p = phone(hook=failing([99], seen))
    p.page.goto(p.base + "/v2/schedule/" + s.rid, wait_until="domcontentloaded")
    p.wait("[data-load-error]", timeout=8000)
    text = p.page.inner_text("body").strip()
    assert text, "the page body is blank"
    assert len(seen) == 3, "no more than two retries before showing the error screen"
