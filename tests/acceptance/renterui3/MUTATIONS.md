# RENTERUI3 mutations (Opus round 0, 09/11/2026)

Run at the gate on the coded branch, one mutation at a time, each file with its own BOT_DB_PATH; the named test must
go red with an AssertionError, then revert. Guards (G*) are green today; xfail tests (A*) are checked after the code.

## Guards (test_renterui3_guards.py)

| id | mutation | test that must go red |
|---|---|---|
| G1 | pages-offers.js buttons(): add `secondary: {text: text('offer_shortlist')}` | test_owner_compare_keeps_one_bottom_button_book_n... (two bar buttons) |
| G2 | buttons(): `n: count + 1` | same (label != btn_schedule_n with n=2) - RUN in round 0: red "Đặt lịch xem 3 căn", list identity guard stayed green |
| G3 | confirmContact(): send `keys.slice(1)` | same (posted keys) |
| G4 | homeCard(): drop `UI.esc(home.area_label)` | test_r25_offers_list_view_and_home_detail_are_identical_to_renterui2 |
| G5 | detail paint: change one class name | same (detail) |
| G6 | compareView(): print the literal "Kevin Do" | test_p5_compare_shows_no_mock_only_data |
| G7 | touch webapp/static/v2/pages-me.js (one space) | test_lane3_touches_only_its_files |
| G8 | renter_text.py: edit the en offer_row_price value | test_renter_text_only_gains_lines_since_renterui2 |
| G9 | offers.css: `.offer-card{color:#fff}` | test_compare_files_have_no_hex_or_rgba_colours |
| G10 | RUI2_REF = a commit before RENTERUI2 (e.g. 91ef1b2) | test_control_ref_is_the_renterui2_code |

## Acceptance (test_renterui3.py, after the code)

| id | mutation | test that must go red |
|---|---|---|
| A1 | data-compare-col without the key | test_c1_each_home..., test_c2_every_card..., test_c5_* |
| A2 | price strip background var(--c-surface) | test_c1_each_home...[light, dark] |
| A3 | card width 360 px (one card fills the screen) | test_c1_columns_scroll_sideways... |
| A4 | drop the fit_reason_text from the fit row | test_c2_every_card... |
| A5 | row label hard-coded in English | test_c2_every_card..., test_c4_a_russian_compare... |
| A6 | always draw the negotiate row | test_c2_the_negotiate_row... |
| A7 | mark best on the rooms row of the home with most bedrooms (JS rule) | test_c3_best_rows... |
| A8 | [data-best] on the value span instead of the row | test_c3_best_rows... |
| A9 | glance price = last key of best.price (`.slice(-1)[0]` for `[0]`) | test_c4_on_a_price_tie_the_cheapest_tile_names_the_first_home... (added 09/11: sample D has one cheapest home, so test_c4_glance_says... alone let it live) |
| A10 | glance below the cards | test_c4_glance_and_the_first_price... |
| A11 | remove offer_glance_best_fit from OFFER_KINDS | test_c4_glance_labels_exist..., test_c4_glance_says... |
| A12 | pick button under the photo (static, not absolute) | test_c5_the_pick_sits_on_the_photo... |
| A13 | draw a pick on gone homes | test_c5_a_gone_home... |
| A14 | renter.css: drop the `box-shadow:none!important` reset and add `[data-renter] .offer-compare__card{box-shadow:0 1px 3px currentColor}` (the old `var(--sh-card)` changed nothing: tokens.css sets `--sh-card:none`) | test_c6_...[dark] |
| A15 | best row border-radius + a filled wrapper div around the rows | test_c6_... (card in card) |
| A16 | keep drawing offer_scroll_hint | test_c7_no_scroll_hint_line... |
| A17 | [data-home] on the pick button | test_c5_tapping_the_pick_only_ticks_the_home_and_opens_no_sheet (added 09/11: test_c5_tapping_a_card_head... taps the head only, so it let this live) |
| A18 | Q-B state never drawn (always draw the cards) | test_qb_one_home_compare..., test_qb_skipping_down... |
| A19 | keep the Book N bar while the Q-B state is shown | test_qb_one_home_compare... |
| A20 | [data-compare-back] reloads the page (picks lost) | test_qb_one_home_compare... |
| A21 | drop offer_compare_back from OFFER_KINDS | test_qb_texts_exist..., test_qb_one_home_compare... |
