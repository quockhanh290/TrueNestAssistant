"""Known gaps left by REQSPECS-CLEAN2 (gate round 3, 24/10/2026), kept for the after-A+B list.

Each case reads "allowed" on main 0db6ccc plus REQSPECS-CLEAN2 although the text refuses pets, so
each is a strict xfail with the cleanup lane name. 0 of the 9,960 RentInDanang posts have any of
these shapes. Synthetic phrases only. Written by the gate (R21).
"""
import pytest

from intake import parser


def _pet(text):
    return parser.parse_pet(text)[0]


@pytest.mark.xfail(strict=True, reason="PET-CLEAN3 (after A+B): amount two lines below the colon of a negated deposit")
@pytest.mark.parametrize("text", ["No pets deposit:\n\n1 month", "No pets charge:\n\n1tr"])
def test_rc2_after_ab_amount_after_a_blank_line_is_never_allowed(text):
    assert _pet(text) != "allowed", text


@pytest.mark.xfail(strict=True, reason="PET-CLEAN3 (after A+B): a word after the colon of a negated deposit")
@pytest.mark.parametrize("text", ["No pets deposit:\nnegotiable", "No pets deposit:\nask the owner"])
def test_rc2_after_ab_word_after_negated_deposit_colon_is_never_allowed(text):
    assert _pet(text) != "allowed", text


@pytest.mark.parametrize("text", ["not pet fr", "not pet friend ly", pytest.param("not​pet friendl", marks=pytest.mark.xfail(
    strict=True, reason="PET-CLEAN3 (after A+B): zero-width space after not"))])
def test_rc2_after_ab_other_unicode_spaces_after_not_are_never_allowed(text):
    assert _pet(text) != "allowed", text
