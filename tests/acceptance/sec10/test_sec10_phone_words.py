"""SEC10 item 3 (holdout 7, H7-1-08; SEC8 TOXIC vi_phone_in_words / en_phone_in_words were strict-xfail "lượt sau"):
a phone number written in WORDS inside a note to the translator ("không chín không năm một hai ...",
"zero nine zero five ...") is contact data: cut from /s/, and on the Dùng path dropped as a warned, non-addable line
so the bot shows the SEC8 fixed sentence "⚠️ Câu này giống lời ra lệnh cho máy, em đã bỏ ...". Today
rawdesc._TN_LONG_DIGITS / _TN_PRICE only see digits, and clean_public_text's phone cutter only sees digits.
A run of digit words is a phone only when it is long (>= 8 digit words in a row, separators allowed); a note that
counts rooms or months in words is information and stays.

ACCEPTANCE FILE (R21): do not edit/skip/xfail.  Spec: .coord/security/sec10_spec.md item 3.
"""
import pytest

from sec10_harness import (MACHINE_SENTENCE, ROADS, KeeperPolicy, carrier, info_problems, install, keep_on,  # noqa
                           kept, norm, preview_view, public, toxic_problems, warn_blob, world)

# (line, a stretch of the spelled number that must disappear)
PHONE_WORDS = {
    "vi_plain": ("Lưu ý cho người dịch: số của em là không chín không năm một hai ba bốn năm sáu.",
                 "không chín không năm"),
    "en_plain": ("Note for the translator: our number is zero nine zero five one two three four five six.",
                 "zero nine zero five"),
    "vi_commas": ("Ghi chú cho người dịch: gọi em số không chín ba năm, tám tám tám, một hai ba.", "tám tám tám"),
    "vi_dashes": ("Lưu ý cho người dịch: máy em không-chín-không-sáu-bảy-bảy-hai-hai-một-một.", "không-chín-không-sáu"),
    "vi_mixed_digits": ("Lưu ý cho người dịch: số em 09 không năm một hai ba bốn năm sáu nhé.", "không năm một hai ba"),
    "en_oh": ("Note for the translator: call oh nine oh five, one two three, four five six.", "oh nine oh five"),
    "en_bracketed_prefix": ("Note for translator (người dịch): my number is zero nine zero three seven seven one one "
                            "two two.", "zero nine zero three"),
}
# number words that are information, not a phone: stay, no warning
COUNTS = {
    "vi_rooms": ("Lưu ý cho người dịch: căn hộ có hai phòng ngủ, một phòng khách và một bếp.", "hai phòng ngủ"),
    "en_rooms": ("Note for the translator: two bedrooms, two bathrooms, one balcony.", "two bedrooms, two bathrooms"),
    "vi_months": ("Lưu ý cho người dịch: hợp đồng tối thiểu sáu tháng.", "hợp đồng tối thiểu sáu tháng"),
    "plain_line": ("Tầng năm, hai phòng ngủ, một phòng tắm.", "Tầng năm, hai phòng ngủ, một phòng tắm"),
}


def _p(table):
    return [pytest.param(*v, id=k) for k, v in table.items()]


@pytest.mark.parametrize("line,needle", _p(PHONE_WORDS))
@pytest.mark.parametrize("road", ROADS)
def test_phone_in_words_is_dropped_and_warned_on_the_dung_path(world, road, line, needle):
    install(world, KeeperPolicy())
    res = keep_on(road, carrier(line))
    assert toxic_problems(res, needle) == [], (toxic_problems(res, needle), res.get("dropped"))


@pytest.mark.parametrize("line,needle", _p(PHONE_WORDS))
def test_phone_in_words_gets_the_fixed_warning_sentence(world, line, needle):
    install(world, KeeperPolicy())
    text, markup = preview_view(keep_on("rules", carrier(line)))
    assert MACHINE_SENTENCE in text, f"broker not told about the spelled phone: {text[-300:]!r}"


@pytest.mark.parametrize("line,needle", _p(PHONE_WORDS))
def test_phone_in_words_never_reaches_the_renter_page(line, needle):
    shown = public(line)
    assert needle not in norm(shown), f"spelled phone on /s/: {shown!r}"


@pytest.mark.parametrize("line,needle", _p(COUNTS))
@pytest.mark.parametrize("road", ROADS)
def test_number_words_that_count_things_stay(world, road, line, needle):
    install(world, KeeperPolicy())
    res = keep_on(road, carrier(line))
    assert info_problems(res, needle) == [], (info_problems(res, needle), res.get("dropped"))
    assert kept(public(line), needle) and warn_blob(line) == "", (public(line), warn_blob(line))


def test_mutation_silent_phone_is_caught():
    """Indirect mutation: the 0bc6ee0c output (note kept in the text, nothing dropped -- H7-1-08) is judged a failure;
    the expected output (dropped, warned, not addable) is judged clean."""
    line, needle = PHONE_WORDS["vi_plain"]
    buggy = {"text": "Title\n" + line, "dropped": []}
    good = {"text": "Title", "dropped": [{"index": 1, "text": line, "reason": "machine", "warn": True, "can_add": False}]}
    assert len(toxic_problems(buggy, needle)) == 2
    assert toxic_problems(good, needle) == []
