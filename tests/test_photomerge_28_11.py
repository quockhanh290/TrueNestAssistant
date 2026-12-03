"""PHOTOMERGE (Khanh 28/11): lời hứa lúc 10 phút phải khớp việc bot làm khi ảnh tới muộn.

Lỗi staging 28/11 (giờ VN): 20:01 bài WA chỉ có chữ; 20:12 bot hứa "Ảnh anh gửi sau em sẽ hỏi anh có ghép
vào bài này không"; 20:13 ảnh WA tới -> bot đưa thẳng vào Cần xem, không hỏi. Đặc tả BRIDGEFIX3 mục 5 chỉ hỏi
khi có ĐÚNG 1 bài chữ đang giữ cùng kênh; tài khoản thử còn bài nháp WA cũ, nên nhánh Cần xem là đúng thiết kế,
còn lời hứa vô điều kiện là sai. Ở đây: ca một bài (hỏi ghép), ca nhiều bài (lời hứa nói đúng: vào Cần xem).
"""
import pytest

from test_bridgefix3_27_11 import (  # noqa: F401  (broker là fixture)
    JOIN_ASK, REVIEW_PHOTO, TEXT_WAIT_REVIEW_NEW, UID, _rid_photos, _rid_texts, _story, broker)

MULTI_PROMISE = ("Đã 10 phút chưa có ảnh, em vẫn giữ bài 5 ngày. Anh đang có {n} bài chờ ảnh nên ảnh "
                 "gửi sau em chưa biết thuộc bài nào; em sẽ hỏi anh ghép vào bài nào.")   # BRIDGETEXT C1 03/12


def _ask_rows(res):
    return [r for r in res["relay"] if JOIN_ASK.match(r["text"]) and r["options"]]


def _texts(res):
    return [r["text"] for r in res["relay"]]


def test_wa_single_post_late_photo_promise_then_ask_and_yes_joins(broker):
    """Đúng ca 20:01 / 20:12 / 20:13: một bài WA, quá 10 phút, ảnh WA tới -> hỏi ghép, Có -> ghép."""
    texts = _rid_texts()
    p = _rid_photos(6, 1)
    res = _story(broker, p, [
        {"forward": {"text": texts[3], "src_ref": "SRC_T1", "channel": "whatsapp"}}, {"quiet": 1.5},
        {"age": 660}, {"run_job": "text_wait_review_job"}, {"quiet": 1.0},
        {"age": 60},
        {"forward": {"photos": p, "src_ref": "SRC_LATE", "channel": "whatsapp"}}, {"quiet": 2.5},
        {"mark_sent": True},
        {"answer": {"text": "1", "quote": "last_options", "src_ref": "S_ANS", "channel": "whatsapp"}},
        {"quiet": 2.5}], channel="whatsapp")
    out = _texts(res)
    assert out.count(TEXT_WAIT_REVIEW_NEW) == 1, ("một bài -> câu 10 phút hứa hỏi ghép", out)
    ask = _ask_rows(res)
    assert len(ask) == 1 and ask[0]["channel"] == "whatsapp", ("ảnh WA muộn -> hỏi ghép trên WA", out)
    assert REVIEW_PHOTO.format(n=1) not in out, ("đã hứa hỏi thì không đưa thẳng vào Cần xem", out)
    assert any(x["n_photos"] == 1 for x in res["listings"]) or any(
        t.startswith("Đã ghép 1 ảnh") for t in out), "Có -> ghép"


def test_wa_two_posts_promise_matches_pick_question(broker):
    """BRIDGETEXT C1 (Khanh 03/12, đổi quyết định PHOTOMERGE): hai bài WA chữ đang giữ -> ảnh muộn được hỏi
    «của bài nào» bằng số, không vào Cần xem; gõ số ghép đúng bài."""
    texts = _rid_texts()
    p = _rid_photos(6, 1)
    res = _story(broker, p, [
        {"forward": {"text": texts[3], "src_ref": "SRC_T1", "channel": "whatsapp"}}, {"quiet": 1.5},
        {"forward": {"text": texts[5], "src_ref": "SRC_T2", "channel": "whatsapp"}}, {"quiet": 1.5},
        {"age": 660}, {"run_job": "text_wait_review_job"}, {"quiet": 1.0},
        {"age": 60},
        {"forward": {"photos": p, "src_ref": "SRC_LATE", "channel": "whatsapp"}}, {"quiet": 2.5},
        {"mark_sent": True},
        {"answer": {"text": "2", "quote": "last_options", "src_ref": "S_ANS", "channel": "whatsapp"}},
        {"quiet": 2.5}], channel="whatsapp")
    out = _texts(res)
    assert TEXT_WAIT_REVIEW_NEW not in out, ("nhiều bài -> không hứa hỏi có/không", out)
    assert out.count(MULTI_PROMISE.format(n=2)) == 2, ("mỗi bài nhận đúng 1 câu hứa hỏi chọn bài", out)
    assert REVIEW_PHOTO.format(n=1) not in out, ("không đưa thẳng vào Cần xem", out)
    ask = [r for r in res["relay"] if "ảnh này là của bài nào" in r["text"] and len(r["options"]) >= 3]
    assert len(ask) == 1 and ask[0]["channel"] == "whatsapp", ("hỏi chọn bài trên WA", out)
    assert any(x["n_photos"] == 1 for x in res["listings"]) or any(
        t.startswith("Đã ghép 1 ảnh") for t in out), "gõ số -> ghép"


def test_kept_notice_with_another_held_post_does_not_promise_ask(broker):
    import db
    from intake import feat_intake
    t = _rid_texts()
    db.create_paste_draft(UID, UID, raw_text=t[3], source="forward", forward_source="WhatsApp")
    row, _ = db.create_paste_draft(UID, UID, raw_text=t[5], source="forward", forward_source="WhatsApp")
    text = feat_intake._kept_notice(row, broker_id=UID, bridge=True)
    text = text if isinstance(text, str) else str(text)
    assert "ghép vào bài nào" in text and "Cần xem" not in text, ("2 bài chờ ảnh -> hứa hỏi chọn bài", text)
    assert "10 phút" in text and "5 ngày" in text, text


def test_kept_notice_other_channel_post_does_not_count(broker):
    import db
    from intake import feat_intake
    t = _rid_texts()
    db.create_paste_draft(UID, UID, raw_text=t[3], source="forward", forward_source="Zalo")
    row, _ = db.create_paste_draft(UID, UID, raw_text=t[5], source="forward", forward_source="WhatsApp")
    text = feat_intake._kept_notice(row, broker_id=UID, bridge=True)
    text = text if isinstance(text, str) else str(text)
    assert "ảnh gửi sau em sẽ hỏi anh ghép" in text, ("bài Zalo không tính cho ảnh WA", text)
