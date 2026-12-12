"""READYFIX 12/12 (N7, rà nút môi giới A2, A3): báo cáo trang cá nhân trong mini app môi giới v3.

- A2: «Chép link trang» chép lỗi thì phải báo lỗi bằng toast, không chỉ rung.
- A3: lý do «Đang ẩn khỏi trang» ở màn Chưa ai xem phải có icon như mọi lý do khác.
Khuôn: tests/test_listingreport_l5.py (server.py thật, Chromium 390x844, API giả qua page.route).
"""
import _layout  # noqa: F401
import re

from test_listingreport_l5 import Api, done, listings, open_page, rep, body_text  # noqa: F401
from test_v3_qa1 import world  # noqa: F401


def test_copy_link_failure_shows_toast(world):
    empty = rep(tiles={"page_opens": 0, "visitors": 0, "listing_views": 0, "contacts": 0, "viewings": 0, "deals": 0}, tips=[], sources=[], top_listings=[],
                by_channel=[], actions={}, daily=[], contact_clients=0)
    page = open_page(world, "/settings/kho/report", Api(report=(200, empty)), wait=".lr-emptycard")
    try:
        page.evaluate("window.TrueNestPlatform.copyText = function () { return Promise.resolve(false); }")
        page.click('[data-act="copy"]')
        page.wait_for_function("document.body.innerText.indexOf('Không chép được') >= 0", timeout=3000)
        t = body_text(page)
        assert "Không chép được, mở trang rồi chép tay link giúp em nhé." in t and "Đã chép link trang." not in t
    finally:
        done(page)


def test_copy_link_failure_toast_english(world):
    empty = rep(tiles={"page_opens": 0, "visitors": 0, "listing_views": 0, "contacts": 0, "viewings": 0, "deals": 0}, tips=[], sources=[], top_listings=[],
                by_channel=[], actions={}, daily=[], contact_clients=0)
    page = open_page(world, "/settings/kho/report", Api(report=(200, empty)), wait=".lr-emptycard", lang="en")
    try:
        page.evaluate("window.TrueNestPlatform.copyText = function () { return Promise.resolve(false); }")
        page.click('[data-act="copy"]')
        page.wait_for_function("document.body.innerText.indexOf('Could not copy') >= 0", timeout=3000)
        assert "Could not copy. Open the page and copy the link by hand." in body_text(page)
    finally:
        done(page)


def test_hidden_reason_has_icon(world):
    base = listings("cold")["rows"][0]
    rows = [dict(base, title="Hidden Home", reason={"kind": "hidden"})]
    api = Api(listings=lambda url: (200, listings("cold", rows=rows)) if "sort=cold" in url else (200, listings("views")))
    page = open_page(world, "/settings/kho/report/listings", api, wait=".lr-cl")
    try:
        page.click('[data-sort="cold"]')
        page.wait_for_selector(".lr-cold")
        why = page.locator('.lr-cold .why[data-why="hidden"]')
        assert "Đang ẩn khỏi trang" in re.sub(r"\s+", " ", why.inner_text())
        assert why.locator("svg").count() == 1
    finally:
        done(page)
