"""PET-Q7 acceptance: owner answers of 23/10 to the six open questions of round 0.

Written by the gate (round 0b). Codex must not edit this file (R21).
Synthetic phrases only. Each test holds the must-read phrases of one answer and its
guards (R17). Every test is red on 2d7f582 and on the REQSPECS-CLEAN gate reference.

Owner answers (Khanh, 23/10):
  1+2. cut-off or misspelt forms "pet friendl", "pet fr", "thanh thien thu cung" read allowed;
  3.   markdown asterisks are dropped before reading ("n**o pets**" reads not_allowed);
  4.   "small, clean pets (are) welcome" with no "accept" reads small_only;
  5.   "no pet fee" reads allowed (pets accepted, no fee);
  6.   "pet deposit" / "cọc thú cưng" read allowed like a fee; "we consider pets" and
       "thú cưng sẽ được xem xét" read ask like "considered".
"""
import pytest

from intake import parser


def _wrong(table):
    out = {}
    for text, expected in table:
        got = parser.parse_pet(text)[0]
        ok = got in expected if isinstance(expected, tuple) else got == expected
        if not ok:
            out[text] = (got, expected)
    return out


NOT_YES = (None, "not_allowed")  # a negation may read empty or not_allowed, never a yes or a maybe

TYPO = [
    ("pet friendl", "allowed"),
    ("fully furnished - pet friendl", "allowed"),
    ("brand new pet fr 1-bedroom", "allowed"),
    ("pet-fr studio", "allowed"),
    ("căn hộ thanh thien thu cung", "allowed"),
    # guards
    ("not pet friendl", "not_allowed"),
    ("no pets, pet fr", "not_allowed"),
    ("pet free building", NOT_YES),
    ("pets from 2tr", None),
    ("đường Thanh Thiện, gần chợ", None),
]


def test_pq7_cut_off_and_misspelt_forms_read_allowed():
    assert _wrong(TYPO) == {}  # PINNED: red on 2d7f582 and on the REQSPECS reference


MARKDOWN = [
    ("n**o pets**", "not_allowed"),
    ("🚫 **No pets**", "not_allowed"),
    ("k**hông nhận thú cưng**", "not_allowed"),
    ("**Pets allowed**", "allowed"),
    ("**small pets ok**", "small_only"),
    # guards: asterisks around a bare pet word still give no policy
    ("**pets**", None),
    ("**Gym, pool, pets**", None),
]


def test_pq7_markdown_asterisks_are_dropped():
    assert _wrong(MARKDOWN) == {}  # PINNED: red on 2d7f582 and on the REQSPECS reference


SMALL_WELCOME = [
    ("small, clean pets are welcome", "small_only"),
    ("pet-friendly: small, clean pets welcome", "small_only"),
    ("small dogs are welcome", "small_only"),
    ("small and quiet pets ok", "small_only"),
    # guards: "small" about something else keeps the pet reading
    ("small kitchen, pets welcome", "allowed"),
    ("small, clean room; pets welcome", "allowed"),
    ("no pets, small, clean room", "not_allowed"),
]


def test_pq7_small_clean_pets_welcome_reads_small_only():
    assert _wrong(SMALL_WELCOME) == {}  # PINNED: red on 2d7f582 and on the REQSPECS reference


FREE_FEE = [
    ("no pet fee", "allowed"),
    ("No pet fee, pets welcome", "allowed"),
    ("without pet fee", "allowed"),
    # Derived reading (answer 5 applied to answer 6, see _spec_pet_q7.md item H): a deposit
    # is read like a fee, so "no pet deposit" reads like "no pet fee".
    ("no pet deposit", "allowed"),
    # guards: a real "no pets" elsewhere still wins, also across a line break
    ("No pets, so no pet fee", "not_allowed"),
    ("No pets\nDeposit 1 month", "not_allowed"),
    ("No pets deposit 1 month", "not_allowed"),
    ("no pet deposit 2tr", "not_allowed"),
    ("no deposit, no pets", "not_allowed"),
]


def test_pq7_no_pet_fee_reads_allowed():
    assert _wrong(FREE_FEE) == {}  # PINNED: red on 2d7f582 and on the REQSPECS reference


DEPOSIT = [
    ("pet deposit 2tr", "allowed"),
    ("Pet deposit: 1,000,000 VND", "allowed"),
    ("cọc thú cưng 1tr", "allowed"),
    ("cọc thêm thú cưng 500k", "allowed"),
    # guards: a deposit line next to a pet word on another line or after a comma is not a pet deposit
    ("deposit 1 month, pets", None),
    ("gym, pool, pets\nDeposit 1 month", None),
    ("cọc 2 tháng, thú cưng", None),
    ("No pets, deposit 2 months", "not_allowed"),
]


def test_pq7_pet_deposit_reads_allowed():
    assert _wrong(DEPOSIT) == {}  # PINNED: red on 2d7f582 and on the REQSPECS reference


CONSIDER_VERB = [
    ("we consider pets", "ask"),
    ("landlord considers pets", "ask"),
    ("thú cưng sẽ được xem xét", "ask"),
    ("thú cưng có thể được xem xét", "ask"),
    ("chủ nhà xem xét thú cưng", "ask"),
    # guards
    ("we do not consider pets", NOT_YES),
    ("we don't consider pets", NOT_YES),
    ("không xem xét thú cưng", NOT_YES),
    ("consider this studio", None),
    ("xem xét hợp đồng 6 tháng", None),
    ("consider small pets", "small_only"),
]


def test_pq7_consider_verb_and_xem_xet_read_ask():
    assert _wrong(CONSIDER_VERB) == {}  # PINNED: red on 2d7f582 and on the REQSPECS reference
    assert parser.parse_listing("Cho thuê 1PN Hải Châu 9tr, thú cưng sẽ được xem xét")["fields"].get("pet_policy") == "ask"
