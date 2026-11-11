# SEC1 fixed mutation list (round 0, Opus, 10/11/2026). Spec: tests/acceptance/sec1/spec.md

Each mutation breaks one PRODUCT function after the lane lands; the named tests must turn red. Apply in-process
(monkeypatch, or code edit + importlib.reload) through pytest only, never by editing a test. Run each mutation only
against `tests/acceptance/sec1/`.

| id | product function | how it is broken | must turn red |
|----|------------------|------------------|---------------|
| M1 | db.descsrc.clean_public_text | do not remove `@username` | test_sec1_publicdesc.py::test_each_kind_of_junk_is_removed[Nhắn @scam_agent], ::test_cleaner_drops_links_handles_and_ai_directive_lines |
| M2 | db.descsrc.clean_public_text | match directive lines only with Vietnamese marks (drop the unaccented form) | test_sec1_publicdesc.py::test_cleaner_drops_links_handles_and_ai_directive_lines |
| M3 | db.descsrc.clean_public_text | drop every line containing "hướng dẫn" (over-broad directive rule) | test_sec1_publicdesc.py::test_clean_text_is_kept_as_is |
| M4 | db.descsrc.public_description | return the confirmed text without cleaning | test_sec1_publicdesc.py::test_public_description_is_clean, ::test_share_page_renderer_gets_the_clean_text, ::test_translation_input_is_the_clean_text |
| M5 | translate.listing_for_public_render | do not clean the stored foreign description | test_sec1_publicdesc.py::test_share_page_cleans_a_stored_foreign_translation |
| M6 | db.descsrc.public_description / clean_public_text | rewrite the stored parsed.description (clean in place) | test_sec1_publicdesc.py::test_broker_still_sees_what_they_typed |
| M7 | translate._anthropic | put the rules back into the user turn (no `system`) | test_sec1_translate.py::test_rules_live_in_the_system_prompt_and_the_source_is_wrapped_as_data |
| M8 | translate output check | skip the `@username` and `t.me/` checks | test_sec1_translate.py::test_translation_adding_links_contacts_or_money_is_dropped[username], [tme] |
| M9 | translate output check | skip the money comparison | test_sec1_translate.py::test_translation_adding_links_contacts_or_money_is_dropped[price_changed], [usd_added], [vnd_added] |
| M10 | translate output check | compare money as raw strings instead of VND values | test_sec1_translate.py::test_faithful_translation_is_kept[million_as_digits], [million_as_M], [decimal_million] |
| M11 | translate output check | treat `__PHONE_n__` tokens as phone numbers | test_sec1_translate.py::test_post_translation_keeps_the_brokers_own_phone |
| M12 | translate.translate_listing | save the AI translation before the output check | test_sec1_translate.py::test_rejected_listing_translation_is_not_saved |
| M13 | webapp.server.validate_init_data | remove the future auth_date check | test_sec1_auth.py::test_auth_date_far_in_the_future_is_rejected, ::test_auth_date_just_over_sixty_seconds_ahead_is_rejected, ::test_future_initdata_gets_401_on_a_route |
| M14 | webapp.server.validate_init_data | future tolerance 0 s | test_sec1_auth.py::test_small_clock_skew_is_accepted |
| M15 | webapp.server broker gate | invert the banned condition | test_sec1_auth.py::test_banned_broker_cannot_call_the_ai_parser (and the other banned/muted tests), ::test_normal_broker_writes_and_uploads |
| M16 | webapp.server broker gate | treat any spam_strikes row as muted (ignore muted_until) | test_sec1_auth.py::test_mute_that_has_ended_does_not_refuse |
| M17 | webapp.server broker gate | drop the is_unlimited exemption from the registration check | test_sec1_auth.py::test_owner_accounts_are_not_refused_even_without_a_brokers_row[admin], [kevin] |
| M18 | webapp.server broker gate | also gate role="renter" routes | test_sec1_auth.py::test_renter_routes_do_not_need_a_brokers_row |
| M19 | webapp.server broker gate | not called from `_upload_photo` | test_sec1_auth.py::test_stranger_cannot_upload_a_photo, ::test_banned_broker_cannot_upload_a_photo |
| M20 | webapp.server broker gate | also gate GET | test_sec1_auth.py::test_banned_broker_can_still_read_own_listings |
| M21 | webapp.api.get_propose | mask the text for the owner too | test_sec1_propose.py::test_owner_keeps_the_full_request |
| M22 | webapp.api.get_propose | filter criteria but keep requirements_raw for a broker without slot | test_sec1_propose.py::test_broker_without_slot_gets_no_client_identity |
| M23 | webapp.api.get_propose | 404 for a broker without slot | test_sec1_propose.py::test_broker_without_slot_still_sees_the_public_criteria |
| M24 | db.descsrc.description_price_warning | lowercase `m` = million | test_sec1_publicdesc.py::test_no_flag_when_text_agrees_or_has_no_rent[metres_not_millions] |
| M25 | db.descsrc.description_price_warning | count amounts under 1,000,000 | test_sec1_publicdesc.py::test_no_flag_when_text_agrees_or_has_no_rent[small_fees] |
| M26 | db.descsrc.confirm_description | refuse to confirm when the price flag is set | test_sec1_publicdesc.py::test_confirm_with_price_mismatch_still_confirms_and_carries_the_flag |
| M27 | webapp.server broker gate | treat muted like banned (block every write) | test_sec1_auth.py::test_muted_broker_can_still_edit_an_existing_listing, ::test_muted_broker_can_still_mark_rented, ::test_muted_broker_can_still_work_with_clients, ::test_muted_broker_viewing_actions_are_not_refused_by_the_gate |
| M28 | webapp.server broker gate | treat banned like muted (block only the three routes) | test_sec1_auth.py::test_banned_broker_cannot_create_a_client, ::test_banned_broker_cannot_mark_rented, ::test_banned_broker_cannot_edit_a_listing, ::test_muted_broker_viewing_actions_are_not_refused_by_the_gate |
| M29 | webapp.server broker gate | muted: leave POST /api/photos open | test_sec1_auth.py::test_muted_broker_cannot_upload_a_photo |
| M30 | webapp.api.get_propose | slot holder gets the raw text unmasked (main behaviour) | test_sec1_propose.py::test_slot_holder_sees_the_request_text_with_contacts_masked |
| M31 | webapp.api.get_propose | slot holder gets requirements_raw = "" | test_sec1_propose.py::test_slot_holder_sees_the_request_text_with_contacts_masked |
| M32 | translate.listing_for_public_render | clean the description only, not highlights/amenities | test_sec1_publicdesc.py::test_share_page_gets_clean_highlights_and_amenities |
| M33 | db.translations.public_source_content | send raw highlights/custom amenities to translation | test_sec1_publicdesc.py::test_translation_source_has_clean_highlights_and_amenities |
| M34 | translate.listing_for_public_render | keep the empty string of a fully removed item | test_sec1_publicdesc.py::test_share_page_gets_clean_highlights_and_amenities |
