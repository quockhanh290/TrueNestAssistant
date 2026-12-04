"""BROKERKHO-DETAIL (04/12/2026): chạm một căn trên /m/<tên> mở đúng màn chi tiết căn của /s/ (thay bảng tạm openSheet),
và nút lọc (icon thanh trượt cạnh ô tìm) phải làm được việc (Khanh thử iPhone staging: bấm không có tác dụng).

Cách làm: /m/<tên>/<mã căn> dùng bộ vẽ chi tiết của webapp/share.py, không tạo trang chia sẻ (không tính là khách được gửi).
Luật giữ: không số trong bài, không số nhà / tên toà; căn ẩn, đã thuê, không thuộc MG, MG hết Premium -> 404 chung;
noindex theo công tắc Google của /m/; lượt xem ghi bảng riêng nguồn trang kho; nút liên hệ là MG chủ trang; nút quay lại về /m/.
"""
import pathlib
import re

from brokerkho_harness import E, P, PHONES, POST_PHONE, Q, app, open_page, world  # noqa: F401

ROOT = pathlib.Path(__file__).resolve().parents[3]
MJS = ROOT / "webapp" / "static" / "m" / "m.js"


def _detail(app, slug, lid, query=""):
    return app.call("GET", f"/m/{slug}/{lid}" + (f"?{query}" if query else ""))


def test_rows_link_to_the_detail_page(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    assert f'href="/m/{slug}/L1"' in raw, "dòng căn phải trỏ tới trang chi tiết /m/<tên>/<mã căn>"
    js = MJS.read_text(encoding="utf-8")
    assert "openSheet" not in js and "data-sheet" not in raw, "bỏ bảng tạm: chạm dòng mở trang chi tiết thật"


def test_detail_is_the_share_detail_with_the_page_owner_contact(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    status, _d, raw, _h = _detail(app, slug, "L1")
    assert status == 200, raw[:300]
    assert 'data-card' in raw and 'data-broker-card' in raw, "dùng đúng khối chi tiết + thẻ môi giới của /s/"
    assert "Trần Minh Anh" in raw and PHONES[P] in raw, "nút liên hệ là MG chủ trang"
    assert f'href="/m/{slug}"' in raw, "nút quay lại về /m/<tên>"
    assert "data-share-path" in raw or 'data-path="' in raw


def test_detail_hides_post_phone_house_number_and_building(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    status, _d, raw, _h = _detail(app, slug, "L1")
    assert status == 200 and POST_PHONE not in raw
    for secret in ("12 Bạch Đằng", "Secret Tower", "Cho thuê 12"):
        assert secret not in raw, f"{secret!r}: trang kho không ghi số nhà, tên toà, bài gốc"


def test_detail_404_for_hidden_rented_foreign_unknown(app):
    w = app.world
    w.add("L1", P)
    w.add("LH", P)
    w.add("LR", P, status="rented")
    w.add("LQ", Q)
    slug = open_page(app, P)
    open_page(app, Q)
    assert app.call("PUT", "/api/broker-page/hidden", P, {"listing_id": "LH", "hidden": True})[0] == 200
    for lid in ("LH", "LR", "LQ", "KHONGCO"):
        status, _d, raw, headers = _detail(app, slug, lid)
        assert status == 404, f"{lid}: phải 404 chung, nhận {status}"
        assert "noindex" in headers.get("x-robots-tag", "")
    assert _detail(app, slug, "L1")[0] == 200


def test_detail_404_when_premium_ended(app):
    app.world.add("LE", E)
    slug = open_page(app, E)
    assert _detail(app, slug, "LE")[0] == 200
    app.world.end_premium(E)
    assert _detail(app, slug, "LE")[0] == 404, "hết Premium: ẩn như /m/"


def test_detail_noindex_follows_the_google_switch(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    _s, _d, raw, headers = _detail(app, slug, "L1")
    assert 'content="noindex"' not in raw and "noindex" not in headers.get("x-robots-tag", "")
    assert app.put(P, seo_index=False)[0] == 200
    _s, _d, raw, headers = _detail(app, slug, "L1")
    assert '<meta name="robots" content="noindex">' in raw and "noindex" in headers.get("x-robots-tag", "")


def test_detail_view_is_logged_as_stock_page_not_as_a_sent_page(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    for _ in range(2):
        assert _detail(app, slug, "L1")[0] == 200
    rows = app.world.rows("SELECT broker_id, listing_id, views FROM broker_page_views")
    assert sum(r["views"] for r in rows if r["listing_id"] == "L1" and r["broker_id"] == P) == 2, rows
    assert app.world.rows("SELECT COUNT(*) AS n FROM share_pages")[0]["n"] == 0, "không tạo trang chia sẻ, không tính khách được gửi"


def test_detail_has_no_booking_or_report_form_until_khanh_decides(app):
    """Đặt lịch / báo sai tin trên /s/ gắn với token trang chia sẻ; phần cho khách ẩn danh chờ Khanh quyết (đề xuất 04/12)."""
    app.world.add("L1", P)
    slug = open_page(app, P)
    status, _d, raw, _h = _detail(app, slug, "L1")
    assert status == 200
    assert '<form data-form="book"' not in raw and '<form data-form="report"' not in raw
    assert 'data-book-jump="' not in raw and 'data-report-open="' not in raw


def test_english_detail_and_language_links_stay_on_the_detail(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    status, _d, raw, _h = _detail(app, slug, "L1", "lang=en")
    assert status == 200 and '<html lang="en"' in raw
    assert f'href="/m/{slug}/L1?lang=vi"' in raw and 'href="/s/' not in raw


# ---------------------------------------------------------------- nút lọc
def test_filter_button_opens_a_filter_sheet(app):
    w = app.world
    w.add("L1", P, price_vnd=7_000_000, bedrooms=1)
    w.add("L2", P, price_vnd=18_000_000, bedrooms=3)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    assert re.search(r'<button type="button" class="v3-sq"[^>]*data-filter', raw), "nút lọc phải có data-filter"
    assert "data-filter-sheet" in raw, "trang phải có bảng lọc"
    for word in ("Dưới 8 triệu", "15 - 25 triệu", "Phòng ngủ", "Xem kết quả"):
        assert word in raw, f"bảng lọc dùng lại câu đã duyệt của /kho: thiếu {word!r}"
    assert 'data-beds="1"' in raw and 'data-beds="3"' in raw, "dòng căn mang số phòng ngủ để lọc"
    js = MJS.read_text(encoding="utf-8")
    assert "[data-filter]" in js and "data-filter-sheet" in js, "m.js phải gắn sự kiện cho nút lọc"
