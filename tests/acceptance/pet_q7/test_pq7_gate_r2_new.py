"""PET-Q7 gate round 2, NEW acceptance tests (G1: product bugs shown with a reproduction).

Every text below reads the value pinned here on main 8837bae (parser.py unchanged since
b4c2be1) and reads something else on the round 2 code. Same classes as round 1 items 1 to 3
(G6): the round 2 fix closed the line break but not the rest of the class.
Written by the gate; Codex does not edit this file (R21).
"""
import pytest

from intake import parser


# NEW 5 (round 1 item 1 class, Must not happen 1 and 8, spec item H "provided no amount
# follows"): "No pets" then a deposit with a colon, a word, a dash or an equals sign before
# the amount, or a tab before the deposit, is not a "no pet deposit" phrase. Round 2 cuts
# the phrase out because its lookahead only refuses a digit or a plus sign right after the
# fee word, and the text then reads allowed.
NO_PETS_DEPOSIT_SAME_LINE = [
    "No pets deposit: 1 month",
    "No pets deposit is 1 month",
    "No pets deposit - 1 month",
    "No pets deposit = 2tr",
    "No pets\tDeposit: 1 month",
]


def test_pq7_no_pets_then_deposit_amount_on_the_same_line_reads_not_allowed():
    got = {t: parser.parse_pet(t)[0] for t in NO_PETS_DEPOSIT_SAME_LINE}
    # main 8837bae reads not_allowed for all five (gate probe 23/10)
    assert got == {t: "not_allowed" for t in NO_PETS_DEPOSIT_SAME_LINE}


# NEW 6 (round 1 item 2 class, Must not happen 1): a negated pet word with a fee and an
# amount later on the same line never reads allowed, whatever sits between the fee word
# and the amount. Round 2 only guards an amount that follows right after spaces or tabs.
NO_PETS_FEE_AMOUNT = [
    "no pets fee: 300k",
    "no pets fee (300k)",
    "no pets fee is 300k",
    "no pets fee-300k",
    "No pets fee + 300k",
    "No pets\tfee: 200k",
]


def test_pq7_no_pets_fee_with_amount_after_punctuation_is_never_allowed():
    assert len(NO_PETS_FEE_AMOUNT) == 6
    for t in NO_PETS_FEE_AMOUNT:
        # main 8837bae reads None for all six (gate probe 23/10)
        assert parser.parse_pet(t)[0] in (None, "not_allowed"), t


# NEW 7 (round 1 items 1 to 3 class, spec items A and C "same line", Must not happen 3):
# the new cut-off forms "friend ly", "friendl", "fr" and the new "thanh thien" reading join
# the pet word across a line break on round 2, so a bare pet word at a line end and an
# unrelated next line read allowed.
NEXT_LINE_STAYS_EMPTY = [
    "Gym, pool, pets\nfr 1/11",
    "Gym, pool, pets\nFriendl staff",
    "Gym, pool, pets\nFriend ly staff",
    "Đường Thanh Thiện\nthú cưng",
]


def test_pq7_cut_off_forms_on_the_next_line_stay_empty():
    got = {t: parser.parse_pet(t)[0] for t in NEXT_LINE_STAYS_EMPTY}
    # main 8837bae reads None for all four (gate probe 23/10)
    assert got == {t: None for t in NEXT_LINE_STAYS_EMPTY}


# NEW 8 (same class, spec item D "one more word joined by a comma, and or &", Must hold
# "small, clean room; pets welcome" stays allowed): the new optional word after "small"
# reaches across a line break on round 2, so a "small, cozy" room line above a "Pets
# welcome" line reads small_only.
SMALL_ROOM_THEN_PET_LINE = [
    "Bedroom: small, cozy\nPets: allowed",
    "Room: small, bright\nPets ok",
    "Small & cosy\nDogs welcome",
]


def test_pq7_small_room_line_then_pet_line_stays_allowed():
    got = {t: parser.parse_pet(t)[0] for t in SMALL_ROOM_THEN_PET_LINE}
    # main 8837bae reads allowed for all three (gate probe 23/10)
    assert got == {t: "allowed" for t in SMALL_ROOM_THEN_PET_LINE}
