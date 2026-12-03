"""DUPQNUM (03/12, Khanh): the duplicate question over the Zalo / WhatsApp bridge carries typed-number choices
(K3 of BRIDGEFIX 25/11 left it text-only), and a typed number always names ONE choice (R14.3: «Đã ghép N ảnh»
with «Bỏ ảnh vừa thêm» followed by the summary card, both numbered 1, typed «1» saved the card).

Run: python -m pytest tests/test_dupqnum_03_12.py -q --timeout=120
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import pytest  # noqa: E402

import test_bridgefix_25_11 as bf  # noqa: E402
from test_bridgefix_25_11 import broker, _call, _relay, _rows, _answers, _cb, UID  # noqa: E402,F401

TOKEN = "dtok1"
OLD = [{"id": "l:old1"}]
POST = "tg:0b683a855b0a"


def _markup(kb):
    return kb.to_dict()


def _answer(text):
    from bridge_save import answer_to_bot
    return answer_to_bot(UID, text, "zalo")


def _send(text, markup, kind="card"):
    rr, _ = _relay()
    _call(rr, "sendMessage", {"chat_id": UID, "text": text, "reply_markup": markup}, kind=kind)
    return rr


def test_duplicate_question_has_numbered_choices_and_number_runs_the_tapped_callback(broker):
    from intake import feat_intake
    kb = feat_intake._duplicate_keyboard({"token": TOKEN}, OLD)
    _send("💡 Tin này có vẻ giống tin X. Chị chọn giúp em nhé 👇", _markup(kb))
    row = _rows()[-1]
    assert [o["data"] for o in row["options"]] == [f"dup:save:{TOKEN}", f"dup:update:{TOKEN}:l:old1"], row["options"]
    assert [o["label"] for o in row["options"]] == ["✅ Vẫn tạo mới", "🔄 Cập nhật tất cả"]
    assert "Gõ số để chọn:" in row["text"]
    out = _answer("2")
    assert out["ok"] and out["kind"] == "callback"
    assert _answers()[-1]["data"] == f"dup:update:{TOKEN}:l:old1"     # the same callback as the Telegram button


def test_same_post_question_choices_numbered_and_mini_app_button_left_out(broker):
    from intake import feat_intake
    kb = feat_intake._same_post_keyboard(TOKEN, {"id": "l:old1"})
    _send("💡 Bài này anh đã đăng thành căn X. Căn còn trống không anh? 👇", _markup(kb))
    row = _rows()[-1]
    assert [o["label"] for o in row["options"]] == ["✅ Còn trống", "🏠 Đã thuê", "🗑 Bỏ", "➕ Căn khác cùng toà"]
    assert "Xem căn" not in row["text"].split("Gõ số để chọn:")[1]      # web_app button: no number
    _answer("2")
    assert _answers()[-1]["data"] == f"dup:keepold:{TOKEN}:l:old1:r"


def test_image_duplicate_question_choices(broker):
    kb = {"inline_keyboard": [[_cb("👀 Xem tin cũ", "imgdup:view")], [_cb("✅ Vẫn giữ tin mới", "imgdup:keep")],
                              [_cb("🔄 Cập nhật căn cũ", "imgdup:update")]]}
    _send("⚠️ Ảnh trong tin mới giống với ảnh trong tin X. Có phải cùng một căn không anh 👇", kb)
    row = _rows()[-1]
    assert [o["data"] for o in row["options"]] == ["imgdup:keep", "imgdup:update"]
    _answer("2")
    assert _answers()[-1]["data"] == "imgdup:update"


def _merged_and_card(card_first=False):
    unphoto = {"inline_keyboard": [[_cb("Bỏ ảnh vừa thêm", f"paste:unphoto:{POST}~1")]]}
    card = {"inline_keyboard": [[_cb("✅ Đúng rồi, lưu tin", f"cfm:save:{POST}")],
                                [_cb("✨ Thêm điểm nổi bật", f"cfm:add_hl:{POST}")],
                                [_cb("✏️ Sửa", f"cfm:edit:{POST}")]]}
    rr, _ = _relay()
    steps = [("Em tóm tắt lại tin này nhé:", card, "card"),
             ("Đã ghép 1 ảnh vào bài 1PN · Phạm Văn Đồng.", unphoto, "photo_merged")]
    for text, markup, kind in (steps if card_first else steps[::-1]):
        _call(rr, "sendMessage", {"chat_id": UID, "text": text, "reply_markup": markup}, kind=kind)
    return rr


def test_r14_3_numbers_continue_after_merged_notice_and_each_names_one_choice(broker):
    """Đã ghép (1. Bỏ ảnh vừa thêm) then the card: the card numbers from 2; «1» drops the photo, «2» saves."""
    _merged_and_card()
    notice, card = _rows()[-2:]
    assert [o["n"] for o in notice["options"]] == [1]
    assert [o["n"] for o in card["options"]] == [2]
    assert "2️⃣ ✅ Đúng rồi, lưu tin" in card["text"] or "2️⃣ Đúng rồi, lưu tin" in card["text"], card["text"]
    assert "1️⃣ Bỏ ảnh vừa thêm" in notice["text"]
    _answer("1")
    assert _answers()[-1]["data"] == f"paste:unphoto:{POST}~1", "typed 1 must drop the photo, not save the card"


def test_r14_3_number_after_notice_saves_the_card(broker):
    _merged_and_card()
    _answer("2")
    assert _answers()[-1]["data"] == f"cfm:save:{POST}"


def test_r14_3_card_first_then_notice_does_not_collide_either(broker):
    _merged_and_card(card_first=True)
    card, notice = _rows()[-2:]
    assert [o["n"] for o in card["options"]] == [1]
    assert [o["n"] for o in notice["options"]] == [2]
    _answer("1")
    assert _answers()[-1]["data"] == f"cfm:save:{POST}"
    _answer("2")
    assert _answers()[-1]["data"] == f"paste:unphoto:{POST}~1"


def test_numbers_still_restart_at_1_for_unrelated_messages(broker):
    """The F1 rule stays: only a «Bỏ ảnh vừa thêm» of the SAME post shifts numbers."""
    _merged_and_card()
    rr, _ = _relay()
    _call(rr, "sendMessage", {"chat_id": UID, "text": "Bài khác", "reply_markup": {"inline_keyboard": [
        [_cb("✅ Đúng rồi, lưu tin", "cfm:save:tg:aaaaaaaaaaaa")]]}}, kind="card")
    assert [o["n"] for o in _rows()[-1]["options"]] == [1]
