"""Chụp 390x844 màn Cài đặt › Liên kết Zalo / WhatsApp (v3, Khanh 27/11) từ code thật, bộ màu cl, sáng + tối.

Máy chủ thật chạy trong pytest với DB tạm của bộ V3REST (môi giới bịa). Liên kết Zalo/WhatsApp gieo vào DB bằng
đúng hàm cầu dùng (db.zalo.redeem_pairing_code), nên JSON là do API thật trả về.
Hộp hỏi "Huỷ liên kết" là hộp gốc của Telegram (showConfirm), trình duyệt không có; ảnh 05 vẽ một lớp phủ giả
bắt chước hộp đó chỉ để thấy câu chữ.

Chạy: python -m pytest ui/v3-settings-bridges-2026-11-27/test_shoot.py -q -p no:cacheprovider
"""
import importlib.util
import re
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
HERE = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world_bridges", HERE.parents[1] / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
world = R.world

FAKE_CONFIRM = """(() => {
  window.Telegram.WebApp.showConfirm = function (msg) {
    const o = document.createElement('div');
    o.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,.45);display:flex;align-items:center;justify-content:center;z-index:9999';
    const dark = window.Telegram.WebApp.colorScheme === 'dark';
    o.innerHTML = '<div style="width:300px;border-radius:14px;padding:20px 20px 8px;font:15px/21px system-ui,sans-serif;' +
      (dark ? 'background:#2c2c2e;color:#fff' : 'background:#fff;color:#000') + '">' +
      '<div style="margin-bottom:16px"></div><div style="display:flex;justify-content:flex-end;gap:24px;padding:8px 0;color:#3390ec;font-weight:600">' +
      '<span>Cancel</span><span>OK</span></div><div style="font:11px/14px system-ui;opacity:.6;padding-bottom:6px">Hộp gốc của Telegram (vẽ giả để chụp)</div></div>';
    o.firstChild.firstChild.textContent = msg;
    document.body.appendChild(o);
  };
})()"""


def _seed_link(channel, ext, name):
    from db import bridge_links as bl
    from db import whatsapp as wam
    from db import zalo as zdb
    code = bl.issue_code(R.BROKER, channel)["code"]
    if channel == "zalo":
        assert zdb.redeem_pairing_code(code, ext, name)["ok"]
    else:
        assert wam.redeem_wa_pairing_code(code, ext, name)["ok"]


def _unlink_all():
    from db import bridge_links as bl
    for ch in bl.CHANNELS:
        bl.unlink(R.BROKER, ch)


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


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_bridges(world, scheme, monkeypatch):
    monkeypatch.setenv("WA_PHONE_NUMBER_ID", "1234567890123")
    _unlink_all()
    _shot(world, "/settings/bridges", ".v3-brg", "02-chua-noi", scheme)

    def get_code(page):
        page.click('[data-brg-act="get:zalo"]')
        page.wait_for_selector(".v3-brg__code", state="visible", timeout=10000)
        page.wait_for_timeout(200)
    _shot(world, "/settings/bridges", ".v3-brg", "03-dang-hien-ma", scheme, get_code)

    _seed_link("zalo", "6213540987235821", "Kevin Đỗ")
    _shot(world, "/settings/bridges", ".v3-brg", "04-da-noi-zalo", scheme)
    _shot(world, "/settings", "[data-pal]", "00-bo-mau", scheme)
    _shot(world, "/settings", '[data-go="/settings/bridges"]', "01-cai-dat", scheme,
          lambda page: (page.locator('[data-go="/settings/bridges"]').scroll_into_view_if_needed(), page.wait_for_timeout(200)))

    def ask(page):
        page.evaluate(FAKE_CONFIRM)
        page.click('[data-brg-act="off:zalo"]')
        page.wait_for_timeout(200)
    _shot(world, "/settings/bridges", ".v3-brg", "05-hoi-huy-noi", scheme, ask)

    _seed_link("whatsapp", "84905222555", "Kevin")
    _shot(world, "/settings/bridges", ".v3-brg", "06-da-noi-ca-hai", scheme)

    monkeypatch.delenv("WA_PHONE_NUMBER_ID", raising=False)
    _unlink_all()
    _shot(world, "/settings/bridges", ".v3-brg", "07-wa-chua-bat", scheme)


def test_shoot_four_states(world):
    """Đang tải, lỗi mạng, hết phiên 401 (sáng). Rỗng: máy chủ luôn trả hai kênh, ảnh 02 là trạng thái chưa liên kết."""
    out = HERE / "png"
    out.mkdir(exist_ok=True)
    for name, handler in (("08-dang-tai", lambda r: None),
                          ("09-loi-mang", lambda r: r.abort()),
                          ("10-het-phien", lambda r: r.fulfill(status=401, content_type="application/json",
                                                               body='{"error":"unauthorized"}'))):
        ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                                 body=R.FAKE_TG.replace("%SCHEME%", "light")))
        ctx.route(re.compile(r"/api/(bridges|profile)(\?|$)"), handler)
        page = ctx.new_page()
        page.goto("%s/v3/settings/bridges?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, R.BROKER),
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(out / ("%s-sang.png" % name)))
        ctx.close()
