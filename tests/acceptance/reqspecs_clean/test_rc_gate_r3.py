"""NEW gate test, REQSPECS-CLEAN round 3 (gate, 23/10/2026), known gap kept for a cleanup lane.

parser.parse_deposit_lease now reads "hd" only as a whole word, so a contract term written
without a space between HĐ and the number ("HĐ1 năm") reads empty, while main d6936a2 read
12. 0 of the 9,960 RentInDanang posts have this shape, so it does not block the lane; the
strict xfail pins it for REQSPECS-CLEAN2. Synthetic phrases only.
"""
import pytest

import parser


@pytest.mark.xfail(strict=True, reason="REQSPECS-CLEAN2: HĐ glued to the number reads empty")
@pytest.mark.parametrize("text,months", [("HĐ1 năm", 12), ("Giá 9tr, HĐ2 năm", 24)])
def test_rc_gate3_contract_years_glued_to_number_are_read(text, months):
    assert parser.parse_listing(text)["fields"].get("min_lease_months") == months


@pytest.mark.parametrize("text", ["full HD 2 năm", "đã cho thuê 3 năm"])
def test_rc_gate3_glued_fix_keeps_guards(text):
    # Guard for the later fix: the two exclusions stay empty.
    assert "min_lease_months" not in parser.parse_listing(text)["fields"]
