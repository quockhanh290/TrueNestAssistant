"""ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.

CHATFIX nhóm A (Khanh chọn sửa 11/11): giá.
A1  c13: trả lời "-5 triệu" trên thẻ tóm tắt bị nhận thành 5tr/tháng không hỏi lại. Giá âm phải
    bị từ chối, giá giữ nguyên, bot hỏi lại giá. Luật nằm ở hàm dùng chung (bot = mini app):
    db/money.parse_price_answer + db/validate đã từ chối "-5 triệu" cho mini app; đường trả lời
    thẻ của bot (db.understand_reply -> listing_ai/parser.parse_listing) bỏ mất dấu trừ.
A2  c02: tin thiếu giá chỉ ghi "Giá: còn thiếu" trong tóm tắt, không có câu hỏi giá riêng; bấm lưu
    thì giá chỉ nằm trong danh sách "Căn còn thiếu: giá thuê, ..." + nút "Mở form bổ sung".
    Phụ thuộc câu hỏi Q-A2 trong spec (hỏi ở đâu): test đặt theo đề xuất "hỏi ở cả hai chỗ".
Kiểm ý, không kiểm nguyên câu.
"""
import re

from cf_harness import bot_after, scenario


def _price_question(texts):
    """Một dòng hỏi giá: có chữ 'giá' và là câu hỏi ('?' hoặc 'bao nhiêu'), không phải dòng
    nhãn '💰 Giá: ...' của bản tóm tắt."""
    for t in texts:
        for line in t.splitlines():
            low = line.strip().lower()
            if not low or low.startswith("💰") or "giá:" in low:
                continue
            if "giá" in low and ("?" in low or "bao nhiêu" in low):
                return line
    return None


def _listing(res):
    rows = res["state"]["listings"]
    assert len(rows) == 1, f"mong một căn, có {len(rows)}"
    return rows[0]


def _reply_texts(res):
    return [e["text"] for e in bot_after(res, res["state"]["mark"])]


# ---- A1 ----------------------------------------------------------------------
def test_a1_negative_price_reply_does_not_change_price():
    """'-5 triệu' trả lời thẻ tóm tắt: giá vẫn trống (không thành 5tr)."""
    res = scenario("a1_negative")
    assert _listing(res)["price_vnd"] is None, \
        f"giá âm bị nhận thành {_listing(res)['price_vnd']:,.0f} đ"


def test_a1_negative_price_reply_is_asked_again():
    """'-5 triệu': bot không báo 'đã cập nhật 5tr' mà hỏi lại giá."""
    texts = _reply_texts(scenario("a1_negative"))
    assert texts, "bot im lặng sau '-5 triệu'"
    assert not any(re.search(r"(?<![\d-])5\s*tr", t) for t in texts), \
        "bot vẫn hiện giá 5tr sau khi môi giới gõ giá âm"
    assert any("giá" in t.lower() for t in texts), "bot không nhắc tới giá khi từ chối giá âm"


def test_a1_negative_price_with_label_also_rejected():
    """'giá -5tr' (có chữ giá) cũng là giá âm: giá vẫn trống."""
    res = scenario("a1_negative_word")
    assert _listing(res)["price_vnd"] is None, \
        f"'giá -5tr' bị nhận thành {_listing(res)['price_vnd']:,.0f} đ"


def test_a1_guard_positive_price_reply_still_saved():
    """Bảo vệ: '13tr' trả lời thẻ vẫn ghi 13.000.000 và tóm tắt hiện 13tr."""
    res = scenario("a1_positive")
    assert _listing(res)["price_vnd"] == 13_000_000
    assert any("13tr" in t for t in _reply_texts(res))


def test_a1_guard_shared_rule_rejects_negative_for_web():
    """Bảo vệ luật dùng chung mini app: update_listing_field từ chối chuỗi giá âm, nhận '13tr'."""
    shared = scenario("a1_shared_rule")["state"]["shared"]
    assert shared["-5 triệu"].startswith("FieldError"), shared
    assert shared["-5000000"].startswith("FieldError"), shared
    assert shared["13tr"] == "ok", shared


# ---- A2 (phụ thuộc Q-A2) --------------------------------------------------------
def test_a2_missing_price_asked_when_summary_shown():
    """[Q-A2] Forward bài không giá: ngay lúc hiện tóm tắt, bot hỏi giá thành câu riêng."""
    texts = [e["text"] for e in bot_after(scenario("a2_noprice_summary"))]
    assert _price_question(texts), \
        "tin thiếu giá chỉ có dòng 'Giá: còn thiếu', không có câu hỏi giá"


def test_a2_missing_price_asked_after_save():
    """[Q-A2] Bấm lưu khi còn thiếu giá: giá được hỏi thành câu riêng, không chỉ nằm trong
    danh sách 'Căn còn thiếu: ...' kèm nút mở form."""
    res = scenario("a2_noprice_save")
    assert _price_question(_reply_texts(res)), \
        "sau khi bấm lưu, giá chỉ nằm trong danh sách còn thiếu, không có câu hỏi giá"


def test_a2_guard_price_known_no_price_question():
    """Bảo vệ: bài đã có giá thì không hỏi giá."""
    texts = [e["text"] for e in bot_after(scenario("a2_withprice_summary"))]
    assert any("12tr" in t for t in texts), "tóm tắt mất giá 12tr"
    assert _price_question(texts) is None, f"hỏi giá dù bài đã có giá: {_price_question(texts)!r}"


def test_a2_guard_missing_price_keeps_listing_unpriced_and_draft():
    """Bảo vệ: bài thiếu giá không bị tự gán giá và chưa được đăng khi bấm lưu."""
    res = scenario("a2_noprice_save")
    row = _listing(res)
    assert row["price_vnd"] is None
    assert row["status"] == "draft", f"bài thiếu giá đã thành {row['status']}"
