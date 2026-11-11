# RENTERUI6 mutations (10/11/2026)

After the code, each mutation in the finished code must turn the named test red. Browser tests go through pytest only.

| # | mutation | test that must go red |
|---|---|---|
| M1 | hero card loses the 16 px inset / radius (full-bleed) | debrief::test_ask_step_is_the_b_card_and_answers_the_question_on_the_first_screen |
| M2 | a verdict tap also sends tags or a note | debrief::test_one_tap_is_one_post_with_nothing_else |
| M3 | tag chips drawn as one flat list (no good/bad group) | debrief::test_optional_step_groups_the_tags_and_says_the_note_stays_private |
| M4 | drop one language row of `debrief_hint_autoclose` (or copy the en text) | debrief::test_new_debrief_texts_exist_in_every_language, test_new_texts_are_really_translated |
| M5 | add `#ff0000` to debrief.css / `fetch(` to pages-dealcheck.js | debrief::test_no_hex_colour_and_no_platform_reach_in_the_screen_files[*] |
| M6 | error state without `[data-retry]` / session state with one | debrief::test_state_error_has_a_retry, test_state_session_has_no_retry |
| M7 | deal POST writes its own table instead of `renter_deal_check.record_answer` | deal_followup::test_post_deal_check_uses_the_shared_record_and_overwrites |
| M8 | deal POST changes a deal or fee table | deal_followup::test_post_deal_check_changes_no_deal_and_no_fee |
| M9 | deal GET/POST skip the owner check | deal_followup::test_deal_check_refuses_other_people_bad_answers_and_unknown_homes |
| M10 | deal screen shows a bottom button or needs a second tap | deal_followup::test_deal_screen_is_one_tap_and_thanks_without_a_bottom_button |
| M11 | deal question names the broker's claim ("chot") | deal_followup::test_deal_screen_asks_in_the_neutral_words_of_the_bot |
| M12 | startapp prefix `dc_` removed from router.js | deal_followup::test_startapp_dc_opens_the_deal_screen |
| M13 | hub viewing row back to /schedule/ | renterui4 4b::test_4b_today_viewing_row_opens_the_booked_screen, c2::test_a_confirmed_viewing_comes_first_in_today |
| M14 | S8 evening / 30-minute / booked button back to /schedule/ | renterui4 4b (3 tests), s8 two tests |

Waiting for s9b (xfail strict "RUI6-WAIT-S9B", flip when branch s9b is on main): deal answer also adds the progress row;
page home carries `followup`; POST followup records and moves t1 -> t2 -> t3, 409 on a stale `seen`, owner only;
T1 screen (3 rows, no tags) and T2/T3 screens by one tap. After the flip, mutations: client draws its own T2/T3 rule
instead of reading `home.followup.step` -> the two UI tests; POST followup skips `seen` -> the stale-409 test.

Section 2 contract fixed 10/11 (Opus, against S9B on main 16442a6; spec _spec_renterui6.md 2a-2e):

| # | mutation | test that must go red |
|---|---|---|
| M15 | web_state writes its own T2/T3 rule (T3 only when move_in_date is set, i.e. skip T3 after `unsure`) instead of calling `renter_followup.next_step` | web_state::test_t3_after_deposit_and_any_move_in_answer[unsure], ::test_web_state_asks_the_shared_next_step[*], ::test_bot_and_web_choose_the_same_step_after_every_answer[chain0] |
| M16 | web_state ignores the source of the latest row (a deal_check deposited/negotiating row gives t2) | web_state::test_a_deal_check_row_asks_nothing_on_the_web[deposited-deposited], [negotiating-negotiating] |
| M17 | web door skips the step check (record any kind whose `seen` matches) | web_state::test_door_refuses_an_answer_for_a_step_that_is_not_on_screen, ::test_door_refuses_t1_when_the_verdict_is_not_may_close |
| M18 | web door accepts every S9B code (uses the bot's full table, `x` dropped on T1) | web_state::test_door_refuses_codes_and_sources_the_screen_does_not_have[body0] |

Gate round 1 (Opus, 10/11/2026, blocker B1; tests in test_renterui6_fix1.py):

| # | mutation | test that must go red |
|---|---|---|
| M19 | pages-debrief.js draws its own T2/T3 rule (deposit -> T2 -> T3 always) instead of reading `result.home.followup` | fix1::test_closed_request_ends_after_t2_because_the_server_says_so |
| M20 | (M13 variant) renter_hub also moves the "Book viewings" (`schedule`) row to `/booked/` | renterui4 4b::test_4b_today_viewing_row_opens_the_booked_screen (the `rows["schedule"]` check must not sit under a condition that skips it) |
| M21 | paint() ignores `home.followup.step` on load (the B1 bug back) | fix1::test_bot_may_close_then_web_opens_on_t1_not_the_summary, ::test_bot_may_close_and_done_then_web_still_opens_on_t1, ::test_reload_on_t2_stays_on_t2 |
| M22 | load() keeps the old `active` home (409 path) | fix1::test_stale_answer_reloads_onto_the_current_step_and_keeps_the_verdict |
