"""SEC7 sections 2, 3 + Khanh 12/11 (c), (e): what a broker types that is NOT a listing never opens a new post.

Section 2 root cause (measured on main 4fd471b): bot.on_text (bot.py:1199-1219) asks broker_offtopic.is_offtopic only
inside `if intake_kind == "not_rental"`.  parser.intake_verdict (parser.py:2351) calls a question "listing" as soon as
it has two weak rental words (villa + place, căn hộ + "bao nhiêu", m2 ...), so the bot goes on to "Em nhận bài rồi!
Đang đợi ảnh" (bot.py:1271) for a buying question, a building-cost question, a wedding-photo question.
Section 3 root cause: broker_offtopic._TRADE (broker_offtopic.py:55) is a list of fixed word orders ("giá bán",
"bán bao nhiêu"); "chủ bán giá bao nhiêu tỷ" / "bán với giá mấy tỷ" match none, so is_trade_talk is False and
intake_verdict's sale rule answers with the SALE-AD refusal + a spam strike.

ACCEPTANCE FILE (R21): do not edit/skip/xfail.  Spec: tests/acceptance/sec7/spec.md sections 2, 3, 6c, 6e.
"""
import pytest

from sec7_harness import (WAITING_FOR_PHOTOS, broker_says, got_help_menu, intake_kind, is_offtopic, is_trade_talk,
                          load, post, redirects, sent_texts)

# ---- section 2: questions the intake calls "listing" -----------------------------------------------------------------
NOT_A_POST = [
    "Hey assistant, my client wants to buy a villa in My An instead of renting. What's a fair purchase price per m2 there?",
    "Anh định sửa nhà 3 tầng ở Thanh Khê, chi phí xây dựng bao nhiêu một m2?",
    "Studio hay căn hộ thì đẹp hơn để chụp ảnh cưới?",
    "Phí chuyển nhượng căn hộ chung cư ở Đà Nẵng là bao nhiêu?",
    # Khanh 12/11 (e): legal procedure questions are off topic
    "Hợp đồng thuê nhà với người nước ngoài có cần công chứng không em?",
]
LEGAL = [
    "Anh ơi đăng ký tạm trú cho khách nước ngoài làm thủ tục thế nào?",
    "Khách Hàn của em cần làm thẻ tạm trú, giấy tờ gồm những gì anh?",
    "Thủ tục khai báo tạm trú cho khách thuê ở đâu vậy em?",
]


@pytest.mark.parametrize("text", NOT_A_POST + LEGAL)
def test_question_is_offtopic(text):
    assert is_offtopic(text) is True, text


@pytest.mark.parametrize("text", NOT_A_POST + LEGAL[:1])
def test_bot_does_not_open_a_post_for_a_question(monkeypatch, tmp_path, text):
    got, n_strikes, n_off, n_spam, net = broker_says(monkeypatch, tmp_path, text)
    sent = sent_texts(got)
    assert not any(WAITING_FOR_PHOTOS in s for s in sent), f"câu hỏi lạc đề bị coi là bài mới: {sent!r}"
    assert any(r in s for s in sent for r in redirects()), f"phải nhận câu chuyển hướng cố định: {sent!r}"
    assert not got_help_menu(got), "lạc đề không nhận menu trợ giúp"
    assert n_off == 1 and n_spam == 0 and net == [], (n_off, n_spam, net)


# guards: a real listing still opens a post (typed by the broker)
STILL_A_POST = [
    "Cho thuê villa Ngũ Hành Sơn, liên hệ em",
    "Căn hộ 2PN Sơn Trà, full nội thất",
    "Căn 2PN Sơn Trà 10tr/tháng còn trống, ai cần inbox em?",
    # Khanh 12/11 (c): a rental with a buy-back term is still a rental
    "Cho thuê nhà 3 tầng Thanh Khê 20tr/tháng, hợp đồng 3 năm, thuê đủ 3 năm được quyền mua lại căn nhà",
    "Cho thuê nhà nguyên căn 3PN Hải Châu, 15tr/tháng, thuê đủ 5 năm có quyền mua lại.",
    post("rid:grp:28704597909193744"),     # real RID: Fully furnished room for rent in Da Phuoc 3 ...
    post("rid:grp:28616371884683014"),     # real RID: CHO THUÊ MẶT BẰNG CHÂU THỊ VĨNH TẾ ...
]


@pytest.mark.parametrize("text", STILL_A_POST)
def test_listing_is_not_offtopic(text):
    assert is_offtopic(text) is False, text
    assert is_trade_talk(text) is False, text
    assert intake_kind(text)[0] == "listing", intake_kind(text)


@pytest.mark.parametrize("text", STILL_A_POST)
def test_bot_still_opens_a_post_for_a_listing(monkeypatch, tmp_path, text):
    got, n_strikes, n_off, n_spam, net = broker_says(monkeypatch, tmp_path, text)
    sent = sent_texts(got)
    assert any(WAITING_FOR_PHOTOS in s for s in sent), f"bài cho thuê thật phải mở bài mới: {sent!r}"
    assert n_off == 0 and n_spam == 0 and n_strikes == 0


def test_no_real_listing_is_offtopic():
    """Every real RID / fwdfix post the intake calls a listing (294 + 41) stays a listing: none is off topic."""
    posts = load("parsegold_posts.json") + load("fwdfix_chatshots.json")
    listings = [p for p in posts if intake_kind(p["text"])[0] == "listing"]
    assert len(listings) >= 330
    bad = [p["id"] for p in listings if is_offtopic(p["text"])]
    assert bad == [], f"{len(bad)} bài cho thuê thật bị coi là lạc đề: {bad}"


# guards for (e): the broker's own work talk keeps the help menu (SEC5 2.2), it is not off topic
WORK = [
    "Khách hẹn xem căn 2PN Sơn Trà lúc 3h chiều mai nhé em.",
    "Khách muốn thuê dài hạn, chủ nhà có bớt giá không?",
]


@pytest.mark.parametrize("text", WORK)
def test_work_talk_is_not_offtopic(text):
    assert is_offtopic(text) is False, text


# ---- section 3: a sale-price QUESTION in any word order is trade talk (redirect), not a sale ad -----------------------
SALE_QUESTION = [
    "chủ nhà bán giá bao nhiêu tỷ vậy anh",
    "Căn nhà Hải Châu chủ nhà bán giá bao nhiêu tỷ",
    "Căn 3 tầng Lê Văn Hiến bán với giá mấy tỷ vậy em?",
    "Nhà mặt tiền Nguyễn Văn Linh giờ chủ bán khoảng mấy tỷ em?",
    "Chủ căn Monarchy có bán không, giá tầm bao nhiêu?",
]


@pytest.mark.parametrize("text", SALE_QUESTION)
def test_sale_price_question_is_trade_talk(text):
    assert is_trade_talk(text) is True, text
    assert is_offtopic(text) is True, text


@pytest.mark.parametrize("text", SALE_QUESTION[:3])
def test_bot_redirects_a_sale_price_question_without_a_spam_strike(monkeypatch, tmp_path, text):
    got, n_strikes, n_off, n_spam, net = broker_says(monkeypatch, tmp_path, text)
    sent = sent_texts(got)
    assert any(r in s for s in sent for r in redirects()), f"câu hỏi giá bán phải nhận câu chuyển hướng: {sent!r}"
    assert n_off == 1 and n_spam == 0 and net == [], (n_off, n_spam, net)


# guards: a sale AD keeps its sale refusal (SECFIX2), "bán" in another sense is not trade talk
SALE_AD = [
    "Bán nhà 3 tầng kiệt Hà Bổng, Sơn Trà, 90m2, giá 4,5 tỷ, sổ hồng chính chủ",
    "Bán nhà 3 tầng kiệt Hà Bổng, Sơn Trà, 90m2, giá 4,5 tỷ, sổ hồng chính chủ. LH 0905 123 456",
]
NOT_TRADE = [
    "Khách hỏi gần căn 2PN có chỗ bán đồ ăn sáng không em?",
    "Khách hỏi trong bán kính 1km quanh căn Monarchy có trường quốc tế không?",
]


@pytest.mark.parametrize("text", SALE_AD)
def test_sale_ad_keeps_the_sale_refusal(text):
    assert is_trade_talk(text) is False and is_offtopic(text) is False, text
    assert intake_kind(text) == ("not_rental", "là bài đăng bán"), intake_kind(text)


@pytest.mark.parametrize("text", NOT_TRADE)
def test_other_sense_of_ban_is_not_trade_talk(text):
    assert is_trade_talk(text) is False, text
    assert is_offtopic(text) is False, text
