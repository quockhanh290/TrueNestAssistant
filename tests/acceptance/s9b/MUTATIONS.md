# S9B fixed mutation list (round 0, 08/11/2026). Spec: .coord/s9b/spec.md

Each mutation breaks one PRODUCT function after the lane lands; the named tests must turn red (R5). Run each mutation
only against the files named (G7). Apply in-process (monkeypatch or code edit + importlib.reload), never by editing a test.

| id | product function (to be written) | how it is broken | must turn red |
|----|----------------------------------|------------------|---------------|
| M1 | feat_renter (may_close branch of on_callback `rb:dv`) | draw main's tag step (`_debrief_optional`) instead of T1 | test_s9b_chain.py::test_may_close_shows_t1_instead_of_tags_with_done_on_the_last_home, ::test_no_step_asks_a_price |
| M2 | renter_followup.next_step | after negotiating go to the end-of-home screen (skip T2) | test_s9b_chain.py::test_negotiating_asks_move_in_then_ends_the_home_without_t3 |
| M3 | renter_followup.next_step | ask T3 after negotiating too | test_s9b_chain.py::test_negotiating_asks_move_in_then_ends_the_home_without_t3 |
| M4 | renter_followup.record | UPDATE the latest row of the same kind instead of INSERT | test_s9b_chain.py::test_rows_are_appended_with_their_own_time_and_never_overwritten, test_s9b_followup.py::test_an_old_t4_button_after_the_next_answer_is_stale |
| M5 | renter_followup.record | ignore the `{n}` seen-count of the callback | test_s9b_chain.py::test_an_old_t1_button_after_t2_is_stale_and_writes_nothing, ::test_the_same_t1_button_twice_writes_one_row, test_s9b_followup.py::test_an_old_t4_button_after_the_next_answer_is_stale, ::test_t5_comes_after_the_request_was_closed |
| M6 | renter_followup.record | skip the owner check (any Telegram id may answer) | test_s9b_chain.py::test_another_person_cannot_answer_t1 |
| M7 | renter_followup.record (close=yes) | write the row but do not call renter_rules.close_request_for | test_s9b_chain.py::test_t3_yes_closes_the_request_through_s12_once_and_the_broker_summary_still_goes, test_s9b_followup.py::test_t4_stops_when_the_request_is_closed |
| M8 | renter_followup.move_in_date | use the host (UTC) date instead of the Vietnam date | test_s9b_dates.py::test_move_in_choice_maps_to_an_approximate_date[answered4-this_week-expected4] |
| M9 | renter_followup.move_in_date | this_month = today + 30 days | test_s9b_dates.py (answered2, answered6, answered8), test_s9b_chain.py::test_rows_are_appended_with_their_own_time_and_never_overwritten |
| M10 | renter_debrief.close_due (last-tap mark) | use MAX(renter_debrief.updated_at) only (main) | test_s9b_chain.py::test_t1_and_t2_taps_move_the_two_minute_mark |
| M11 | renter_followup.plan_followups (T4) | anchor +24 h on the answer time instead of renter_debrief_closed.closed_at | test_s9b_followup.py::test_t4_counts_from_the_close_not_from_the_answer |
| M12 | renter_followup.plan_followups (T4) | keep reminding after +3 days (add a +7 days step) | test_s9b_followup.py::test_negotiating_gets_t4_at_24h_and_3_days_after_the_close_and_then_never |
| M13 | renter_followup.plan_followups (T4) | ignore the latest progress (remind deposited/dropped homes too) | test_s9b_followup.py::test_t4_dropped_stops_the_last_reminder, ::test_deposit_and_liked_homes_get_no_t4, ::test_t4_deposit_goes_on_to_move_in_and_t3_and_stops_t4 |
| M14 | renter_followup.plan_followups (T4) | queue with next_try_at=due, not quiet_until(due) | test_s9b_followup.py::test_t4_waits_for_the_end_of_the_quiet_hours |
| M15 | renter_followup.plan_followups (T5) | use a hard-coded 07:00 end instead of db.settings quiet bounds | test_s9b_followup.py::test_t5_waits_for_a_late_quiet_end |
| M16 | renter_notify.ENDED_KINDS | leave notice:followup_movein out | test_s9b_followup.py::test_t5_comes_after_the_request_was_closed |
| M17 | renter_followup.plan_followups (T5) | plan T5 for unsure / dropped homes (fall back to end of month) | test_s9b_followup.py::test_unsure_and_dropped_never_get_t5 |
| M18 | renter_followup.asked_today | always return False | test_s9b_dealcheck.py::test_deal_check_waits_when_t1_was_asked_the_same_day, ::test_t4_waits_when_the_deal_check_went_the_same_day, ::test_t5_waits_when_the_deal_check_went_the_same_day (re-added by the gate 10/11 with a negotiating home), ::test_deal_check_waits_when_t1_was_skipped_with_done_the_same_day |
| M20 | renter_debrief._broker_summary | append the S9B progress label to the home line | test_s9b_chain.py::test_the_broker_sees_nothing_new |
| M21 | renter_text (ru table) | copy the en followup_* strings into ru | test_s9b_texts.py::test_ru_zh_ko_are_translated_not_copied[ru] |
| M22 | renter_text (en table) | followup_movein_next_week = "This week" | test_s9b_texts.py::test_buttons_of_one_message_are_distinct[en], ::test_en_and_vi_keep_the_owner_meaning[en-words0] |

## Must not happen (spec 14)
A price question at any step; an UPDATE or DELETE on renter_home_states; a renter answer reaching the broker, a deal or a
fee; T4 before the viewing closed, after +3 days, or for a home not negotiating/thinking; T5 for an unsure or dropped
home; two progress questions about the same home on the same Vietnam day; an S9B message inside the quiet hours; a press
on an old message that writes a row.

## Added after the owner answers (popup 08/11)

| id | product function | how it is broken | must turn red |
|----|------------------|------------------|---------------|
| M23 | renter_notify.outbox_batch / _still_due (deal_check, Q1) | send a waiting deal_check even when the latest progress is deposited or dropped | test_s9b_dealcheck.py::test_deal_check_is_dropped_when_t1_said_deposited, ::test_deal_check_is_dropped_when_t4_said_dropped |
| M24 | renter_notify (deal_check, Q1) | drop every deferred deal_check (also when negotiating) | test_s9b_dealcheck.py::test_deal_check_waits_when_t1_was_asked_the_same_day, ::test_a_deal_check_not_renting_answer_stops_t4 |
| M25 | feat_renter rb:dc branch / renter_followup (Q1) | record the deal_check answer only in renter_deal_checks, no state row | test_s9b_dealcheck.py::test_the_deal_check_answer_is_kept_and_s9b_rows_are_untouched, ::test_a_deal_check_not_renting_answer_stops_t4 |
| M26 | renter_followup.plan_followups (T4, Q4) | skip may_close homes that have no progress row | test_s9b_followup.py::test_skipping_t1_with_done_counts_as_thinking_and_gets_t4 |
| M27 | renter_followup.move_in_date (Q3) | allow the date to equal the answer day | test_s9b_dates.py (answered3, answered6, answered7) |
| M28 | renter_followup.plan_followups (T5, Q3) | next_try_at = 07:00 of the date instead of 09:00 | test_s9b_followup.py::test_t5_goes_at_nine_not_earlier |
| M29 | renter_debrief._close / renter_notify (Q5) | still send notice:debrief_done for a request closed by T3 yes | test_s9b_chain.py::test_t3_yes_closes_the_request_through_s12_once_and_the_broker_summary_still_goes |
| M30 | renter_followup.plan_followups (T5, Q6) | no second T5 after "Chưa" | test_s9b_followup.py::test_t5_not_yet_asks_once_more_after_three_days_then_never |
| M31 | renter_followup.plan_followups (T5, Q6) | ask again after every "Chưa" (no cap) | test_s9b_followup.py::test_t5_not_yet_asks_once_more_after_three_days_then_never |

## Added by the gate (10/11/2026)

| id | product function | how it is broken | must turn red |
|----|------------------|------------------|---------------|
| M32 | renter_followup.asked_today | drop the `renter_debrief verdict='may_close'` branch (T1 skipped with [Xong] no longer counts) | test_s9b_dealcheck.py::test_deal_check_waits_when_t1_was_skipped_with_done_the_same_day |
| M33 | renter_followup.notice_still_due (deal_check) | drop the deal_check also when the latest progress is negotiating | test_s9b_dealcheck.py::test_t5_waits_when_the_deal_check_went_the_same_day, ::test_deal_check_waits_when_t1_was_asked_the_same_day |
| M34 | renter_notify.outbox_batch (S9BFIX-1, after the fix lands) | forget the per-batch set of (request, home) already claimed | test_s9b_dealcheck.py::test_deal_check_and_t4_due_in_one_batch_send_only_one, ::test_t4_and_t5_held_to_a_late_quiet_end_send_only_one |

S9BFIX-1 (gate 10/11): the two one-batch tests are `xfail(strict=True)` until outbox_batch keeps a per-batch set of
(request_id, listing_id) for notice:followup_remind / notice:followup_movein / notice:deal_check and defers the second one
to quiet_until(next_vn_day(now)). The fix must remove both xfail marks in the same commit (strict: they turn XPASS -> fail).
