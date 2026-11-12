# TRANSFIX fixed mutation list (Opus round 0, 12/11/2026)

Each mutation is applied to the product code AFTER the lane's fix; the named tests must turn red.

| id | product function | how it is broken | must turn red |
|---|---|---|---|
| M1 | db/send_rules.prepare_send | call translate.schedule_listing_translation once per listing on the caller thread again (main 495656c lines 355-358) | test_a_translation_adds_no_per_listing_db_work_to_the_send[1], [5] |
| M2 | translate number check (_same_number_in or its replacement) | drop the x10,000 (만/万) reading | test_b_local_money_form_from_the_ai_is_kept[ko], [zh] |
| M3 | translate number/added-money check | stop reading space / no-break-space groups | test_b_ru_space_grouped_amount_is_kept |
| M4 | translate._output_adds_nothing (or its replacement) | ignore local money forms (만/万/млн) | test_b_added_price_in_local_form_is_refused |
| M5 | translate listing path | skip the fold of leftover marked words | test_c_leftover_name_and_gloss_lose_their_marks[en..ru] |
| M6 | translate listing path | skip the untranslated-line check | test_c_untranslated_title_line_is_asked_again[ko,ru], test_c_title_untranslated_twice_stores_nothing |
| M7 | translate listing path | skip the local-style price rendering | test_p_description_price_written_as_main_price_field[en..ru] |
| M8 | translate._anthropic | send the text without strip_phone_numbers | test_guard_no_phone_reaches_ai_or_storage (if the description filter is also bypassed) |

Must not happen: see .coord/_spec_transfix.md "Không được xảy ra".
