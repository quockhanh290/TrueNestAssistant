"""BWFIX3 (broker-walk 28/11, 12/13): chi tiết căn NHÁP v3 không có nút chính "Gửi khách".

Nháp còn thiếu mục bắt buộc: "Bổ sung thông tin" (BWFIX2 H). Nháp đủ mục mà chưa đăng: "Đăng tin".
Căn đang đăng vẫn "Gửi khách" / "Hẹn xem".
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path

import test_v3_n2 as n2
from test_v3_n2fix import detail

needs_node = n2.needs_node


@needs_node
def test_complete_draft_main_button_is_publish(tmp_path):
    for status in ("draft", "pending_info"):
        r = n2.v3(tmp_path, "/listings/L1", replies=detail(status=status, missing_required=[]))
        assert n2.bottom(r["buttons0"])[0] == "Đăng tin", (status, r["buttons0"])


@needs_node
def test_live_listing_still_sends(tmp_path):
    r = n2.v3(tmp_path, "/listings/L1", replies=detail(status="submitted", missing_required=[]))
    assert n2.bottom(r["buttons0"]) == ("Gửi khách", "Hẹn xem"), r["buttons0"]
