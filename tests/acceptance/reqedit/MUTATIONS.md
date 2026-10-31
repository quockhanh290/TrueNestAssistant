# REQEDIT fixed mutation list (round 0, 30/10/2026)

Each line: product function, how it is broken, which test file or test must turn red. Run each mutation only against the files named. Not run yet (no product code exists).

## Auth (test_reqedit_auth.py)
M1 server renter auth: accept initData signed with BOT_TOKEN as well -> test_broker_signed_initdata_does_not_open_renter_route_even_for_same_telegram_id.
M2 server broker auth: accept initData signed with RENTER_BOT_TOKEN -> test_sale_signed_initdata_does_not_open_any_broker_route_even_for_a_real_broker.
M3 renter auth: call db.gate.note_bot_use -> test_renter_calls_leave_no_broker_record_and_no_pilot_usage.
M4 renter auth: skip the not-configured check (empty token validates nothing but returns 401) -> test_missing_sale_token_refuses_renter_route_clearly_and_leaves_brokers_alone (both params).
M5 renter auth: do not treat token equal to BOT_TOKEN as not configured -> test_sale_token_equal_to_broker_token_counts_as_not_configured.
M6 renter route: honour ?demo=1 under DEV_MODE -> test_demo_mode_never_opens_the_renter_route.
M7 ownership: return 403 or a different body for someone else's request -> test_other_renter_gets_the_same_answer_as_a_missing_request.
M8 GET body: add phone or original_text -> test_renter_response_carries_no_contact_or_raw_text.
M9 Route.role default wrong or renter routes left broker -> test_role_is_a_route_property_and_only_renter_routes_use_it.

## Rules (test_reqedit_rules.py)
M10 validate_edit: drop the 200 million cap, or the min>max check against the STORED max_price -> INVALID cases max_price_over_200m, min_over_stored_max.
M11 validate_edit: ignore unknown keys instead of refusing -> unknown_field_* cases.
M12 validate_edit: accept 4 or "5" or True for max_brokers -> brokers_* cases.
M13 edit_request: apply valid fields before validation fails (partial save) -> test_a_valid_field_next_to_an_invalid_one_is_not_applied.
M14 edit_request: count a no-change save (mark_requirement_changed on equal values) -> test_empty_changes_and_same_values_are_not_edits.
M15 edit_request: skip the owner check -> test_not_owner_and_missing_look_the_same_and_change_nothing.
M16 edit_request: skip expires_at check (trust status only) -> test_request_that_expired_a_second_ago_is_not_editable_even_before_the_expiry_job_ran.
M17 edit_request: allow chosen -> test_request_with_a_chosen_broker_is_locked.
M18 edit_request: set expires_at = now + 7 days -> test_edit_does_not_extend_the_seven_days.
M19 limit gate: allow 4 or refuse at 3 -> test_three_edits_are_allowed_and_the_fourth_is_refused_out_loud.
M20 limit gate: return ok False without text, or save part before refusing -> same test (text and snapshot comparison).
M21 counter: count every edit instead of once per window -> test_edits_inside_one_five_minute_window_count_once.
M22 counter: count a max_brokers-only edit -> test_changing_only_the_broker_count_is_not_a_requirement_edit, test_a_mixed_edit_after_the_limit_is_refused_whole.
M23 write alias: leave budget_max in parsed_fields -> test_legacy_alias_keys_cannot_hide_the_new_value.
M24 hidden row writer: not called by create_request, or by edit_request -> test_a_new_request_already_writes_pets_and_excluded_areas_to_the_matcher_row, test_edit_gives_the_same_hidden_row_as_creating_the_request_with_the_final_values.
M25 hidden row writer: write pets "none" literally -> test_pets_none_or_missing_writes_no_pet_owner_flag, test_optional_fields_can_be_cleared.
M26 renter_text: drop one language of one EDIT kind, or return the English text for ru/zh/ko -> test_every_edit_text_kind_exists_in_all_five_languages, test_refusal_texts_follow_the_request_language.
M27 edit_request: call demand_ai or record_ai_call -> test_editing_never_calls_ai_and_never_counts_an_ai_use.
M28 edit_status: swap the order expired/closed, or ignore pending_sync for limit -> test_edit_status_reasons, test_edit_status_shape_and_counts.

## Matching (test_reqedit_match.py)
M29 renter pet filter removed (only the soft demotion) -> test_new_request_with_pets_does_not_queue..., test_the_proposal_page_matcher_also_drops_the_banned_listing, test_adding_pets_by_edit_cancels...
M30 pet filter applied when pets is "none" -> test_pets_none_does_not_filter.
M31 pet filter applied to broker-to-broker clients -> existing matching tests (run them with this lane).
M32 excluded_areas not written to the hidden row -> the three ward tests.
M33 snapshot not cleared on edit -> test_the_matching_input_is_live_right_after_an_edit_even_when_an_old_snapshot_exists.
M34 first_edit_due shortcut also applied to a virtual owner -> test_a_proposer_gets_one_change_notice_five_minutes_after_the_last_edit_and_no_reset_sentence.
M35 first_edit_due shortcut removed for broker owners -> test_PROTECTION_old_broker_request_first_edit_is_due_on_the_next_tick.
M36 change_limit notice removed for broker owners -> test_PROTECTION_broker_request_still_gets_the_change_limit_notice_on_the_fourth_edit.
M37 build_broker_post pets check back to truthiness -> test_broker_post_says_pets_only_when_the_renter_has_pets.

## Notify, queue, cap, board (test_reqedit_notify.py)
M38 proposer notice sent per edit (not per window) or before 300 seconds after the last edit -> first test of the file.
M39 notice keeps the "60 phut" sentence for virtual owners -> same test; removing it for broker requests -> test_PROTECTION_broker_holder_text_for_a_broker_request_is_unchanged.
M40 notice sent to brokers who only received the lead -> test_brokers_who_only_received_the_lead_get_no_change_notice.
M41 no-op edit notifies -> test_no_op_edit_tells_nobody.
M42 queued leads not rewritten -> test_unsent_leads_are_rewritten_so_the_old_content_is_never_sent.
M43 queued lead not cancelled when no longer matching -> test_an_unsent_lead_is_cancelled_when_the_broker_no_longer_matches.
M44 send_due uses the payload loaded before the slice (no re-read) -> test_an_edit_made_while_the_queue_is_sending_cannot_leak_old_content_to_the_next_broker.
M45 rewrite drops the limited marker or shows details -> test_limited_leads_keep_their_short_form_after_an_edit.
M46 below_proposed gate missing, or the bot button bypasses it -> the two broker-count floor tests, test_raise_lower_raise_keeps_every_rule.
M47 requeue also revives rows with attempts >= 1 -> test_a_broker_who_blocked_the_bot_is_not_requeued_by_a_larger_count.
M48 requeue runs while the request is full -> test_requeue_does_not_flap_while_the_request_is_still_full.
M49 requeue never runs -> test_raising_the_count_after_it_was_full_requeues_the_brokers_dropped_for_lack_of_room.
M50 send_queue unique index changed or a second row made per broker -> test_the_unique_row_per_broker_and_request_survives_every_requeue, test_a_broker_who_already_got_the_lead_is_not_told_again_and_has_one_row.
M51 board edit made on every tick, or not retried after an error, or text with phone -> the board tests of the file.
M52 board edit made for a no-change edit -> test_a_no_op_edit_does_not_touch_the_board.

## Bot = web, entry, page (test_reqedit_bot_web.py)
M53 web handler with its own range check (for example max_price up to 300 million) -> test_web_and_direct_call_give_the_same_answer_and_the_same_data (bad_price / price_range cases) and the spy test.
M54 PUT route that calls the rule via a copied import (not the module attribute) -> test_the_web_route_goes_through_the_shared_function.
M55 _open_view without the Edit button, with a second web button, or Edit shown for a chosen request -> the open view tests.
M56 _saved_view without the count buttons or without Edit -> test_saved_message_keeps_the_count_buttons_and_adds_edit.
M57 MINIAPP_EDIT_READY left False, or edit_note_temp still used -> test_flag_is_on_in_the_commit_that_ships_the_screen, test_the_temporary_close_and_recreate_sentence_is_gone_from_every_screen.
M58 pages-request.js with fetch(, window.Telegram, a hex color, or a Vietnamese word -> the static page tests.
M59 docs page map not updated -> test_page_map_document_lists_the_new_screen_and_the_tap_count.

## Equivalent or not mutation-testable here
Screenshots at 390 px, the keyboard-open check and the real Telegram check are not covered by these tests (gate, by hand).

## Sua G12 (cross-check by a second reviewer, 31/10/2026, before the lane goes to Codex)
Method: read all 147 tests against the spec and the owner decisions; ran the whole folder on 8802f90 (134 red by AssertionError, 13 green = protections and preconditions); ran 10 scratch probes of the fixtures on the real base (dropped lead rows, send slice, limited leads, board post, snapshot, sync timing); checked every column, table and function the tests use against the code.
S1 test_pets_none_or_missing_writes_no_pet_owner_flag and test_optional_fields_can_be_cleared accepted the literal word none in clients.pets, so mutation M25 (write none literally) was not caught by them and spec 5.2 was not pinned. Now only NULL or empty text passes.
S2 test_every_edit_text_kind_exists_in_all_five_languages passed no used slot although spec 9.1 gives edit_edits_left the slots left and used; now passes used=1 (a text with a used slot can no longer fail on a slot the test forgot).
S3 test_the_web_route_goes_through_the_shared_function: the spy named its first parameter tg, the spec names it tg_id, so a handler calling edit_request(tg_id=...) would have broken the spy. Names now follow spec section 4.
S4 test_page_map_document_lists_the_new_screen_and_the_tap_count: the second check (regex r_ followed by anything) was true for any text containing the letters r_ (for example user_id). Now it needs the word startapp and a token r_<...> in the same page-map file. The tap count is still not checked by a test (gate, by hand).
Spec text (no behaviour change, only what the tests already require): unknown_field error carries the offending key as field; HTTP 409 body carries why / proposed / min_allowed; the proposer notice carries requirements_summary verbatim; set_max_brokers keeps its own ownership read for not_yours and maps any not_editable to closed.

## Extra groups 31/10 (test_reqedit_extra.py, 6 tests, all red on 8802f90 by AssertionError)
M60 get_propose for a lead-only broker still shows the old summary or budget, or offers a listing over the new budget -> test_lead_only_broker_opening_the_page_sees_the_new_need_and_gets_no_more_messages.
M61 a lead-only broker is messaged after the edit -> same test.
M62 HTTP 409 for below_proposed without why, proposed or min_allowed, or the save goes through -> test_http_lowering_the_count_under_the_proposers_is_409_with_why_proposed_and_minimum.
M63 on_start or on_my (real handlers, fake update) without the Edit web_app button, with Edit for a chosen request, or without Close -> the two real_start_and_my tests.
