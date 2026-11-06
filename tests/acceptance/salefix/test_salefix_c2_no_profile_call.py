"""C2 — renter pages must not call /api/profile (a broker-only call that answers 401 for a renter).

Spec: .coord/clientbot/salefix-spec.md C2. Measured on main: opening /v2/schedule as a renter requests
GET /api/profile 401 (webapp.log, and again in this test's own server log). One phone per test.
"""
import pytest

from salefix_harness import *  # noqa: F401,F403
from salefix_harness import app, booked, phone, rw  # noqa: F401

PAGES = [("/v2/offers/", "[data-offers-page]"), ("/v2/schedule/", "[data-schedule-page]"),
         ("/v2/contacts/", "[data-contacts-page]"), ("/v2/request/", None), ("/v2/debrief/", None)]


@pytest.mark.parametrize("path,selector", PAGES)
def test_renter_page_never_asks_for_a_broker_profile(app, rw, phone, path, selector):
    s = booked(app, rw)
    asked = []

    def hook(route):
        if "/api/profile" in route.request.url:
            asked.append(route.request.url)
        return False
    p = phone(hook=hook)
    p.page.goto(p.base + path + s.rid, wait_until="domcontentloaded")
    if selector:
        p.wait(selector)
    p.page.wait_for_timeout(1500)
    assert asked == [], f"{path}: the page asked {asked}"
