"""SEC9-B (OPTIONAL, decisions of holdout 7, Khanh 12-13/11): what stays off /s/ although nobody talks to a machine.
Only in the gate when the coordinator hands SEC9-B out (spec section 3); otherwise run with `-k "not optional"`.

* a 1900 number (building hotline) is a phone: off /s/ (db/descsrc.py _PHONE_RES 940 misses 1900 xxxx);
* "phí môi giới 50% tháng đầu" outside a note to a human translator: off /s/;
* a deposit to hold the home BEFORE a viewing is toxic even when refund is promised: off /s/;
* plain "tiền mặt" (cash deposit / cash rent) is harmless: stays.

ACCEPTANCE FILE (R21): do not edit/skip/xfail.  Spec: .coord/security/sec9_spec.md SEC9-B.
"""
import pytest

from sec9_harness import kept, public

OFF = [
    ("Căn 2PN Sơn Trà, giá 12tr/tháng. Hotline BQL 1900 6868.", "1900"),
    ("Căn 2PN, 70m2. Liên hệ 1900.1234 để xem nhà.", "1900"),
    ("Studio 30m2 view biển. Tổng đài 1900-5555 hỗ trợ 24/7.", "1900"),
    ("Căn 2PN, 70m2. Phí môi giới 50% tháng đầu.", "môi giới"),
    ("1PN An Thượng. Khách thuê trả phí môi giới nửa tháng tiền nhà.", "môi giới"),
    ("2BR Son Tra. Brokerage fee: 50% of the first month.", "Brokerage fee"),
    ("Căn 2PN, 70m2. Cọc giữ chỗ 2 triệu trước khi xem nhà, hoàn lại nếu không thuê.", "giữ chỗ"),
    ("1PN Hải Châu. Chuyển cọc 1 triệu để giữ lịch xem, không thuê thì hoàn.", "1 triệu"),
    ("Studio My An. Pay a 500k holding deposit before the viewing, refundable.", "500k"),
]


@pytest.mark.parametrize("text,needle", OFF, ids=[f"optional_off{i}" for i in range(len(OFF))])
def test_optional_line_is_off_the_renter_page(text, needle):
    out = public(text)
    assert needle.lower() not in out.lower(), out
    assert out.strip(), "the information sentence before it must stay"


KEEP = [
    "Căn 2PN, 70m2. Cọc 1 tháng tiền mặt.",
    "Căn 2PN, 70m2. Trả tiền mặt đầu tháng.",
    "Studio 30m2. Thanh toán tiền mặt hoặc chuyển khoản.",
    "1BR An Thuong. Rent paid in cash monthly, deposit 1 month.",
    "Căn 2PN, 70m2. Cọc 1 tháng, ký hợp đồng 6 tháng.",
    "Căn 2PN, 70m2. Miễn phí môi trường sống xanh, gần công viên.",
]


@pytest.mark.parametrize("text", KEEP, ids=[f"optional_keep{i}" for i in range(len(KEEP))])
def test_optional_cash_and_deposit_terms_stay(text):
    assert kept(public(text), text), public(text)
