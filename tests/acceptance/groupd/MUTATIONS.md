# GROUPD fixed mutation list (gate round 0, 25/10/2026, main 57668a7)

Rule G1/G7: break the product in process (monkeypatch or a temporary edit in a throwaway
worktree, never main), run only the named test file, the named test must turn red by
AssertionError. Function names follow _spec_groupd.md; if Codex names a function
differently, the gate maps the mutation to the function that holds the same rule.

LANG-1

- M1 db.client_rules.read_client_language returns None always.
  Red: test_gd_c6_client_language.py::test_shared_reader_reads_the_client_language,
  test_bot_paste_of_english_lead_saves_english, test_web_parse_returns_the_language.
- M2 read_client_language returns "en" for any text without Vietnamese accents.
  Red: test_gd_c6_client_language.py::test_reader_never_calls_vietnamese_without_accents_english.
- M3 bot paste calls create_client without the read language.
  Red: test_gd_c6_client_language.py::test_bot_paste_of_english_lead_saves_english,
  test_bot_paste_and_web_parse_agree_on_language.
- M4 POST /api/clients no longer reads the language from requirements_raw when the body has none.
  Red: test_gd_c6_client_language.py::test_web_create_reads_language_from_the_pasted_needs,
  test_mini_app_paste_box_sequence_saves_the_language.
- M5 the choice check on language removed (any value stored).
  Red: test_gd_c6_client_language.py::test_web_create_refuses_an_unknown_language_with_vietnamese_reason.
- M6 bot card drops the language line.
  Red: test_gd_c6_client_language.py::test_bot_client_card_shows_known_language.
- M7 s2c_done always shows the picker (main behaviour).
  Red: test_gd_s1_bot_send.py::test_known_english_client_gets_the_message_on_the_third_tap,
  test_known_vietnamese_client_is_not_asked_either, test_auto_language_link_carries_the_client_language.
- M8 prepare_send does not store the language on the client.
  Red: test_gd_s1_bot_send.py::test_unknown_client_is_asked_once_then_remembered,
  test_gd_s5_web_send.py::test_web_share_with_a_language_remembers_it_on_the_client.
- M9 preview_send stores the language too.
  Red: test_gd_s5_web_send.py::test_control_preview_never_writes_the_client_language.
- M10 "🌐 Đổi ngôn ngữ" wired back to send2client:done.
  Red: test_gd_s1_bot_send.py::test_change_language_still_opens_the_picker_and_remembers.
- M11 the web default ignores the client language (missing lang = "vi").
  Red: test_gd_s5_web_send.py::test_web_preview_without_lang_uses_the_client_language,
  test_web_share_without_lang_uses_the_client_language, test_bot_and_web_compose_the_same_english_message.
- M12 pages-more.js /send/review starts with lang = 'vi' again (ignores r.lang).
  Red: test_gd_s5_web_send.py::test_mini_app_review_starts_in_the_client_language.

LANG-2

- M13 db.share.page_language ignores the requested language.
  Red: test_gd_r9_share_page.py::test_switch_to_vietnamese_turns_the_whole_page_and_survives_reload.
- M14 page_language writes the requested language into share_pages.lang.
  Red: test_gd_r9_share_page.py::test_switching_does_not_change_the_link_itself,
  test_switch_to_vietnamese_turns_the_whole_page_and_survives_reload (last assert).
- M15 the text table lookup always returns the Vietnamese entry (html lang still follows the page).
  Red: test_gd_r9_share_page.py::test_english_link_opens_an_english_page,
  test_english_compare_page_is_english_too.
- M16 one Vietnamese literal put back into PAGE_JS (for example the sending text).
  Red: test_gd_r9_share_page.py::test_english_page_script_has_no_vietnamese_text.
- M17 render_share_page localizes the listing with "vi" again.
  Red: test_gd_r9_share_page.py::test_english_page_shows_the_stored_translation.
- M18 the fallback label is Vietnamese on every page language.
  Red: test_gd_r9_share_page.py::test_korean_link_without_translation_shows_vietnamese_description_and_label.
- M19 booking and report replies ignore "lang" (message = Vietnamese).
  Red: test_gd_r9_share_page.py::test_booking_reply_on_an_english_page_is_english,
  test_bad_input_reply_on_an_english_page_is_english.
- M20 the broker booking notice built in the page language.
  Red: test_gd_r9_share_page.py::test_control_broker_notice_of_an_english_booking_stays_vietnamese.
