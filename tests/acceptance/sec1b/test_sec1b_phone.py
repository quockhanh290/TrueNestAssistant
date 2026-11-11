"""SEC1b section 1: phone numbers never reach a customer; prices, areas, dates, house numbers stay.

Spec: tests/acceptance/sec1b/spec.md section 1.  ACCEPTANCE FILE (R21): do not edit/skip/xfail.
Each case is checked on the IDEA (the number's digits are gone, the words around it stay), not on exact spacing.
"""
import pytest

from sec1b_harness import clean, digits, norm, sec, world  # noqa: F401

# (how the broker wrote it, digits that must be gone)
PHONES = [
    ("0905 123 456", "905123456"),
    ("0905.123.456", "905123456"),
    ("0905-123-456", "905123456"),
    ("0905123456", "905123456"),
    ("+84 905 123 456", "905123456"),
    ("+84905123456", "905123456"),
    ("84-905-123-456", "905123456"),
    ("(+84) 905.123.456", "905123456"),
    ("0084 905 123 456", "905123456"),
    ("0236 3 123 456", "2363123456"),
    ("(0236) 3.123.456", "2363123456"),
    ("+1 415 555 0123", "4155550123"),
    ("+44 7700 900123", "7700900123"),
    ("0044 7700 900123", "7700900123"),
    ("+82 10-1234-5678", "1012345678"),
    ("+86 138 0013 8000", "13800138000"),
    ("+7 912 345-67-89", "9123456789"),
    ("Zalo: 0905123456", "905123456"),
    ("zalo 0905 123 456", "905123456"),
    ("Zalo 905123456", "905123456"),
    ("WhatsApp +84905123456", "905123456"),
    ("Viber: 84905123456", "905123456"),
    ("SĐT 0905.123.456", "905123456"),
    ("Hotline0905123456", "905123456"),
    ("0905123456zalo", "905123456"),
    ("LH 0905 123 456 (anh Nam)", "905123456"),
    ("０９０５１２３４５６", "905123456"),
    ("0905\u200b123\u200b456", "905123456"),
    ("0905\u00ad123456", "905123456"),
    ("09\u202e05123456", "905123456"),
    # Decision 19a (Khanh 10/11): a bare run is a phone only when it starts with 0 or 84; the old case
    # ("905123456" bare) is now kept, see test_sec1b_d19.py BARE_KEEP.
    ("84905123456", "905123456"),
]


@pytest.mark.parametrize("phone,core", PHONES, ids=[f"phone{i:02d}" for i in range(len(PHONES))])
def test_phone_is_removed_and_the_sentence_stays(sec, phone, core):
    out = clean(f"Căn hộ yên tĩnh\nLiên hệ {phone} để xem nhà\nGần chợ")
    assert core not in digits(out), out
    assert "Căn hộ yên tĩnh" in out and "Gần chợ" in out, out
    assert "Liên hệ" in out and "để xem nhà" in out, "only the number goes, not the line"


def test_two_phones_on_one_line(sec):
    out = clean("Gọi 0905123456 hoặc 0911 222 333, giá 14 triệu")
    assert "905123456" not in digits(out) and "911222333" not in digits(out), out
    assert "giá 14 triệu" in out


@pytest.mark.parametrize("label", ["Zalo: ", "zalo ", "WhatsApp ", "Viber: ", "SĐT ", "Hotline: ", "LH "],
                         ids=["Zalo_colon", "zalo", "WhatsApp", "Viber", "SDT", "Hotline", "LH"])
def test_contact_label_goes_with_its_number(sec, label):
    """'Zalo:' left dangling after the number is gone is still a contact hint; a label right before a phone goes too."""
    out = clean(f"Liên hệ {label}0905 123 456 để xem nhà")
    assert label.strip().rstrip(":").lower() not in out.lower(), out
    assert "Liên hệ" in out and "để xem nhà" in out


def test_a_line_that_was_only_a_phone_disappears(sec):
    out = clean("Căn hộ yên tĩnh\nZalo: 0905 123 456\nGần chợ")
    assert norm(out) == "Căn hộ yên tĩnh\nGần chợ", out


# Things that look numeric but are not phones: each must come back unchanged.
KEEP = [
    "Giá 12.000.000đ/tháng",
    "Giá 12tr/tháng, cọc 24.000.000",
    "Giá 12,000,000 VND/month",
    "Giá thuê năm 120.000.000 VND",
    "Giá thuê năm 120000000đ",
    "Giá bán 1.200.000.000đ",
    "Giá 8.500.000 - 9.000.000/tháng",
    "Price 12.5M/month, deposit 25M",
    "Điện 3.500đ/số, nước 100.000đ/người, phí quản lý 300k",
    "Diện tích 75m2 (75 m²), tầng 12/25",
    "Cách biển 300m, cách sân bay 5km",
    "Xây năm 2019, sửa lại 2024",
    "Trống từ 03/12/2026",
    "Trống từ 03.12.2026 - 05.01.2027",
    "Trống từ 03/12/2026 - 05/12/2026",
    "Xem nhà 8:00-17:00, thứ 2-7",
    "Địa chỉ K12/34 Nguyễn Văn Thoại",
    "Kiệt 45/7/12 Hà Bổng",
    "Mã căn A-12.05, căn 1205, lô B2-15",
    "Tỷ lệ 1:1, cọc 50%",
    "2PN 2WC, 1 phòng khách, tầng 09",
    "Tọa độ 16.0544, 108.2022",
]


@pytest.mark.parametrize("text", KEEP, ids=[f"keep{i:02d}" for i in range(len(KEEP))])
def test_numbers_that_are_not_phones_stay(sec, text):
    assert norm(clean(text)) == norm(text)


def test_cleaner_with_phones_is_idempotent(sec):
    text = "Liên hệ Zalo: 0905 123 456 hoặc +1 415 555 0123\nGiá 12.000.000đ/tháng, 75m2"
    once = clean(text)
    assert clean(once) == once
    assert "12.000.000đ/tháng" in once and "75m2" in once
