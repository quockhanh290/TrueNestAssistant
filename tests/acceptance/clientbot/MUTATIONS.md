# CB1 fixed mutation list (gate round 0, rewritten 30/10/2026 for the new input flow)

Each mutation: product function, how it is broken, the test that must turn red. The gate applies these to the finished lane; a mutation that stays green means a missing test. Test names are in test_cb1.py.
Status: NOT yet verified against a real implementation (none exists). The checker's fake in the scratchpad implements the OLD single-select flow, so it cannot run the new tests green; mutations are unverified ("chua xac minh").

| # | Product function | How it is broken | Test that must be red |
|---|---|---|---|
| M1 | renter_rules.missing_steps | treat bedrooms 0 (studio) as missing | test_missing_steps_order_multi_choice_and_falsy_zero, test_read_request_vi_en_samples_and_phone_does_not_hide_budget |
| M2 | renter_rules.missing_steps | swap the order to area, budget, bedrooms | test_missing_steps_order_multi_choice_and_falsy_zero, test_questions_follow_budget_bedrooms_area_order_and_progress_lives_in_the_db |
| M3 | renter_rules.language_from_code | return en or vi instead of None for an unsupported code | test_language_from_code_returns_none_when_unsupported, test_start_with_an_unsupported_code_asks_the_language_first |
| M4 | renter_rules.detect_language | ignore scripts (Hangul/Han/Cyrillic) | test_detect_language_uses_scripts_only, test_language_button_then_scripts_decide_and_undetectable_text_keeps_it |
| M5 | renter_rules.detect_language | bring back a Latin keyword list ("can" reads as English/Vietnamese) | test_detect_language_uses_scripts_only |
| M6 | demand_ai.mask_contacts | no masking, or mask any 6+ digit run so 15.000.000 / 12000000-15000000 lose meaning | test_mask_contacts_removes_phones_zalo_usernames_but_keeps_money, test_ai_gets_no_phone_zalo_or_username_but_keeps_the_budget, test_contacts_are_never_stored_echoed_or_asked |
| M7 | demand_ai.read_demand | send the raw text to the AI (mask after, or not at all) | test_ai_gets_no_phone_zalo_or_username_but_keeps_the_budget |
| M8 | demand_ai.read_demand | no validation of AI district / budget / bedrooms | test_ai_values_that_fail_the_checks_are_left_empty |
| M9 | demand_ai.read_demand | no fallback to the rules on timeout / URL error / broken JSON / no key | test_ai_failures_fall_back_to_the_rules[*] |
| M10 | demand_ai.read_demand | wrong model, timeout other than 8, no 2000 cap, or no x-api-key | test_ai_request_shape_model_key_timeout_and_length_cap |
| M11 | demand_ai.read_demand | return the raw model dict instead of the reader shape (no bedroom_options, no areas) | test_ai_values_come_back_in_the_reader_shape_and_catalogue_names |
| M12 | feat_renter.on_text | call the AI on the main thread | test_the_bot_reads_with_the_ai_in_a_worker_thread_and_goes_straight_to_the_summary |
| M13 | renter_rules.ai_allowed | no limit, limit 10, or count kept in memory | test_ai_allowance_is_5_calls_per_request_and_the_customer_is_told, test_cancelling_the_draft_does_not_reset_the_ai_count_and_it_survives_a_reload |
| M14 | renter_rules.ai_allowed | /cancel or a new draft resets the count; or save does not reset it | test_cancelling_the_draft_does_not_reset_the_ai_count_and_it_survives_a_reload, test_a_saved_and_closed_request_gives_the_next_request_a_fresh_allowance |
| M15 | feat_renter.on_text | exhausted allowance but the customer is not told | test_ai_allowance_is_5_calls_per_request_and_the_customer_is_told |
| M16 | feat_renter.on_text | merge overwrites read fields with blanks, or replaces the draft | test_longer_text_is_merged_and_only_read_fields_overwrite |
| M17 | feat_renter.on_text | short number does not answer the pending question | test_short_number_answers_the_pending_question, test_answer_typed_short_numbers_only |
| M18 | feat_renter.on_text | nothing read drops into the button questions instead of the two choices | test_sentences_nothing_can_read_get_the_two_choices_not_the_questions, test_ai_that_reads_nothing_gives_the_two_choices |
| M19 | feat_renter.on_text | mid-flow text that reads nothing changes the draft | test_text_that_reads_nothing_mid_flow_changes_nothing_and_asks_again |
| M20 | feat_renter.on_callback | rb:bed / rb:area do not toggle (last value wins) | test_bedrooms_and_areas_take_many_choices_a_toggle_and_a_done_button, test_apply_answer_toggles_choices_and_rejects_bad_values |
| M21 | feat_renter.on_callback | done accepts an empty selection | test_done_with_nothing_chosen_is_refused |
| M22 | renter_rules.submit_draft | max_brokers default missing or not 5 | test_fully_readable_text_needs_one_confirm_tap_and_saves_everything, test_broker_count_defaults_to_five_and_a_later_tap_only_updates |
| M23 | renter_rules.set_max_brokers | accepts 7, another account, a closed request; or queues again | test_broker_count_defaults_to_five_and_a_later_tap_only_updates, test_broker_count_ignores_other_accounts_bad_values_and_closed_requests |
| M24 | renter_text.ask_brokers | drop the maximum, no-guarantee or disturbance idea in one language, or the 5 listings | test_broker_count_text_says_max_no_guarantee_disturbance_and_five_listings_in_every_language |
| M25 | renter_text.edit_note_kind | wrong default (miniapp wording), or the flag ignored | test_note_kind_is_a_pure_flagged_function_defaulting_to_the_temporary_wording, test_the_note_is_in_the_write_invitation_and_before_the_confirmation[*] |
| M26 | feat_renter | note missing from the write invitation or from the summary | test_the_note_is_in_the_write_invitation_and_before_the_confirmation[*] |
| M27 | db.renter._virtual_owner | accepted_bedrooms / accepted_areas not written | test_saved_request_has_virtual_owner_with_all_choices_and_nothing_goes_to_brokers |
| M28 | feat_renter.on_callback | token not compared, or a stale tap acts | test_old_message_button_after_a_new_text_is_stale_and_changes_nothing, test_a_mode_button_tapped_after_the_flow_moved_on_is_stale, test_another_accounts_button_changes_nothing |
| M29 | feat_renter.on_callback | double tap advances twice or confirms twice | test_tapping_the_same_answer_twice_advances_only_once, test_confirm_twice_makes_one_request_and_one_queue_row, test_a_confirmed_request_leaves_no_draft_behind (M29b: submit_draft keeps the draft) |
| M30 | feat_renter.on_callback | callback split with split(":") so rb:nb:/rb:close:<rid> breaks, or malformed data raises | test_malformed_callbacks_never_crash_or_change_state, test_broker_count_ignores_other_accounts_bad_values_and_closed_requests, test_close_needs_two_taps_and_a_second_close_says_already_closed |
| M31 | db.renter.get_draft | 24 h expiry off by one or never | test_draft_still_valid_just_inside_24_hours, test_expired_draft_creates_nothing_and_is_removed |
| M32 | renter_rules.close_request_for | no owner or status check | test_another_account_cannot_close_my_request, test_close_needs_two_taps_and_a_second_close_says_already_closed |
| M33 | renter_rules.start_gate / submit_draft | ValueError shown raw, or caps not enforced | test_open_request_blocks_a_second_one_and_offers_close, test_three_requests_in_seven_days_then_allowed_again, test_value_errors_at_confirm_become_customer_messages[*], test_an_unlisted_create_error_reads_as_the_stale_message_not_a_raw_code (M33b: reasons.get(str(exc), "stale") -> str(exc)) |
| M34 | feat_renter.on_text | contacts echoed, stored, or request_contact button added | test_contacts_are_never_stored_echoed_or_asked |
| M35 | feat_renter | reader given the host date, not db.vntime.now() | test_reader_gets_the_vietnam_clock_not_the_host_date |
| M36 | feat_renter.on_start | first screen asks the language even when the code is supported, or greets with no language buttons | test_start_with_a_supported_code_greets_with_language_and_mode_buttons[*] |
| M37 | renter_bot.load_token | token equal to the main bot accepted | test_token_equal_to_main_bot_counts_as_missing |
| M38 | renter_rules.missing_steps / feat_renter.on_text | a "room" (phong tro) text skips the bedroom question | test_a_boarding_room_text_still_asks_for_the_bedroom_count |
| M39 | demand_ai.read_demand / feat_renter.on_text | phone or username reaches any part of the HTTP body (system, metadata), not just the user message | test_ai_gets_no_phone_zalo_or_username_but_keeps_the_budget, test_the_bot_never_puts_a_phone_or_username_into_the_ai_http_body |
| M40 | feat_renter | the confirm summary goes back to printing the bare budget number (no unit) | test_confirm_summary_shows_a_15_million_budget_with_its_currency_unit[*], test_confirm_summary_zh_shows_12_5_million_as_1250_wan |
