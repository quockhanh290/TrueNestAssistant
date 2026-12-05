"""VICOPY cau 85 (Khanh 05/12): cau ve so dien thoai duoi o nhap tren form dat lich cua trang gioi thieu can.
Nam ngon ngu, cau Khanh duyet 05/12."""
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


OTHERS = {
    "en": "Your phone number is saved and shown to the agent only after they confirm a viewing time (or right away if you are already that agent's client).",
    "ko": "전화번호는 저장되며, 중개인이 방문 시간을 확정한 후에만 중개인에게 표시됩니다 (이미 해당 중개인의 고객인 경우에는 바로 표시됩니다).",
    "zh": "您的电话号码会被记录，经纪人确认看房时间后才能看到（如果您已经是该经纪人的客户，则会立即显示）。",
    "ru": "Номер телефона сохраняется и станет виден агенту только после того, как он подтвердит время просмотра (или сразу, если вы уже клиент этого агента).",
}


def test_other_languages_show_their_own_approved_sentence():
    for lang, note in OTHERS.items():
        html = share._booking_form({"n": 1, "id": "x"}, lang)
        assert share._esc(note) in html and NOTE not in html, lang
