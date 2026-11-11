# SEC1b fixed mutation list (round 0, Opus, 10/11/2026). Spec: tests/acceptance/sec1b/spec.md

Each mutation breaks one PRODUCT function after the lane lands; the named tests must turn red. Apply in-process
(monkeypatch, or code edit + importlib.reload) through pytest only, never by editing a test. Run each mutation
against `tests/acceptance/sec1b/` (and `tests/acceptance/sec1/` must stay as before the mutation for M1–M3).

| id | product function | how it is broken | must turn red |
|----|------------------|------------------|---------------|
| M1 | db.descsrc.clean_public_text | detect only Vietnamese numbers (drop the international `+`/`00` rule P2) | test_sec1b_phone.py::test_phone_is_removed_and_the_sentence_stays[phone11..phone16] |
| M2 | db.descsrc.clean_public_text | detect phones with no separator only (`0905123456`), not grouped `0905 123 456` / `0905.123.456` | test_sec1b_phone.py::test_phone_is_removed_and_the_sentence_stays[phone00], [phone01], [phone02], ::test_two_phones_on_one_line |
| M3 | db.descsrc.clean_public_text | over-broad: remove every run of ≥ 8 digits counting `.` `,` `/` as separators | test_sec1b_phone.py::test_numbers_that_are_not_phones_stay[keep00], [keep03], [keep05], [keep13], [keep14] |
| M4 | db.descsrc.clean_public_text | remove the number but keep the contact label (`Zalo:` left behind) | test_sec1b_phone.py::test_contact_label_goes_with_its_number[*], ::test_a_line_that_was_only_a_phone_disappears |
| M5 | db.descsrc.clean_public_text | remove hidden characters AFTER phone/link detection instead of before | test_sec1b_phone.py::test_phone_is_removed_and_the_sentence_stays[phone27], [phone28], [phone29], test_sec1b_hidden.py::test_hidden_characters_cannot_split_a_link_past_the_cleaner[tme], [handle] |
| M6 | db.descsrc.clean_public_text | remove only zero-width U+200B–U+200F (not bidi, tags, soft hyphen, BOM) | test_sec1b_hidden.py::test_every_format_character_of_unicode_is_removed, ::test_hidden_instruction_in_unicode_tags_is_removed, ::test_bidi_override_cannot_reorder_a_price |
| M7 | db.descsrc.clean_public_text | remove every ZWJ, even between two emoji | test_sec1b_hidden.py::test_zwj_inside_an_emoji_sequence_is_kept[family], [skin_tone_job], [rainbow_flag], [heart_on_fire], test_sec1b_paths.py::test_faithful_translation_is_still_saved[emoji_family] |
| M8 | db.descsrc.clean_public_text | remove every non-spacing mark (category Mn) as "hidden" | test_sec1b_hidden.py::test_vietnamese_combining_marks_stay, ::test_zwj_inside_an_emoji_sequence_is_kept[red_heart_vs16], [keycap] |
| M9 | db.descsrc.clean_public_text | keep U+E0100–U+E01EF (variation selector supplement) | test_sec1b_hidden.py::test_variation_selector_supplement_payload_is_removed |
| M10 | translate.listing_for_public_render | return the stored foreign description without cleaning | test_sec1b_paths.py::test_share_page_cleans_a_stored_translation_with_a_phone_or_hidden_character |
| M11 | translate._output_adds_nothing | phone check uses the old VN-only `_phone_digits` again | test_sec1b_paths.py::test_translation_adding_a_phone_is_not_saved[foreign_phone], [zalo_9_digits] |
| M12 | translate._output_adds_nothing | look for links in the raw reply (hidden characters not removed first) | test_sec1b_paths.py::test_translation_adding_a_phone_is_not_saved[split_link] |
| M13 | db.descsrc.public_description / clean_public_text | clean the stored `parsed.description` in place | test_sec1b_paths.py::test_broker_detail_view_and_stored_text_keep_the_original, ::test_broker_api_detail_shows_the_original |
| M14 | db.translations.public_source_content | stop cleaning highlights / typed amenities | test_sec1b_paths.py::test_translation_source_content_is_safe, ::test_the_ai_never_sees_a_phone_or_hidden_character |

Phone ids: phone00 `0905 123 456` … phone11 `+1 415 555 0123`, phone12 `+44 7700 900123`, phone13 `0044 7700 900123`,
phone14 `+82 10-1234-5678`, phone15 `+86 138 0013 8000`, phone16 `+7 912 345-67-89`, phone27 ZWSP inside,
phone28 soft hyphen inside, phone29 RLO inside (order of `PHONES` in test_sec1b_phone.py).
Keep ids follow the order of `KEEP` (keep00 `12.000.000đ/tháng`, keep03 `120.000.000 VND`, keep05
`1.200.000.000đ`, keep13 `03.12.2026 - 05.01.2027`, keep14 `03/12/2026 - 05/12/2026`).
