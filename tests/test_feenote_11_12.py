"""FEENOTE lượt 2 11/12: dòng mô tả + câu xác nhận của TRUENEST_FEE_RATE đọc nguyên văn (Khanh duyệt lại)."""
from pathlib import Path

SRC = (Path(__file__).resolve().parent.parent / "webapp" / "static" / "v3" / "pages-admin3.js").read_text(encoding="utf-8")
VI = "Số mới áp dụng sau 7 ngày kể từ lúc lưu. Deal đã ghi giữ % cũ."


def test_fee_rate_apply_note_verbatim():
    assert "TRUENEST_FEE_RATE: '" + VI + "'" in SRC


def test_old_wrong_sentence_and_separate_note_gone():
    assert "Đổi % chỉ áp cho deal ghi sau khi lưu" not in SRC
    assert "FIELD_NOTE" not in SRC


def test_other_apply_notes_unchanged():
    assert SRC.count("Số mới áp dụng sau 7 ngày kể từ lúc lưu.',") == 2  # WINDOW_DAYS, DEBT_GRACE_DAYS
    assert "TRUENEST_FEE_WINDOW_DAYS: 'Số mới áp dụng sau 7 ngày kể từ lúc lưu.'," in SRC
