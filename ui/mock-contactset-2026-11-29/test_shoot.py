"""Chụp 390x844 CONTACTSET (29/11/2026): Cài đặt › Thông tin liên lạc + hàng nút liên hệ trên trang chia sẻ /s/, từ code thật.

Bộ màu cl, sáng (-sang) và tối (-toi). Máy chủ thật trong pytest, DB tạm của bộ V3REST (môi giới bịa, số bịa).
Chạy: python -m pytest ui/mock-contactset-2026-11-29/test_shoot.py -q -p no:cacheprovider
Ảnh vào ui/mock-contactset-2026-11-29/png/ (tên đánh số theo README.md).
"""
import importlib.util
import re
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
HERE = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world_contactset", HERE.parents[1] / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
world = R.world
OUT = HERE / "png"
SUFFIX = {"light": "sang", "dark": "toi"}


def _png(page, name, scheme):
    OUT.mkdir(exist_ok=True)
    page.screenshot(path=str(OUT / ("%s-%s.png" % (name, SUFFIX[scheme]))))


def _reset(username="kevin_do", zalo="0901234567", channels=None):
    """Môi giới bịa ở trạng thái xác định: username Telegram, số Zalo, và cột contact_channels (None = chưa từng lưu)."""
    import json
    import db
    db.update_broker(R.BROKER, username=username, zalo=zalo, phone="0901234567")
    with db.connect() as conn:
        conn.execute("UPDATE brokers SET contact_channels = ? WHERE user_id = ?",
                     (json.dumps(channels) if channels is not None else None, R.BROKER))
        conn.commit()
    if username:
        pass


def _settings(world, scheme, name, before=None, path="/settings/contacts", ready="[data-ct]"):
    page, ctx = R.open_page(world, path, ready, scheme=scheme)
    try:
        if before:
            before(page)
        _png(page, name, scheme)
    finally:
        ctx.close()


def _press(page, text):
    btn = page.locator(".actionbar__btn:visible", has_text=text)
    assert btn.count() == 1, "không có đúng một nút đáy %s" % text
    btn.click()
    page.wait_for_timeout(700)


def _share_token(world):
    import db
    ids = world.ids
    return db.create_share_page(R.BROKER, [ids["l1"], ids["l2"], ids["l3"]], title="2PN Sơn Trà cho chị Lan", client_id=ids["c1"])


def _share(world, token, scheme, name, scroll=False):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, color_scheme=scheme)
    try:
        page = ctx.new_page()
        page.goto("%s/s/%s" % (world.base, token), wait_until="domcontentloaded")
        page.wait_for_selector("[data-broker-card]", state="visible", timeout=15000)
        page.wait_for_timeout(500)
        _png(page, name, scheme)
    finally:
        ctx.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_settings(world, scheme):
    # 01 Cài đặt: hàng mới, dòng phụ nói khách đang thấy gì (chưa lưu: luật cũ, Zalo đã có số)
    _reset(channels=None)
    _settings(world, scheme, "01-cai-dat-hang-moi", path="/settings", ready='[data-go="/settings/contacts"]',
              before=lambda p: (p.locator('[data-go="/settings/contacts"]').scroll_into_view_if_needed(), p.wait_for_timeout(200)))
    # 02 lần đầu: Telegram lấy từ username, Zalo từ số đã có, WhatsApp trống; chưa bấm Lưu
    _settings(world, scheme, "02-lan-dau-tu-dien")

    # 03 gõ WhatsApp rồi bấm Lưu: cả ba kênh bật, khung "Khách thấy" có đủ ba nút
    def three(page):
        page.fill("#ct-whatsapp", "0905 123 456")
        page.wait_for_timeout(200)
        _press(page, "Lưu thông tin liên lạc")
    _reset(channels=None)
    _settings(world, scheme, "03-da-luu-ba-kenh", before=three)

    # 04 chỉ bật một kênh (Zalo): hai công tắc kia tắt, khung xem thử chỉ có Gọi + Zalo
    _reset(channels={"telegram": {"value": "kevin_do", "show": False}, "zalo": {"show": True},
                     "whatsapp": {"value": "84905123456", "show": False}})
    _settings(world, scheme, "04-chi-mot-kenh")

    # 05 lỗi định dạng: hai ô đỏ kèm câu tiếng Việt, chưa ghi gì
    def bad(page):
        page.fill("#ct-telegram", "ab")
        page.fill("#ct-whatsapp", "abc")
        page.wait_for_timeout(200)
        _press(page, "Lưu thông tin liên lạc")
    _reset(channels=None)
    _settings(world, scheme, "05-loi-dinh-dang", before=bad)


def test_shoot_four_states(world):
    """Đang tải, lỗi mạng, hết phiên 401 (sáng). Rỗng không áp dụng: máy chủ luôn trả đủ ba kênh (kênh chưa có số để trống)."""
    OUT.mkdir(exist_ok=True)
    for name, handler in (("06-dang-tai", lambda r: None),
                          ("07-loi-mang", lambda r: r.abort()),
                          ("08-het-phien", lambda r: r.fulfill(status=401, content_type="application/json",
                                                               body='{"error":"unauthorized"}'))):
        ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                                 body=R.FAKE_TG.replace("%SCHEME%", "light")))
        ctx.route(re.compile(r"/api/profile(\?|$)"), handler)
        page = ctx.new_page()
        page.goto("%s/v3/settings/contacts?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, R.BROKER),
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(OUT / ("%s-sang.png" % name)))
        ctx.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_share_page(world, scheme):
    token = _share_token(world)
    # 09 chưa từng lưu: luật cũ, Gọi + Zalo (đã có số), không có Telegram / WhatsApp
    _reset(channels=None)
    _share(world, token, scheme, "09-trang-chia-se-chua-luu")
    # 10 một kênh: Gọi + Telegram (Zalo tắt)
    _reset(channels={"telegram": {"value": "kevin_do", "show": True}, "zalo": {"show": False},
                     "whatsapp": {"value": "", "show": False}})
    _share(world, token, scheme, "10-trang-chia-se-mot-kenh")
    # 11 cả ba kênh
    _reset(channels={"telegram": {"value": "kevin_do", "show": True}, "zalo": {"show": True},
                     "whatsapp": {"value": "84905123456", "show": True}})
    _share(world, token, scheme, "11-trang-chia-se-ba-kenh")
