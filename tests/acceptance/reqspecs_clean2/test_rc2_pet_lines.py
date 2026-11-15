"""REQSPECS-CLEAN2 acceptance (gate round 0, 23/10/2026): pet refusals across lines and words.

Written by the gate. Codex must not edit this file (R21).
All rules live in parser.parse_pet (parser.py:324-385 on dae7379). Gaps:
  2. A "No pets" line followed by a fee line with no pet word ("No pets" then "Fee: 300k")
     reads empty on dae7379 and on 8837bae, because the look-ahead after "no pets" in
     _parse_pet_legacy (parser.py:310, "(?!\\s+(?:extra\\s+)?fee\\b)") crosses the line break.
     "No pets" then "Charge: 200k" and "Pets: no" then "Fee: 300k" read not_allowed today,
     so the fee line must not undo the refusal.
  3. PET-Q7 known gap (dae7379 message): an amount on the next line after a colon, or an
     amount in words, after a negated pet deposit ("No pets deposit:" then "1 month",
     "No pets deposit one month") reads allowed; 8837bae read not_allowed. The PET-Q7 rule
     is that "no pet fee" counts only when its line holds no amount; an amount written in
     words, or on the next line right after a colon, is still an amount.
  4. PET-Q7 known gap: "not" before a line break, or a non-breaking space between "not" and
     "pet friend ly" / "pet fr" / "pet friendl", reads allowed; 8837bae read empty. The exact
     value (empty or not_allowed) is an owner question (see _spec_reqspecs_clean2.md, Q1, Q2);
     these tests pin only what is certain: it never reads allowed.
Measured on the 9,960 RentInDanang posts read only: 0 posts have any of these shapes.
Synthetic phrases only.
"""
import pytest

from intake import parser

NBSP = " "


def _pet(text):
    return parser.parse_pet(text)[0]


def _listing_pet(text):
    return parser.parse_listing("Cho thuê căn hộ 2PN Sơn Trà, giá 10tr. " + text)["fields"].get("pet_policy")


# ---------------------------------------------------------------- gap 2
NO_PETS_THEN_FEE_LINE = [
    "No pets\nFee: 300k/month",
    "No pets\nfee 300k",
    "No pets\n\nFee: 300k",
    "No pets\nExtra fee: 300k",
    "No pets\nFee: 1 month",
]


@pytest.mark.parametrize("text", NO_PETS_THEN_FEE_LINE)
def test_rc2_no_pets_line_then_fee_line_reads_not_allowed(text):
    # PINNED: red on dae7379 (None for every case).
    assert _pet(text) == "not_allowed", text
    assert _listing_pet(text) == "not_allowed", text


# ---------------------------------------------------------------- gap 3
NEGATED_DEPOSIT_AMOUNT = [
    "No pets deposit:\n1 month",
    "No pets deposit:\n1tr",
    "No pets deposit one month",
    "No pets deposit: one month",
    "No pets deposit two months",
    "No pets charge: one month",
]


@pytest.mark.parametrize("text", NEGATED_DEPOSIT_AMOUNT)
def test_rc2_negated_pet_deposit_with_amount_reads_not_allowed(text):
    # PINNED: red on dae7379 (allowed); 8837bae read not_allowed for the deposit cases, and
    # the one-line digit forms "No pets deposit: 1 month" / "No pets charge: 1 month" read
    # not_allowed on dae7379.
    assert _pet(text) == "not_allowed", text
    assert _listing_pet(text) == "not_allowed", text


# A negated pet FEE with an amount reads like its one-line digit form (empty on dae7379;
# the PET-Q7 rule says "no pets fee: 300k" never reads allowed). Pairs: (text, digit form).
NEGATED_FEE_AMOUNT = [
    ("No pets fee:\n300k", "No pets fee: 300k"),
    ("No pets fee: one month", "No pets fee: 1 month"),
    ("No pets fee two hundred k", "No pets fee 200k"),
]


@pytest.mark.parametrize("text,digit_form", NEGATED_FEE_AMOUNT, ids=[t for t, _ in NEGATED_FEE_AMOUNT])
def test_rc2_negated_pet_fee_with_amount_reads_like_the_digit_form(text, digit_form):
    # PINNED: red on dae7379 (allowed).
    got = _pet(text)
    assert got != "allowed", text
    assert got == _pet(digit_form), (text, got, _pet(digit_form))


# ---------------------------------------------------------------- gap 4
NOT_SPLIT = [
    "not\npet friend ly",
    "not\npet fr",
    "not\npet friendl",
    "not" + NBSP + "pet friend ly",
    "not" + NBSP + "pet fr",
    "Not" + NBSP + "pet friendl",
]


@pytest.mark.parametrize("text", NOT_SPLIT, ids=[repr(t) for t in NOT_SPLIT])
def test_rc2_split_not_before_cut_off_pet_friendly_never_reads_allowed(text):
    # PINNED: red on dae7379 (allowed); 8837bae read None. Exact value: owner Q1 / Q2.
    assert _pet(text) in (None, "not_allowed"), text
    assert _listing_pet(text) in (None, "not_allowed"), text


# ---------------------------------------------------------------- must not change
# Each passes on dae7379 and must keep passing (R17 guards, as many as the new readings).
# Not repeated here: tests/acceptance/pet_q7/ (all files) and
# tests/acceptance/reqspecs_clean/test_rc_pet_*.py stay green unchanged.
GUARDS = [
    ("No pets\nCharge: 200k", "not_allowed"),
    ("Pets: no\nFee: 300k", "not_allowed"),
    ("Không nuôi thú cưng\nPhí: 300k", "not_allowed"),
    ("No pets deposit: 1 month", "not_allowed"),
    ("not pet friend ly", "not_allowed"),
    ("not pet fr", "not_allowed"),
    ("Pets allowed\nFee: 300k", "allowed"),
    ("No pet fee", "allowed"),
    ("no pet fee\nDeposit: 1 month", "allowed"),
    ("Pet deposit:\n1 month", "allowed"),
    ("Pet deposit one month", "allowed"),
    ("pet friend ly", "allowed"),
    ("pet fr", "allowed"),
    ("Fee: 300k\nDeposit: 1 month", None),
]


@pytest.mark.parametrize("text,expected", GUARDS, ids=[repr(t) for t, _ in GUARDS])
def test_rc2_guards_keep_todays_reading(text, expected):
    assert _pet(text) == expected, text
