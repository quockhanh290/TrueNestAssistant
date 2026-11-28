"""Chụp 390x844 màn Trợ giúp gom lệnh bot (v3 /help, HELPPAGE 28/11) từ code thật, bộ màu cl, sáng + tối.

Máy chủ thật chạy trong pytest với DB tạm của bộ V3REST (môi giới bịa); danh sách lệnh do GET /api/help thật trả,
tức cùng bảng account/help_commands.py với menu lệnh của bot.

Chạy: python -m pytest ui/v3-help-2026-11-28/test_shoot.py -q -p no:cacheprovider
"""
import importlib.util
import re
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
HERE = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world_help", HERE.parents[1] / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
world = R.world


def _scroll_to(selector):
    def go(page):
        page.locator(selector).first.evaluate("e => window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - 70)")
        page.wait_for_timeout(250)
    return go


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


def _sec(title):
    return '.tn-sec:has-text("%s")' % title


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_help(world, scheme):
    _shot(world, "/settings", '[data-go="/help"]', "01-cai-dat", scheme,
          lambda page: (page.locator('[data-go="/help"]').scroll_into_view_if_needed(), page.wait_for_timeout(200)))
    _shot(world, "/help", "[data-copy]", "02-tro-giup-khung-dau", scheme)
    _shot(world, "/help", "[data-copy]", "03-dang-can-khach", scheme, _scroll_to(_sec("Đăng căn")))
    _shot(world, "/help", "[data-copy]", "04-lien-ket", scheme, _scroll_to(_sec("Liên kết Zalo / WhatsApp")))
    _shot(world, "/help", "[data-copy]", "05-go-trong-zalo-wa", scheme, _scroll_to(_sec("Gõ trong Zalo / WhatsApp")))

    def tap(page):
        _scroll_to(_sec("Khách và lịch xem"))(page)
        page.click('[data-copy="/clients"]')
        page.wait_for_timeout(300)
    _shot(world, "/help", "[data-copy]", "06-cham-de-chep", scheme, tap)


def test_shoot_states(world):
    """Khối lệnh: đang tải, lỗi mạng, hết phiên 401 (sáng). Rỗng: máy chủ luôn trả bảng lệnh; có test riêng."""
    out = HERE / "png"
    out.mkdir(exist_ok=True)
    for name, handler in (("07-dang-tai", lambda r: None),
                          ("08-loi-mang", lambda r: r.abort()),
                          ("09-het-phien", lambda r: r.fulfill(status=401, content_type="application/json",
                                                               body='{"error":"unauthorized"}'))):
        ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                                 body=R.FAKE_TG.replace("%SCHEME%", "light")))
        ctx.route(re.compile(r"/api/help(\?|$)"), handler)
        page = ctx.new_page()
        page.goto("%s/v3/help?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, R.BROKER),
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.locator("[data-cmds]").evaluate("e => window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - 200)")
        page.wait_for_timeout(200)
        page.screenshot(path=str(out / ("%s-sang.png" % name)))
        ctx.close()
