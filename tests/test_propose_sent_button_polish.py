"""Polish (19/11): after sending, the disabled propose button reads 'Đã gửi N căn'; a changed pick reads 'Gửi N căn đề xuất'."""
import pathlib

SRC = (pathlib.Path(__file__).resolve().parent.parent / "webapp" / "static" / "v2" / "pages-more.js").read_text(encoding="utf-8")


def test_sent_state_label_exists_and_follows_changed():
    assert "'Đã gửi ' + n + ' căn'" in SRC
    i = SRC.index("'Đã gửi ' + n + ' căn'")
    window = SRC[i - 200:i + 200]
    assert "changed()" in window


def test_changed_label_kept():
    assert "'Gửi ' + n + ' căn đề xuất'" in SRC
