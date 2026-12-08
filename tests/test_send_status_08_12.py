"""RANUT 08/12 — «Gửi cho khách» không được im lặng.

Khanh thử 08/12: nút quay 25–30 s không có chữ nào rồi mới hiện hộp Share (staging: POST /api/share/prepare
18781 ms, phần lớn là bắt tay mạng tới Telegram). Ngoài sửa mạng (giữ kết nối, tests/test_tg_keepalive_08_12.py),
màn Xem lại phải nói đang làm gì trong lúc chờ, và xoá câu đó khi xong hoặc lỗi.

Run: python -m pytest tests/test_send_status_08_12.py -q --timeout=120 -p no:cacheprovider
"""
import _layout  # noqa: F401  (topic dirs on sys.path)
import re

import pytest

from test_wide_shell_07_12 import _open, browser, world  # noqa: F401  (fixtures: temp DB + real server + chromium)
from test_select_send_wide_08_12 import sendable  # noqa: F401

pytestmark = pytest.mark.timeout(120)
PREPARING = "Đang chuẩn bị tin để gửi…"


def _held(page):
    """Hold every share-creating request until released; returns the list of held routes."""
    held = []
    page.route(re.compile(r".*/api/share(/prepare)?(\?.*)?$"), lambda route, req: held.append(route) if req.method == "POST" else route.continue_())
    return held


@pytest.mark.parametrize("width", [390, 1024])
def test_waiting_send_says_it_is_preparing_then_clears(browser, world, sendable, width):  # noqa: F811
    page, errs = _open(browser, world, "/send/review", width, query="&ids=" + ",".join(sendable))
    try:
        page.wait_for_selector("textarea[data-message]")
        held = _held(page)
        page.get_by_role("button", name=re.compile(r"^Gửi cho")).first.click()
        page.wait_for_function("() => document.querySelector('[data-result]') && "
                               "document.querySelector('[data-result]').textContent.length > 0", timeout=5000)
        assert page.locator("[data-result]").inner_text() == PREPARING
        assert held, "the send request should be waiting"
        for route in held:
            route.continue_()
        page.wait_for_function("t => document.querySelector('[data-result]').textContent !== t", arg=PREPARING, timeout=15000)
        assert PREPARING not in page.locator("[data-result]").inner_text()
        assert not errs, errs
    finally:
        page.context.close()


def test_failed_send_clears_the_preparing_line(browser, world, sendable):  # noqa: F811
    page, errs = _open(browser, world, "/send/review", 390, query="&ids=" + ",".join(sendable))
    try:
        page.wait_for_selector("textarea[data-message]")
        page.route(re.compile(r".*/api/share(/prepare)?(\?.*)?$"),
                   lambda route, req: route.fulfill(status=500, content_type="application/json", body='{"error":"x"}')
                   if req.method == "POST" else route.continue_())
        page.get_by_role("button", name=re.compile(r"^Gửi cho")).first.click()
        page.wait_for_timeout(1500)
        assert PREPARING not in page.locator("[data-result]").inner_text()
    finally:
        page.context.close()
