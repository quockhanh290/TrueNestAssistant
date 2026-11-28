"""BWFIX2 H (broker-walk 28/11): chi tiết căn v3 còn thiếu mục bắt buộc.

- Nút đáy chính là "Bổ sung thông tin" (mở form Sửa căn đúng mục thiếu đầu tiên), không phải "Gửi khách".
- Ô "Trống từ" khi chưa rõ ngày ghi "Chưa rõ" như các ô thiếu khác, không ghi "Chưa rõ ngày trống" bị cụt chữ.
Căn đủ thông tin vẫn "Gửi khách" / "Hẹn xem" (test_v3_n2fix.test_e_bottom_buttons_send_main_book_secondary).
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path

import test_v3_n2 as n2
from test_v3_n2fix import detail

needs_node = n2.needs_node
LACK = [{"field": "landlord_phone", "label": "SĐT chủ nhà"}, {"field": "furnishing", "label": "Nội thất"}]


@needs_node
def test_missing_required_main_button_is_fill_in(tmp_path):
    r = n2.v3(tmp_path, "/listings/L1", replies=detail(missing_required=LACK))
    assert n2.bottom(r["buttons0"]) == ("Bổ sung thông tin", "Hẹn xem"), r["buttons0"]


@needs_node
def test_complete_listing_still_sends(tmp_path):
    r = n2.v3(tmp_path, "/listings/L1", replies=detail(missing_required=[]))
    assert n2.bottom(r["buttons0"]) == ("Gửi khách", "Hẹn xem"), r["buttons0"]


@needs_node
def test_unknown_availability_tile_says_chua_ro(tmp_path):
    html = n2.v3(tmp_path, "/listings/L1", replies=detail(
        available_from=None, availability={"state": "unknown", "label": "Chưa rõ ngày trống"}))["html"]
    cells = [n for n in n2.tree(html).nodes if n.attrs.get("data-field") == "available_from"]
    assert cells, "thiếu ô Trống từ"
    assert "Chưa rõ ngày trống" not in cells[0].text
    assert "Chưa rõ" in cells[0].text
