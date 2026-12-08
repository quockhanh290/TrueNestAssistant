"""RANUT 08/12 — Quản lý căn, chế độ «Chọn để gửi» ở màn rộng (Telegram máy tính / iPad).

Khanh 08/12: chọn 3 căn rồi gửi, trang chia sẻ chỉ có 1 căn (staging: hai trang 13:05 và 13:06 giờ VN, đều 1 căn =
căn đầu danh sách). Cơ chế đã tái hiện: màn rộng tự mở chi tiết căn đầu bên phải; nút đáy là của trang trên cùng
(chi tiết) và thanh nút của khung danh sách bị CSS ẩn, nên «Tiếp (n)» không bao giờ hiện, chỉ còn «Gửi khách» của
căn đang mở -> gửi 1 căn. Thêm: chạm căn không gửi được thì im lặng.

Run: python -m pytest tests/test_select_send_wide_08_12.py -q --timeout=120 -p no:cacheprovider
"""
import _layout  # noqa: F401  (topic dirs on sys.path)
import re

import pytest

from test_wide_shell_07_12 import _open, browser, world  # noqa: F401  (fixtures: temp DB + real server + chromium)

pytestmark = pytest.mark.timeout(120)


@pytest.fixture(scope="module")
def sendable(world):  # noqa: F811
    """Two listings the send rule accepts (matching.is_sendable: sendable status + price + at least one photo)."""
    import db
    ids = [db.create_listing(world.bid, raw_text="RANUT %d" % i, status="submitted", photo_file_ids=["photo"],
                             parsed={"building_name": "Can RANUT %d" % i, "price_vnd": 10_000_000 + i, "district": "Sơn Trà"})
           for i in range(2)]
    yield ids
    for lid in ids:
        db.set_listing_status(lid, "deleted")


def _enter_select(page):
    page.click("[data-select-start]")
    page.wait_for_selector(".v3-selhead")
    page.wait_for_timeout(300)
    assert page.locator("[data-pick]").count(), page.locator("#listings-list").inner_text()[:300]


def _enabled_rows(page):
    return page.locator('[data-pick]:not([aria-disabled="true"])')


def _next_button(page):
    return page.locator("button", has_text=re.compile(r"^Tiếp \(\d+\)$"))


@pytest.mark.parametrize("width", [1024, 1280])
def test_wide_select_mode_closes_auto_detail_and_shows_next_button(browser, world, sendable, width):  # noqa: F811
    page, errs = _open(browser, world, "/listings", width)
    page.wait_for_function("location.pathname.indexOf('/v3/listings/') === 0")      # detail of the first row auto-opened
    _enter_select(page)
    assert page.evaluate("location.pathname") == "/v3/listings"
    assert page.locator('section.view[data-pane="detail"]:not([hidden])').count() == 0
    rows = _enabled_rows(page)
    assert rows.count() >= 2, "fixture must have at least two sendable listings"
    ids = [rows.nth(i).get_attribute("data-pick") for i in range(2)]
    rows.nth(0).click(); rows.nth(1).click()
    assert page.locator("[data-select-count]").inner_text() == "2"
    btn = _next_button(page)
    assert btn.is_visible(), "«Tiếp (n)» must be visible in the list pane"
    assert not page.locator("button:visible", has_text="Gửi khách").count()
    btn.click()
    page.wait_for_function("location.pathname === '/v3/send/clients'")
    sent = page.evaluate("new URLSearchParams(location.search).get('ids')").split(",")
    assert sent == ids
    assert not errs, errs
    page.context.close()


def test_phone_select_mode_unchanged(browser, world, sendable):  # noqa: F811
    page, errs = _open(browser, world, "/listings", 390)
    _enter_select(page)
    rows = _enabled_rows(page)
    rows.nth(0).click(); rows.nth(1).click()
    assert _next_button(page).is_visible()
    assert page.evaluate("location.pathname") == "/v3/listings"
    assert not errs, errs
    page.context.close()


def test_tapping_an_unsendable_listing_says_why(browser, world, sendable):  # noqa: F811
    # world's own three listings have no photo, so the send rule refuses them: they render as disabled pick rows
    page, errs = _open(browser, world, "/listings", 390)
    _enter_select(page)
    bad = page.locator('[data-pick][aria-disabled="true"]')
    assert bad.count() >= 1
    bad.first.click(force=True)   # aria-disabled does not stop a real tap
    page.wait_for_function("document.body.innerText.indexOf('chưa gửi được') >= 0")
    assert page.locator("[data-select-count]").inner_text() == "0"
    page.context.close()
