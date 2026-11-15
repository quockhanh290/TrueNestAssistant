"""NEW gate tests, REQSPECS-CLEAN2 round 2b (gate, 24/10/2026). Written by the gate; Codex must not edit (R21).

Coordinator ruling 24/10 on the round 1 criterion (CHANGED CRITERIA in _gate_reqspecs_clean2_round2.md):
keep main's reading exactly. Only "fee" and "extra fee" after a negated pet word with an amount read
empty; "fees", "surcharge", "phí", "phụ thu", "deposit", "charge" and "cọc" with an amount read
not_allowed, as on main b420d41 (the look-ahead after "no pets" in parser._parse_pet_legacy skips
only "fee" and "extra fee"). Synthetic phrases only; 0 of the 9,960 RentInDanang posts have this shape.
"""
import pytest

from intake import parser


def _pet(text):
    return parser.parse_pet(text)[0]


def _listing_pet(text):
    return parser.parse_listing("Cho thuê căn hộ 2PN Sơn Trà, giá 10tr. " + text)["fields"].get("pet_policy")


@pytest.mark.parametrize("text", ["no pets fees: 2 months", "No pets fees 300k", "No pets surcharge: 200k",
                                  "No pet surcharge 300k", "No pet phí 300k", "No pets phí: 200k",
                                  "No pet phụ thu 300k", "No pets phụ thu: 1 tháng"])
def test_rc2_gate7_other_cost_words_with_amount_read_not_allowed(text):
    # main b420d41 reads not_allowed for each (measured by the gate).
    assert _pet(text) == "not_allowed", text
    assert _listing_pet(text) == "not_allowed", text


@pytest.mark.parametrize("text", ["No pets deposit: 1 month", "No pets charge: 1 month", "No pets cọc 1 tháng",
                                  "No pets coc: 1tr"])
def test_rc2_gate7_deposit_charge_coc_with_amount_read_not_allowed(text):
    assert _pet(text) == "not_allowed", text


@pytest.mark.parametrize("text", ["No pets fee: 300k", "No pets extra fee 300k", "no pets fee 300k",
                                  "No pet extra fee: 1 month"])
def test_rc2_gate7_fee_and_extra_fee_with_amount_read_empty(text):
    assert _pet(text) is None, text
    assert _listing_pet(text) is None, text
