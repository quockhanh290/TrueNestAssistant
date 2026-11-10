# RENTERUI5 mutations (Opus round 0, 09/11/2026)

Guards (green today, must stay green). M1-M4 were run on 09/11 and each turned its guard red; the files were restored.

| # | mutation | guard that goes red | run 09/11 |
|---|---|---|---|
| M1 | add a line inside `renter_schedule.schedule_page` (lane 4 function) | test_r25_schedule_functions_of_other_lanes_unchanged | red |
| M2 | reword an existing line of `renter_text.py` (`none_open`) | test_renter_text_only_gains_lines | red |
| M3 | append a line to `webapp/static/v2/pages-schedule.js` | test_other_lanes_files_unchanged | red |
| M4 | add `fetch('/x')` to `pages-kept.js` | test_layers_in_the_screen_files[pages-kept.js] | red |
| M5 | change one class in the hub rows of `pages-me.js` (renderHub) | test_r25_hub_and_history_markup_identical_to_the_branch_start[/v2/me] | not run (browser), same mechanism as RENTERUI2 R25 |

Acceptance (xfail strict "RENTERUI5"; after the code these must catch):

| # | mutation in the finished code | test that must go red |
|---|---|---|
| A1 | `doors()` back to `not ended` for contacts | api::test_d3_contacts_door_stays_open_after_the_request_ended[*], ui::test_d3_privacy_opens_the_contacts_of_a_closed_request |
| A2 | bot /my lists ended logs by its own query instead of `renter_hub.contact_logs` | api::test_d3_bot_my_reads_the_shared_log_function |
| A3 | `contact_logs` keeps the 30-day window | api::test_d3_contact_logs_have_no_30_day_limit_and_list_newest_first, api::test_profile_outlives_the_hub_window_of_30_days |
| A4 | thumbs built from the /api/renter/tgphoto/ link | api::test_c8_contacts_and_kept_never_send_a_temporary_telegram_photo_link, ui::test_d4_* |
| A5 | `liked` counts every answered home | api::test_c2_contact_rows_carry_a_photo_per_home_and_the_liked_count |
| A6 | kept group shown while the request is open | api::test_d2_hub_privacy_hides_kept_while_open..., ui::test_c5_privacy_while_open... |
| A7 | answering the keep question queues a broker message | api::test_d2_hub_privacy_hides_kept_while_open... (send_queue / renter_message_queue counts) |
| A8 | delete without closing the open request first (no S12) | api::test_d1_delete_closes_the_open_request_by_s12_then_forgets_the_renter |
| A9 | delete removes viewings / renter_debrief / intents rows | api::test_d1_broker_keeps_the_viewing_record_and_the_fee_link |
| A10 | delete keeps the request text or the S9 note | api::test_d1_no_personal_content_is_left_on_the_renter_side |
| A11 | delete leaves the request row with the renter's Telegram id (keep question still planned) | api::test_d1_a_deleted_renter_never_gets_the_keep_question |
| A12 | delete button without showConfirm, or POST on Cancel | ui::test_d1_cancel_in_the_confirm_sends_nothing |
| A13 | delete button coloured --c-primary | ui::test_c6_profile_ready_need_cells_rows_and_one_destructive_button |
| A14 | keep question moved to the bottom bar | ui::test_d2_privacy_after_close..., ui::test_d2_kept_page_question_in_the_content_without_a_bar |
| A15 | booked link shown after the request ended | ui::test_d3_contacts_of_a_closed_request_read_only |
| A16 | mock sentence "cannot be taken back" / "notes, budget" kept | api::test_new_texts_say_only_what_is_true |

## Fix round after gate 1 (Opus, 09/11/2026) - tests/acceptance/renterui5/test_renterui5_fix.py

All xfail strict "RUI5FIX" on a3f3d2c (except F9 contacts and F10 profile, green today). After the fix, each mutation
below in the fixed code must turn the named test red.

| # | mutation in the fixed code | test that must go red |
|---|---|---|
| X1 | `_money_range` passes raw VND to `renter_text.money` again (no / 1 000 000) | fix::test_f1_profile_budget_reads_in_millions_vi_and_ko |
| X2 | `hub_texts` fills open/closed/viewings/answers from SLOTS_EXAMPLE ('—') again | fix::test_f2_profile_texts_keep_the_activity_slots_for_the_page[*], fix::test_f2_profile_rows_show_real_numbers |
| X3 | Kept tile back to `profile.logs.length` | fix::test_f3_kept_tile_counts_homes_on_the_kept_page_and_opens_it, fix::test_f3_kept_tile_is_zero_while_nothing_is_kept |
| X4 | Kept tile without the tap to /kept/<id> | fix::test_f3_kept_tile_counts_homes_on_the_kept_page_and_opens_it |
| X5 | move_in printed raw (ISO) or language raw `vi` | fix::test_f4_move_in_month_year_and_language_label |
| X6 | drop the `[data-renter]` prefix from the lane rules (`.profile-row`, `.me-row` padding back to 0) | fix::test_f5_profile_rows_and_group_header_have_inner_padding[*], fix::test_f5_privacy_rows_have_inner_padding |
| X7 | privacy `<h1>` without the page-title class (browser size) | fix::test_f6_privacy_header_uses_the_page_title_style[light/dark] |
| X8 | privacy kept row body back to bare `<span>` / no group header / no "until" line / keep-choices margin 0 | fix::test_f7_privacy_kept_rows_blocks_header_until_and_spacing |
| X9 | privacy state block without svg/h2, error without [data-retry], loading without skeleton | fix::test_f8_privacy_four_states[*] |
| X10 | kept / profile block prints the title again as body | fix::test_f9_state_title_is_not_the_body[kept-*, profile-*] |
| X11 | contacts or kept state icon back to ICON.home, or error and session share one icon | fix::test_f10_error_lock_and_home_icons_differ[contacts/kept/privacy/profile] |
| X12 | contacts header drops the contacts_count label, or the count moves into the number card | fix::test_f11_* |
| X13 | privacy keep/drop without the `saving` lock or without PF.haptic | fix::test_small_privacy_keep_choice_haptics_and_one_post_while_saving |
| X14 | privacy keep/drop ignores 401 | fix::test_small_privacy_keep_choice_401_shows_the_session_state |
| X15 | re-add route `/me/privacy-old` | fix::test_small_dead_route_privacy_old_is_gone |
| X16 | `.me-row__text small` back to nowrap + ellipsis | fix::test_small_never_row_wraps_without_ellipsis[vi/ru] |
| X17 | profile row icon tile without an accent background / delete note transparent / pets chip blue | fix::test_small_profile_icon_tiles_red_delete_note_green_pets[light/dark] |
| X18 | privacy rows without icon tile or without the "Riêng tư" group header | fix::test_small_privacy_row_icons_and_private_group_header[light/dark] |

## Fix round after gate 2 (Opus, 10/11/2026) - tests/acceptance/renterui5/test_renterui5_fix2.py

All xfail strict "RUI5FIX2" on 960446f. After the fix, each mutation below must turn the named test red.

| # | mutation in the fixed code | test that must go red |
|---|---|---|
| Y1 | contacts row prints the channel span when `item.channel` is null (empty pill) | fix2::test_g1_closed_contacts_rows_have_no_empty_badge |
| Y2 | privacy drop success only removes the buttons again (no reload) | fix2::test_g2_privacy_drop_removes_the_kept_list_and_until_line |
| Y3 | kept empty body back to `keep_title`, or keep_empty_body missing in one language | fix2::test_g3_kept_empty_body_is_its_own_sentence |
| Y4 | kept page header margin back to 0, or 'until' line without [data-keep-until] / colour --c-text | fix2::test_g4_kept_page_header_apart_from_list_and_until_line_muted |
| Y5 | privacy keep/drop non-401 error leaves `button.disabled` true, or shows no toast | fix2::test_g5_privacy_keep_choice_network_error_unlocks_and_tells |
