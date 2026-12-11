"""FEENOTE 11/12: dòng ghi chú dưới ô chỉnh % phí TrueNest, câu Khanh duyệt nguyên văn (vi). Quản trị chưa có bản en."""
from pathlib import Path

SRC = (Path(__file__).resolve().parent.parent / "webapp" / "static" / "v3" / "pages-admin3.js").read_text(encoding="utf-8")
VI = "Đổi % chỉ áp cho deal ghi sau khi lưu. Deal đã ghi giữ % cũ."


def test_feenote_text_verbatim_and_keyed_on_fee_rate():
    assert "TRUENEST_FEE_RATE: '" + VI + "'" in SRC


def test_feenote_rendered_in_editor_sheet():
    assert "FIELD_NOTE[it.key]" in SRC and "var FIELD_NOTE" in SRC
