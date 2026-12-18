"""Man Dong thoi gian rong phai noi ro vi sao trong (Khanh duyet nguyen van 08/12)."""
from pathlib import Path

JS = Path(__file__).resolve().parents[1] / "webapp/static/v3/pages-admin-timeline3.js"
TEXT = ("Chưa có sự kiện nào. Màn hình này chỉ ghi nhận các bước của khách đến từ bot khách. Lịch xem, hủy lịch và giao dịch của "
        "khách riêng của môi giới (đặt từ trang chia sẻ) không hiển thị ở đây.")


def test_timeline_empty_state_says_why_it_is_empty():
    src = JS.read_text(encoding="utf-8")
    assert TEXT in src
    assert "Chưa có sự kiện nào được ghi" not in src
