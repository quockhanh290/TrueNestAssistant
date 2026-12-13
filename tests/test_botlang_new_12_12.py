"""BROKER-EN 12/12 (Khanh duyet bang bang-en-tinh-nang-moi-12-12.md): cau bot moi qua core.bot_text_en.to_en, cau Viet giu
nguyen khi broker khong chon en, va dieu 2.1 ban EN nhanh on_rent (LE-06) co du so. «client introduction fee» ->
«referral fee» o cac cau moi (Khanh quyet)."""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "consent"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from consent_harness import NEWB, rw  # noqa: E402,F401
from deal30_harness import h, setting  # noqa: E402,F401

RENT_LINE = "💰 Anh chuyển phí giới thiệu (25% một tháng tiền nhà) giúp em nhé:"
# (Vietnamese as the code sends it, English approved by Khanh)
CASES = [
    (RENT_LINE + "\n\n🏦 Vietcombank 123\n📱 MoMo: 090",
     "💰 Please transfer the referral fee (25% of one month's rent):\n\n🏦 Vietcombank 123\n📱 MoMo: 090"),
    ("💰 Chị chuyển phí platform (30% hoa hồng) giúp em nhé:\n\n🏦 B",
     "💰 Please transfer the platform fee (30% of the commission):\n\n🏦 B"),
    ("Đã ghi nhận giao dịch. Trong giai đoạn thử nghiệm, TrueNest miễn phí giới thiệu khách ạ.",
     "Deal recorded. During the trial period, TrueNest waives the referral fee."),
    ("Đã ghi nhận giao dịch và tổng hoa hồng rồi ạ. Trong giai đoạn thử nghiệm, phí giới thiệu được miễn.",
     "Deal and total commission recorded. The referral fee is waived during the trial period."),
    ("Đã ghi nhận giao dịch. Khoản này không tính phí giới thiệu ạ.",
     "Deal recorded. No referral fee applies to this deal."),
    # FEEMONTH 13/12 (C7, Khanh duyệt nguyên văn): «cho mỗi 12 tháng thuê» / «per 12 months of lease»
    ("💰 <b>Hoa hồng</b>\n\nTheo dõi hoa hồng từ các giao dịch đã chốt. Khách do TrueNest giới thiệu có phí 25% một tháng "
     "tiền nhà cho mỗi 12 tháng thuê; giai đoạn thử nghiệm được miễn.",
     "💰 <b>Commission</b>\n\nTrack commission from closed deals. Clients introduced by TrueNest carry a fee of 25% of "
     "one month's rent per 12 months of lease; it's waived during the trial period."),
    ("💰 <b>Hoa hồng</b>\n\nTheo dõi hoa hồng từ các giao dịch đã chốt. Khách do TrueNest giới thiệu có phí 30% trên hoa hồng "
     "thực nhận; giai đoạn thử nghiệm được miễn.",
     "💰 <b>Commission</b>\n\nTrack commission from closed deals. Clients introduced by TrueNest carry a 30% fee on the "
     "commission received; it's waived during the trial period."),
    ("📊 Bản tin thị trường", "📊 Market bulletin"),
    ("➖ Khách bỏ 1 căn khỏi buổi xem\n\n👤 Mai · Trang cá nhân\n🗑 Đã bỏ: Sunrise\n📅 Buổi 12/12 lúc 09:30 còn 2 căn:\n1. A",
     "➖ The client removed 1 listing from the viewing\n\n👤 Mai · My page\n🗑 Removed: Sunrise\n"
     "📅 Viewing 12/12 at 09:30, 2 listings left:\n1. A"),
    ("➖ Khách bỏ 1 căn khỏi buổi xem\n\n👤 Mai · Trang giới thiệu căn\n📅 Buổi 12/12 còn 2 căn:\n1. A",
     "➖ The client removed 1 listing from the viewing\n\n👤 Mai · Listing page\n📅 Viewing 12/12, 2 listings left:\n1. A"),
    ("Em chưa đăng lại tin này được: anh còn phí quá 7 ngày chưa thanh toán. Thanh toán xong, em đăng tiếp.",
     "I can't repost this listing yet: you have a fee more than 7 days overdue. Once it's paid, I'll post it again."),
    ("Nhập tiền nhà mỗi tháng để tính phí giới thiệu.", "Enter the monthly rent so we can calculate the referral fee."),
    ("Mở phiếu đầy đủ", "Open the full form"),
    ("Tắt logo TrueNest trên ảnh", "Hide the TrueNest logo on photos"),
    ("Báo cáo hiệu quả căn và trang", "Listing and page performance report"),
    ("Hiện không còn căn nào của anh phù hợp với khách này.", "None of your listings match this client right now."),
    # FEEMONTH 13/12 (C7): the re-consent notice carries the same tail
    ("TrueNest cập nhật Điều khoản từ ngày 12/12: phí giới thiệu khách 25% một tháng tiền nhà cho mỗi 12 tháng thuê; thời "
     "gian tính phí 30 ngày. Anh bấm «Đọc và đồng ý» để tiếp tục nhận khách TrueNest mới. Khách đang dở luồng giữ điều "
     "khoản cũ.",
     "TrueNest is updating its Terms from 12/12: referral fee 25% of one month's rent per 12 months of lease; fee period "
     "30 days. Tap “Read and accept” to keep getting new TrueNest clients. Clients already in progress stay on the "
     "previous terms."),
    # FEEMONTH 13/12 (C8, Khanh duyệt nguyên văn): the payment line of a by-month deal names its lease months
    ("💰 Anh chuyển phí giới thiệu (25% một tháng tiền nhà, hợp đồng 3 tháng) giúp em nhé:\n\n🏦 Vietcombank 123",
     "💰 Please transfer the referral fee (25% of one month's rent, 3-month lease):\n\n🏦 Vietcombank 123"),
]


@pytest.mark.parametrize("vi,en", CASES)
def test_new_bot_sentence_reads_the_approved_english(vi, en):
    from core.bot_text_en import to_en
    assert to_en(vi) == en


def test_new_sentences_say_referral_fee_not_introduction_fee():
    from core.bot_text_en import to_en
    for vi, _en in CASES:
        assert "introduction fee" not in to_en(vi)


@pytest.mark.parametrize("vi,en", CASES[:6])
def test_vietnamese_broker_keeps_the_vietnamese(rw, vi, en):
    from tgkit import lang_request
    from telegram.request._requestdata import RequestData
    from telegram.request._requestparameter import RequestParameter as R
    rw.named_broker(NEWB)
    assert lang_request.rewrite("sendMessage", RequestData([R.from_input("chat_id", NEWB), R.from_input("text", vi)])) is None


def test_english_clause_2_1_on_rent_has_by_month_formula_and_renewal(h):
    """FEEMONTH 13/12 (C2, Khanh duyệt nguyên văn) replaces floor / cap / half fee: the levels set below stay on the
    admin page but no longer reach the clause."""
    from db import broker_terms
    setting("TRUENEST_FEE_ON_RENT", True)
    setting("TRUENEST_FEE_FLOOR_VND", 800_000)
    setting("TRUENEST_FEE_CAP_VND", 20_000_000)
    setting("TRUENEST_FEE_SHORT_LEASE_MONTHS", 4)
    setting("TRUENEST_FEE_MAX_SHARE", 0.2)
    text = "\n".join(c["text"] for a in broker_terms.articles(lang="en") for c in a["clauses"])
    # TERMS1212 mục 4 (Khanh 12/12): English money uses thousands commas, like the Premium price
    assert ("of one month's rent as listed on TrueNest, multiplied by the lease months and divided by 12. A lease with no "
            "months recorded counts as 12 months; for example, a 6-month lease pays half that amount and a 24-month lease "
            "pays twice. A renewal of the lease with that client is charged like a new transaction, on the renewal "
            "months,") in text
    assert "The fee is rounded down to a multiple of 100,000 ₫." in text
    assert "800,000" not in text and "20,000,000" not in text and "half fee" not in text
    assert "client introduction fee" not in text.split("you pay TrueNest a referral fee")[1].split(chr(10))[0]
