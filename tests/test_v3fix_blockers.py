"""V3FIX 27/11: lỗi chặn dùng từ rà soát v3 (ui/v3-broker-review-2026-11-27/REPORT.md).

Chặn 1: Đăng căn mới, nút "Đăng căn" tắt khi chưa có ảnh (quyết định 23/11, giữ) nhưng không nói vì sao; nút tắt thì
không bấm được nên validate() không chạy. Sửa: khối ảnh có câu trung tính nói rõ điều kiện ngay lúc mở (không tô lỗi,
không dùng câu lỗi "Cần có ít nhất 1 ảnh" của test_v3_photoblock); có ảnh rồi thì câu biến mất.
Chạy: python -m pytest tests/test_v3fix_blockers.py -q
"""
import _layout  # noqa: F401

import test_v3_n4b as b

HINT = "Thêm ít nhất 1 ảnh thì nút Đăng căn mới bật."


@b.needs_node
def test_f1_open_says_why_main_is_off(tmp_path):
    r = b.sc(tmp_path, "v3", "f1_open")
    h = r["html"]
    assert r["buttons0"]["main"]["disabled"] is True, "giữ quyết định 23/11: chưa có ảnh thì nút tắt"
    assert HINT in h, "nút tắt phải có lý do nhìn thấy ngay ở khối ảnh"
    assert "is-error" not in h and "Cần có ít nhất 1 ảnh" not in h, "câu lý do trung tính, không phải trạng thái lỗi"


@b.needs_node
def test_f1_hint_gone_once_photo_added(tmp_path):
    r = b.run(tmp_path, "v3", "/listings/new", replies=b.R1, steps=[b.PHOTO])
    assert HINT not in b.last(r)
    assert r["afters"][-1]["buttons"]["main"]["disabled"] is False


@b.needs_node
def test_f3_edit_never_shows_new_listing_hint(tmp_path):
    r = b.sc(tmp_path, "v3", "f3_open")
    assert HINT not in r["html"]
