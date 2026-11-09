# RENTERUI2 fixed mutation list (Opus round 0, 08/11/2026; A48-A64 and G5-G8 added in round 0b). R21: do not edit.

Gate rule G7: run each mutation only against the file named in "turns red". Acceptance mutations (A*) apply to the
code Codex writes, so the gate runs them from round 1 on. Guard mutations (G*) were run in round 0 on today's code
(each was applied, the guard went red with an AssertionError, the file was restored with git checkout).

| id | product function / file | how it is broken | turns red |
|---|---|---|---|
| A1 | pages-me.js /me paint (nav rows) | drop the privacy row from the rendered rows | test_renterui2.py::test_p2_hub_rows_are_the_api_rows_in_one_b_card_and_open_their_page |
| A2 | pages-me.js /me paint | add a sixth row data-me-row="contacts" (Who has your number) to the nav card | same test (row count) |
| A3 | pages-me.js /me paint | sort rows by label instead of API order | same test (order) |
| A4 | me.css (or renter.css) hub group | margin 0 / border-radius 0 (edge-to-edge list, not a B card) | same test (_framed) and test_p2_hub_today_is_the_main_question_with_no_bar_and_no_back |
| A5 | pages-me.js /me route | remove noBack: true (Back shows on the hub) | test_p2_hub_today_is_the_main_question_with_no_bar_and_no_back |
| A6 | pages-me.js /me route | buttons() returns { main: ... } on the hub | test_p2_hub_today_is_the_main_question_with_no_bar_and_no_back |
| A7 | pages-me.js paintState('error') | drop the [data-retry] button | test_b13_hub_four_states_in_b_frame[error] |
| A8 | pages-offers.js listView | render activeHomes() reversed | test_p3_offer_cards_follow_b_and_keep_every_home |
| A9 | pages-offers.js selectControl (card action row) | drop the Skip button | test_p3_offer_cards_follow_b_and_keep_every_home and test_p3_shortlist_and_skip_in_the_card_row_keep_main_behaviour |
| A10 | offers.css price strip | background var(--c-surface) instead of an accent token | test_p3_offer_cards_follow_b_and_keep_every_home |
| A11 | pages-offers.js list header | put a tall block (summary + hint) of 700px above the first card | test_p3_first_card_answers_the_main_question_in_the_first_frame |
| A12 | pages-offers.js state('session') | add the retry button to the session state | test_b13_offers_states_in_b_frame[session] |
| A13 | pages-offers.js /offers/:id/home/:key paint | move [data-price] after the spec grid and description | test_p4_detail_price_is_the_main_answer_in_the_first_frame |
| A14 | pages-offers.js detail paint | drop floor_text from the page | test_p4_detail_spec_grid_chips_and_every_main_fact |
| A15 | pages-offers.js detail paint | render amenities as one joined line, not chips | test_p4_detail_spec_grid_chips_and_every_main_fact |
| A16 | pages-offers.js detail paint | add a tel: link with a digit string in the contact card | test_p4_detail_contact_card_says_contact_is_hidden_and_has_no_link |
| A17 | pages-offers.js detailState('network') | drop the retry button | test_b13_detail_states_in_b_frame[network] |
| A18 | webapp/static/v2/index.html | link renter.css before tokens.css (or not at all) | test_p1_index_links_shared_renter_css_after_tokens_and_no_hex_in_lane_files |
| A19 | offers.css | add color: #ffffff to a rule | test_p1_index_links_shared_renter_css_after_tokens_and_no_hex_in_lane_files |
| A20 | pages-offers.js detail paint | add a "Price check" group with "17M" median | test_p4_detail_spec_grid_chips_and_every_main_fact and guards::test_p5_no_mock_only_data_on_the_three_screens |
| A21 | pages-offers.js detail bar | show two buttons (Choose + Book) | test_q1_detail_has_exactly_one_bottom_button_choose_this_home |
| A22 | pages-offers.js detail Choose | POST /shortlist with the one key before going back | test_q1_choose_returns_to_offers_with_the_home_ticked_and_saves_nothing_yet (posts == []) |
| A23 | pages-offers.js list load | reset the picks to in_shortlist only (main line 325), dropping the carried pick | test_q1_choose_returns_to_offers_with_the_home_ticked_and_saves_nothing_yet |
| A24 | pages-offers.js detail Choose | toggle: a ticked home's button unticks it | test_q1_a_ticked_home_shows_the_chosen_state_and_tapping_keeps_the_tick |
| A25 | renter_text.py | offer_pick_home only in en and vi (others fall back) | test_q1_choose_this_home_text_exists_in_five_languages |
| A26 | renter_offers.home_page | broker_name = raw display_name (no public_broker_name) | test_q2_detail_api_sends_the_broker_name_and_no_number |
| A27 | renter_offers.home_page | add the broker phone next to the name | test_q2_detail_api_sends_the_broker_name_and_no_number |
| A28 | pages-offers.js contact card | drop the broker name, keep the note | test_q2_detail_contact_card_shows_the_broker_name_and_no_link |
| A29 | platform.js / pages-me.js | greet with initDataUnsafe.user.first_name | test_q3_hub_greets_by_the_server_name_and_ignores_init_data_unsafe ("Mallory") |
| A30 | renter_hub.hub_state | renter_name = "" or a fallback word when no first_name | test_q3_hub_api_name_comes_only_from_the_signed_init_data, test_q3_no_name_means_no_greeting |
| A31 | pages-me.js | greeting block drawn with an empty name | test_q3_no_name_means_no_greeting |
| A32 | renter_hub offers_card | count / range over every offer, skipped homes included | test_q4_hub_api_offers_card_is_built_from_the_live_offers |
| A33 | renter_hub offers_card | price_text built with an own format, not renter_text.money | test_q4_hub_api_offers_card_is_built_from_the_live_offers |
| A34 | renter_hub offers_card | sent as {} / count 0 when there are no offers | test_q4_no_offers_means_no_card |
| A35 | pages-me.js offers card | data-go to /me or no tap handler | test_q4_hub_draws_the_offers_card_and_opens_offers_in_one_tap |
| A36 | renter.css | one rule without the [data-renter] prefix (e.g. .row-card) | test_q5_every_renter_css_rule_is_scoped_and_matches_nothing_on_the_broker_hub |
| A37 | index.html or pages-hub.js | data-renter on body for every page, broker hub included | test_q5_every_renter_css_rule_is_scoped_and_matches_nothing_on_the_broker_hub |
| A38 | pages-offers.js detail | detail root outside [data-renter] | test_q5_renter_screens_sit_inside_the_marker[home] |
| A39 | offers.css or me.css | add border: 1px solid #fff to a rule | test_p1_index_links_shared_renter_css_after_tokens_and_no_hex_in_lane_files |
| A40 | pages-offers.js detail paint | drop water_text (or fee_text, direction_text) | test_p4_detail_spec_grid_chips_and_every_main_fact |
| A41 | pages-me.js offers card | put the card above Today | test_q4_hub_draws_the_offers_card_and_opens_offers_in_one_tap |
| A42 | renter_hub hub_state | renter_name = raw first_name (no phone strip, no 40 cut) | test_q3_hub_api_name_comes_only_from_the_signed_init_data |
| A43 | renter_hub offers_card | thumb of the cheapest home, not the first | test_q4_hub_api_offers_card_is_built_from_the_live_offers |
| A44 | renter_hub offers_card | price_text "11 tr - 11 tr" when min = max | test_q4_one_price_and_all_skipped |
| A45 | pages-offers.js detail | button state read from pending only (ignore in_shortlist) | test_q1_a_home_saved_on_the_server_opens_in_the_chosen_state |
| A46 | pages-offers.js detail | show the button on a closed request | test_q1_read_only_request_has_no_bottom_button |
| A47 | pages-me.js empty hub | drop the privacy row | test_b13_hub_four_states_in_b_frame[empty] |
| A48 | pages-me.js /me paint | data-q="main" on both [data-today] and [data-me-nav] (or on neither when Today is empty) | test_p2_hub_has_exactly_one_main_answer_with_and_without_today[True/False] |
| A49 | pages-offers.js state('loading') | plain text, no [data-skeleton] blocks | test_b13_offers_states_in_b_frame[loading] |
| A50 | pages-offers.js state('missing') | show the retry button (404 drawn as network) | test_b13_offers_states_in_b_frame[missing] |
| A51 | pages-offers.js detailState('loading') | plain text, no [data-skeleton] blocks | test_b13_detail_states_in_b_frame[loading] |
| A52 | pages-offers.js detail buttons() | return the Choose button on every detail state (network/session/missing) | test_b13_detail_states_in_b_frame[network/session/missing] |
| A53 | pages-offers.js detail paint | floor_text only in a plain info row, not in a [data-spec] tile | test_p4_detail_spec_grid_chips_and_every_main_fact |
| A54 | pages-offers.js detail paint | spec grid shows the bedrooms tile only (no rooms_text, no baths tile) | test_p4_detail_spec_grid_chips_and_every_main_fact |
| A55 | pages-offers.js list untick | an untick in the list leaves the key in pending[rid] | test_q1_untick_in_the_list_then_the_detail_is_not_chosen |
| A56 | pages-offers.js pending | keep pending[rid] in sessionStorage (key with the home key) | test_q1_carried_pick_lives_in_memory_only_and_is_gone_after_reload and guards::test_q1_offers_page_keeps_web_storage_for_the_text_cache_only |
| A57 | pages-offers.js detail buttons() | show Choose when home.selectable is false (gone) | test_q1_a_gone_home_has_no_choose_button |
| A58 | renter_hub offers_card | ignore read_only / closed request (card from offer_stats only) | test_q4_closed_request_and_no_request_mean_no_card |
| A59 | renter_hub hub_state | renter_name = "" when the name is only a phone | test_q3_a_name_that_is_only_a_phone_is_null |
| A60 | webapp/share.py _page | no data-renter on html / page roots | test_q5_share_page_sits_inside_the_marker_and_keeps_its_page_colour[page/expired] |
| A61 | webapp/share.py _error_page | data-renter only on the normal page root (.rt-app of the list), not on the expired screen | test_q5_share_page_sits_inside_the_marker_and_keeps_its_page_colour[expired] |
| A62 | renter.css | [data-renter] body background var(--c-surface) instead of var(--c-bg) | test_q5_share_page_sits_inside_the_marker_and_keeps_its_page_colour[page] |
| A63 | pages-offers.js list button | Book N text with n = picks + 1 | test_q1_choose_returns_to_offers_with_the_home_ticked_and_saves_nothing_yet and test_p3_shortlist_and_skip_in_the_card_row_keep_main_behaviour |
| A64 | pages-offers.js contact card | broker phone written as "0911 222 333" (spaced digits) | test_q2_detail_contact_card_shows_the_broker_name_and_no_link |

Guards (run in round 0, all red as stated, then restored):

| id | file | how it was broken | red test, AssertionError seen |
|---|---|---|---|
| G1 | pages-offers.js compareView | class offer-best-legend renamed | guards::test_r25_compare_view_is_byte_identical_to_main ("the compare view changed") |
| G2 | pages-me.js /me/privacy privacyRow | data-privacy-row value prefixed with x | guards::test_r25_privacy_and_history_pages_are_identical_to_main[/v2/me/privacy] ("/v2/me/privacy changed") |
| G3 | pages-offers.js detail paint | " 17M median" appended to the price line | guards::test_p5_no_mock_only_data_on_the_three_screens ("17M") |
| G4 | app2.css | one comment line appended | guards::test_p6_and_other_lanes_files_untouched (['webapp/static/v2/app2.css']) |
| G5 | pages-me.js | line "// fetch('/x')" appended | guards::test_claude_md_layers_screen_files_never_call_fetch_telegram_or_location[pages-me.js] ("fetch(") |
| G6 | pages-offers.js | line "// var x = location.search;" appended | guards::test_claude_md_layers_screen_files_never_call_fetch_telegram_or_location[pages-offers.js] ("location.") |
| G7 | pages-offers.js savedTexts | root.sessionStorage.setItem(pendingStore, "{}") added | guards::test_q1_offers_page_keeps_web_storage_for_the_text_cache_only (key pendingStore) |
| G8 | renter_text.py | " # edited" written into an existing line | guards::test_renter_text_only_gains_lines_on_this_branch (lines removed or changed); control: a line appended at the end stays green |

P7 flat /s/ and renter screens (owner 08/11, round 0 of P7). File: test_renterui2_flat.py (F:: below).

| id | product function / file | how it is broken | turns red |
|---|---|---|---|
| A65 | tokens.css --sh-card (or renter.css .card-b) | box-shadow: 0 1px 2px var(--c-border) on .card-b again | F::test_p7_share_pages_have_no_shadow[*] and F::test_p7_renter_screens_have_no_shadow[*] |
| A66 | renter.css (dark only) | under [data-scheme=dark] give .me-group / .offer-card a 0 0 12px glow | F::test_p7_renter_screens_have_no_shadow[*-dark] only (light stays green) |
| A67 | renter.css .actionbar | border-top removed (no line) | F::test_p7_share_bottom_bar_is_flat_with_a_thin_top_line and F::test_p7_renter_detail_bottom_bar_is_flat_with_a_thin_top_line |
| A68 | renter.css .actionbar | box-shadow var(--sh-bar) back on the bar | same two bar tests |
| A69 | share.py _detail | render the amenities chips as a card of their own again | F::test_p7_share_detail_has_at_most_four_flat_cards_in_the_owner_order |
| A70 | share.py _detail | broker card moved after the details card | same test (broker index <= 1) and the first-frame guard if it leaves 390x844 |
| A71 | share.py _detail / _report_form | report button in its own card after booking | same test (booking + report share the last card) |
| A72 | renter.css spec cells | background var(--c-surface-2) + border-radius 12px on the cells | F::test_p7_share_detail_has_no_card_inside_a_card and F::test_p7_share_spec_grid_is_bedrooms_bathrooms_area_floor_in_one_row_without_boxes |
| A73 | renter.css merged sections | each section inside the details card keeps background + radius 12px | F::test_p7_share_detail_has_no_card_inside_a_card |
| A74 | share.py _spec_tiles | furnishing cell kept as the 5th cell | F::test_p7_share_spec_grid_is_bedrooms_bathrooms_area_floor_in_one_row_without_boxes and F::test_p7_share_furnishing_and_other_facts_stay_in_the_details_card |
| A75 | share.py _spec_tiles | order area, bedrooms, bathrooms, floor | F::test_p7_share_spec_grid_is_bedrooms_bathrooms_area_floor_in_one_row_without_boxes |
| A76 | share.py _info_blocks | furnishing dropped from the details (removed from the grid but not added below) | F::test_p7_share_furnishing_and_other_facts_stay_in_the_details_card |
| A77 | renter.css .spec-grid | grid-template-columns repeat(2, 1fr) (two rows) | F::test_p7_share_spec_grid_is_bedrooms_bathrooms_area_floor_in_one_row_without_boxes |

Guard (green in round 0; NOT run in round 0 because share.py holds uncommitted round-2 code that may not be touched -
the gate runs it on a copy, then restores):

| id | file | how to break it | red test |
|---|---|---|---|
| G9 | share.py _detail | put {_broker_card(broker, lang)} after {tail} (below the booking card) | F::test_p7_guard_share_price_and_broker_number_in_the_first_frame[*] ("broker number in the first frame") |

P7b in-app home detail (owner 08/11):

| id | product function / file | how it is broken | turns red |
|---|---|---|---|
| A78 | pages-offers.js detail paint | furnishing cell kept in [data-specs] (5 cells) | F::test_p7b_app_detail_spec_grid_is_bedrooms_bathrooms_area_floor_in_one_row_without_boxes, F::test_p7b_app_detail_furnishing_and_the_old_grid_facts_stay_in_the_details_card, test_renterui2.py::test_p4_detail_spec_grid_chips_and_every_main_fact |
| A79 | pages-offers.js detail paint | cells in order area, bedrooms, bathrooms, floor | same spec test and test_p4_detail_spec_grid_chips_and_every_main_fact |
| A80 | pages-offers.js detail paint | pets/deposit dropped from the page (removed from the grid, not added to the details) | F::test_p7b_app_detail_furnishing_and_the_old_grid_facts_stay_in_the_details_card and test_p4 (every field in the page text) |
| A81 | pages-offers.js detail paint | amenity chips in a card of their own after the details card | F::test_p7b_app_detail_has_at_most_four_flat_cards_in_the_owner_order |
| A82 | pages-offers.js detail paint | [data-contact] card moved after the details card | same card test (contact index <= 1) |
| A83 | renter.css .offer-spec | background var(--c-surface) + radius 12px back on the cells | F::test_p7b_app_detail_spec_grid_... (no fill) |

| id | file | how to break it (gate, on a copy) | red test |
|---|---|---|---|
| G10 | renter.css | inside the details card give one section background var(--c-surface-2) + border-radius 12px | F::test_p7b_guard_app_detail_has_no_card_inside_a_card ("no filled rounded block inside a card") |
