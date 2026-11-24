"""UIFORM2-24-11 acceptance (spec docs/design/v3-uiform2-spec-2026-11-24.md), written BEFORE the code.

Measured defects (staging main 99b09216):
 A. /deals/<id>: clear "Hoa hồng nhận được" then Lưu -> PUT sent, server 400, only a transient generic toast, no field mark, button stays enabled;
 B. select arrow (.v3-pol .tn-fr select, v3.css:577) renders as a jagged 3-piece shape instead of one clean chevron/triangle (viewing-new);
 C. two 0px gaps confirmed by 390px images: date field -> "Trống ngay" soft button (/listings/new), template preview text -> unknown-placeholder warning.
Run: python -m pytest tests/test_v3_uiform2.py -q. The coder does not edit, rename, skip or xfail anything in this file.
"""
import _layout  # noqa: F401
import io

import pytest

from test_v3_qa1 import BROKER, close, open_page, world  # noqa: F401


@pytest.fixture(scope="module")
def deal_id(world):
    import db
    return db.create_deal(BROKER, client_name="Khách sửa deal", commission_vnd=5_000_000)


def _deal(world, deal_id, scheme="light"):
    return open_page(world, "/deals/%s" % deal_id, scheme=scheme, wait="[name=commission_amount]", settle=700)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_deal_empty_commission_is_flagged_inline_and_blocks_save(world, deal_id, scheme):
    page = _deal(world, deal_id, scheme)
    try:
        puts = []
        page.on("request", lambda r: puts.append(r.url) if r.method == "PUT" and "/api/deal/" in r.url else None)
        page.fill("[name=commission_amount]", "")
        page.dispatch_event("[name=commission_amount]", "change")
        page.wait_for_timeout(400)
        err = page.evaluate("""() => { const i = document.querySelector('[name=commission_amount]'); const row = i.closest('.tn-fr');
            const e = row && row.querySelector('[role=alert],.tn-fr__err'); const r = e && e.getBoundingClientRect();
            return { shown: !!(e && !e.hidden && r.height > 0 && e.textContent.trim().length > 3), text: e ? e.textContent.trim() : null,
                     mark: !!(row && (row.classList.contains('is-bad') || row.classList.contains('is-missing'))) }; }""")
        assert err["shown"], "ô Hoa hồng trống phải hiện câu báo ngay tại ô (không chỉ toast): %r" % err
        assert err["mark"], "hàng Hoa hồng phải được đánh dấu lỗi (is-bad hoặc is-missing)"
        main = page.query_selector(".actionbar__btn--main")
        blocked = main.is_disabled()
        if not blocked:
            main.click()
            page.wait_for_timeout(600)
        assert blocked or not puts, "để trống hoa hồng mà vẫn gửi PUT lên máy chủ: %s" % puts
    finally:
        close(page)


def test_deal_valid_edit_still_saves(world, deal_id):
    """GUARD: sửa sang số hợp lệ thì lỗi biến mất và Lưu hoạt động."""
    page = _deal(world, deal_id)
    try:
        page.fill("[name=commission_amount]", "")
        page.dispatch_event("[name=commission_amount]", "change")
        page.fill("[name=commission_amount]", "6.000.000")
        page.dispatch_event("[name=commission_amount]", "change")
        page.wait_for_timeout(300)
        shown = page.evaluate("""() => { const e = document.querySelector('[name=commission_amount]').closest('.tn-fr').querySelector('[role=alert],.tn-fr__err');
            return !!(e && !e.hidden && e.getBoundingClientRect().height > 0); }""")
        assert not shown, "đã nhập số hợp lệ mà câu báo lỗi vẫn hiện"
        main = page.query_selector(".actionbar__btn--main")
        assert not main.is_disabled()
        with page.expect_response(lambda r: r.request.method == "PUT" and "/api/deal/" in r.url) as info:
            main.click()
        assert info.value.status == 200
    finally:
        close(page)


def _arrow_components(page, sel):
    """Chụp vùng mũi tên bên phải ô select, trả về (số mảnh rời, rộng, cao) của các điểm khác màu nền."""
    from PIL import Image
    box = page.query_selector(sel).bounding_box()
    shot = page.screenshot(clip={"x": box["x"] + box["width"] - 30, "y": box["y"] + box["height"] / 2 - 10, "width": 30, "height": 20})
    im = Image.open(io.BytesIO(shot)).convert("RGB")
    w, h = im.size
    bg = im.getpixel((2, 2))
    pts = {(x, y) for x in range(w) for y in range(h) if sum(abs(a - b) for a, b in zip(im.getpixel((x, y)), bg)) > 60}
    seen, comps = set(), 0
    for p in pts:
        if p in seen:
            continue
        comps += 1
        stack = [p]
        while stack:
            q = stack.pop()
            if q in seen or q not in pts:
                continue
            seen.add(q)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    stack.append((q[0] + dx, q[1] + dy))
    xs = [p[0] for p in pts] or [0]
    ys = [p[1] for p in pts] or [0]
    return comps, max(xs) - min(xs) + 1, max(ys) - min(ys) + 1


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_select_arrow_is_one_clean_shape(world, scheme):
    page = open_page(world, "/viewings/new", scheme=scheme, wait=".tn-fr select", settle=900)
    try:
        comps, w, h = _arrow_components(page, ".v3-pol .tn-fr select")
        assert comps == 1, "mũi tên ô chọn vỡ thành %d mảnh rời (cần 1 hình liền)" % comps
        assert 8 <= w <= 16 and 4 <= h <= 10, "mũi tên %dx%dpx: không giống chevron/tam giác chuẩn (8-16 x 4-10)" % (w, h)
    finally:
        close(page)


def test_listing_new_date_field_and_soft_button_have_gap(world):
    page = open_page(world, "/listings/new", wait=".v3-dtp--date", settle=900)
    try:
        r = page.evaluate("""() => { const d = document.querySelector('.v3-dtp--date'); const b = d.parentElement.querySelector('button.tn-btn--soft');
            return b ? Math.round((b.getBoundingClientRect().top - d.getBoundingClientRect().bottom) * 10) / 10 : null; }""")
        assert r is not None, "không thấy nút 'Trống ngay' dưới ô ngày"
        assert r >= 8, "ô ngày và nút 'Trống ngay' hở %spx < 8px (--s-2)" % r
    finally:
        close(page)


def test_template_preview_and_unknown_placeholder_warning_have_gap(world):
    page = open_page(world, "/tools/templates/new", wait="textarea", settle=900)
    try:
        page.fill("textarea", "Xin chao {abc}")
        page.wait_for_timeout(500)
        r = page.evaluate("""() => { const a = document.querySelector('.v3-prevtxt'); const b = document.querySelector('.v3-prev__bad');
            return a && b ? Math.round((b.getBoundingClientRect().top - a.getBoundingClientRect().bottom) * 10) / 10 : null; }""")
        assert r is not None, "không thấy .v3-prevtxt hoặc .v3-prev__bad (cảnh báo chỗ điền lạ)"
        assert r >= 8, "chữ xem trước và cảnh báo hở %spx < 8px (--s-2)" % r
    finally:
        close(page)
