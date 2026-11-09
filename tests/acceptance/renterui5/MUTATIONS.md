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
