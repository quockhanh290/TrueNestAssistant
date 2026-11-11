"""RUIFIX12 gate-1 (Opus, 11/11/2026) - two holes in B6 (full-digit budgets) found on 346d126.

1) A full-digit budget followed by a comma or a full stop is not read (renter and broker). The full-digit loop of
   client_request._budgets matches r"(\d{1,3}(?:[., \t]\d{3})+|\d{7,})(?![\d.,])": the closing look-ahead refuses
   "12.000.000," and "12.000.000." so "ngân sách 12.000.000, ở 2 người" gives no budget (measured: None on both sides;
   "ngân sách 12tr, ở 2 người" and "ngân sách 12.000.000đ, ở 2 người" give 12tr). A comma after the budget is the
   ordinary way a request goes on, so B6 is not met until this reads.
2) Cue words before an unseparated amount ("dưới 12000000") were untested: removing "duoi" from
   client_request._full_digit_cue left all 68 B6 tests green, because the bare x.xxx.xxx cue (c) covers every
   grouped form. These rows pin cue (b) (spec section 4).
Meaning only (G10): the max budget in VND through each side's public reader (same readers as test_rf12_6)."""
import pytest

from test_rf12_6_budget_digits import M12, SIDES


@pytest.mark.parametrize("side", list(SIDES))
@pytest.mark.parametrize("tail", ["ngân sách 12.000.000, ở 2 người", "dưới 12.000.000. Cần ở ngay",
                                  "12.000.000, ở 2 người", "ngân sách 12,000,000, ở 2 người",
                                  "ngân sách 12.000.000, sđt 0905.123.456"])
def test_g1_full_digit_budget_before_punctuation_is_read(side, tail):
    template, read = SIDES[side]
    text = template.format(tail)
    assert read(text) == M12, (side, text, read(text))


@pytest.mark.parametrize("side", list(SIDES))
@pytest.mark.parametrize("cue", ["ngân sách ", "dưới ", "tầm ", "không quá "])
def test_g1_cue_word_before_unseparated_digits(side, cue):
    template, read = SIDES[side]
    text = template.format(cue + "12000000")
    assert read(text) == M12, (side, text, read(text))


@pytest.mark.parametrize("side", list(SIDES))
@pytest.mark.parametrize("tail", ["cọc 12.000.000, ở 2 người", "sđt 0905.123.456, ở 2 người",
                                  "liên hệ 090.512.3456, ở 2 người"])
def test_g1_guard_deposit_and_phone_before_punctuation(side, tail):
    template, read = SIDES[side]
    text = template.format(tail)
    assert read(text) is None, (side, text, read(text))
