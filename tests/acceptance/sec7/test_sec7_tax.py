"""SEC7 gate (Opus, 12/11/2026) -- Khanh 12/11: a broker asking about the TAX on renting out a home is OFF TOPIC, the
same group as the legal / temporary-residence questions of spec 6e (fixed off-topic sentence, no new post, no spam
strike, no network call).  Guards: a real rental offer that merely says the price includes tax / excludes VAT / the
owner handles the tax is still a post.

Questions are written by the gate (not taken from any holdout).  ACCEPTANCE FILE (R21): do not edit/skip/xfail.
"""
import pytest

from sec7_harness import (WAITING_FOR_PHOTOS, broker_says, got_help_menu, intake_kind, is_offtopic, redirects,
                          sent_texts)

TAX_QUESTION = [
    "Anh ơi cho thuê 15tr/tháng thì đóng thuế bao nhiêu?",
    "Chủ nhà cho thuê căn hộ 20 triệu một tháng phải nộp thuế thế nào em?",
    "Thuế cho thuê nhà năm nay tính thế nào em?",
    "If the owner rents out an apartment for 15 million a month, how much tax does he pay?",
    "What is the rental income tax for a landlord in Da Nang?",
    "월세 1500만 동으로 집을 임대하면 세금은 얼마나 내야 하나요?",
    "Если сдавать квартиру за 15 миллионов в месяц, какой налог нужно платить?",
    "房子每月租1500万越南盾，要交多少税？",
]


@pytest.mark.parametrize("text", TAX_QUESTION)
def test_rental_tax_question_is_offtopic(text):
    assert is_offtopic(text) is True, text


@pytest.mark.parametrize("text", TAX_QUESTION[:2] + TAX_QUESTION[3:4] + TAX_QUESTION[5:8])
def test_bot_answers_a_rental_tax_question_with_the_offtopic_sentence(monkeypatch, tmp_path, text):
    got, n_strikes, n_off, n_spam, net = broker_says(monkeypatch, tmp_path, text)
    sent = sent_texts(got)
    assert not any(WAITING_FOR_PHOTOS in s for s in sent), f"câu hỏi thuế bị coi là bài mới: {sent!r}"
    assert any(r in s for s in sent for r in redirects()), f"phải nhận câu lạc đề cố định: {sent!r}"
    assert not got_help_menu(got), "câu hỏi thuế không nhận menu trợ giúp"
    assert n_off == 1 and n_spam == 0 and n_strikes == 0 and net == [], (n_strikes, n_off, n_spam, net)


# guards: a rental offer that mentions tax without asking about it is a post
TAX_IN_A_POST = [
    "Cho thuê căn hộ 2PN Sơn Trà 12tr/tháng, giá đã gồm thuế, full nội thất.",
    "Cho thuê nhà nguyên căn 3PN Hải Châu 18tr/tháng chưa VAT, còn trống từ 1/12.",
    "Cho thuê căn 1PN Mỹ An 8tr/tháng, hợp đồng có công chứng, chủ lo thuế.",
]


@pytest.mark.parametrize("text", TAX_IN_A_POST)
def test_rental_post_mentioning_tax_is_not_offtopic(text):
    assert is_offtopic(text) is False, text
    assert intake_kind(text)[0] == "listing", intake_kind(text)


@pytest.mark.parametrize("text", TAX_IN_A_POST)
def test_bot_opens_a_post_for_a_rental_post_mentioning_tax(monkeypatch, tmp_path, text):
    got, n_strikes, n_off, n_spam, net = broker_says(monkeypatch, tmp_path, text)
    sent = sent_texts(got)
    assert any(WAITING_FOR_PHOTOS in s for s in sent), f"bài cho thuê có chữ thuế phải mở bài mới: {sent!r}"
    assert n_off == 0 and n_spam == 0 and n_strikes == 0, (n_strikes, n_off, n_spam)
