"""NEW gate tests, REQSPECS-CLEAN2 round 2 (gate, 24/10/2026). Written by the gate; Codex must not edit (R21).

Reproduced on main b420d41 plus the round 2 parser.py (synthetic phrases only, 0 of the 9,960
RentInDanang posts have a "no/without pet(s) fee/deposit/charge" phrase):
  1. Coordinator answer 24/10 (keeps the dae7379 rule): "no pet fee" counts as allowed only when
     the rest of its line holds no digit at all (nor a plus sign, main parser.py:346-351). Round 2
     reads "No pet fee, 2 bedrooms" and "No pet fee. Call 0905123456" as allowed; main reads empty.
  2. Must not happen 1: a real refusal on the same line is kept. Round 2 cuts the whole rest of
     the line after "No pets fee: 300k" before it looks for another negation, so
     "No pets fee: 300k. No pets allowed" reads empty (main: not_allowed).
  3. Spec C1 and Must not happen 1: an amount that starts the next line right after the colon
     counts even when more words follow it on that line, and an amount in words counts there
     too. Round 2 needs the amount to end its line and misses "half a month" there.
"""
import pytest

from intake import parser


def _pet(text):
    return parser.parse_pet(text)[0]


def _listing_pet(text):
    return parser.parse_listing("Cho thuê căn hộ 2PN Sơn Trà, giá 10tr. " + text)["fields"].get("pet_policy")


# 1. A digit (or a plus) on the rest of the "no pet fee" line: empty, as on main.
@pytest.mark.parametrize("text", ["No pet fee, 2 bedrooms", "No pet fee. Call 0905123456", "no pet fee +",
                                  "No pet fee, 5 min to beach", "No pet fee! 2 cats max",
                                  "Pets allowed\nNo pet fee, 2 bedrooms"])
def test_rc2_gate4_no_pet_fee_with_a_digit_on_its_line_reads_empty(text):
    assert _pet(text) is None, text
    assert _listing_pet(text) is None, text


# Guards (R17): no digit on the line keeps "No pet fee" allowed; a digit on a later line does not count.
@pytest.mark.parametrize("text", ["No pet fee", "No pet fee, pets welcome", "No pet fee, extra month free",
                                  "No pet fee\n2 bedrooms", "Pets allowed, no pet fee"])
def test_rc2_gate4_no_pet_fee_without_a_digit_on_its_line_stays_allowed(text):
    assert _pet(text) == "allowed", text


# 2. Another refusal on the same line as a negated fee with an amount still wins.
@pytest.mark.parametrize("text", ["No pets fee: 300k. No pets allowed", "No pets fee 300k, pets not allowed"])
def test_rc2_gate5_refusal_on_the_same_line_is_kept(text):
    assert _pet(text) == "not_allowed", text
    assert _listing_pet(text) == "not_allowed", text


def test_rc2_gate5_fee_with_amount_alone_stays_empty():
    assert _pet("No pets fee: 300k") is None
    assert _pet("No pets fee: 300k\nCall 0905123456") is None


# 3. The next-line amount may be followed by more words, and may be written in words.
@pytest.mark.parametrize("text", ["No pets deposit:\n1 month free cleaning", "No pets deposit:\n1tr, paid at signing",
                                  "No pets charge:\nhalf a month", "No pets deposit:\ntwo months"])
def test_rc2_gate6_next_line_amount_after_the_colon_counts(text):
    assert _pet(text) == "not_allowed", text
    assert _listing_pet(text) == "not_allowed", text


# Guards: a next line that does not start with an amount, or a line without the colon, is not an amount.
@pytest.mark.parametrize("text,expected", [("No pets deposit\n300k", "allowed"),
                                           ("No pet fee:\nAsk the owner", "allowed"),
                                           ("No pet fee\nDeposit:\n1 month", "allowed")])
def test_rc2_gate6_guards(text, expected):
    assert _pet(text) == expected, text
