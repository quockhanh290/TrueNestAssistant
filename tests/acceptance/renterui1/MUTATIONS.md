# RENTERUI1 fixed mutation list (Opus round 0, 08/11/2026). Gate runs each against the named test only.

Function names follow _spec_renterui1.md section 3 (layers). Each mutation is applied in-process
(monkeypatch or a temporary code edit + importlib.reload), never by editing the test.

| # | product function | how it is broken | test that must turn red |
|---|---|---|---|
| M1 | db/viewing_bands.py check_band | drop the MIN_NOTICE comparison (any band of the 7 days accepted) | test_q6_server_checks_band, test_q6_same_rule_as_cb3_mini_app[5-30] |
| M2 | db/viewing_bands.py MIN_NOTICE_S | 4*3600 -> 3*3600 in the /s/ path only (renter_schedule keeps its own value) | test_q6_same_rule_as_cb3_mini_app[14-30] |
| M3 | db/viewing_bands.py band_choices | first day = host date (dt.date.today()) instead of Vietnam date | test_q6_grid_seven_days_three_bands_vietnam_clock[20-1] and [22-1] |
| M4 | db/viewing_bands.py BANDS | evening start 18 -> 19 | test_q6_grid_seven_days_three_bands_vietnam_clock[0-0], test_q6_same_rule_as_cb3_mini_app[5-30] |
| M5 | webapp/share.py _handle_booking_raw | skip the check_band call (store band unchecked) | test_q6_server_checks_band |
| M6 | db/share.py create_share_booking_with_pending | do not write preferred_band | test_q6_server_checks_band |
| M7 | db/viewings.py format_share_booking_lines | omit the band word from the "Muon xem" line | test_q6_broker_notice_has_day_and_band |
| M8 | webapp/share.py render of the detail action bar | append a third button (Zalo) to [data-actionbar] | test_q5_detail_bar_exactly_book_and_call |
| M9 | webapp/share.py broker card | mask the phone (keep last 3 digits, rest bullets) | test_q5_broker_card_full_phone_and_zalo_in_content |
| M10 | webapp/share.py report form | add a 6th radio "other" or a textarea | test_q7_report_exactly_five_reasons_no_detail_box |
| M11 | webapp/static/v2/renter.css | write one literal hex colour (e.g. the old teal) | test_q1_no_hex_in_page_and_renter_css_only_tokens |
| M12 | webapp/share.py page head | remove the data-role=scheme script or make it ignore matchMedia | test_q2_scheme_follows_os_preference |
| M13 | webapp/share.py error page | cancelled link rendered with data-page-state=not_found | test_q8_status_pages |
| M14 | webapp/share_text.py band labels | en band labels fall back to the Vietnamese words | test_q6_band_labels_come_from_client_text_map |
| M15 | webapp/share.py list rows | rented row data-status=open | test_q3_list_broker_card_and_chat_rows |
| M16 | db/viewing_bands.py check_band | band selectable only when its START is 4 h away (drop Q13 partial rule) | test_q13_partial_morning_opens_from_ten, test_q6_same_rule_as_cb3_mini_app[5-30] |
| M17 | db/viewing_bands.py band_choices / check_band | first_hour = band start instead of earliest valid hour | test_q6_same_rule_as_cb3_mini_app[5-30], test_q13_partial_morning_opens_from_ten |
| M18 | webapp/share.py _handle_booking_raw | reject a date without band (400) | test_q11_date_only_booking_is_whole_day |
| M19 | db/viewings.py format_share_booking_lines | print a band word or an hour for all_day | test_q11_date_only_booking_is_whole_day |
| M20 | webapp/share.py render_share_page | TTL-expired page back to 404 / data-page-state=not_found | test_q12_naturally_expired_link_is_410_expired_not_404 |
| M21 | webapp/static/v2/tokens.css | change one variable in the @media light copy only | test_q14_tokens_light_palette_twice_identical |
| M22 | webapp/share.py list broker card | drop the tel: link (or show name only) | test_q15_list_broker_card_full_phone_and_zalo |
| M24 | webapp/static/v2/tokens.css | change the value of an existing variable (e.g. --c-bg) | test_q2_main_tokens_unchanged_and_app2_identical |
| M25 | webapp/share.py broker card | always print the Zalo link, even with an empty zalo | test_q9_no_zalo_means_no_zalo_link_and_list_card_unmasked |
| M26 | PAGE_JS scheme script | set data-scheme once, no change listener | test_q2_scheme_follows_os_preference |
| M23 | db/viewings.py format_share_booking_lines | omit preferred_from hour | test_q6_broker_notice_has_day_and_band |

Old tests rewritten in round 0 (section 7 of the spec) must stay green under every mutation above except where
they assert the same meaning (for example M8 does not touch them; M9 also turns
tests/test_share_page_layout.py red only if it removes the tel: link).
