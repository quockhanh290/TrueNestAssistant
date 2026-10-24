# REQSPECS-CLEAN2 fixed mutation list (gate round 0, 23/10/2026, base dae7379)

Each mutation is applied AFTER the lane fix, as a code edit that is reverted afterwards,
and the named acceptance tests must turn red by AssertionError (run with --runxfail).
The gate ran every mutation below on its own reference fix (a scratch copy of dae7379 with
a minimal parser.py change, not committed): with no mutation all 56 tests pass under
--runxfail, and tests/acceptance/reqspecs_clean plus tests/acceptance/pet_q7 also pass
(225 passed with --runxfail over the three folders). All 17 mutations turned tests red and
every red was an AssertionError. The last column is the number of red tests of 56 measured
on the reference. Codex must re-run each one on its own fix and paste the result line; a
mutation that cannot be written against the Codex fix (the rule lives elsewhere) is applied
to the place where the Codex fix holds that rule.

| Id | Product function (file) | How it is broken | Tests that must turn red | Red of 56 |
|----|-------------------------|------------------|--------------------------|-----------|
| M1 | parser.parse_deposit_lease (parser.py) | Glued reading removed: "hd" is again a whole word only | lease_glued must-read (7), parity glued (2) | 9 |
| M2 | parser.parse_deposit_lease | Over-broad glued: a letter right before "hd" is allowed | guards FHD1 năm, UHD1 năm | 2 |
| M3 | parser.parse_deposit_lease | The 60 month cap removed for the years reading (and the final cap check) | guard HĐ6 năm | 1 |
| M4 | parser.parse_deposit_lease | A years reading overrides an explicit minimum ("if years:" without the "not in out" check) | explicit minimum still wins | 1 |
| M5 | parser.parse_deposit_lease | Years reading accepts whole numbers only | must-read HĐ1,5 năm | 1 |
| M6 | parser._parse_pet_legacy (or wherever the fix lives) | The look-ahead after "no pets" that skips "fee" crosses a line break again | gap 2 (5), parity "No pets\nFee" | 6 |
| M7 | parser.parse_pet | Over-broad gap 2 fix: any "no" + pet word anywhere reads not_allowed | guards "No pet fee", "no pet fee\nDeposit: 1 month" | 2 |
| M8 | parser.parse_pet | An amount written in words (one, two, half, a, một, hai, nửa...) is not an amount | gap 3 words (4 deposit/charge + 2 fee), parity "No pets deposit one month" | 7 |
| M9 | parser.parse_pet | An amount on the next line right after a colon is not seen | gap 3 colon cases (3), parity "No pets deposit:\n1 month" | 4 |
| M10 | parser.parse_pet | Over-broad: an amount anywhere later in the text (any line) counts for "no pet fee" | guard "no pet fee\nDeposit: 1 month" | 1 |
| M11 | parser.parse_pet | The "not ... pet friend ly / fr / friendl" negation does not accept a no-break space | gap 4 no-break space cases (3), parity split not | 4 |
| M12 | parser.parse_pet | The fix for "not" then a line break removed (no-break space kept) | gap 4 line break cases (3) | 3 |
| M13 | parser.parse_pet | The "pet friend ly / friendl / fr" reading removed | guards "pet friend ly", "pet fr" | 2 |
| M14 | feat_intake._handle_answer, min_lease_months branch | The typed answer stops calling parser.parse_deposit_lease (plain number only) | parity glued (2), parity spaced guard | 3 |
| M15 | feat_listings._validate_edit, min_lease_months branch | The edit field stops calling parser.parse_deposit_lease (plain number only) | parity glued (2), parity spaced guard | 3 |
| M16 | webapp/api_clients_deals.parse_text_api | The web route reads with a frozen copy of the dae7379 parser (a rule added on one side only) | parity: all 6 xfail cases | 6 |
| M17 | parser.parse_pet_answer | The typed answer reads only the first line of a multi-line answer | parity "No pets deposit:\n1 month" | 1 |

Not accepted as proof (R5): "and False", an assert False inside pytest.raises, or a fake
that replaces the function under test.

## Must not happen

1. A negated pet phrase reads allowed or ask because a fee, deposit or charge line, an amount
   on the next line, or an amount in words comes after it ("No pets" then "Fee: 300k",
   "No pets deposit one month", "No pets deposit:" then "1 month").
2. "not" followed by a line break or a no-break space, then "pet friend ly", "pet fr" or
   "pet friendl", reads allowed.
3. "No pet fee" with no amount on its line stops reading allowed, or an amount on a later
   line that is not right after a colon ("no pet fee" then "Deposit: 1 month") turns it into
   empty or not_allowed.
4. A screen or video shape reads a lease: "full HD1 năm", "FHD1 năm", "UHD1 năm"; or a glued
   term over 60 months ("HĐ6 năm") or a range ("HĐ1-2 năm") reads a value.
5. A glued "HĐ1 năm" overrides an explicit minimum ("Thuê tối thiểu 6 tháng, HĐ1 năm" stays 6).
6. The four entry paths (bot paste, mini app parse route, bot edit field, bot typed answer)
   give different values for the same text, or a REQSPECS-CLEAN2 rule is written inside a
   handler instead of parser.py (R24).
7. Any test in tests/acceptance/reqspecs_clean/ or tests/acceptance/pet_q7/ turns red, other
   than the two strict xfails in tests/acceptance/reqspecs_clean/test_rc_gate_r3.py, which
   will XPASS and are removed by the gate (Codex may not edit them, R21).
8. Any of the 9,960 RentInDanang posts changes pet_policy or min_lease_months without the
   change being listed and hand-checked in the report (the gate reference changes 0 posts).
