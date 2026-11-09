# RENTERUI4 fixed mutation list (Opus round 0, 08/11/2026). R21: do not edit.

Gate rule G7: run each mutation only against the test named in "turns red". Acceptance mutations (A*) apply to the
code Codex writes, so the gate runs them from round 1 on. Guard mutations (G*) were run in round 0 on today's code
(applied, the guard went red with an AssertionError, the file restored with git checkout).
Run through pytest only (memory: tests never outside pytest).

| id | product function / file | how it is broken | turns red |
|---|---|---|---|
| A1 | renter_schedule.booked_page | order bookings by slot_at DESC | test_b1_bookings_are_nearest_first_..., test_b2_cards_nearest_first_... |
| A2 | renter_schedule.booked_page | drop broker_phone (or mask it with _mask) | test_b1_bookings_..., test_b2_cards_..., test_b2_call_dials_... |
| A3 | renter_schedule.booked_page waiting | sent_count = len(renter_availability rows) (4, ignores taken hours) | test_b1_waiting_rows_count_..., test_b2_waiting_list_... |
| A4 | renter_schedule.booked_page waiting | include intents with status 'declined' or 'cancelled' | test_b1_a_declined_or_cancelled_broker_leaves_both_lists |
| A5 | renter_schedule.booked_page waiting | add "broker_phone" to each waiting row and print it | test_b1_waiting_rows_..., test_b2_waiting_list_... |
| A6 | renter_schedule.booked_page | list bookings with slot_at < now too | test_b1_a_viewing_whose_hour_has_passed_is_not_listed |
| A7 | renter_schedule.booked_page | skip the renter_telegram_id check | test_b1_only_the_renter_who_owns_the_request_reads_it |
| A8 | renter_schedule.booked_page | viewing_tips built from a copied list instead of renter_prep.build_texts (drop question 7) | test_b1_the_pack_is_the_s8_function_... |
| A9 | renter_schedule.booked_page | home titles from parsed["building_name"] instead of renter_offers.safe_title / price not renter_text.money | test_b1_bookings_..., test_b2_cards_... |
| A10 | pages-booked.js buttons() | return { main: Call } (a bottom bar) | test_b2_own_route_with_back_and_no_bottom_bar, test_b2_loading_..., test_b2_empty_... |
| A11 | router.js fromStartParam | drop the bk_ line | test_b2_startapp_code_opens_the_booked_screen, test_static_router_... |
| A12 | pages-booked.js cancel | call API.cancelRenterBooking without PF.confirm | test_b2_cant_go_asks_first_..., test_b2_saying_no_keeps_the_booking |
| A13 | pages-booked.js cancel error | swallow the error (no [data-booked-error]) | test_b2_a_failed_cancel_is_told_and_the_card_stays |
| A14 | pages-booked.js Call | root.location.href = 'tel:' + n directly (bypasses PF.openTel) | test_b2_call_dials_the_full_number_through_the_platform, test_static_booked_page_file_... |
| A15 | pages-booked.js waiting row | render a "Remind" button inside [data-waiting] | test_b2_waiting_list_one_read_only_row_... |
| A16 | pages-booked.js paint | show the empty state whenever bookings == [] (ignore waiting) | test_b2_nothing_fixed_yet_shows_the_waiting_list_not_the_empty_state |
| A17 | pages-booked.js pack | render all 7 questions open (no fold) | test_b2_the_s8_lists_are_open_..._folded_to_three |
| A18 | pages-booked.js pack | render the pack on every card | same |
| A19 | pages-booked.js pack | hide the checks behind a toggle | same, s8::test_schedule_card_opens_the_tips |
| A20 | pages-booked.js paint | put a 600 px header block above the first card | test_b2_the_nearest_card_answers_when_who_and_call_in_the_first_frame |
| A21 | pages-booked.js state('error') | drop [data-retry] | test_b2_network_error_retries |
| A22 | pages-booked.js state('session') | add [data-retry] | test_b2_session_state_says_open_again_without_retry |
| A23 | pages-booked.js | ignore "ended" (draw the cards of a closed request) | test_b2_closed_request_is_locked_with_no_cards |
| A24 | schedule.css (booked card) | box-shadow: 0 1px 2px var(--c-text) | test_b2_flat_no_shadow_no_card_inside_a_card[light/dark] |
| A25 | pages-booked.js | wrap the homes of a card in their own filled rounded block | test_b2_flat_no_shadow_no_card_inside_a_card |
| A26 | pages-booked.js | add a map image / "Khu vực gần đúng" chip | test_b2_cards_nearest_first_... |
| A27 | pages-schedule.js /schedule paint | keep drawing data.bookings as [data-booking] cards | test_s1_book_viewings_only_picks_hours_... |
| A28 | pages-schedule.js | drop [data-booked-link] | test_s1_book_viewings_only_picks_hours_... |
| A29 | pages-schedule.js | draw the homes list after the board | test_s2_the_homes_to_view_head_the_screen_... |
| A30 | renter_schedule.schedule_page homes | price_text built with a different formatter ("12.000.000") | test_s2_the_homes_to_view_... |
| A31 | pages-schedule.js | show no hours until a day is opened (old chevron behaviour) | test_s3_the_seven_by_three_board_is_always_open |
| A32 | pages-schedule.js | [data-day-open] toggles the open day closed | test_s3_the_seven_by_three_board_is_always_open |
| A33 | pages-schedule.js | add the mock's big band "<b>N</b> free hours chosen" above the board | test_s4_one_number_the_chosen_hours_on_the_send_button |
| A34 | pages-schedule.js buttons() | send button text without the count | test_s4_one_number_... |
| A35 | schedule.css | .schedule-day card nested inside the board card with its own surface + radius 12 | test_s5_flat_board_no_shadow_no_nested_card_at_most_four_cards |
| A36 | pages-schedule.js shell | drop data-renter from the root | test_s5_flat_board_... |
| A37 | pages-booked.js | add fetch( for the cancel | test_static_booked_page_file_follows_the_layers_and_tokens |
| A38 | docs/design/navigation-2026-10-17.md | no /booked/ line | test_static_page_map_lists_the_booked_screen |
| G1 | pages-schedule.js '/pick/:id' block | change one character inside the block (round 0: 'pick_closed' -> 'pick_closedX') | test_renterui4_guards.py::test_g1_the_broker_pick_screen_is_untouched |
| G2 | renter_schedule.schedule_page | "bookings": [] | test_renterui4_guards.py::test_g2_the_schedule_answer_still_lists_the_booking |
| G3 | renter_text.py | reword one existing vi line (round 0: "Hủy lịch xem này?" -> "Hủy lịch này?") | test_renterui4_guards.py::test_g3_renter_text_only_gains_lines |
