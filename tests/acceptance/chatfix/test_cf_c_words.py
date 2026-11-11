"""ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.

CHATFIX nhóm C (Khanh chọn sửa 11/11): chữ tiếng Anh lẫn trong câu bot tiếng Việt.
Chỉ kiểm các từ KHÔNG có quyết định đặt tên: "text" và "forward"; cộng một luật hình dạng:
mọi nút đưa về cùng trang chính phải mang cùng một nhãn (hôm nay có "☰ Menu", "⬅️ Menu",
"Menu" cho cùng một màn). Tên "Menu"/"Dashboard" là câu hỏi Q-C1 trong spec, KHÔNG kiểm ở đây.
Kiểm ý, không kiểm nguyên câu. Chạy: python -m pytest tests/acceptance/chatfix -q
"""
import re

from cf_harness import all_bot, buttons, scenario

TEXT_WORD = re.compile(r"(?<![a-z0-9_])text(?![a-z0-9_])", re.I)
FWD_WORD = re.compile(r"(?<![a-z0-9_])forward(?:ed)?(?![a-z0-9_])", re.I)
CHANNEL = "Kênh Cho Thuê Đà Nẵng"
MENU_DATA = {"menu:home", "menu:back"}


def _texts(name):
    return [e["text"] for e in all_bot(scenario(name))]


def test_c1_paste_wait_message_has_no_word_text():
    """c04: dán bài không ảnh -> câu chờ ảnh không được dùng chữ 'text'."""
    hits = [t for t in _texts("c_paste_then_photo") if TEXT_WORD.search(t)]
    assert not hits, f"bot vẫn dùng chữ 'text' trong câu tiếng Việt: {hits[:1]}"


def test_c1_guard_paste_still_asks_for_photo():
    """Bảo vệ: sau khi dán bài, câu đầu tiên vẫn đòi ảnh và vẫn ra tóm tắt sau khi có ảnh."""
    texts = _texts("c_paste_then_photo")
    assert texts and "ảnh" in texts[0].lower(), f"câu đầu không còn nhắc gửi ảnh: {texts[:1]}"
    assert any("Loại:" in t and "Giá:" in t for t in texts), "không còn ra bản tóm tắt sau khi gửi ảnh"


def test_c2_summary_has_no_word_forward():
    """c02: tóm tắt bài forward ghi '(forward từ Kênh ...)' -> không dùng chữ 'forward'."""
    for name in ("a2_withprice_summary", "c_fwd_text_then_photo"):
        hits = [t for t in _texts(name) if FWD_WORD.search(t)]
        assert not hits, f"{name}: bot vẫn dùng chữ 'forward': {hits[0][:120]!r}"


def test_c2_guard_source_channel_still_shown():
    """Bảo vệ: bỏ chữ 'forward' nhưng tóm tắt vẫn cho môi giới biết bài lấy từ kênh nào."""
    for name in ("a2_withprice_summary", "c_fwd_text_then_photo"):
        summaries = [t for t in _texts(name) if "Loại:" in t]
        assert summaries, f"{name}: không có bản tóm tắt"
        assert any(CHANNEL in t for t in summaries), f"{name}: tóm tắt mất tên kênh nguồn"


def _menu_buttons():
    out = []
    for name in ("c_menus", "d2_pick", "d1_chat", "d1_sale"):
        out += [(lab, data) for lab, data in buttons(all_bot(scenario(name))) if data in MENU_DATA]
    return out


def test_c3_one_label_for_back_to_main_menu():
    """c07/c11/c09: '☰ Menu', '⬅️ Menu', 'Menu' đều mở cùng trang chính -> một nhãn duy nhất.
    (Nhãn là gì: câu hỏi Q-C1/Q-C2; test chỉ đòi MỘT nhãn.)"""
    labels = sorted({lab for lab, _ in _menu_buttons()})
    assert len(labels) == 1, f"cùng một đích trang chính nhưng {len(labels)} nhãn khác nhau: {labels}"


def test_c3_guard_menu_button_still_offered():
    """Bảo vệ: câu từ chối, /viewings rỗng, /premium vẫn có nút về trang chính."""
    for name in ("c_menus", "d1_chat", "d1_sale"):
        assert any(d in MENU_DATA for _, d in buttons(all_bot(scenario(name)))), \
            f"{name}: mất nút về trang chính"
