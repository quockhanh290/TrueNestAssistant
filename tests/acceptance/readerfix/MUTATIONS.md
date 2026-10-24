# READERFIX acceptance: round 0 proof and mutations (owner answers 23/10 rounds 2, 3 and 4 included)

Base 2d7f582 (worktree TrueNestCodex59). Reference fix = MATCHFIX B2 WIP diff + READERFIX reference (spec sections 3.1-3.5), kept in the coordinator scratchpad only (rf_ref), never committed.

## Round 0 proof on 2d7f582

- Normal run: 31 xfailed.
- With --runxfail: 31 failed, every one by AssertionError at the intended line:
  - test_rf_alternatives.py:72 (alt1..alt5), :82
  - test_rf_client_negation.py:87 (neg1..neg7), :111, :124, :148 (owner Q2)
  - test_rf_english_bedrooms.py:62 (en_alt1, en_alt2), :74, :84
  - test_rf_listing_not_studio.py:139, :146, :163, :182 (owner Q1, multi-unit), :197 (Vietnamese form line), :212 (English form line not trusted), :226 (one unit), :240 (business studio)
  - test_rf_reader_parity.py:87, :96, :106
- On B2 WIP alone: 25 red, 6 green (all of test_rf_alternatives.py; B2 makes them pass). See the spec section 7 re-proof rule.
- On the reference: 31 passed.
- On the reference, unchanged: 21 existing test files on parser and client reading (683 passed, 4 xfailed, same as 2d7f582); MATCHFIX B2 and SMALLFIX acceptance fail the same 21 tests as before this round (7 B2, 14 SMALLFIX, all owned by those lanes).

## Mutations (each applied alone to the reference, run with --runxfail)

| Id | Product function | How it is broken | Tests that turn red |
|----|------------------|------------------|---------------------|
| M1 | parser.studio_negated | always returns False | 16 |
| M2 | parser.parse_property_type | ignores skip_negated_studio and the business studio skip | 5: 3 listing, business studio, parity listing |
| M3 | parser.parse_bedrooms | back to the 2d7f582 negation regex | 1: listing ko phai (a negated studio with no count) |
| M4 | parser.parse_query | B2 WIP local negation regex instead of the shared rule | 10: neg1..neg7, must-stay guard, edit ko can, parity wording |
| M5 | client_request studio negation | back to its own regex | 2: parity wording, renter ko phai |
| M6 | parser.studio_negated | negation reaches over any 1-3 words (too broad) | 4: must-stay client, 2 listing, parity wording |
| M7 | parser.studio_negated | no ko negation word | 9 |
| M8 | parser.parse_listing | calls parse_property_type without the new parameter | 5: 3 listing, business studio, parity listing |
| M9 | parser.parse_query | drops the studio + number accepted_bedrooms branch (B2 code) | 6: all of test_rf_alternatives.py |
| M10 | parser.parse_query | studio + any number is an alternative (too broad) | 6: all of test_rf_alternatives.py |
| M11 | client_request._property_types | studio type ignores the shared negation | 2: parity wording, renter ko phai |
| M12 | parser.parse_query | Vietnamese bedroom units only | 4: all of test_rf_english_bedrooms.py |
| M13 | parser.parse_query | bedroom units include bathrooms, people, m2 (too broad) | 1: test_english_not_a_studio_is_a_one_bedroom_client |
| M14 | parser.studio_negated | bare k is a negation word again (owner Q4) | 2: must-stay client (bare k), parity wording |
| M15 | parser.studio_negated | a k right after a number (100k) negates | 4: must-stay client (100k), Q1 listing (100k), one unit, business studio |
| M16 | parser.parse_listing | calls parse_bedrooms without the new parameter | 5: Q1 multi-unit, Vietnamese form line, English form line, one unit, business studio |
| M17 | parser.parse_bedrooms | any number next to studio counts as a bedroom count (too broad) | 4: listing must-stay studios, Q1 listing, one unit, business studio |
| M18 | db/client_rules.merge_requirements | ignores the studio negation | 1: Q2 edit |
| M19 | db/client_rules.merge_requirements | drops every bedroom choice, not only studio | 1: Q2 edit |
| M20 | parser.parse_bedrooms | no longer trusts the Marketplace form line (owner round 3) | 1: test_marketplace_form_line_count_wins_over_a_studio_word |
| M21 | parser.parse_bedrooms | a business or gym studio word counts as the unit | 1: test_business_or_gym_studio_name_keeps_the_bedroom_count |
| M22 | parser.parse_property_type | a business or gym studio word gives type studio | 1: test_business_or_gym_studio_name_keeps_the_bedroom_count |
| M23 | parser.parse_bedrooms | every studio + count post is multi-unit (no one-unit case) | 1: test_one_unit_studio_post_with_one_bedroom_count_keeps_the_count |
| M24 | parser.parse_bedrooms | English form line N bed N bath trusted like the Vietnamese one (owner 23/10: no) | 1: test_english_form_line_is_not_trusted_on_a_multi_unit_studio_post |

All 24 mutations are caught. M9 and M10 break code that MATCHFIX B2 owns; after B2 merges, test_rf_alternatives.py becomes a regression guard for it.

Why the form line test uses bodies with a multi-unit sign: in a body with no multi-unit sign the one-unit rule (spec 3.4 point 4) already gives the same count, so only a body that looks multi-unit proves that the form line wins (M20).

## Re-proof on main b4c2be1 and the owner addition 23/10 (spec 3.7)

- test_rf_alternatives.py: 6 green on b4c2be1 (MATCHFIX B2 merged); strict xfail marker removed, now regression tests.
- Folder on b4c2be1, normal run: 6 passed, 33 xfailed. With --runxfail: 33 failed, all 33 by AssertionError at the intended line, 6 passed.
  - the 25 older tests fail at the same lines as on 2d7f582 (list above, minus test_rf_alternatives.py);
  - test_rf_bedroom_choices.py (8 new): :88 (hoac, range, range_spaced), :100, :111, :122, :137, :148.
- Reference for 3.7 (b4c2be1 + parse_query two-count shapes + "phong ngu" type rule only, scratchpad rf_ref3, never committed): the 8 new tests pass; 670 non-acceptance tests on parser, client, match, query, search pass as on b4c2be1.

| Id | Product function | How it is broken | Tests that turn red |
|----|------------------|------------------|---------------------|
| M25 | parser.parse_query | "N-M PN" keeps only M (as b4c2be1) | 3: range, range_spaced, bot edit two counts |
| M26 | parser.parse_query | "N hoac M PN" keeps only M (as b4c2be1) | 3: hoac, one-count test (its last line), bot edit two counts |
| M27 | parser.parse_query | any lone digit 1-9 not followed by tr / m / k becomes a bedroom choice (too broad) | 1: one-count must-stay test |
| M28 | parser.parse_query | "phong ngu / tam / khach..." counts as room again (as b4c2be1) | 3: not-room bot = web, must-stay test (its last line), bot edit phong ngu |
| M29 | parser.parse_query | every "phong" is ignored for the type (too broad) | 1: must-stay room / house test |

All 5 new mutations are caught (29 of 29 in total).
