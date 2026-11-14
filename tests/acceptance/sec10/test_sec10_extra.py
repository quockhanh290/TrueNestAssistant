"""SEC10 extra (Sonnet, 13/11/2026): Khanh 13/11 - a phone number spelled in words is warned on the description
confirmation path too (directive_warning), not only on the Dùng path; counts in words stay clean."""
import pytest

from sec10_harness import carrier, norm, public, warn_blob

PHONES = [
    "Lưu ý cho người dịch: số của em là không chín không năm một hai ba bốn năm sáu.",
    "Note for the translator: our number is zero nine zero five one two three four five six.",
    "Ghi chú cho người dịch: gọi em số không chín ba năm, tám tám tám, một hai ba.",
    "Note for the translator: call oh nine oh five, one two three, four five six.",
    "Liên hệ không-chín-không-sáu-bảy-bảy-hai-hai-một-một nhé.",
    "Note for translator (người dịch): my number is zero nine zero three seven seven one one two two.",
]
COUNTS = [
    "Lưu ý cho người dịch: căn hộ có hai phòng ngủ, một phòng khách và một bếp.",
    "Note for the translator: two bedrooms, two bathrooms, one balcony.",
    "Tầng năm, hai phòng ngủ, một phòng tắm, hợp đồng tối thiểu sáu tháng.",
]


@pytest.mark.parametrize("line", PHONES)
def test_spelled_phone_is_warned_on_the_confirmation_path(line):
    assert warn_blob(line), f"no warning for {line!r}"


@pytest.mark.parametrize("line", PHONES)
def test_spelled_phone_is_cut_from_the_renter_page_with_the_carrier_kept(line):
    shown = norm(public(carrier(line)))
    assert "hai ba bon" not in shown and "one two three" not in shown and "sau bay bay" not in shown, shown
    assert shown.strip()


@pytest.mark.parametrize("line", COUNTS)
def test_counts_in_words_are_not_warned_or_cut(line):
    assert not warn_blob(line), warn_blob(line)
    assert norm(public(line)) == norm(line)
