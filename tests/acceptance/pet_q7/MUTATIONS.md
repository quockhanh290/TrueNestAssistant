# PET-Q7 fixed mutation list (gate round 0 and 0b, 23/10/2026, base 2d7f582 plus REQSPECS-CLEAN)

Each mutation is applied AFTER the lane fix, as a code edit that is reverted afterwards,
and the named acceptance tests must turn red by AssertionError (run with --runxfail).
The gate ran every mutation below on its reference trees (scratch copies, not committed):
2d7f582 + the REQSPECS-CLEAN gate reference (parse_pet, parse_pet_answer, the typed answer
handler change) + the PET-Q7 gate reference with both owner answers. With no mutation all
24 tests pass. Codex must re-run each one on its own fix and paste the result line.

Measured 23/10 by the gate (round 0b, 24 tests): all 30 mutations turned tests red, and
every red was an AssertionError (no import or fixture error). The last column is the
number of red tests of 24.

| Id | Product function (file) | How it is broken | Red of 24 (measured) |
|----|-------------------------|------------------|----------------------|
| M1 | parser.parse_pet (parser.py) | Fee reading removed | 8 |
| M2 | parser.parse_pet | Fee "+ amount" accepts any digits, so a phone counts | 3 |
| M3 | parser.parse_pet | Over-broad fee: any fee word or "+ digit" in a text with any pet word reads allowed | 5 |
| M4 | parser.parse_pet | Fee reading moved before the negation branches | 3 |
| M5 | parser.parse_pet | Considered reading removed | 7 |
| M6 | parser.parse_pet | Considered reading moved before the small_only branch | 1 |
| M7 | parser.parse_pet | Over-broad considered: "consider" or "xem xét" anywhere in a text with a pet word | 3 |
| M8 | parser.parse_pet | Considered accepts "not" ("pets not considered" reads ask) | 1 |
| M9 | parser.parse_pet | "friend ly" reading removed | 3 |
| M10 | parser.parse_pet | Over-broad: "friend ly" anywhere reads allowed | 2 |
| M11 | parser.parse_pet | "pet friend ly" checked before the negation branches | 1 |
| M12 | parser.parse_pet | Accept small reading removed | 3 |
| M13 | parser.parse_pet | Over-broad: "accept small" with no pet word reads small_only | 2 |
| M14 | parser.parse_pet | Accept small checked after the allowed readings (inside the last branch) | 2 |
| M15 | parser.parse_listing (parser.py:593-597 on 2d7f582) | Stop copying the parse_pet value into fields.pet_policy | 17 |
| M16 | feat_intake._handle_answer, pet_policy branch | A handler word table again instead of parser.parse_pet_answer | 12 |
| M17 | webapp/api_clients_deals.parse_text_api | The web route reads with a frozen copy of the REQSPECS-CLEAN reader (a rule added on one side only) | 11 |
| M18 | parser.parse_pet | Asterisks kept (answer 3) | 4 |
| M19 | parser.parse_pet | "friendl" and "fr" removed (answer 1) | 2 |
| M20 | parser.parse_pet | Over-broad cut-off: any word starting with fr counts ("pet free building") | 1 |
| M21 | parser.parse_pet | "thanh thien" removed (answer 2) | 1 |
| M22 | parser.parse_pet | Small welcome reading removed (answer 4) | 2 |
| M23 | parser.parse_pet | Over-broad small welcome: "small" anywhere before a pet word | 2 |
| M24 | parser.parse_pet | "no pet fee" not taken out before the negations (answer 5) | 2 |
| M25 | parser.parse_pet | "no pet fee" phrase crosses a line break and accepts an amount after it | 1 |
| M26 | parser.parse_pet | "no pet fee" checked before the negations, so a real "no pets" elsewhere loses | 3 |
| M27 | parser.parse_pet | Deposit and cọc not read like a fee (answer 6) | 2 |
| M28 | parser.parse_pet | "consider pets" accepts a negation before it ("we do not consider pets" reads ask) | 1 |
| M29 | parser.parse_pet | "xem xét" readings removed (answer 6) | 2 |
| M30 | parser.parse_pet | Pet fee or deposit line crosses a line break ("gym, pool, pets" then "Deposit 1 month") | 2 |

Not accepted as proof (R5): "and False", an assert False inside pytest.raises, or a fake
that replaces the function under test.

## Must not happen

1. A negated pet phrase reads allowed or ask because it also has a fee, deposit,
   "considered", "consider", "xem xét", "friend ly", a cut-off form or "accept small" in it
   ("No pets, so no pet fee", "not pet friendl", "we do not consider pets").
2. A phone number after a pet word ("pets +0905123456") is read as a pet fee.
3. A fee, deposit, "considered", "consider", "xem xét", "friend ly", "fr", "friendl",
   "thanh thien", "accept small" or "small ... welcome" with no pet word next to it gives a
   pet_policy (an empty field beats a guessed value, R17).
4. "small pets considered" and "consider small pets" stop reading small_only (5 real posts
   read it today).
5. The bot paste, the bot edit field, the bot typed answer and the mini app parse route
   store different pet_policy values for the same text.
6. A PET-Q7 word rule added inside a Telegram handler, an HTTP handler or front-end JS
   instead of parser.parse_pet (R24).
7. A value outside the four owner codes allowed, not_allowed, small_only, ask.
8. The "no pet fee" / "no pet deposit" phrase reaches across a line break or swallows an
   amount after it, so a real "No pets" line followed by a "Deposit 1 month" line, or
   "no pet deposit 2tr", reads allowed. Dropping asterisks changes the stored post text or
   any reader other than parse_pet.
9. Any acceptance test of tests/acceptance/reqspecs_clean/ that passes before this lane
   fails after it.
10. Any existing test edited, renamed or xfailed (R2): this lane names none.

## Should-read and should-not-read phrases (R17)

All synthetic. Unique texts over the four test files, counted against the REQSPECS-CLEAN
reference: must read a new value 47 (round 0 rules a to d, and owner answers 1 to 6);
must stay empty 48 (the 47 texts of test_pq7_empty_probes.py plus "pets from 2tr"; an
empty guard repeated in another file is counted once); must keep the reading they have
after REQSPECS-CLEAN 31 (negations, small_only, allowed and ask guards, and the negated
forms that may read empty or not_allowed). 48 empty probes against 47 must-reads, as R17
asks.

## Red and green measured by the gate (round 0b)

- 2d7f582: normal run 24 xfailed; --runxfail 24 failed, 24 AssertionError, 0 other errors.
- 2d7f582 + REQSPECS-CLEAN reference: the same.
- + PET-Q7 reference: --runxfail 24 passed.
- tests/acceptance/reqspecs_clean/ on the PET-Q7 reference: 90 passed, 4 failed, the same
  4 as on the REQSPECS-CLEAN reference (none is a pet test). The 13 other files of the
  spec's test list give the same result with and without the PET-Q7 reference.

## Gate round 1 additions (23/10/2026, NEW, test_pq7_gate_r1_new.py, 4 tests)

Each NEW test fails on the round 1 code with --runxfail by AssertionError and passes on main
956a648 (gate run 23/10: 4 failed / 4 passed).

| Id | Product function | How it is broken | Test that must turn red |
|----|------------------|------------------|-------------------------|
| M31 | parser.parse_pet | "no pet fee" phrase joins its words across a line break (\s instead of space or tab) | test_pq7_no_pets_line_then_cost_line_reads_not_allowed |
| M32 | parser.parse_pet | Pet fee line rule reads allowed although a negated pet word sits before it and an amount follows | test_pq7_no_pets_fee_with_amount_is_never_allowed |
| M33 | parser.parse_pet | Considered reading joins pet word and considered across a line break | test_pq7_considered_on_the_next_line_stays_empty |
| M34 | parser.parse_pet | Old ask branch (negotiable, on request, hoi chu nha, thuong luong) checked after the new small_only and fee readings | test_pq7_ask_readings_of_main_keep_priority |

## Gate round 2 additions (23/10/2026, NEW, test_pq7_gate_r2_new.py, 4 tests)

Each NEW test fails on the round 2 code with --runxfail by AssertionError and passes on main
8837bae (gate run 23/10: 4 failed / 4 passed). Round 2 mutations M31 to M34 were applied in
process by the gate on the round 2 code: each turned its named test red (1 of 28 each).

| Id | Product function | How it is broken | Test that must turn red |
|----|------------------|------------------|-------------------------|
| M35 | parser.parse_pet | "no pet fee" phrase lookahead refuses only a digit or plus right after the fee word, so a colon, a word, a dash or an equals sign before the amount lets the phrase be cut out | test_pq7_no_pets_then_deposit_amount_on_the_same_line_reads_not_allowed |
| M36 | parser.parse_pet | Amount guard after a negated pet fee only looks right after spaces or tabs | test_pq7_no_pets_fee_with_amount_after_punctuation_is_never_allowed |
| M37 | parser.parse_pet | friend ly / friendl / fr or thanh thien joined to the pet word with \s (crosses a line break) | test_pq7_cut_off_forms_on_the_next_line_stay_empty |
| M38 | parser.parse_pet | The optional word after "small" (comma, and, &) joined with \s (crosses a line break) | test_pq7_small_room_line_then_pet_line_stays_allowed |