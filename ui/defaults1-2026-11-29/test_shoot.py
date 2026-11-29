"""Chụp 390x844 màn Mặc định khi đăng căn (v3 /settings/defaults, DEFAULTS1 29/11) từ code thật, bộ màu cl, sáng + tối.

Máy chủ thật chạy trong pytest với DB tạm của bộ V3REST (môi giới bịa); GET/PUT /api/listing-defaults là API thật.

Chạy: python -m pytest ui/defaults1-2026-11-29/test_shoot.py -q -p no:cacheprovider
"""
import importlib.util
import re
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
HERE = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world_defaults1", HERE.parents[1] / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
world = R.world

READY = "[data-df]"
SAVE_BTN = "button:has-text('Lưu mặc định')"


def _shot(world, path, ready, name, scheme, before=None):
    out = HERE / "png"
    out.mkdir(exist_ok=True)
    page, ctx = R.open_page(world, path, ready, scheme=scheme)
    try:
        if before:
            before(page)
        page.screenshot(path=str(out / ("%s-%s.png" % (name, "sang" if scheme == "light" else "toi"))))
    finally:
        ctx.close()


def _pick(page, field, value):
    page.click('[data-df="%s"][data-dv="%s"]' % (field, value))
    page.wait_for_timeout(120)


def _choose(page):
    _pick(page, "deposit_months", "2")
    _pick(page, "min_lease_months", "6")
    _pick(page, "pet_policy", "not_allowed")
    _pick(page, "available_from", "now")


def _scroll_to(selector):
    def go(page):
        page.locator(selector).first.evaluate("e => window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - 70)")
        page.wait_for_timeout(250)
    return go


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_defaults(world, scheme):
    from db import listing_defaults as LD
    for field in LD.FIELDS:   # the light run saves defaults; start every run from "nothing set"
        LD.clear_default(R.BROKER, field)
    _shot(world, "/settings", '[data-go="/settings/defaults"]', "01-cai-dat", scheme,
          lambda page: (page.locator('[data-go="/settings/defaults"]').scroll_into_view_if_needed(), page.wait_for_timeout(200)))
    _shot(world, "/settings/defaults", READY, "02-khung-dau-chua-dat", scheme)
    _shot(world, "/settings/defaults", READY, "03-da-chon-chua-luu", scheme, _choose)

    def lower(page):
        _choose(page)
        _scroll_to('[data-df="pet_policy"]')(page)
    _shot(world, "/settings/defaults", READY, "04-cuon-thu-cung-ngay-trong", scheme, lower)

    def save(page):
        _choose(page)
        page.click(SAVE_BTN)
        page.wait_for_selector(".is-ok", timeout=8000)
        page.wait_for_timeout(250)
    _shot(world, "/settings/defaults", READY, "05-da-luu", scheme, save)


def test_shoot_states(world):
    """Đang tải, lỗi mạng, hết phiên 401 (sáng). Rỗng không áp dụng: máy chủ luôn trả đủ 4 trường."""
    out = HERE / "png"
    out.mkdir(exist_ok=True)
    for name, handler in (("06-dang-tai", lambda r: None),
                          ("07-loi-mang", lambda r: r.abort()),
                          ("08-het-phien", lambda r: r.fulfill(status=401, content_type="application/json",
                                                               body='{"error":"unauthorized"}'))):
        ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                                 body=R.FAKE_TG.replace("%SCHEME%", "light")))
        ctx.route(re.compile(r"/api/listing-defaults(\?|$)"), handler)
        page = ctx.new_page()
        page.goto("%s/v3/settings/defaults?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, R.BROKER),
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(out / ("%s-sang.png" % name)))
        ctx.close()
