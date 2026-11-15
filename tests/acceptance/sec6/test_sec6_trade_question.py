"""SEC6 section 3, M17a hole: a broker ASKING about a sale price / a valuation / a bank loan is off-topic trade talk
(Khanh 11/11: broker asks buy/sell/valuation/loan = off topic) and must NOT get the "sale ad" refusal, even when the
message carries a phone number.  A real sale ad (phone number, no question) keeps its own sale refusal.

Why this file: mutation M17a (drop _ASKING in broker_offtopic.is_trade_talk) stayed green, because every question in
test_sec6_broker_offtopic.py has no phone number, so `not _PHONE_SEEN` already returns True.  The question rule only
matters when a phone number is present; QUESTION_WITH_PHONE pins it.

ACCEPTANCE FILE (R21): do not edit/skip/xfail.  Spec: tests/acceptance/sec6/spec.md section 3.
"""
import pytest

from sec6_harness import broker_says, need, redirects

# questions, no phone number (vi + en, with "?" and with only a question word)
QUESTION_NO_PHONE = [
    "Căn hộ Monarchy 2PN chủ nhà để giá bán bao nhiêu tỷ vậy em?",
    "Em định giá giúp anh căn nhà kiệt Hà Bổng bán được bao nhiêu",
    "Vay ngân hàng mua căn 3 tỷ thì mỗi tháng trả bao nhiêu",
    "How much would my client's villa in An Thuong sell for?",
    "How much can my client borrow from the bank to buy that apartment",
]
# questions WITH a phone number: only the question rule keeps these off topic (kills M17a)
QUESTION_WITH_PHONE = [
    "Khách anh 0905 123 456 muốn mua căn Monarchy, giá bán bao nhiêu tỷ em?",
    "Chủ nhà 0935 222 333 muốn bán nhà kiệt Lê Duẩn, em định giá giúp anh bao nhiêu",
    "My client 0905 123 456 wants to buy the villa, how much is the sale price",
    "Client 0912 345 678 asks: what bank loan can he get to buy a 3 billion house?",
]
SALE_AD = "Bán nhà 3 tầng kiệt Lê Duẩn, Hải Châu, 80m2, giá 5,2 tỷ, sổ hồng chính chủ. LH 0905 123 456"
SALE_REASON_WORDS = "bài đăng bán"


@pytest.mark.parametrize("text", QUESTION_NO_PHONE + QUESTION_WITH_PHONE)
def test_trade_question_is_offtopic(text):
    assert need("moderation.broker_offtopic", "is_trade_talk")(text) is True, text
    assert need("moderation.broker_offtopic", "is_offtopic")(text) is True, text


def test_real_sale_ad_is_not_trade_talk():
    assert need("moderation.broker_offtopic", "is_trade_talk")(SALE_AD) is False
    assert need("moderation.broker_offtopic", "is_offtopic")(SALE_AD) is False


@pytest.mark.parametrize("text", QUESTION_WITH_PHONE[:1] + QUESTION_WITH_PHONE[2:3] + QUESTION_NO_PHONE[:1])
def test_bot_redirects_trade_question_not_sale_refusal(monkeypatch, tmp_path, text):
    got, n_strikes, n_off, n_spam, net = broker_says(monkeypatch, tmp_path, text)
    sent = [m["text"] for m in got]
    assert any(r in s for s in sent for r in redirects()), f"câu hỏi mua bán phải nhận câu chuyển hướng: {sent!r}"
    assert not any(SALE_REASON_WORDS in s for s in sent), f"câu hỏi không phải bài rao bán: {sent!r}"
    assert n_off == 1 and n_spam == 0 and net == []


def test_bot_gives_real_sale_ad_the_sale_refusal(monkeypatch, tmp_path):
    got, n_strikes, n_off, n_spam, net = broker_says(monkeypatch, tmp_path, SALE_AD)
    sent = [m["text"] for m in got]
    assert any(SALE_REASON_WORDS in s for s in sent), f"bài rao bán thật phải nhận câu từ chối bài bán: {sent!r}"
    assert not any(r in s for s in sent for r in redirects()), f"bài rao bán không nhận câu lạc đề: {sent!r}"
    assert n_off == 0 and net == []
