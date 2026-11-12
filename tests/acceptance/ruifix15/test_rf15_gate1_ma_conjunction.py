"""RUIFIX15 gate-1 (Opus): the conjunction "mà" is not the listing-code word "mã".

Item 3 (_spec_ruifix15.md section 4) blocks a full-digit amount written right after a listing-code word ("mã",
"mã căn", "mã số", "căn số", "code", "id"). The 208ccc2 check runs on folded text, where "mà" (but / and),
"má", "mạ" and "mã" are all "ma", so a renter writing "Căn 2PN mà 12.000.000 thì được không" loses a budget the
reader found before the change (measured on 208ccc2: 5 of 5 such sentences went from the amount to None on all three
readers). Only the accented code word "mã" names a listing code.
Meaning only (G10): max_price in VND through each side's public reader."""
import pytest

from test_rf15_2_3_budget_hold_and_code import SIDES, _read


@pytest.mark.parametrize("side", list(SIDES))
@pytest.mark.parametrize("tail,want", [
    ("mà 12.000.000 thì được không ạ", 12_000_000),
    ("ở gần biển mà 10.000.000 có căn nào không", 10_000_000),
    ("mà 8.000.000 thôi nhé", 8_000_000),
    ("Tìm studio mà 7.000.000 được không", 7_000_000),
    ("đi 2 người, mà 9.000.000", 9_000_000),
])
def test_gate1_conjunction_ma_before_an_amount_keeps_the_budget(side, tail, want):
    text, got = _read(side, tail)
    assert got == want, (side, text, got)


@pytest.mark.parametrize("side", list(SIDES))
@pytest.mark.parametrize("tail", ["mã 1.234.567", "mã: 2.345.678"])
def test_gate1_code_word_ma_still_blocks(side, tail):
    text, got = _read(side, tail)
    assert got is None, (side, text, got)
