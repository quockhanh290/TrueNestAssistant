"""RANUT 08/12 — mở thẳng một trang chi tiết (/v3/support/:id) ở màn rộng: danh sách trái phải nạp cùng lúc với chi tiết.

Staging 16:28:24 VN: /api/support/4 gọi lúc 24.706, danh sách /api/support mãi 28.414 mới gọi (cùng /api/today);
API danh sách chỉ 51 ms. Khung trái hiện khung chờ ~3,7 s.

Run: python -m pytest tests/test_wide_deeplink_08_12.py -q --timeout=120 -p no:cacheprovider
"""
import _layout  # noqa: F401  (topic dirs on sys.path)
import re
import time

import pytest

from test_wide_shell_07_12 import _open, browser, world  # noqa: F401  (fixtures: temp DB + real server + chromium)

pytestmark = pytest.mark.timeout(120)


@pytest.fixture(scope="module")
def ticket(world):  # noqa: F811
    from db import support
    return support.create_ticket(world.bid, "khac", "RANUT deeplink", notify_ops=lambda *a, **k: None)["id"]


def _api_times(page):
    times = {}
    t0 = time.monotonic()

    def on_request(req):
        m = re.search(r"/api/(support(?:/\d+)?)(?:\?|$)", req.url)
        if m and m.group(1) not in times:
            times[m.group(1)] = time.monotonic() - t0
    page.on("request", on_request)
    return times


def _open_small(browser, world, ticket, viewport, screen):
    from test_wide_shell_07_12 import FAKE_TG    # platform tdesktop, version 8.0 (requestFullscreen at start)
    ctx = browser.new_context(viewport={"width": viewport, "height": 900}, screen={"width": screen, "height": 1000})
    ctx.route("**/telegram-web-app.js", lambda r, *_: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("PE " + str(e)[:200]))
    times = _api_times(page)
    page.goto("%s/v3/support/%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, ticket, world.bid),
              wait_until="domcontentloaded")
    page.wait_for_function("() => !!document.querySelector('section.view')", timeout=10000)
    page.wait_for_timeout(1200)
    return page, times, errs


def test_wide_shell_follows_window_drag_across_744_without_reload(browser, world, ticket):  # noqa: F811
    """DESKWIN 10/12: máy tính không tự phóng toàn màn hình; khung 600px là khung hẹp (một khung), kéo rộng qua 744 thì
    danh sách trái tự hiện (không tải lại trang), kéo hẹp lại thì tắt."""
    page, times, errs = _open_small(browser, world, ticket, 600, 1280)   # màn hình rộng nhưng khung thật hẹp
    try:
        assert "support/%s" % ticket in times and "support" not in times, times
        assert page.locator("section.view").count() == 1
        page.evaluate("window.__marker = 1")
        page.set_viewport_size({"width": 1024, "height": 900})
        page.wait_for_function("() => !!document.querySelector('section.view[data-pane=\"list\"]')", timeout=10000)
        page.wait_for_timeout(500)
        list_pane = page.locator('section.view[data-pane="list"]')
        assert list_pane.is_visible() and page.locator('section.view[data-pane="detail"]').is_visible()
        assert not list_pane.locator(".tn-skb").count(), "list still shows its skeleton"
        page.set_viewport_size({"width": 600, "height": 900})
        page.wait_for_function("() => document.documentElement.getAttribute('data-shell') !== 'wide'", timeout=10000)
        assert page.evaluate("window.__marker") == 1, "page was reloaded"
        assert not errs, errs
    finally:
        page.context.close()


def test_phone_screen_does_not_build_a_hidden_list(browser, world, ticket):  # noqa: F811
    page, times, errs = _open_small(browser, world, ticket, 390, 390)
    try:
        assert "support/%s" % ticket in times and "support" not in times, times
        assert page.locator("section.view").count() == 1
        assert not errs, errs
    finally:
        page.context.close()


def test_wide_open_still_shows_list_and_detail(browser, world, ticket):  # noqa: F811
    page, errs = _open(browser, world, "/support/%s" % ticket, 1024)
    try:
        assert page.locator('section.view[data-pane="list"]').is_visible()
        assert page.locator('section.view[data-pane="detail"]').is_visible()
        assert not errs, errs
    finally:
        page.context.close()
