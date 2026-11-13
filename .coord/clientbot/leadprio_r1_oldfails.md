# LEADPRIO round 1 - old suite failures, independent classification (02/11/2026)

Worktree D:\TrueNest\TrueNestLP (uncommitted). Totals: 60 failures. A=46 B=7 C=5 D=2 E=0. Main passes the 3 misc tests re-run there, so none is E.

| test id | class | reason |
|---|---|---|
| tests/acceptance/cb2a/test_cb2a.py::test_g4_cap_decides_who_gets_a_slot_and_who_waits[3-bot] | A | parametrized cap 3/10 via stored max_brokers; spec L6 ignores it, cap fixed 5 |
| tests/acceptance/cb2a/test_cb2a.py::test_g4_cap_decides_who_gets_a_slot_and_who_waits[3-web] | A | parametrized cap 3/10 via stored max_brokers; spec L6 ignores it, cap fixed 5 |
| tests/acceptance/cb2a/test_cb2a.py::test_g4_cap_decides_who_gets_a_slot_and_who_waits[10-bot] | A | parametrized cap 3/10 via stored max_brokers; spec L6 ignores it, cap fixed 5 |
| tests/acceptance/cb2a/test_cb2a.py::test_g4_cap_decides_who_gets_a_slot_and_who_waits[10-web] | A | parametrized cap 3/10 via stored max_brokers; spec L6 ignores it, cap fixed 5 |
| tests/acceptance/cb2a/test_cb2a.py::test_g4_request_flips_to_matched_exactly_at_the_cap[3] | A | parametrized cap 3/10 via stored max_brokers; spec L6 ignores it, cap fixed 5 |
| tests/acceptance/cb2a/test_cb2a.py::test_g4_request_flips_to_matched_exactly_at_the_cap[10] | A | parametrized cap 3/10 via stored max_brokers; spec L6 ignores it, cap fixed 5 |
| tests/acceptance/cb2a/test_cb2a.py::test_g4_end_to_end_three_proposals_flip_a_cap_of_three_but_not_the_default[cap3] | A | parametrized cap 3/10 via stored max_brokers; spec L6 ignores it, cap fixed 5 |
| tests/acceptance/cb2b/test_cb2b.py::test_a_queued_lead_is_dropped_at_the_cap_and_who_proposed_is_not_affected | A | request built with cap=3/10 (max_brokers); premise removed, spec L6 |
| tests/acceptance/cb2b/test_cb2b.py::test_the_drop_rule_is_one_shared_domain_function | A | request built with cap=3/10 (max_brokers); premise removed, spec L6 |
| tests/acceptance/cb2b/test_cb2b.py::test_the_renter_cap_decides_who_gets_a_slot_and_one_more_is_told_full[3] | A | request built with cap=3/10 (max_brokers); premise removed, spec L6 |
| tests/acceptance/cb2b/test_cb2b.py::test_the_renter_cap_decides_who_gets_a_slot_and_one_more_is_told_full[10] | A | request built with cap=3/10 (max_brokers); premise removed, spec L6 |
| tests/acceptance/cb2b/test_cb2b.py::test_racing_for_the_last_slot_has_exactly_one_winner[3] | A | request built with cap=3/10 (max_brokers); premise removed, spec L6 |
| tests/acceptance/cb2b/test_cb2b.py::test_racing_for_the_last_slot_has_exactly_one_winner[10] | A | request built with cap=3/10 (max_brokers); premise removed, spec L6 |
| tests/acceptance/cb2b/test_cb2b.py::test_pin_the_race_harness_shows_one_winner_on_todays_hold_slot | A | request built with cap=3/10 (max_brokers); premise removed, spec L6 |
| tests/acceptance/cb2b/test_cb2b.py::test_a_full_request_does_not_open_the_form | A | request built with cap=3/10 (max_brokers); premise removed, spec L6 |
| tests/acceptance/cb2b/test_cb2b.py::test_a_full_refusal_comes_from_the_shared_rule | A | request built with cap=3/10 (max_brokers); premise removed, spec L6 |
| tests/acceptance/cb3/test_cb3_after.py::test_the_count_of_brokers_is_locked_too | A | calls renter_rules.set_max_brokers, removed by L6 |
| tests/acceptance/cb3/test_cb3_gate_r4.py::test_every_notice_kind_in_the_code_has_a_scene_here | B | new notice kind round_full has no scene in the test list; spec L7 adds notice:round_full (cb3 folder is on Codex do-not-touch list) |
| tests/acceptance/cb3/test_cb3_shortlist.py::test_a_key_of_another_request_is_unknown_here | B | submit refused priority_listing: listing <50 inside window; spec L4 (+L2) |
| tests/acceptance/compare/test_compare_auth.py::test_a_home_key_of_another_request_is_unknown | B | harness offer(): broker listing score <50 refused in 30-min window (priority_window/priority_listing); spec L2/L4 |
| tests/acceptance/compare/test_compare_contact.py::test_a_key_of_another_request_is_unknown_here | B | harness offer(): broker listing score <50 refused in 30-min window (priority_window/priority_listing); spec L2/L4 |
| tests/acceptance/compare/test_compare_more.py::test_every_proposal_of_every_match_request_of_the_request_is_read | B | harness offer(): broker listing score <50 refused in 30-min window (priority_window/priority_listing); spec L2/L4 |
| tests/acceptance/compare/test_compare_more.py::test_the_old_read_functions_are_byte_for_byte_the_same_as_the_base | B | db/match.py propose_refusal changed (renter branch); spec section 5 allows it |
| tests/acceptance/compare/test_compare_text_bot.py::test_the_just_saved_message_has_it_too | A | expects rb:nb broker-count buttons in saved message; removed by L6 |
| tests/acceptance/compare/test_compare_text_bot.py::test_the_page_touches_no_fetch_telegram_or_location | C | pages-offers.js requestMore() calls root.fetch('/api/renter/offers/.../more') directly |
| tests/acceptance/compare/test_compare_text_bot.py::test_the_url_lives_only_in_api2 | C | pages-offers.js requestMore() calls root.fetch('/api/renter/offers/.../more') directly |
| tests/acceptance/reqedit/test_reqedit_bot_web.py::test_get_returns_fields_in_the_edit_shape_options_and_the_ui_texts_in_the_request_language | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_bot_web.py::test_saved_message_keeps_the_count_buttons_and_adds_edit[vi] | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_bot_web.py::test_saved_message_keeps_the_count_buttons_and_adds_edit[en] | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_bot_web.py::test_saved_message_keeps_the_count_buttons_and_adds_edit[ru] | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_bot_web.py::test_saved_message_keeps_the_count_buttons_and_adds_edit[zh] | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_bot_web.py::test_saved_message_keeps_the_count_buttons_and_adds_edit[ko] | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_extra.py::test_http_lowering_the_count_under_the_proposers_is_409_with_why_proposed_and_minimum | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_gate.py::test_after_the_limit_only_the_broker_count_can_still_be_saved_over_http | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_gate.py::test_the_page_shows_the_count_only_form_at_the_limit_and_it_sends_only_the_count | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_gate.py::test_a_broker_who_already_proposed_is_not_requeued_by_a_larger_count | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_gate_bugs.py::test_an_edit_during_the_scan_cannot_send_the_old_budget | D | RecursionError: lead_priority.round_state -> _prospective_has_window -> matching.responder_candidates (test monkeypatches it to call edit) -> refresh_leads -> round_state ...; test guard is set only after edit returns; new code adds an extra responder_candidates call inside scan/refresh |
| tests/acceptance/reqedit/test_reqedit_gate_bugs.py::test_a_broker_who_turned_leads_off_is_not_requeued | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_gate_bugs.py::test_a_requeued_lead_shows_no_details_to_a_broker_now_in_debt_or_banned[debt] | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_gate_bugs.py::test_a_requeued_lead_shows_no_details_to_a_broker_now_in_debt_or_banned[banned] | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_gate_bugs.py::test_the_count_button_tells_the_renter_the_smallest_allowed_number | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_notify.py::test_lowering_the_count_below_the_number_who_proposed_is_refused_with_the_minimum | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_notify.py::test_the_bot_buttons_for_the_count_obey_the_same_floor | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_notify.py::test_raise_lower_raise_keeps_every_rule | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_notify.py::test_raising_the_count_after_it_was_full_requeues_the_brokers_dropped_for_lack_of_room | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_notify.py::test_a_broker_who_blocked_the_bot_is_not_requeued_by_a_larger_count | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_notify.py::test_requeue_does_not_flap_while_the_request_is_still_full | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_notify.py::test_the_unique_row_per_broker_and_request_survives_every_requeue | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_rules.py::test_all_eight_fields_are_saved_and_the_hidden_client_row_follows | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_rules.py::test_edit_gives_the_same_hidden_row_as_creating_the_request_with_the_final_values | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_rules.py::test_empty_changes_and_same_values_are_not_edits | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_rules.py::test_edit_status_shape_and_counts | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_rules.py::test_changing_only_the_broker_count_is_not_a_requirement_edit | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_rules.py::test_a_mixed_edit_after_the_limit_is_refused_whole | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/acceptance/reqedit/test_reqedit_rules.py::test_the_old_helper_still_exists_and_the_bot_button_for_broker_count_uses_the_rules | A | uses max_brokers / min_brokers / rb:nb / set_max_brokers / below_proposed / cap-3 world; all removed by L6 |
| tests/test_backend_hardening.py::TestOwnershipMatrix::test_request_routes_are_explicitly_handler_owned | B | route table now has POST /api/renter/offers/{request}/more; spec L7 route |
| tests/test_matching_web_followup.py::test_web_proposal_uses_bot_full_matching_criteria | D | api.get_propose now calls lead_priority.round_state -> match.get_match_request on the real DB while the test mocks api.db only: OperationalError no such table match_requests |
| tests/test_miniapp_cleanup.py::TestMiniAppCleanup::test_loaded_static_files_obey_layer_gate_and_are_served | D | api.get_propose now calls lead_priority.round_state -> match.get_match_request on the real DB while the test mocks api.db only: OperationalError no such table match_requests |
| tests/test_miniapp_cleanup.py::TestTemplateScreens::test_tools_page_script_is_loaded_by_index_and_obeys_layer_gate | D | api.get_propose now calls lead_priority.round_state -> match.get_match_request on the real DB while the test mocks api.db only: OperationalError no such table match_requests |
| tests/test_web_photo_upload.py::test_no_fetch_outside_api2_js | C | pages-offers.js has a direct fetch(  |
