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
