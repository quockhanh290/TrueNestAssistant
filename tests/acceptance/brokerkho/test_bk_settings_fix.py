"""BROKERKHO-SETTINGS (04/12/2026): lỗi đo được trên màn Cài đặt › Trang kho của tôi (.coord/brokerkho-settings/).

1. Mọi lệnh ghi của màn gửi thiếu header Idempotency-Key -> máy chủ trả 400 idempotency_key_required, không lưu được gì.
   Bộ test cũ không bắt vì Http của harness tự thêm mã; ở đây đọc đúng tệp api2.js mà app chạy.
2. Màn Căn ẩn và màn chọn căn của nhóm liệt kê cả căn đã thuê / đã cọc (không bao giờ lên trang): máy chủ trả
   page_listing_ids = căn mở của MG (đang hiện + đang ẩn), app chỉ liệt kê các căn đó.
3. Dòng Ảnh xem trước hiện mã căn thô: máy chủ trả og_image_title.
4. Mọi lớp kh-* màn dùng phải có kiểu trong CSS v3 (trước đây không lớp nào có).
"""
import pathlib
import re

from brokerkho_harness import P, app, open_page, world  # noqa: F401

ROOT = pathlib.Path(__file__).resolve().parents[3]
API2 = ROOT / "webapp" / "static" / "v2" / "api2.js"
PAGE = ROOT / "webapp" / "static" / "v3" / "pages-broker-page.js"
CSS = ROOT / "webapp" / "static" / "v3" / "v3.css"


def test_every_broker_page_write_sends_an_idempotency_key():
    lines = [ln for ln in API2.read_text(encoding="utf-8").splitlines() if "/api/broker-page" in ln]
    writes = [ln for ln in lines if re.search(r"request\('(PUT|POST|DELETE)'", ln)]
    assert len(writes) >= 6, f"phải thấy đủ 6 lệnh ghi trang kho (đổi tên đã bỏ 04/12) trong api2.js, thấy {len(writes)}"
    missing = [ln.strip()[:90] for ln in writes if "Idempotency-Key" not in ln]
    assert not missing, "lệnh ghi thiếu Idempotency-Key (máy chủ trả 400, không lưu được):\n" + "\n".join(missing)


def test_the_server_refuses_a_write_without_the_key(app):
    """Chốt lý do của test trên: route ghi trang kho thật sự đòi mã (nếu bỏ đòi mã thì test trên mới được nới)."""
    open_page(app, P)
    status, data, _raw, _ = app.call("PUT", "/api/broker-page", P, {"palette": "clo"}, headers={"Idempotency-Key": ""})
    assert status == 400 and data.get("error") == "idempotency_key_required", (status, data)


def test_settings_list_only_the_homes_that_can_be_on_the_page(app):
    w = app.world
    for lid, st in (("bkO1", "submitted"), ("bkO2", "negotiating"), ("bkR1", "rented"), ("bkD1", "deposited")):
        w.add(lid, P, status=st)
    open_page(app, P)
    status, _d, _r, _ = app.call("PUT", "/api/broker-page/hidden", P, {"listing_id": "bkO2", "hidden": True})
    assert status == 200
    status, data, raw, _ = app.page_settings(P)
    assert status == 200, raw[:200]
    assert sorted(data.get("page_listing_ids") or []) == ["bkO1", "bkO2"], (
        "chỉ căn mở (đang hiện + đang ẩn) mới chọn ẩn / gom nhóm được; căn đã thuê, đã cọc không lên trang: %r"
        % data.get("page_listing_ids"))
    js = PAGE.read_text(encoding="utf-8")
    assert js.count("page_listing_ids") >= 2, "màn Căn ẩn và màn nhóm phải lọc theo page_listing_ids"


def test_preview_image_row_names_the_home_not_its_id(app):
    app.world.add("bkO1", P, building_name="Secret Tower")
    open_page(app, P)
    status, data, raw, _ = app.put(P, og_image_listing_id="bkO1")
    assert status == 200, raw[:200]
    title = data.get("og_image_title") or ""
    assert title and "bkO1" not in title, f"og_image_title phải là tên căn đọc được, nhận {title!r}"
    js = PAGE.read_text(encoding="utf-8")
    assert "og_image_title" in js and "val: d.og_image_listing_id" not in js, "dòng Ảnh xem trước không hiện mã căn thô"


def test_every_kh_class_has_a_style():
    used = set(re.findall(r"\bkh-[a-z0-9-]+", PAGE.read_text(encoding="utf-8")))
    css = CSS.read_text(encoding="utf-8")
    missing = sorted(c for c in used if not re.search(r"\.%s(?![a-z0-9-])" % re.escape(c), css))
    assert not missing, f"lớp kh-* chưa có kiểu trong v3.css: {missing}"


def test_inline_forms_use_styled_v3_fields():
    js = PAGE.read_text(encoding="utf-8")
    css = CSS.read_text(encoding="utf-8")
    assert 'class="tn-input' not in js, "tn-input là lớp v2, không có kiểu trong v3 (ô nhập hiện thô)"
    assert ".kh-field" in css and "kh-field" in js, "ô nhập trên màn trang kho dùng lớp kh-field có kiểu"


def test_palette_and_list_style_use_the_app_settings_radio_rows():
    """Khanh 04/12: nút phân đoạn tiếng Anh dính mép / xuống dòng ở 360px -> dùng lại dòng chọn .v3-opt của Cài đặt app."""
    js = PAGE.read_text(encoding="utf-8")
    assert "v3-seg" not in js and "kh-segrow" not in js, "màn trang kho không còn nút phân đoạn"
    assert js.count('class="v3-opt"') >= 1 and "data-pal" in js and "data-style" in js and "v3-radio" in js


def test_page_name_row_does_not_repeat_the_slug():
    """Khanh 04/12: thẻ trên cùng đã ghi /m/<tên>; cột phải lặp tên làm dòng phụ C40 xuống 2 dòng ở 390px."""
    js = PAGE.read_text(encoding="utf-8")
    assert "val: d.slug" not in js, "dòng Tên trang không lặp tên trang ở cột phải"


def test_verify_value_is_short_enough_for_one_line():
    """Khanh 04/12 (popup, phương án A): cột phải dòng Xác minh số vừa 1 dòng ở 360px."""
    from webapp.broker_page_copy import TABLE as C
    assert C["C18"] == ("Chưa", "Not yet") and C["C17"] == ("Xong", "Verified")
