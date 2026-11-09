# SLANG fixed mutation list (Opus round 0, 08/11/2026). Gate runs each against the named test only.

Applied in-process (monkeypatch, or a temporary code edit + importlib.reload), never by editing the
test. M1-M16 are run after SLANG is coded; G1-G7 were already run on main a7eb968 (round 0) against
the guard tests that are green today, and each turned its test red.

| # | product place | how it is broken | test that must turn red |
|---|---|---|---|
| M1 | webapp/share.py `_facts` | call the label helper without `lang` (Vietnamese amenity/view/pet labels) | test_d1_coded_values_use_the_shared_code_table[ko], test_d1_no_vietnamese_or_english_left_on_page[ko-multi] |
| M2 | webapp/share_text.py | ko `listing_prefix` back to the en value | test_b_sixteen_keys_are_translated[ko], test_d1_no_vietnamese_or_english_left_on_page[ko-multi] |
| M3 | webapp/share.py detail | uncertain warning from db.matching Vietnamese constant | test_d1_no_vietnamese_or_english_left_on_page[en-multi] |
| M4 | webapp/share.py gallery | alt back to the literal "Ảnh {i} của {title}" | test_d1_no_vietnamese_or_english_left_on_page[en-single] |
| M5 | market.py / share.py insight | Vietnamese label and sentence for every language | test_d1_no_vietnamese_or_english_left_on_page[zh-single] |
| M6 | webapp/share.py insight | drop the market line on foreign pages | test_d1_translation_keeps_every_item[ru-multi] |
| M7 | webapp/share.py money text | currency sign "đ" for every language | test_d1_no_vietnamese_or_english_left_on_page[ru-single] |
| M8 | webapp/share_text.py zh `selected` | insert the Vietnamese pronoun again | test_d1_no_vietnamese_or_english_left_on_page[zh-multi] |
| M9 | webapp/share.py language row | aria-label "Language" on every page | test_d1_no_vietnamese_or_english_left_on_page[ko-rented] |
| M10 | webapp/share.py `_TYPE_LABEL` path | vi direction/type labels changed (e.g. "Đông Nam" -> "Hướng Đông Nam") | test_vi_page_words_unchanged[multi] / [types] |
| M11 | db/send_rules.py prepare_send | (a) translate synchronously before returning; (b) do not start translation at send (only on open) | (a)+(b) test_d2_send_returns_now_and_starts_translation[ko] |
| M11b | custom amenities | translate them in a separate AI call, or not at all | test_d2_send_returns_now_and_starts_translation[en] |
| M12 | highlight translation | translate each highlight twice (no reuse inside one send) | test_d2_send_returns_now_and_starts_translation[en] |
| M13 | highlight storage | keep only in memory (no DB row) | test_d2_next_link_reuses_storage_not_ai |
| M14 | failure path | store the source text (or fallback) as the translation | test_d2_failed_translation_is_not_stored |
| M15 | db/send_rules.py prepare_send | skip translation when reusing `existing_token` | test_d2_resend_old_link_in_new_language_translates |
| M16 | translate.listing_for_public_render | ignore stored highlight translation | test_d2_send_returns_now_and_starts_translation[zh] |
| G1 | webapp/share.py `_DIRECTION_VI` | "southeast" -> "Southeast" | test_vi_page_words_unchanged[multi] |
| G2 | webapp/share_text.py ko `err_name` | Vietnamese text | test_d1_post_messages_are_in_page_language[ko] |
| G3 | webapp/share_text.py zh `r_state_exp_title` | Vietnamese text | test_d1_state_pages_have_no_leak[zh-expired] |
| G4 | webapp/share.py PAGE_JS | add a Vietnamese string literal | test_d1_page_script_never_shows_vietnamese[en] |
| G5 | webapp/share.py `_insight_badge` | return "" | test_d1_translation_keeps_every_item[ru-multi] |
| G6 | db/send_rules.py prepare_send | also call translate_listing(lid, "en") on a vi send | test_d2_vi_link_never_calls_ai |
| G7 | db/descsrc.py public_description | return the unconfirmed text | test_d2_unconfirmed_description_never_reaches_ai |
