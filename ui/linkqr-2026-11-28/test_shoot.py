"""LINKQR (Khanh 28/11): chụp 390x844 /settings/bridges từ code thật, bộ màu cl, sáng + tối.

Máy chủ thật chạy trong pytest với DB tạm của bộ V3REST (môi giới bịa), số TrueNest đặt bằng biến môi trường
như trên VPS (BRIDGE_WA_CONTACT, BRIDGE_ZALO_CONTACT). "Máy tính" = Telegram giả báo platform 'tdesktop'.
Ảnh PNG ghi vào ui/linkqr-2026-11-28/png/ (ngoài git).

Chạy: python -m pytest ui/linkqr-2026-11-28/test_shoot.py -q -p no:cacheprovider
"""
import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
HERE = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world_linkqr", HERE.parents[1] / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
world = R.world


def _seed_zalo_link():
    from db import bridge_links as bl
    from db import zalo as zdb
    assert zdb.redeem_pairing_code(bl.issue_code(R.BROKER, "zalo")["code"], "6213540987235821", "Kevin Đỗ")["ok"]


def _unlink_all():
    from db import bridge_links as bl
    for ch in bl.CHANNELS:
        bl.unlink(R.BROKER, ch)


def _shot(world, name, scheme, before=None):
    out = HERE / "png"
    out.mkdir(exist_ok=True)
    page, ctx = R.open_page(world, "/settings/bridges", ".v3-brg", scheme=scheme)
    try:
        if before:
            before(page)
        page.screenshot(path=str(out / ("%s-%s.png" % (name, "sang" if scheme == "light" else "toi"))))
    finally:
        ctx.close()


def _get(channel, scroll_to=".v3-brg__code"):
    def run(page):
        page.click('[data-brg-act="get:%s"]' % channel)
        page.wait_for_selector('[data-brg-open="%s"]' % channel, state="visible", timeout=10000)
        page.locator(scroll_to).first.scroll_into_view_if_needed()
        page.evaluate("window.scrollBy(0, 40)")
        page.wait_for_timeout(250)
    return run


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_linkqr(world, scheme, monkeypatch):
    monkeypatch.setenv("WA_PHONE_NUMBER_ID", "1234567890123")
    monkeypatch.setenv("BRIDGE_WA_CONTACT", "+84703584425")
    monkeypatch.setenv("BRIDGE_ZALO_CONTACT", "0703584425")
    _unlink_all()
    _shot(world, "01-chua-lien-ket", scheme)
    _shot(world, "02-ma-zalo-dien-thoai", scheme, _get("zalo"))
    _shot(world, "03-ma-whatsapp-dien-thoai", scheme, _get("whatsapp", '[data-brg-open="whatsapp"]'))
    monkeypatch.setattr(R, "FAKE_TG", R.FAKE_TG.replace("platform:'android'", "platform:'tdesktop'"))
    _shot(world, "04-ma-whatsapp-may-tinh-qr", scheme, _get("whatsapp", '[data-brg-open="whatsapp"]'))
    _shot(world, "05-ma-zalo-may-tinh-qr", scheme, _get("zalo"))
    monkeypatch.setattr(R, "FAKE_TG", R.FAKE_TG.replace("platform:'tdesktop'", "platform:'android'"))
    _seed_zalo_link()
    _shot(world, "06-zalo-da-lien-ket", scheme)
    monkeypatch.delenv("WA_PHONE_NUMBER_ID", raising=False)
    _unlink_all()
    _shot(world, "07-whatsapp-chua-bat", scheme)
