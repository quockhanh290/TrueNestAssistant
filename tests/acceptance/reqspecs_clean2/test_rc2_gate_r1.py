"""NEW gate tests, REQSPECS-CLEAN2 round 1 (gate, 24/10/2026). Written by the gate; Codex must not edit (R21).

Reproduced on main b420d41 plus the round 1 parser.py (synthetic phrases only, 0 of the 9,960
RentInDanang posts have a "no pet(s) fee/deposit/charge" phrase):
  1. Spec C2: a negated pet FEE with an amount reads exactly as its one-line digit form, and those
     forms read empty on dae7379 and b420d41. Round 1 turns the digit forms themselves into
     not_allowed (an early return for every "no pets fee" + amount), so the relative test in
     test_rc2_pet_lines.py still passes while the reading changed. Pinned here to the main value.
  2. Spec C1 and Must not happen 3: an amount on the next line counts only right after the colon
     that ends the negated fee phrase ("No pets deposit:" then "1 month"). Round 1 accepts any
     colon later in the text, so "No pet fee" then "Deposit:" then "1 month" reads not_allowed.
  3. Must not happen 3: "No pet fee" with no amount on its line keeps reading allowed. Round 1
     reads "extra month" as the words amount "a month" (no word boundary before "a").
"""
import pytest

from intake import parser


def _pet(text):
    return parser.parse_pet(text)[0]


def _listing_pet(text):
    return parser.parse_listing("Cho thuê căn hộ 2PN Sơn Trà, giá 10tr. " + text)["fields"].get("pet_policy")


# 1. The one-line digit forms of a negated pet fee keep main's reading (empty), spec C2.
FEE_DIGIT_FORMS = ["No pets fee: 300k", "No pets fee 200k", "No pets fee: 1 month", "no pets fee 300k",
                   "No pet fee 200.000"]


@pytest.mark.parametrize("text", FEE_DIGIT_FORMS)
def test_rc2_gate1_negated_fee_digit_form_keeps_main_reading(text):
    # main b420d41 parser.py:346-351: "no pet fee" + a number on its line returns (None, None).
    assert _pet(text) is None, text
    assert _listing_pet(text) is None, text


def test_rc2_gate1_negated_fee_words_and_colon_forms_follow_the_digit_form():
    for text in ("No pets fee:\n300k", "No pets fee: one month", "No pets fee two hundred k"):
        assert _pet(text) is None, text


# The deposit and charge forms keep reading not_allowed (spec C2, unchanged from round 1).
@pytest.mark.parametrize("text", ["No pets deposit: 1 month", "No pets charge: 1 month",
                                  "No pets deposit one month", "No pets deposit:\n1 month"])
def test_rc2_gate1_negated_deposit_and_charge_keep_not_allowed(text):
    assert _pet(text) == "not_allowed", text


# 2. A colon on a later line is not the fee phrase's colon (spec C1, Must not happen 3).
@pytest.mark.parametrize("text,expected", [
    ("No pet fee\nDeposit:\n1 month", "allowed"),
    ("No pet fee\nPrice:\n7tr", "allowed"),
    ("No pet fee\n\nGiá:\n5tr", "allowed"),
])
def test_rc2_gate2_later_colon_line_is_not_the_fee_amount(text, expected):
    assert _pet(text) == expected, text
    assert _listing_pet(text) == expected, text


def test_rc2_gate2_negated_deposit_without_its_own_colon_keeps_q3_reading():
    # Owner Q3 (24/10): "No pets deposit" then a line break then "300k" keeps today's reading
    # (allowed on b420d41). A later "Rent:" colon line must not change that.
    assert _pet("No pets deposit\n300k") == "allowed"
    assert _pet("No pets deposit\nRent:\n5tr") == "allowed"


# 3. Words inside other words are not an amount; "No pet fee" with no amount stays allowed.
@pytest.mark.parametrize("text", ["No pet fee, extra month free", "No pet fee, data month plan",
                                  "No pet fee, someone month"])
def test_rc2_gate3_word_amount_needs_a_word_boundary(text):
    assert _pet(text) == "allowed", text


def test_rc2_gate3_frequency_is_never_a_refusal():
    # Spec C1 counts "a month" as an amount, so this may read empty like the digit form,
    # but a pet-friendly "no pet fee" line is never turned into a refusal.
    assert _pet("No pet fee, cleaning once a month") != "not_allowed"
