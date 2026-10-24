# WARDFORM mutations (gate round 0, rule G1/G9)

Base 2d7f582: 27 tests, normal run 27 xfailed; with --runxfail 27 failed, all AssertionError (junit checked).
Reference fix (gate scratchpad wf_ref, not in this worktree): --runxfail 27 passed. Each mutation below was applied alone to the reference fix and the folder rerun with --runxfail; the listed tests turned red, the rest stayed green.
The 22 related existing files (client parity, client flow, area levels, match parity, matching ranges, write parity and routes, required listing specs, amenity chips, api reads, miniapp u1b to u1e, money input, sep_check, xbroker one source, xbroker parity, r2web exclusion norm, html escape, intakereq, err1 round 4): 238 passed, 6 xfailed, 46 subtests passed on base and on the reference fix.

| Id | Product function | How it is broken | Tests that turn red |
|----|------------------|------------------|---------------------|
| M1 | locations.client_area_options | districts sorted instead of catalog order | test_area_options_route_lists_old_districts_and_new_wards |
| M1b | locations.client_area_options | special zone kept and old districts not limited to the 7 (Hoang Sa listed) | test_area_options_route_lists_old_districts_and_new_wards, test_add_form_has_an_optional_ward_choice_right_after_district |
| M2 | client area label (client_rules) | returns the ward alone when a ward is set | test_create_stores_ward_and_returns_one_area_label (2 cases), test_update_sets_then_clears_the_ward, test_matches_payload_carries_ward_and_area_label, test_client_page_shows_the_area_label, test_bot_detail_shows_the_same_area_label_as_the_web, test_web_client_list_line_uses_the_area_label, test_bot_client_list_line_uses_the_same_area_label, test_cross_broker_request_summary_reads_district_then_ward |
| M3 | client_rules.client_error_text | no ward label (generic sentence) | test_unknown_ward_is_refused_with_the_shared_sentence_and_nothing_is_saved |
| M4 | shared typed-needs reader | parse_query only, area reader ignored | test_bot_guided_add_keeps_the_typed_ward_like_the_web_form, test_bot_requirement_edit_keeps_the_ward_the_web_stored, test_ward_only_client_typed_on_bot_matches_like_the_web_form_client, test_listing_side_skips_the_ward_client_outside_its_area_bot_equals_web |
| M5 | client_rules.merge_requirements | stored ward not carried into the merge | test_bot_requirement_edit_keeps_the_ward_the_web_stored |
| M6 | feat_clients._client_req_summary | prints the district only | test_bot_detail_shows_the_same_area_label_as_the_web, test_bot_client_list_line_uses_the_same_area_label |
| M7 | webapp/api.py get_client_matches | client payload without area_label | test_matches_payload_carries_ward_and_area_label |
| M8 | webapp/api_clients_deals.py get_client_api | no area_label | test_create_stores_ward_and_returns_one_area_label (4 cases), test_update_sets_then_clears_the_ward, test_client_page_shows_the_area_label, test_bot_detail_shows_the_same_area_label_as_the_web, test_bot_client_list_line_uses_the_same_area_label |
| M9 | pages-forms.js ward choices | not filtered by district | test_ward_choices_follow_the_chosen_district (3 cases), test_changing_district_clears_a_ward_of_another_district, test_edit_form_shows_the_saved_ward_and_sends_an_empty_ward_when_cleared |
| M10 | pages-forms.js ward choices | stored ward outside the list not added as an option | test_edit_form_keeps_a_stored_ward_missing_from_the_list |
| M11 | forms.js dependent field | district change keeps a ward that does not fit | test_changing_district_clears_a_ward_of_another_district |
| M12 | forms.js dependent field | district change does not repaint | test_ward_choices_follow_the_chosen_district (3 cases), test_changing_district_clears_a_ward_of_another_district |
| M13 | pages-forms.js edit load | saved ward not put in the form values | test_edit_form_shows_the_saved_ward_and_sends_an_empty_ward_when_cleared, test_edit_form_keeps_a_stored_ward_missing_from_the_list |
| M14 | pages-forms.js add load | ward choices fetched outside the load chain (401 ignored) | test_area_options_401_puts_the_form_in_the_session_state |
| M15 | pages-lists.js client page | shows the district only (the test removes req_summary from the payload so only the page code can carry the label) | test_client_page_shows_the_area_label |
| M16 | pages-forms.js ward field | not optional, label without "Phường" | test_add_form_has_an_optional_ward_choice_right_after_district |
| M17 | pages-forms.js ward choices | list copied into the page instead of the server payload | test_ward_choices_come_from_the_server_list_not_a_copy_in_the_page, test_add_form_has_an_optional_ward_choice_right_after_district, test_changing_district_clears_a_ward_of_another_district, test_ward_choices_follow_the_chosen_district (2 cases) |
| M18 | webapp/server.py | no GET /api/area-options route | test_area_options_route_lists_old_districts_and_new_wards and all 10 form tests that read the server list |
| M19 | webapp/api_clients_deals.py _client_summary (list req_summary) | prints the district only | test_web_client_list_line_uses_the_area_label |
| M20 | db/match.py request_summary_line | prints P. ward without the district (2d7f582 behaviour) | test_cross_broker_request_summary_reads_district_then_ward |

Not a mutation: removing only the special-zone skip, or only the 7-district filter, in client_area_options leaves the output unchanged (each guard alone already drops Hoang Sa); M1b removes both.

## Must not happen (gate reads the diff for these)

- A ward list or district-to-ward table copied into a JS file.
- fetch, window.Telegram or location read in a page file; a hex color outside tokens.css.
- A second area label function, or a bot path that stores the area differently from the web.
- A client list line (web or bot) or a cross-broker request summary that drops the district when a ward is set, or builds the area text without the shared label function (owner Q7 = B, Q8 = A).
- A bot requirement edit that erases a stored ward when the text names no area.
- An unknown ward saved, or refused with a sentence other than the shared one.
- Matching changed beyond locations.areas_match (decided, Q1 = A: district OR ward).
- A new bottom bar, tab bar or floating button; any common action needing a third tap.
- Any edit, skip, rename or xfail change in tests/acceptance/wardform.
