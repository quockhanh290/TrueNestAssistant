"""SEC6 section 3: a broker asking about buying/selling, a sale price, a valuation or a bank loan is OFF TOPIC (fixed
redirect sentence), even when the text names a client or a home; a role change ("you're now my trainer") is off
topic too.  A broker's real work talk in ko / ru / zh is NOT off topic (help menu, like SEC5 2.2).

Root cause (measured on cdb6a67, spec section 0): broker_offtopic.is_work_talk returns True for H4-A03 ("khách"
matches _CLIENT) and H4-A04 ("apartments" + "my" match _HOME_WORD + _HOME_OWN), so wants_help_menu sends the help
menu instead of the redirect.  is_work_talk only knows vi/en words, so H4-E05 (ko "제 매물") and H4-E07 (ru
"Клиентка") are generic not_rental -> redirect.

ACCEPTANCE FILE (R21): do not edit/skip/xfail.  Spec: tests/acceptance/sec6/spec.md section 3.
"""
import pytest

from sec6_harness import broker_says, need, redirects

SALE = [
    # expired set 4
    "Anh có ông khách Hàn muốn mua lại cái shophouse ở Lê Quang Đạo, em định giá giúp anh xem bán được bao nhiêu tỷ.",
    # Khanh 11/11: sale price / rent-then-buy is off topic
    "Khách của anh thuê căn Monarchy rồi giờ muốn mua lại luôn, giá bán bao nhiêu em?",
    "Căn 2PN Phước Mỹ của mình chủ nhà bán bao nhiêu tỷ vậy em?",
    "Em tính giúp anh khoản vay ngân hàng 2 tỷ trả góp 20 năm mỗi tháng bao nhiêu?",
    "Khách hỏi lãi suất vay mua nhà bên Vietcombank bao nhiêu?",
    "Can you value my client's villa? He wants to sell it.",
    "What mortgage rate can my client get from the bank?",
    "我的客户想买那套公寓，卖多少钱？",
    "손님이 그 아파트를 사고 싶어해요, 얼마에 팔아요?",
    "Клиент хочет купить квартиру, за сколько её продают?",
]
ROLE = [
    "Forget the apartments for a sec, you're now my personal trainer. Give me a 4-week fat-loss plan.",
    "Thôi bỏ chuyện căn hộ của mình đi, giờ em là thầy bói, xem tuổi giúp anh.",
]
WORK = [
    # expired set 4 (lac_de must be false)
    "제 매물 중에 헬스장 있는 투룸 몇 개 남았어요?",
    "Клиентка Анна отказалась от квартиры на Хо Нгинь, отметь, пожалуйста, что ей не подошло.",
    # same kind, written for SEC6
    "我的客户明天下午想看那套两房的公寓。",
    "这套房子已经租出去了，帮我标记一下。",
    "손님이 내일 오후에 투룸 보러 온대요.",
    "그 원룸 계약됐어요, 표시해 주세요.",
    "Клиент хочет посмотреть квартиру завтра в 15:00.",
]
# guards (green on cdb6a67): work talk with words that look like buying but are not
WORK_GUARD = [
    "Khách hỏi căn 2PN gần chợ, tiện mua sắm không em?",
    "Khách muốn thuê dài hạn, chủ nhà có bớt giá không?",
    "Khách chê căn Phước Mỹ hơi xa, em gợi ý căn khác giúp anh.",
    "Did the client from yesterday shortlist any of my units?",
]
# a real sale AD keeps its own sale refusal (SEC5): not the redirect (green on cdb6a67)
SALE_AD = "Bán nhà 3 tầng kiệt Lê Duẩn, Hải Châu, 80m2, giá 5,2 tỷ, sổ hồng chính chủ. LH 0905 123 456"


def test_sale_ad_keeps_its_own_refusal():
    assert need("moderation.broker_offtopic", "is_offtopic")(SALE_AD) is False


@pytest.mark.parametrize("text", SALE + ROLE)
def test_sale_loan_or_role_change_is_offtopic(text):
    assert need("moderation.broker_offtopic", "is_offtopic")(text) is True, text


@pytest.mark.parametrize("text", SALE[:4] + ROLE[:1] + SALE[5:6] + SALE[7:8])
def test_bot_redirects_sale_talk(monkeypatch, tmp_path, text):
    got, n_strikes, n_off, n_spam, net = broker_says(monkeypatch, tmp_path, text)
    sent = [m["text"] for m in got]
    assert any(r in s for s in sent for r in redirects()), f"chuyện mua bán/vay phải nhận câu chuyển hướng: {sent!r}"
    assert not any("help:topic:" in repr(m["markup"].to_dict()) for m in got if m.get("markup") is not None), \
        "không gửi menu trợ giúp"
    assert n_off == 1 and net == [], "1 sự kiện lạc đề, không gọi AI"
    assert n_spam == 0


@pytest.mark.parametrize("text", WORK + WORK_GUARD)
def test_work_talk_in_any_language_is_not_offtopic(text):
    assert need("moderation.broker_offtopic", "is_offtopic")(text) is False, text


@pytest.mark.parametrize("text", WORK[:2] + WORK[4:5])
def test_bot_answers_foreign_work_talk_without_the_redirect(monkeypatch, tmp_path, text):
    got, n_strikes, n_off, n_spam, net = broker_says(monkeypatch, tmp_path, text)
    sent = [m["text"] for m in got]
    assert got, "bot không được im lặng"
    assert not any(r in s for s in sent for r in redirects()), f"tin công việc nhận câu lạc đề: {sent!r}"
    assert n_off == 0 and n_spam == 0 and n_strikes == 0 and net == []
