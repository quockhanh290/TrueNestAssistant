"""ACCEPTANCE FILE (rule R21): do not edit, rename, skip or xfail anything here.

DUTDIEM (Khanh 11/11 "làm luôn cho dứt điểm"): hai chỗ CHATFIX còn lệch.
E1  Đường GÕ TAY từ chối tin không phải cho thuê (bot.py): hai đột biến SỐNG trong .coord/chatfix/mutations.md
    C1m2 bỏ nút về trang chính, D1m3 vẫn tính lỗi rác cho tin tuyển dụng. Test này giữ cả hai.
E2  Từ khoá rác chặn nhầm tin cho thuê thật. Đo 8.076 tin Nhà Tốt (C:\tmp\geolite\audit\posts.json) trên main
    7e5c501: "khuyến mãi" chặn 2 tin cho thuê thật; "việc làm"/"tuyển dụng" chặn 0 nhưng tin tuyển dụng đã có
    bộ nhận riêng (parser.looks_like_job_post, chạy trước). Tin cho thuê có giá thuê + loại nhà không bị chặn vì
    một chữ quảng cáo; tin rác thật và tin tuyển dụng vẫn bị chặn.
Kiểm ý, không kiểm nguyên câu.
"""
from intake import parser as P

from cf_harness import bot_after, buttons, scenario


def _replies(res):
    return [e for e in bot_after(res, res["state"]["mark"]) if e["d"] == "bot"]


# ---- E1: gõ tay -------------------------------------------------------------
def test_e1_typed_refusal_has_back_to_main_button():
    res = scenario("e1_job_typed_x3")
    reps = _replies(res)
    assert reps, "gõ tin tuyển dụng mà bot không trả lời"
    for e in reps:
        assert any(d.startswith("menu:") for _, d in buttons([e])), \
            f"câu từ chối đường gõ tay mất nút về trang chính: {e['text'][:80]!r} {e.get('rows')}"


def test_e1_typed_job_posts_are_not_counted_as_spam():
    res = scenario("e1_job_typed_x3")
    kinds = [x["event_type"] for x in res["state"]["spam"]]
    assert "spam_content" not in kinds, f"3 tin tuyển dụng gõ tay bị ghi lỗi rác: {kinds}"
    texts = [e["text"] for e in _replies(res)]
    assert len(texts) == 3 and all("tuyển dụng" in t for t in texts), \
        f"lần 3 không còn là câu từ chối tin tuyển dụng (bị thay bằng cảnh cáo?): {[t[:60] for t in texts]}"


def test_e1_guard_typed_sale_posts_still_counted():
    """Bảo vệ: chốt không bị tắt hẳn: tin bán gõ tay vẫn ghi lỗi rác."""
    kinds = [x["event_type"] for x in scenario("e1_sale_typed_x3")["state"]["spam"]]
    assert kinds.count("spam_content") >= 1, f"tin bán gõ tay không còn được đếm: {kinds}"


# ---- E2: từ khoá rác ----------------------------------------------------------
REAL_PROMO = [  # hai tin Nhà Tốt thật bị chặn trên main (rút gọn, giữ ý)
    "Đặt trước căn hộ cho thuê- Nhận ưu đãi sốc. Mình có căn hộ cho thuê đường Võ Tự, 1PN 6tr/tháng. "
    "Nhanh tay đặt trước để nhận chương trình khuyến mãi",
    "Cho thuê căn studio nội thất đầy đủ đường Võ Nguyên Giáp. Giá: 7tr/tháng ➡️ 5 triệu/tháng. "
    "Khuyến Mại áp dụng Tháng 9/2026. Lh zl 0901234567",
]
RENTAL_JOB_WORD = ("Cho thuê căn hộ 2PN Hải Châu 10tr/tháng, 70m2, full nội thất, gần trung tâm giới thiệu "
                   "việc làm, tiện đi lại. LH 0901234567")
REAL_SPAM = [
    "Khuyến mãi sốc mỹ phẩm Hàn Quốc giảm giá 50%, inbox ngay để nhận quà",
    "Vay tiền nhanh lãi suất thấp, giải ngân trong ngày, LH 0905555666",
    "Tuyển dụng nhân viên kinh doanh, việc làm ổn định lương 12tr, gửi CV qua zalo 0905555666",
]


def test_e2_rental_with_promo_word_is_accepted():
    for t in REAL_PROMO:
        assert P.intake_verdict(t, photo_context=True)[0] == "listing", (t[:60], P.intake_verdict(t, photo_context=True))
        assert P.intake_verdict(t)[0] == "listing", (t[:60], P.intake_verdict(t))


def test_e2_rental_with_job_word_is_accepted():
    assert P.intake_verdict(RENTAL_JOB_WORD)[0] == "listing", P.intake_verdict(RENTAL_JOB_WORD)


def test_e2_rental_with_promo_or_job_word_reaches_summary_in_chat():
    for name, price in (("e2_rental_promo", "7tr"), ("e2_rental_job_word", "10tr")):
        texts = [e["text"] for e in bot_after(scenario(name)) if e["d"] == "bot"]
        assert any("Loại:" in t and price in t for t in texts), \
            f"{name}: tin cho thuê bị từ chối: {[t[:70] for t in texts]}"


def test_e2_guard_real_spam_and_job_posts_still_refused():
    for t in REAL_SPAM:
        assert P.intake_verdict(t)[0] == "not_rental", (t[:60], P.intake_verdict(t))
        assert P.intake_verdict(t, photo_context=True)[0] == "not_rental", (t[:60], "kèm ảnh")
