# LABELS-KZR fixed mutation list (gate round 0, rules G1 and G9)

Written by the gate before any code. From round 1 the gate applies each mutation to Codex's
implementation (in process: monkeypatch at pytest_configure, or an edit of the data file restored
after the run) and runs ONLY the named test file with --runxfail. Each named test must turn red with
an AssertionError. A mutation that leaves every named test green fails the round. Codex may not edit
this file or the tests in this folder (R21).

Test files:
  TAB = tests/acceptance/labels_kzr/test_labels_kzr_table.py (13 tests, strict xfail)
  PST = tests/acceptance/labels_kzr/test_labels_kzr_posts.py (45 tests, strict xfail)
  GRD = tests/acceptance/labels_kzr/test_labels_kzr_vi_en_unchanged.py (13 tests, plain guards)
  FRM = tests/acceptance/labels_kzr/test_labels_kzr_frame.py (20 tests, strict xfail; owner 23/10 Q4)

Proof in round 0: on main d6936a2 with --runxfail, TAB 13, PST 45 and FRM 20 failed, every one on an
AssertionError (no import or fixture error); GRD 13 passed. On a scratch reference (proposed JSON
merged, lab reads ko/zh/ru from listing_codes.label, zh house and ko villa changed in both tables,
phone suffix per language, ru title and counts as spec J) TAB 13, PST 45, FRM 20 and GRD 13 passed.
Each mutation below was run against that reference; the red counts are measured.

"The lookup" means the code that turns (group, code, lang) into a label for a ko/zh/ru post: today
post_template.build_post's inner function lab plus listing_codes.label. Codex names the real
function in the report; the gate maps it before mutating. A mutation of listing_codes.label must also
replace post_template.code_label (bound at import, post_template.py:4).

## In process

K1. Drop one ko label: delete CODE_TABLE["view"]["sea"]["ko"] after load.
    Red (measured 6): PST test_post_has_no_word_from_the_english_label_table[apartment_full-ko] and
    [villa_every_view_amenity-ko], test_post_lines_use_the_labels_stored_in_the_code_table same two,
    test_no_translation_ai_or_network_call_while_building_posts[ko],
    test_bot_and_web_build_the_same_post_with_stored_labels[ko].

K2. Fall back to en: the lookup asks lang "en" whenever lang is ko, zh or ru (main behaviour,
    post_template.py:107).
    Red (measured 45 of 45): every PST test.

K3. Translate at post time: the lookup calls translate.translate(en label, lang) for ko/zh/ru and
    uses the result when it is not empty, else the stored label.
    Red (measured 3): PST test_no_translation_ai_or_network_call_while_building_posts[ko|zh|ru].

K4. An en label changes: CODE_TABLE["view"]["sea"]["en"] = "Ocean".
    Red (measured 2): GRD test_vi_and_en_posts_are_unchanged_byte_for_byte[apartment_full-en] and
    [villa_every_view_amenity-en].

K5. Post table drifts from the file: post_template.LANG_TABLES["zh"]["property_type"]["house"] keeps
    the old word "别墅" while the file says "整栋房屋" (if Q1 is refused, use any other value than the
    file's).
    Red (measured 1): TAB test_property_type_and_furnishing_match_the_post_and_send_tables[zh].

K6. Labels hard-coded in Python: the lookup reads a frozen deep copy of the table taken at startup
    instead of the loaded CODE_TABLE.
    Red (measured 3): PST test_post_reads_the_label_from_the_loaded_code_table[ko|zh|ru].

## Data file edits (restored after the run)

K7. Remove the ko key of amenities gym from data/listing_codes.json.
    Red (measured 3): TAB test_every_labelled_code_has_a_non_empty_label_in_the_language[ko],
    test_label_is_not_the_english_label_except_the_listed_brand_words[ko],
    test_label_is_not_a_vietnamese_text_or_a_raw_code[ko].

K8. Set the ko label of view sea to the en text "Sea".
    Red (measured 3): TAB test_label_is_not_the_english_label_except_the_listed_brand_words[ko];
    PST test_post_has_no_word_from_the_english_label_table[apartment_full-ko] and
    [villa_every_view_amenity-ko].

K9. Change the vi label of view sea from "Biển" to "Biển xanh".
    Red (measured 3): GRD test_vi_and_en_posts_are_unchanged_byte_for_byte[apartment_full-vi] and
    [villa_every_view_amenity-vi], test_code_table_without_ko_zh_ru_is_the_table_of_main.

## Frame code edits (spec section J; restored after the run)

K10. Phone suffix: the ko phone line goes back to "(Zalo/Call)".
     Red (measured 1): FRM test_phone_line_is_in_the_post_language[ko] (same for zh, ru).

K11. ru title: ru uses the old ko/zh title shape (bedrooms, type, rent word last).
     Red (measured 11 of 11): FRM test_russian_title_reads_rent_word_first_with_correct_case[*].

K12. ru counts: the counting helper always returns the singular form.
     Red (measured 4): FRM test_russian_specs_line_uses_the_counting_form[2-2], [4-3], [5-5], [10-10].

K13. ru title case: always "спальнями", also for 1.
     Red (measured 1): FRM test_russian_title_reads_rent_word_first_with_correct_case[apartment_full-1].

K14. Client message keeps ko villa "빌라" in db/send_message.PTYPE_MAP while the file says "단독 빌라".
     Red (measured 1): TAB test_property_type_and_furnishing_match_the_post_and_send_tables[ko].

K15. ru room title keeps a bedroom part ("Сдаётся комната с 1 спальней").
     Red (measured 1): FRM test_russian_title_reads_rent_word_first_with_correct_case[room-1].

## Must not happen (spec section G)

- An AI or translation call to produce a label, at post time or at startup.
- A ko/zh/ru label hard-coded in Python instead of the data file (LANG_TABLES and the send tables
  may stay, but must equal the file).
- Any change to a vi or en label, a vi or en post, or the line order; no ko/zh/ru frame change other
  than spec section J.
- Editing, skipping or xfailing any file in this folder.

## After merge

The coordinator (not Codex) removes the module-level xfail markers of TAB, PST and FRM when the lane is
merged, as was done for the REGEN files.
