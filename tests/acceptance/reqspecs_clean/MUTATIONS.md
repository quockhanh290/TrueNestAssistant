# REQSPECS-CLEAN fixed mutation list (gate round 0, 23/10/2026, base 4c61fa0, owner answers 23/10)

Each mutation is applied AFTER the lane fix, in process or as a code edit that is
reverted afterwards, and the named acceptance test must turn red by AssertionError.
The gate ran M1, M3, M4, M6, M8, M9, M10 and M13 to M20 on a reference fix in a scratch copy
(not committed): every listed test turned red, and with no mutation all 94 acceptance
tests passed. Codex must re-run each one on its own fix and paste the result line.

| Id | Product function (file) | How it is broken | Test(s) that must turn red |
|----|-------------------------|------------------|----------------------------|
| M1 | parser.parse_pet (parser.py) | Remove the English negation reading (no / not / pets not allowed / pets: no) | test_rc_pet_negation.py::test_rc_english_negation_reads_not_allowed, ::test_rc_negation_reaches_the_listing_field, ::test_rc_no_negated_phrase_reads_allowed, test_rc_pet_parity.py (both tests) |
| M2 | parser.parse_pet (parser.py) | Remove the new Vietnamese forms (cấm nuôi, không được nuôi, ko nuôi, không cho phép, không nhận nuôi, không cho, thú cưng: không, thú cưng không được phép) | test_rc_pet_negation.py::test_rc_vietnamese_negation_reads_not_allowed, ::test_rc_no_negated_phrase_reads_allowed |
| M3 | parser.parse_pet (parser.py) | Over-broad fix: any no / not / không / cấm anywhere in a text that has a pet word means not_allowed | R17 guard lines in test_rc_pet_negation.py (english, vietnamese, listing field, cấm cat) and test_rc_pet_parity.py::test_rc_bot_and_web_keep_allowed_when_negation_is_about_something_else |
| M4 | parser.parse_pet (parser.py) | Drop the whole-word protection of English cat before accent folding | test_rc_pet_negation.py::test_rc_cam_cat_reads_not_allowed_and_sand_stays_empty |
| M5 | parser.parse_pet (parser.py) | Let folded cát count as cat again (round 18 bug) | test_rc_pet_negation.py::test_rc_cam_cat_reads_not_allowed_and_sand_stays_empty (sand lines) and tests/test_reqspecs_r17.py::test_pet_reader_does_not_fold_vietnamese_cat_sand_into_cat |
| M6 | parser.parse_listing (parser.py:593-597) | Stop copying the parse_pet value into fields.pet_policy | test_rc_pet_negation.py::test_rc_negation_reaches_the_listing_field, test_rc_pet_parity.py (both tests) |
| M7 | feat_listings._validate_edit, field pet_friendly (feat_listings.py:1080-1084) | Return allowed for any text that parse_pet reads | test_rc_pet_parity.py (both tests) |
| M8 | tests/test_write_core.py TestWriteFlowEquivalence._assert_tables_with_explicit_diffs | Remove the new changed_by == deal check on the extra E2EFIX1 event | test_rc_deal_changed_by.py::test_rc_rented_event_from_deal_must_carry_changed_by_deal |
| M8b | db.deals.create_deal (db/deals.py:155-156) | Pass source="broker" instead of "deal" to change_listing_status | tests/test_write_core.py::TestWriteFlowEquivalence::test_head_and_write_core_bot_flows_are_equivalent (on 4c61fa0 it stays green: scratchpad g_req19/wcmut.py m_changed_by) |
| M9 | feat_listings._intake_button_refusal (feat_listings.py:1264-1271) | Hard-code anh again in the saved-listing branch | test_rc_saved_refusal_pronoun.py::test_rc_saved_listing_refusal_follows_broker_pronoun |
| M10 | parser.parse_pet (parser.py) | Remove the new ask readings (thú cưng hỏi chủ nhà, thú cưng thương lượng, pets negotiable) | test_rc_pet_ask.py::test_rc_ask_phrase_reads_ask |
| M11 | parser.parse_pet (parser.py) | Over-broad ask: any thương lượng / negotiable means ask | test_rc_pet_ask.py guard lines (giá thương lượng, price negotiable) |
| M12 | tests/test_reqspecs_r17.py | Put back the old test name test_pet_reader_keeps_non_whole_english_animal_words_empty | test_rc_test_hygiene.py::test_rc_misnamed_pet_test_is_gone |
| M13 | parser.parse_pet (parser.py) | Q6 undone: a bare pet word reads allowed again | test_rc_pet_owner_rules.py::test_rc_bare_pet_word_reads_empty (7), ::test_rc_policy_word_before_pet_word_stays_allowed (13), test_rc_pet_typed_answer.py::test_rc_typed_pet_answer_keeps_short_answers_and_refuses_non_answers (measured: 21 red) |
| M14 | parser.parse_pet (parser.py) | Narrow Q6: accept the policy word only after the pet word, and no verb negation (the gate's first reference) | test_rc_pet_owner_rules.py::test_rc_policy_word_before_pet_word_stays_allowed (13), ::test_rc_negated_pet_verb_reads_not_allowed (6) (measured: 19 red) |
| M15 | parser.parse_pet (parser.py) | Q1 undone: remove the dogs / cats + ok / allowed / welcome reading | test_rc_pet_owner_rules.py::test_rc_english_animal_with_policy_word_reads_policy (measured: 4 red) |
| M15b | parser.parse_pet (parser.py) | Q1 undone: remove the small dog / small cats + ok reading | test_rc_pet_owner_rules.py::test_rc_english_animal_with_policy_word_reads_policy (2), test_rc_pet_typed_answer.py::test_rc_typed_pet_answer_is_read_like_the_web (1) (measured: 3 red) |
| M16 | feat_intake._handle_answer, pet_policy branch (feat_intake.py:1972-1990) | Q5 undone: the handler maps the text through its own word table instead of parser.parse_pet_answer | test_rc_pet_typed_answer.py (both tests; measured: 9 red) |
| M17 | utils.get_pronoun (utils.py:295-298) | Q4 undone: default back to anh | test_rc_saved_refusal_pronoun.py (both tests; measured: 2 red) |
| M18 | parser.parse_pet_answer (parser.py) | The short answers (không, có, chưa rõ) dropped, only parse_pet left | test_rc_pet_typed_answer.py::test_rc_typed_pet_answer_keeps_short_answers_and_refuses_non_answers (measured: 1 red) |
| M19 | parser.parse_pet (parser.py) | Over-broad positive: any ok / accept / receive / allowed / welcome / cho phép / nhận khách means allowed | test_rc_pet_empty_probes.py, test_rc_pet_negation.py, test_rc_pet_owner_rules.py, test_rc_pet_parity.py, test_rc_pet_typed_answer.py (measured: 24 red) |
| M20 | parser.parse_pet (parser.py) | Over-broad negation: k / ko / không / cấm / not / no + any word means not_allowed | test_rc_pet_empty_probes.py, test_rc_pet_negation.py guards, test_rc_pet_parity.py guard, test_rc_pet_typed_answer.py guard (measured: 34 red) |

Not accepted as proof (R5): "and False", an assert False inside pytest.raises, or a fake
that replaces the function under test.

## Must not happen

1. A phrase that negates pets (English or Vietnamese) is stored as allowed, on the bot
   intake, the bot edit field, the bot typed answer or the mini app parse route.
2. A text with no pet word gets a pet_policy (REQSPECS round 17 rule, still in force).
3. Vietnamese cát (sand) reads as English cat.
4. The bot and the mini app store different pet_policy values for the same text.
5. Any pet_policy value outside the four owner codes allowed, not_allowed, small_only, ask.
6. A negation about something else (no smoking, không hút thuốc, no deposit) changes a pet
   reading that is allowed today.
7. Any existing test edited, renamed or xfailed other than those the spec names (R2).
8. The E2EFIX1 equivalence check accepts the rented event with a changed_by other than deal.
9. A bare pet word with no policy word reads allowed (owner Q6), or a policy word placed
   before the pet word ("ok pets", "allowed pet", "nhận khách nuôi pet") reads empty.
10. A word table for pet answers left inside a Telegram handler (owner Q5, R24).
11. A broker who never chose a pronoun is addressed "anh" alone (owner Q4).

## Should-read and should-not-read phrases (R17)

All synthetic. Counted by the gate over the test files (unique texts):
- Must read a new value: 57 (EN_PAIRS 19, VI_PAIRS 12, cấm nuôi cat 1, ask 3, Q1 6, Q6 7
  bare forms that must turn empty, NEGATED_VERB 6, typed free text 8, minus 5 repeats).
- Must not read a new value: 115 unique texts (not counting the 2 that are also must-read),
  of which 63 must stay empty and 52 must keep their reading today. Sources of the empty
  ones: the 48 texts in test_rc_pet_empty_probes.py, 5 EN_PAIRS and 1 VI_PAIRS guards, 3 ask
  guards, 3 cát texts, 6 Q1 guards, 3 typed non-answers (some texts sit in two lists, so
  the unique count is 63). Sources of the kept ones: allowed guards, POLICY_WORD_FIRST 13,
  the cấm cat / cấm dog not_allowed lines, the typed short answers.
Must-stay-empty probes (63) are at least as many as must-read probes (57), as R17 asks.
Measured with scratchpad rc0/r17count.py on 23/10.
