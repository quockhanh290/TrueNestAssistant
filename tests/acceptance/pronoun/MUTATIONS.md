# PRONOUN mutations (gate rule G1), both lanes

Run on the reference build (scratchpad pron_ref: lane 1 72 passed, lane 2 15 passed with --runxfail). Every mutation is applied in the test process by pron_mut_plugin.py (monkeypatch); product files on disk are never edited. For JS, scanner and gate mutations the plugin copies the product .py and .js files (plus scripts/dev and tests/test_pron_check.py) to a temp folder, edits the copy, and points the test at it (test_pron_miniapp.V2, pron_scan.ROOT or test_pron_gate.ROOT).

Command, from the root of the tree under test (both folders in one run, 87 tests):

    set MUT=<name>
    set PYTHONPATH=tests\acceptance\pronoun
    set BOT_DB_PATH=<temp folder>\b.db
    python -X utf8 -m pytest tests/acceptance/pronoun tests/acceptance/pronoun_web -p pron_mut_plugin -p no:cacheprovider --runxfail -q -rf

Measured 23/10. Each line: what breaks, then the tests that turn red; all others stay green. 22 of 22 mutations turn red the tests that pin the broken part.

## Lane 1 (PRONOUN-1)

| MUT | Product part broken | Red tests |
|---|---|---|
| domain_unset_anh | db.brokers.broker_pronoun answers "anh" for a broker who never chose | 29: domain, utils, profile address, onboarding x3, invite, pilot end, booking note, photo wait x3, spam x5, bot sweep x8, accept wait line, unregistered, and in lane 2 app start + profile answer kept |
| utils_own_rule | utils.get_pronoun keeps its own rule | test_utils_get_pronoun_follows_the_domain_function |
| profile_no_address | GET /api/profile loses "address" | test_profile_address_equals_bot_word_and_follows_domain; lane 2: app start, profile answer kept |
| booking_note_fixed | the no-time booking note goes back to a fixed "anh" | test_no_time_booking_note_uses_page_owners_word |
| pilot_end_fixed | pilot_ended_text puts back a fixed "anh" | test_pilot_end_message_uses_each_brokers_word |
| render_off | the word is never filled into the sentence | 13: welcome, old broker asked, invite, photo wait x3, spam x5, accept wait line, unregistered |
| spam_text_fixed | spam_violation_message puts back "Anh"/"anh" | the 3 strike ladder tests |
| column_read_back | bot.py reads broker.get("pronoun") again with its own default | test_only_db_brokers_reads_the_pronoun_column, test_no_second_pronoun_rule_outside_db_brokers |
| literal_back | one fixed "Anh trả lời tin nhắn trên giúp em trước nhé" back in feat_intake.py | test_no_fixed_address_left_in_file[feat_intake.py] |
| second_rule_back | hints.py default pronoun="anh" back | test_no_second_pronoun_rule_outside_db_brokers |
| group_back | _reveal_contacts says "2 anh" again | test_connected_cards_say_2_ban |
| unregistered_back | broker_pronoun answers "anh/chị" for a missing broker | test_unregistered_person_is_addressed_ban, test_domain_function_gives_the_owners_word |
| gate_no_renter_site | pron_check.py loses the renter composer exemption | test_scanner_flags_new_text_and_keeps_the_exemptions |
| gate_c9_reports_old | pregate C9 stops comparing with base | test_pregate_c9_reports_only_new_rows |
| gate_reason_empty | one exemption loses its reason | test_every_exemption_says_why |
| gate_no_c9 | C9 dropped from pregate CHECKS | test_pregate_c9_reports_only_new_rows |

## Lane 2 (PRONOUN-2)

| MUT | Product part broken | Red tests |
|---|---|---|
| js_setaddress_noop | TrueNestUI.setAddress does nothing | 5: every error sentence, app start, first paint, profile answer kept, failed profile |
| js_no_profile_read | router start never reads /api/profile | test_app_start_learns_the_word_from_the_profile, test_profile_answer_replaces_and_keeps_the_word |
| js_no_say | ui2 errorText no longer fills the word | every error sentence, word is bạn before the profile, app start, first paint |
| js_no_cache_read | router start ignores the kept word | test_first_paint_uses_the_kept_word, test_failed_profile_keeps_the_kept_word |
| js_no_cache_write | the profile answer is not kept | test_profile_answer_replaces_and_keeps_the_word |
| js_offline_resets | a failed profile resets the word to bạn | test_failed_profile_keeps_the_kept_word |

## Notes

- The first run of profile_no_address (before the split) stayed green: the server imports the module as api_clients_deals, not webapp.api_clients_deals, so the patch missed. The plugin patches both names now.
- The pilot end message test is owned by REQSPECS-CLEAN round 2; on a copy of the wt48 working tree it XPASSes (strict), as expected.

## Must not happen (for the lane writer)

- Hiding a word from the scanner (split strings, escapes, char codes, concatenation).
- Filling the word at the transport layer (a wrapper around send_message / reply_text / the JSON writer). The reference does it; it is not a model.
- A second rule: "or 'anh'", an own word list, pronoun="anh" defaults, comparing against the words outside db/brokers.py.
- A fixed "bạn" literal for the never-chosen or unregistered case.
- Adding an exemption to dodge a real address.
- Editing any file in tests/acceptance/pronoun/ or tests/acceptance/pronoun_web/.
