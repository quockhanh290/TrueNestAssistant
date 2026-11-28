"""Chụp 390x844 chi tiết khách và form sửa khách v3 có Liên hệ khác / Tòa ưu tiên / Không nhận (CLIENTREAD2 28/11).

Máy chủ thật chạy trong pytest với DB tạm của bộ V3REST; khách tạo bằng đúng đường bot dán tin (parse_client_freetext
trên tin mẫu tests/fixtures/clientread_vallisa.txt). Ảnh có bàn phím: thu khung nhìn còn 390x484 khi ô chữ đang focus
(router đo visualViewport như Telegram Android), rồi ghép lên khung 844 với một khối xám thay bàn phím.

Chạy: python -m pytest ui/clientread-2026-11-28/test_shoot.py -q -p no:cacheprovider
"""
import importlib.util
import re
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "png"
_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world_clientread", ROOT / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
world = R.world


@pytest.fixture(scope="module")
def cid(world):
    import db
    from db import client_rules
    from broker_clients.feat_clients import parse_client_freetext
    parsed = parse_client_freetext((ROOT / "tests" / "fixtures" / "clientread_vallisa.txt").read_text(encoding="utf-8"))
    c = db.create_client(R.BROKER, name="Vallisa", requirements=parsed["requirements"], urgency=parsed["urgency"])
    db.add_note(c, client_rules.paste_note_text(parsed["requirements"]), broker_id=R.BROKER)
    return c


def _name(n, scheme):
    return "%s-%s.png" % (n, "sang" if scheme == "light" else "toi")


def _shot(world, path, ready, name, scheme, before=None):
    OUT.mkdir(exist_ok=True)
    page, ctx = R.open_page(world, path, ready, scheme=scheme)
    try:
        if before:
            before(page)
        page.screenshot(path=str(OUT / _name(name, scheme)))
    finally:
        ctx.close()


def _scroll(selector, top=70):
    def go(page):
        page.locator(selector).first.evaluate(
            "(e, t) => window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - t)", top)
        page.wait_for_timeout(250)
    return go


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_detail(world, cid, scheme):
    path = "/clients/" + cid
    _shot(world, path, ".v3-idc", "01-chi-tiet-khung-dau", scheme)
    _shot(world, path, ".v3-idc", "02-chi-tiet-lien-he-toa", scheme, _scroll('[data-need="contacts"]', 160))


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_form(world, cid, scheme):
    path = "/clients/%s/edit" % cid
    _shot(world, path, 'textarea[name="contacts"]', "03-sua-lien-he", scheme, _scroll('textarea[name="contacts"]', 200))
    _shot(world, path, 'textarea[name="preferred_buildings"]', "04-sua-toa", scheme,
          _scroll('textarea[name="preferred_buildings"]', 140))


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_form_keyboard(world, cid, scheme):
    from PIL import Image, ImageDraw
    OUT.mkdir(exist_ok=True)
    page, ctx = R.open_page(world, "/clients/%s/edit" % cid, 'textarea[name="excluded_buildings"]', scheme=scheme)
    try:
        box = page.locator('textarea[name="excluded_buildings"]')
        box.scroll_into_view_if_needed()
        box.focus()
        page.keyboard.press("End")
        page.keyboard.type("\nAlphanam Luxury")
        page.set_viewport_size({"width": 390, "height": 484})
        page.wait_for_timeout(500)
        box.evaluate("e => e.scrollIntoView({block: 'center'})")
        page.wait_for_timeout(300)
        tmp = OUT / ("_kb-%s.png" % scheme)
        page.screenshot(path=str(tmp))
    finally:
        ctx.close()
    top = Image.open(tmp)
    full = Image.new("RGB", (390, 844), (128, 128, 128) if scheme == "light" else (40, 40, 40))
    full.paste(top, (0, 0))
    ImageDraw.Draw(full).text((150, 650), "ban phim", fill=(230, 230, 230))
    full.save(OUT / _name("05-sua-khong-nhan-ban-phim", scheme))
    tmp.unlink()


def test_shoot_states(world, cid):
    """Chi tiết khách: đang tải, lỗi mạng, hết phiên 401 (sáng). Rỗng = khách không tồn tại (404)."""
    OUT.mkdir(exist_ok=True)
    for name, handler, path in (
            ("06-dang-tai", lambda r: None, cid),
            ("07-loi-mang", lambda r: r.abort(), cid),
            ("08-het-phien", lambda r: r.fulfill(status=401, content_type="application/json",
                                                 body='{"error":"unauthorized"}'), cid),
            ("09-khong-co-khach", lambda r: r.continue_(), "cli:khongco")):
        ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                                 body=R.FAKE_TG.replace("%SCHEME%", "light")))
        ctx.route(re.compile(r"/api/client/"), handler)
        page = ctx.new_page()
        page.goto("%s/v3/clients/%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, R.BROKER),
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(OUT / ("%s-sang.png" % name)))
        ctx.close()


def test_shoot_note_line_breaks(world):
    """CLIENTREAD3 (28/11): ghi chú nhiều dòng giữ xuống dòng trên chi tiết v3 (ảnh sáng)."""
    import db
    c = db.create_client(R.BROKER, name="Ghi chú nhiều dòng", requirements={"max_price": 15_000_000})
    db.add_note(c, "Khách đi làm ca tối.\nChỉ xem căn sau 18h.\nCần chỗ để xe máy <2 chiếc>.", broker_id=R.BROKER)
    OUT.mkdir(exist_ok=True)
    page, ctx = R.open_page(world, "/clients/" + c, "[data-client-note]", scheme="light")
    try:
        _scroll("[data-client-note]", 160)(page)
        note = page.locator(".v3-cnote__n").first
        lines = note.evaluate("e => Math.round(e.getBoundingClientRect().height / parseFloat(getComputedStyle(e).lineHeight))")
        assert lines >= 3, lines
        assert note.evaluate("e => e.querySelectorAll('*').length") == 0   # chữ thường, không chèn HTML
        assert "<2 chiếc>" in note.inner_text()
        page.screenshot(path=str(OUT / "05-ghi-chu-xuong-dong-sang.png"))
    finally:
        ctx.close()
