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
    ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile Safari/604.1"   # LISTINGREPORT L2: no User-Agent is not a view (spec 3.3)
    for _ in range(2):
        assert app.call("GET", f"/m/{slug}/L1", headers={"User-Agent": ua})[0] == 200
    rows = app.world.rows("SELECT broker_id, listing_id, views FROM broker_page_views")
    assert sum(r["views"] for r in rows if r["listing_id"] == "L1" and r["broker_id"] == P) == 2, rows
    assert app.world.rows("SELECT COUNT(*) AS n FROM share_pages")[0]["n"] == 0, "xem không tạo trang chia sẻ, không tính khách được gửi"


def _book_body(**over):
    import datetime
    from db import vntime
    body = {"listing_id": "L1", "name": "Lan", "phone": "0901111111", "band": "morning", "contact_channel": "call", "consent": True,
            "preferred_date": (vntime.today() + datetime.timedelta(days=2)).isoformat()}
    body.update(over)
    return body


def test_detail_has_the_share_booking_and_report_forms_posting_to_the_stock_path(app):
    """Khanh 04/12 (popup): đặt lịch + báo sai tin dùng nguyên form của /s/, gửi về MG chủ trang."""
    app.world.add("L1", P)
    slug = open_page(app, P)
    status, _d, raw, _h = _detail(app, slug, "L1")
    assert status == 200
    # M-MAUD 11/12 (Khanh duyệt mẫu D, thay SNOBAR 07/12): form đặt lịch 1 căn cuối trang bỏ; đặt lịch qua 2 nút đáy
    # «Thêm vào danh sách | Đặt lịch xem» -> bước xác nhận BOOKALL. Form báo sai tin vẫn ở trang, gửi về MG chủ trang.
    assert '<form data-form="book"' not in raw and '<form data-form="report"' in raw
    assert "data-book-jump" not in raw and "data-actionbar" not in raw and "data-bar-book" in raw
    assert f'data-path="/m/{slug}/L1"' in raw, "form gửi về /m/<tên>/<mã căn>/book, không lộ token /s/"
    assert 'data-token=""' not in raw and "/s/" not in raw.split("<script", 1)[0]


def test_booking_from_the_stock_page_reaches_the_page_owner_and_is_not_a_send(app):
    w = app.world
    w.add("L1", P)
    slug = open_page(app, P)
    status, data, raw, _h = app.call("POST", f"/m/{slug}/L1/book", body=_book_body())
    assert status == 200 and data.get("ok"), raw[:300]
    assert data.get("booking_code") and data.get("viewing_id")
    rows = w.rows("SELECT broker_id, listing_id, name FROM share_bookings")
    assert [(r["broker_id"], r["listing_id"], r["name"]) for r in rows] == [(P, "L1", "Lan")]
    assert w.rows("SELECT COUNT(*) AS n FROM viewings WHERE broker_id=?", (P,))[0]["n"] == 1
    # lượt thứ hai (khách khác) dùng lại cùng trang ẩn, không sinh thêm trang
    assert app.call("POST", f"/m/{slug}/L1/book", body=_book_body(name="Minh", phone="0902222222"))[0] == 200
    pages = w.rows("SELECT token, prepared_at, sent_confirmed_at FROM share_pages")
    assert len(pages) == 1 and pages[0]["prepared_at"] and pages[0]["sent_confirmed_at"] is None, pages
    from db import share as share_db, webreads
    assert share_db.list_share_pages(P) == [], "không tính là lượt gửi: không hiện trong danh sách link đã gửi"
    assert len(webreads.broker_share_bookings(P)) == 2, "MG vẫn thấy lịch đặt trong danh sách lịch hẹn"
    code = data["booking_code"]
    st, sdata, sraw, _ = app.call("POST", f"/m/{slug}/L1/booking-status", body={"code": code})
    assert st == 200 and sdata.get("state"), sraw[:200]
    assert app.call("POST", f"/m/{slug}/L1/contact", body={"channel": "phone"})[0] == 200


def test_report_from_the_stock_page_reaches_the_review_queue(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    status, data, raw, _ = app.call("POST", f"/m/{slug}/L1/report", body={"listing_id": "L1", "reason": "price_wrong"})
    assert status == 200 and data.get("ok"), raw[:200]
    rows = app.world.rows("SELECT listing_id, broker_id FROM listing_reports")
    assert [(r["listing_id"], r["broker_id"]) for r in rows] == [("L1", P)]


def test_stock_actions_404_when_the_listing_or_page_is_not_public(app):
    w = app.world
    w.add("LH", P)
    w.add("LQ", Q)
    w.add("LE", E)
    slug = open_page(app, P)
    eslug = open_page(app, E)
    assert app.call("PUT", "/api/broker-page/hidden", P, {"listing_id": "LH", "hidden": True})[0] == 200
    w.end_premium(E)
    for s, lid in ((slug, "LH"), (slug, "LQ"), (slug, "KHONGCO"), (eslug, "LE"), ("khongco", "LH")):
        for action, body in (("book", _book_body(listing_id=lid)), ("report", {"listing_id": lid, "reason": "price_wrong"}),
                             ("contact", {"channel": "phone"})):
            status = app.call("POST", f"/m/{s}/{lid}/{action}", body=body)[0]
            assert status == 404, f"{s}/{lid}/{action}: phải 404, nhận {status}"
    assert w.rows("SELECT COUNT(*) AS n FROM share_pages")[0]["n"] == 0
    assert w.rows("SELECT COUNT(*) AS n FROM share_bookings")[0]["n"] == 0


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
