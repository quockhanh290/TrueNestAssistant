"""VICOPY cau 85 (Khanh 05/12): cau ve so dien thoai duoi o nhap tren form dat lich cua trang gioi thieu can.
Chi cau tieng Viet duoc duyet, nen ngon ngu khac khong hien gi."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "webapp")))

import share  # noqa: E402

NOTE = ("Số điện thoại được ghi nhận và chỉ hiển thị cho môi giới sau khi họ xác nhận giờ xem "
        "(hoặc hiển thị ngay nếu bạn đã là khách của môi giới đó).")


def test_vietnamese_form_shows_the_phone_sentence_right_under_the_phone_box():
    html = share._booking_form({"n": 1, "id": "x"}, "vi")
    assert NOTE in html
    assert html.index('data-error="phone"') < html.index(NOTE) < html.index("data-channels")


def test_other_languages_show_no_phone_sentence():
    for lang in ("en", "ko", "zh", "ru"):
        html = share._booking_form({"n": 1, "id": "x"}, lang)
        assert "data-phone-note" not in html and NOTE not in html, lang
