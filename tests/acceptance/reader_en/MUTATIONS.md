# READER-EN round 0: proof and mutations (23/10/2026)

Spec: _spec_reader_en.md at the worktree root. Base: 0f503be. Python 3.11.4.
All runs: python -m pytest tests/acceptance/reader_en -q -p no:cacheprovider, PYTHONDONTWRITEBYTECODE=1, BOT_DB_PATH in a temp folder.

## Proof

- 0f503be, normal run: 29 xfailed (round 0 rerun 23/10 after the owner answers Q1 = 26,000 and Q6).
- 0f503be, --runxfail: 29 failed, every one by AssertionError at its intended line: test_re_parity.py:50, :60, :70, :85; test_re_unit_budgets.py:69 (11 cases), :84, :94, :110, :127, :136; test_re_usd.py:59, :72 (6 cases), :82, :96. No ImportError, TypeError, fixture error or timeout.
- Throwaway reference (scratchpad re_ref\tree, never committed; config.USD_TO_VND = 26_000), --runxfail: 29 passed.
- test_bot_paste_keeps_the_vietnamese_reading_when_it_reads_a_budget: its first assertion (the Vietnamese reading) passes at 0f503be by design; the test is red at :127, the English text.

## Existing tests

15 files in one process (test_api_reads, test_client_parity, test_client_request_movein, test_client_request_reader, test_filter13..18_client_request, test_matching_ranges, test_renter_db, test_sales_flow_fixes, test_xbroker_one_source, test_parser_studio_negation): 452 passed, 6 xfailed at 0f503be and the same on the reference.

## Corpus (G4)

9,960 RentInDanang listing posts (rental.db read only, text sha256 prefix f8fe80548a27): parse_listing price_vnd changes on 0 posts (7,279 priced at base and at the reference). parse_query run on the same post texts changes its budget on 8,232 posts when the fallback is applied to every caller, as the reference does: this is why the spec requires a parameter that keeps the listing search (feat_listings.py:127) unchanged (spec 3.1, Q4).

## Mutations (source edit on the reference, run with --runxfail, restore by git checkout)

Script: scratchpad re_ref\mutate.py. "Red" = tests that fail; each failure is an AssertionError.

| Id | Broken behaviour | Red tests |
|---|---|---|
| M1 | parse_query never calls the shared reader | 28 of 29 (all except test_renter_reader_uses_the_same_rate) |
| M2 | USD rate taken from the module constant, not config | 2: rate-at-call-time, renter-same-rate (the module constant is also 26,000, so the fixed-rate cases pass) |
| M3 | floor words ("from", "at least") not read as a minimum | 3: floor-word test, both parity tests |
| M4 | "between A and B" not read as a range | 3: between_and, both parity tests |
| M5 | "$A-B" not read as a range | 1: dollar_range |
| M6 | "15M-25M" (unit on both ends) not read as a range | 1: unit_on_both |
| M7 | monthly 1M-200M sanity range removed | 1: usd_after ("taxi 5 usd" becomes a budget) |
| M8 | bare "m" read without money context | 1: up_to ("50m from the beach" becomes a budget) |
| M9 | period_at always None | none (equivalent mutation: _price_basis at client_request.py:211 marks the same per-night/per-week amounts non-monthly, so the guards still pass; period_at only names the period) |
| M10 | the shared reader overrides a Vietnamese reading | 1: test_bot_paste_keeps_the_vietnamese_reading_when_it_reads_a_budget |
| M11 | phone numbers not stripped before reading | 1: phone-number test |
| M13 | config.USD_TO_VND = 25,000 instead of the owner's 26,000 | 8: owner-rate test, the 6 USD cases, rate-at-call-time |
| M14 | per-night / per-week amounts treated as monthly (client_request _budgets drops the non_monthly branch) | 5: nightly-or-weekly test (Q6), dollar_before ("$40 per night"), renter-same-rate, both parity tests |
| M12 | the fallback keeps only the maximum | 8: range_m, between_and, to_million, unit_on_both, floor-word, dollar_range, both parity tests |

M1, M2, M7, M9, M13 and M14 were rerun after the Q1/Q6 update (29 tests); M3-M6, M8, M10-M12 touch code the update did not change and were run before it (on 26 or 27 tests).

First run: M4 and M5 were not applied correctly (the edit "[] or finditer" still ran the loop) and M10 had no test. M4/M5 were rewritten ("() and finditer") and rerun; the M10 test was added; all 27 rerun red at 0f503be and green on the reference.

## Must not happen (gate checks besides these tests)

- 0 of the 9,960 listing price reads change; parse_query without the new parameter returns what it returns at 0f503be.
- 0 of the 979 leads lose or change a budget, bedroom count or area that 0f503be reads.
- One free-text budget reader (client_request), one USD rate in config for client budgets (26,000, owner Q1).
