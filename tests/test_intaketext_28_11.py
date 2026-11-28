from pathlib import Path

SRC = (Path(__file__).resolve().parents[1] / "intake" / "feat_intake.py").read_text(encoding="utf-8")


def test_new_intake_texts_present():
    assert "chuyển tiếp tin đăng (kèm ảnh) từ Telegram, Zalo, WhatsApp, hoặc chép chữ bài đăng Facebook dán vào đây nhé 📋" in SRC
    assert "gửi tin tiếp theo nhé 📋" in SRC
    assert SRC.count('"📋 Nhập từ tin có sẵn"') == 2


def test_old_intake_texts_gone():
    for old in ("paste bài đăng FB", "forward/paste", "forward hoặc paste"):
        assert old not in SRC
