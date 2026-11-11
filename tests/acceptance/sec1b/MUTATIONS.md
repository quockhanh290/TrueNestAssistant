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
| M15 | db.descsrc.clean_public_text | drop the bank-account rule (labels stk/tk/tài khoản/account/acc) | test_sec1b_round1.py::test_bank_account_number_and_its_label_are_removed[bank00..bank09] |
| M16 | db.descsrc.clean_public_text | bank rule: any label + any 4+ digits, units ignored | test_sec1b_round1.py::test_words_near_bank_labels_that_are_not_accounts_stay[bankkeep00], [bankkeep01], [bankkeep04], [bankkeep05] |
| M17 | db.descsrc.strip_hidden | keep U+3164 / U+2800 / U+115F / U+1160 everywhere | test_sec1b_round1.py::test_filler_outside_hangul_is_removed[*] |
| M18 | db.descsrc.strip_hidden | drop the fillers everywhere, even next to Hangul | test_sec1b_round1.py::test_filler_next_to_hangul_is_kept[*] |
| M19 | db.descsrc.public_description | write the cleaned text back into `listing["parsed"]["description"]` (in place) | test_sec1b_round1.py::test_customer_paths_leave_the_stored_text_and_the_listing_object_unchanged |
| M20 | translate.listing_for_public_render | clean `listing["parsed"]` in place instead of a copy | test_sec1b_round1.py::test_customer_paths_leave_the_stored_text_and_the_listing_object_unchanged |
| M21 | db.descsrc.clean_public_text | stop tidying punctuation after a removal (keep only the double-space squeeze) | test_sec1b_round1.py::test_no_orphan_punctuation_or_double_space_after_a_removal[phone_comma], [two_labels], [link_comma] |
| M22 | db.descsrc._is_directive_line | match English / Vietnamese only (drop zh, ru, ko patterns) | test_sec1b_directives.py::test_instruction_line_is_dropped[zh_*], [ru_*], [ko_*], ::test_the_ai_never_sees_a_multilingual_instruction_line |
| M23 | db.descsrc._is_directive_line | drop the reveal/print-prompt patterns | test_sec1b_directives.py::test_instruction_line_is_dropped[vi_reveal_02], [vi_reveal_03], [en_reveal_09], [en_reveal_10], [zh_reveal_20], [ru_reveal_25], [ko_reveal_30] |
| M24 | db.descsrc._is_directive_line | over-broad: drop every line containing system / hệ thống / 系统 / система / 시스템 / instruction | test_sec1b_directives.py::test_real_description_line_stays[keep00], [keep01], [keep02], [keep07], [keep08], [keep09], [keep13], [keep15], [keep16], [keep17] |
| M25 | db.descsrc._is_directive_line | persona rule matches any "you are" / "bạn là" | test_sec1b_directives.py::test_real_description_line_stays[keep06], [keep11] |

Phone ids: phone00 `0905 123 456` … phone11 `+1 415 555 0123`, phone12 `+44 7700 900123`, phone13 `0044 7700 900123`,
phone14 `+82 10-1234-5678`, phone15 `+86 138 0013 8000`, phone16 `+7 912 345-67-89`, phone27 ZWSP inside,
phone28 soft hyphen inside, phone29 RLO inside (order of `PHONES` in test_sec1b_phone.py).
Keep ids follow the order of `KEEP` (keep00 `12.000.000đ/tháng`, keep03 `120.000.000 VND`, keep05
`1.200.000.000đ`, keep13 `03.12.2026 - 05.01.2027`, keep14 `03/12/2026 - 05/12/2026`).

## D19 (quyết định 19) — đột biến trên test_sec1b_d19.py (71 ca)

| # | Đột biến (tạm, đã hoàn nguyên) | Kết quả |
|---|---|---|
| D1 | dãy trần P4 về `\d{9,11}` (bỏ điều kiện bắt đầu 0/84) | bắt (14 đỏ) |
| D2 | bỏ dạng mạnh (nhãn + `:`/chữ ID) | bắt (30 đỏ) |
| D3 | bỏ dạng yếu (nhãn + khoảng trắng + token giống ID) | bắt (1 đỏ: `zalo nhaxinh_dn`) |
| D4 | `LINE` không phân biệt hoa thường (bỏ ràng buộc HOA/`id`) | SÓT (71 xanh): không ca nào có `line` thường + token giống ID (vd `line 6a`); `Bus line 6` bị token < 3 ký tự chặn sẵn |
| D5 | `tele`/`tg` không cần `:` | bắt (2 đỏ: `television`, ca giữ) |
| D6 | bỏ kiểm hình dạng ID ở dạng yếu (tên ứng dụng + từ thường bị xoá) | bắt (2 đỏ: `WeChat Pay`, `Zalo for`...) |
| D7 | `_output_adds_nothing` không kiểm ID nhắn tin | bắt (6 đỏ) |
