"""PET-Q7 gate round 1, NEW acceptance tests (G1: product bugs shown with a reproduction).

Every text below reads the value pinned here on main 956a648 (REQSPECS-CLEAN) and reads
something else on the round 1 code. Written by the gate; Codex does not edit this file (R21).
"""
import pytest

from intake import parser


# NEW 1 (Must not happen 1 and 8, spec item H "on the same line"): the "no pet fee" /
# "no pet deposit" phrase must not reach across a line break. On round 1 the joining
# whitespace matches a newline, so a real "No pets" line followed by a deposit or charge
# line is taken out as a "no pet deposit" phrase and the text reads allowed.
NO_PETS_THEN_COST_LINE = [
    "No pets\nDeposit: 1 month",
    "No pets\nDeposit is 1 month",
    "No pets\n\nDeposit: 2 months",
    "No pet\nCharge: electricity 3.5k",
]


def test_pq7_no_pets_line_then_cost_line_reads_not_allowed():
    got = {t: parser.parse_pet(t)[0] for t in NO_PETS_THEN_COST_LINE}
    # main 956a648 reads not_allowed for all four (gate probe 23/10)
    assert got == {t: "not_allowed" for t in NO_PETS_THEN_COST_LINE}


# NEW 2 (Must not happen 1): a negated pet phrase followed by a fee amount never reads
# allowed. Round 1 reads "no pets fee 300k" allowed through the pet fee line rule.
def test_pq7_no_pets_fee_with_amount_is_never_allowed():
    for t in ("no pets fee 300k", "No pet fee 200.000"):
        assert parser.parse_pet(t)[0] in (None, "not_allowed"), t


# NEW 3 (Must not happen 3, same line-break class as item A and M30): "considered" on the
# next line is not next to the pet word.
CONSIDERED_NEXT_LINE = [
    "Gym, pool, pets\nConsidered by owner",
    "Pets\nConsidered location near beach",
]


def test_pq7_considered_on_the_next_line_stays_empty():
    got = {t: parser.parse_pet(t)[0] for t in CONSIDERED_NEXT_LINE}
    assert got == {t: None for t in CONSIDERED_NEXT_LINE}


# NEW 4 (spec corpus rule "nothing else moves", spec item F "keep the reading they have
# after REQSPECS-CLEAN"): an ask reading of main (negotiable, on request, hoi chu nha,
# thuong luong) keeps priority over the new small_only and fee readings, as the shared
# reader orders it on main. No owner rule moves these texts.
ASK_ON_MAIN = [
    "small pets negotiable",
    "pets negotiable, pet fee 300k",
    "pets on request, pet fee 300k",
    "thú cưng thương lượng, phí thú cưng 200k",
]


def test_pq7_ask_readings_of_main_keep_priority():
    got = {t: parser.parse_pet(t)[0] for t in ASK_ON_MAIN}
    # main 956a648 reads ask for all four (gate probe 23/10)
    assert got == {t: "ask" for t in ASK_ON_MAIN}
