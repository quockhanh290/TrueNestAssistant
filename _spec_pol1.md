# POL1 - small clean-ups of the renter mini app (10/11/2026)

Branch pol1 (from 1c8b9af). Tests: tests/acceptance/pol1/test_pol1.py (plus two edits in older tests, listed at the end).
Owner approved the clean-up direction 10/11 (including the compare-tile change below, which edits _spec_renterui3.md 3.4).

## 1. Booked viewings / Book viewings (lane 4)
1. Booked screen with only the waiting list: the subtitle says nothing is fixed yet (new text `booked_subtitle_waiting`, 5 languages);
   with at least one booking it stays `booked_subtitle`. Tests: test_p1_waiting_only_booked_screen..., test_p1_with_a_booking..., test_p1_waiting_subtitle_exists_in_five_languages...
2. Book viewings page: the in-flow end of the page only clears the fixed share note (96 px + gutter; the router adds the bar height),
   so the blank under the last note is 0-48 px. Test: test_p1_schedule_page_leaves_no_big_blank...
3. Mutation A20 (600 px block above the first booked card) survived because the test judged the frame as 844 px for every phone.
   The test now runs at 844 and 700 px and judges the real window height (law unchanged). Test: test_b2_the_nearest_card_answers... [844, 700] in renterui4,
   and test_p1_a20_... in pol1.

## 2. Compare (lane 3)
1. "Cheapest" glance tile also shows the broker name of the cheapest home (second small line); "Best fit" tile unchanged.
   Spec change to _spec_renterui3.md 3.4, owner approved the clean-up direction 10/11. Tests: test_p2_cheapest_tile_names_the_broker, test_p2_the_glance_still_fits...
2. The pick button on a compare card is at least 32 x 32 px (CSS already had 32; now pinned). Test: test_p2_pick_button_on_the_compare_card_is_at_least_32px.

## 3. Offers page (shared)
1. No area to filter means no area chip (and no empty area block in the filter sheet); a filter row with no control in it is not drawn. Tests: test_p3_no_area..., test_p3_a_filter_row...
2. Inline save-error row: text is a span centred on the Retry button, wrapped balanced (no orphan word). Test: test_p3_inline_save_error_text...
3. Loading is a skeleton (pill row, photo card, two rows) and the loading words stay for screen readers only (sr-only); no bare text line. Test: test_p3_loading_uses_skeleton...

## 4. Lane 5 leftovers
1. Kept page: a failed save (not 401) unlocks the buttons and shows a toast (like G5 on Privacy). Tests: test_p4_kept_page_choice_network_error..., test_p4_kept_page_second_tap...
2. Empty Privacy for a renter with no request speaks the renter's language: the page keeps the texts fetched with Telegram language_code
   (region stripped, default vi) instead of the server fallback en. No server change. Tests: test_p4_empty_privacy_... [vi, ru, zh]

## Older tests touched
- renterui4/test_renterui4.py: A20 test parametrised by phone height (stricter, law unchanged).
- renterui5/test_renterui5_fix.py F8 empty: expected hub texts in vi (the phone language) instead of en (the server fallback that was the bug).
