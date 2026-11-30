"""Chụp 390x844 CONTACTSET L5-A (30/11/2026): ô Zalo nhận số hoặc link zalo.me + tải ảnh mã QR, và trang /s/ có khung QR, từ code thật.

Bộ màu cl, sáng (-sang) và tối (-toi). Máy chủ thật trong pytest, DB tạm của bộ V3REST (môi giới bịa, số bịa).
Ảnh QR trong bản chụp là ảnh vẽ giả (PIL), không phải mã Zalo thật.
Chạy: python -m pytest ui/mock-contactset-qr-2026-11-30/test_shoot.py -q -p no:cacheprovider
Ảnh vào ui/mock-contactset-qr-2026-11-30/png/.
"""
import importlib.util
import json
import random
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
HERE = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world_contactset_qr", HERE.parents[1] / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
world = R.world
OUT = HERE / "png"
SUFFIX = {"light": "sang", "dark": "toi"}
LINK = "https://zalo.me/g/abc123"


def _png(page, name, scheme):
    OUT.mkdir(exist_ok=True)
    page.screenshot(path=str(OUT / ("%s-%s.png" % (name, SUFFIX[scheme]))))


def _fake_qr(path):
    """Ảnh giả giống mã QR: lưới 29x29 ô ngẫu nhiên cố định + ba ô định vị."""
    from PIL import Image, ImageDraw
    n, cell = 29, 8
    rnd = random.Random(30)
    img = Image.new("RGB", (n * cell, n * cell), "white")
    d = ImageDraw.Draw(img)
    for r in range(n):
        for c in range(n):
            if rnd.random() < 0.5:
                d.rectangle([c * cell, r * cell, (c + 1) * cell - 1, (r + 1) * cell - 1], fill="black")
    for (r, c) in ((0, 0), (0, n - 7), (n - 7, 0)):
        d.rectangle([c * cell, r * cell, (c + 7) * cell - 1, (r + 7) * cell - 1], fill="white")
        d.rectangle([c * cell, r * cell, (c + 7) * cell - 1, (r + 7) * cell - 1], outline="black", width=cell)
        d.rectangle([(c + 2) * cell, (r + 2) * cell, (c + 5) * cell - 1, (r + 5) * cell - 1], fill="black")
    img.save(path, "PNG")


def _reset(qr=False):
    import db
    from db import broker_contacts as bc
    db.update_broker(R.BROKER, username="kevin_do", zalo="0901234567", phone="0901234567")
    from contextlib import closing
    from db.core import connect
    with closing(connect()) as conn:
        conn.execute("UPDATE brokers SET contact_channels = ? WHERE user_id = ?", (json.dumps(
            {"telegram": {"value": "kevin_do", "show": True}, "zalo": {"show": True, "link": LINK},
             "whatsapp": {"value": "84905123456", "show": True}}), R.BROKER))
        conn.commit()
    if qr:
        p = HERE / "_fake_qr.png"
        _fake_qr(p)
        bc.set_zalo_qr(R.BROKER, p.read_bytes(), "image/png")
        p.unlink()
    else:
        bc.clear_zalo_qr(R.BROKER)


def _zalo_in_view(page):
    page.locator('[data-ct="zalo"]').scroll_into_view_if_needed()
    page.evaluate("document.querySelector('[data-ct=\"zalo\"]').scrollIntoView({block:'start'})")
    page.wait_for_timeout(250)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_settings_qr(world, scheme):
    OUT.mkdir(exist_ok=True)
    _reset(qr=False)
    page, ctx = R.open_page(world, "/settings/contacts", "[data-ct]", scheme=scheme)
    try:
        _zalo_in_view(page)
        _png(page, "01-man-lien-lac-chua-co-qr", scheme)            # ô Zalo đang giữ link zalo.me, chưa có ảnh QR
        qr = HERE / "_fake_qr.png"
        _fake_qr(qr)
        page.set_input_files("[data-ct-qr-file]", str(qr))           # tải thật qua giao diện
        page.wait_for_selector(".v3-ct__qrimg", timeout=8000)
        qr.unlink()
        page.wait_for_timeout(300)
        _zalo_in_view(page)
        _png(page, "02-man-lien-lac-co-qr", scheme)
        assert page.locator("[data-ct-qr-del]").count() == 1
    finally:
        ctx.close()


@pytest.mark.parametrize("scheme", ["light"])
def test_shoot_settings_qr_errors(world, scheme):
    """Link lạ bị chặn ở màn; ảnh sai loại / quá 2 MB báo ngay dưới ô QR."""
    _reset(qr=False)
    page, ctx = R.open_page(world, "/settings/contacts", "[data-ct]", scheme=scheme)
    try:
        page.fill("#ct-zalo", "https://evil.com/x")
        page.locator(".actionbar__btn:visible", has_text="Lưu thông tin liên lạc").click()
        page.wait_for_timeout(500)
        assert "zalo.me" in page.inner_text('[data-ct="zalo"] [data-ct-err]')
        bad = HERE / "_bad.gif"
        bad.write_bytes(b"GIF89a")
        page.set_input_files("[data-ct-qr-file]", str(bad))
        page.wait_for_timeout(300)
        bad.unlink()
        assert "PNG, JPG hoặc WEBP" in page.inner_text("[data-ct-qr-err]")
        _zalo_in_view(page)
        _png(page, "03-man-lien-lac-loi-link-va-anh", scheme)
    finally:
        ctx.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_share_qr(world, scheme):
    import db
    ids = world.ids
    token = db.create_share_page(R.BROKER, [ids["l1"], ids["l2"], ids["l3"]], title="2PN Sơn Trà cho chị Lan", client_id=ids["c1"])
    _reset(qr=True)
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, color_scheme=scheme)
    try:
        page = ctx.new_page()
        page.goto("%s/s/%s" % (world.base, token), wait_until="domcontentloaded")
        page.wait_for_selector("[data-broker-card]", state="visible", timeout=15000)
        page.wait_for_timeout(500)
        _png(page, "04-trang-chia-se-co-qr", scheme)
        page.locator("[data-zalo-qr]").first.click()
        page.wait_for_selector("[data-zqr]:not([hidden])", timeout=3000)
        page.wait_for_timeout(500)
        assert "Quét mã để nhắn Zalo" in page.inner_text("[data-zqr]:not([hidden])")
        _png(page, "05-trang-chia-se-khung-qr", scheme)
        page.keyboard.press("Escape")
        assert page.locator("[data-zqr]:not([hidden])").count() == 0
    finally:
        ctx.close()
