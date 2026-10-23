# REGEN fixed mutation list (gate round 0, rule G1)

Written by the gate before any code. From round 1 the gate applies each
mutation below to Codex's implementation (in process: monkeypatch, or a code
edit re-applied after importlib.reload) and runs ONLY the named test file(s).
Each named test must turn red. A mutation that leaves every named test green
fails the round. Codex may not edit this file or the tests in this folder
(R21).

Test files:
  TPL = tests/acceptance/regen/test_regen_template.py
  SET = tests/acceptance/regen/test_regen_settings.py
  OUT = tests/acceptance/regen/test_regen_outdated.py
  REG = tests/acceptance/regen/test_regen_regenerate.py
  UI  = tests/acceptance/regen/test_regen_web_ui.py (node, post screen)
  SUI = tests/acceptance/regen/test_regen_settings_web_ui.py (node, setting screen)

Lanes (owner 23/10, Q13: REGEN is split in two lanes, each with its own
4-round cap):
  REGEN-A template + setting: TPL, SET, SUI; mutations M1-M25, M47-M52.
  REGEN-B outdated mark + regenerate (after REGEN-A is merged): OUT, REG,
          UI; mutations M26-M46, M53-M56.

Names used below (spec _spec_regen.md section F; Codex names the real
functions in the report, the gate maps them before mutating):
  "the assembler"   builds one post text from (listing, lang, settings,
                    translator) - pure, no DB, no network.
  "the fingerprint" hashes the template inputs plus the settings.
  "the settings store" reads/writes the broker post setting.
  "the regenerate function" rewrites every saved language of a listing.
  "the outdated check" compares stored and current fingerprints.

## Mutations - template (owner preview 20/10)

M1. The assembler: put the description block right after the title (old
    order of feat_write.generate_post).
    Red: TPL test_full_listing_vietnamese_post_matches_the_approved_frame.

M2. The assembler: keep the old price format "15tr/tháng (cọc 1.0 tháng)".
    Red: TPL test_full_listing_vietnamese_post_matches_the_approved_frame,
    TPL test_each_switch_removes_exactly_its_part[show_deposit].

M3. The assembler: English price with dots ("15.000.000 VND/month").
    Red: TPL test_full_listing_english_post_uses_english_frame_and_translated_free_text.

M4. The assembler: drop the ward from title and address at level full.
    Red: TPL test_full_listing_vietnamese_post_matches_the_approved_frame.

M5. The assembler: print unit_number after the building name.
    Red: TPL test_full_listing_vietnamese_post_matches_the_approved_frame,
    TPL test_each_location_level_changes_only_title_and_address[*].

M6. The assembler: keep the floor ("tầng 12") at level street.
    Red: TPL test_each_location_level_changes_only_title_and_address[street].

M7. The assembler: keep the street at level ward.
    Red: TPL test_each_location_level_changes_only_title_and_address[ward].

M8. The assembler: a location level also hides the view line or the costs
    line (level touches more than title and address).
    Red: TPL test_each_location_level_changes_only_title_and_address[district].

M9. The assembler: show_deposit off removes the whole price line.
    Red: TPL test_each_switch_removes_exactly_its_part[show_deposit].

M10. The assembler: show_phone off removes the phone line without the Inbox
     line (vi and en).
     Red: TPL test_each_switch_removes_exactly_its_part[show_phone],
     TPL test_hidden_phone_in_english_says_message_for_details.

M11. The assembler: print the raw phone "0905123456" (no grouping).
     Red: TPL test_full_listing_vietnamese_post_matches_the_approved_frame.

M12. The assembler: keep an empty slot as a line ("✨ Tiện ích: " with
     nothing, or an empty description block) for the minimal listing.
     Red: TPL test_minimal_listing_drops_every_empty_line[*].

M13. The assembler: send the whole post (or the phone line, or
     private_note) to the translator instead of only description and
     highlights.
     Red: TPL test_translator_gets_only_free_text_never_phone_or_private_note.

M14. The assembler: when translation fails, add a "(tiếng Việt)" label or
     leave the slot empty.
     Red: TPL test_translation_unavailable_keeps_vietnamese_free_text_without_a_label,
     REG test_translation_unavailable_during_regenerate_keeps_vietnamese_free_text.

M15. The assembler: call translate.py private fetchers (_mymemory, _lingva)
     or the network directly instead of the public seam translate.translate.
     Red: TPL test_full_listing_english_post_uses_english_frame_and_translated_free_text.

M16. The bot writegenlang path keeps calling the old generator (two
     formatters).
     Red: TPL test_bot_and_web_generate_the_same_new_post.

M17. write_core.submit_listing keeps the old generator or ignores the broker
     setting for the auto post.
     Red: TPL test_auto_post_on_web_create_uses_the_template_and_the_broker_setting.

## Mutations - settings (owner 20/10, one default per broker)

M18. The settings store: keep values in ctx.user_data or a module dict
     instead of the DB.
     Red: SET test_a_choice_made_in_the_bot_is_what_the_mini_app_reads,
     SET test_bot_screen_after_restart_reads_the_stored_value.

M19. Default location level "street" (or any switch off by default).
     Red: SET test_defaults_are_full_and_all_switches_on_on_both_surfaces.

M20. PUT replaces the whole setting (missing keys reset to default).
     Red: SET test_partial_put_changes_only_the_named_keys.

M21. PUT accepts an unknown level, a non-boolean switch, an unknown key or
     an empty object (or answers 500).
     Red: SET test_bad_values_are_refused_with_a_vietnamese_reason_and_change_nothing[*],
     SET test_put_body_that_is_not_an_object_is_400_not_500.

M22. Bot setting button toggles the stored value instead of carrying the
     value it sets.
     Red: SET test_bot_setting_button_tapped_twice_or_from_an_old_message_does_not_flip_back.

M23. Bot setting callback writes the setting of the broker named in the
     callback data instead of the tapping user.
     Red: SET test_settings_belong_to_one_broker_only.

M24. Bot setting screen: all 8 setting buttons plus back in one message
     (more than 6 buttons).
     Red: SET (every test reading the bot screen; regen_harness asserts <= 6).

M25. Bot post view without the postset:open button.
     Red: SET test_bot_post_view_offers_the_setting.

## Mutations - outdated mark

M26. The fingerprint: include private_note, photos or unit_number.
     Red: OUT test_fields_the_post_never_shows_do_not_mark_outdated[*].

M27. The fingerprint: leave the settings out.
     Red: OUT test_changing_the_post_setting_marks_that_brokers_posts_outdated.

M28. The fingerprint: leave price out (or any field the assembler reads).
     Red: OUT test_price_edit_on_web_marks_outdated_and_keeps_the_old_text,
     OUT test_price_edit_in_the_bot_marks_outdated_on_web.

M29. Outdated as a sticky flag set on any edit (never cleared by editing a
     value back or by switching a setting back).
     Red: OUT test_editing_a_value_back_clears_the_mark,
     OUT test_changing_the_post_setting_marks_that_brokers_posts_outdated.

M30. Outdated set only in webapp/api.py (bot edits via
     feat_listings._finish_edit not covered).
     Red: OUT test_price_edit_in_the_bot_marks_outdated_on_web,
     OUT test_quick_value_button_in_the_bot_marks_outdated.

M31. A listing edit regenerates the post automatically (old text replaced).
     Red: OUT test_price_edit_on_web_marks_outdated_and_keeps_the_old_text,
     OUT test_a_hand_edited_post_is_kept_when_the_listing_changes.

M32. A post with no stored fingerprint (saved before REGEN) counts as
     outdated at once, or after a setting change, or after a private_note
     edit.
     Red: OUT test_a_post_saved_before_regen_is_outdated_only_after_a_template_field_edit.

M33. One fingerprint per listing instead of per language.
     Red: OUT test_each_language_has_its_own_mark.

M34. Bot view: banner without the button, or the button dropped by
     cap_rows when three tabs are shown.
     Red: OUT test_bot_button_cap_keeps_regenerate_copy_and_edit_reachable,
     OUT test_price_edit_on_web_marks_outdated_and_keeps_the_old_text.

M35. A hand edit (PUT /api/post or bot writeedit) marks the post outdated.
     Red: OUT test_a_hand_edited_post_is_kept_when_the_listing_changes.

## Mutations - regenerate

M36. The regenerate function: rewrites only the language on screen.
     Red: REG test_web_regenerate_rewrites_every_saved_language,
     REG test_bot_and_web_regenerate_store_the_same_posts.

M37. The regenerate function: skips the tier gate (Free broker gets ko
     rewritten) or deletes the paid language.
     Red: REG test_free_broker_keeps_a_paid_language_and_it_stays_outdated.

M38. The regenerate function: does not store the new fingerprint.
     Red: REG test_web_regenerate_rewrites_every_saved_language,
     REG test_bot_regenerate_tapped_twice_after_restart_or_from_an_old_message.

M39. The regenerate function: reuses the stored description translation
     after the description changed (stale free text).
     Red: REG test_web_regenerate_rewrites_every_saved_language.

M40. Route: regenerate with no saved post creates one (200) or answers 500.
     Red: REG test_regenerate_without_a_saved_post_is_a_400_with_a_reason.

M41. Route or bot callback: drop the owner check.
     Red: REG test_another_brokers_listing_is_404_and_untouched,
     REG test_another_broker_tapping_the_regenerate_button_changes_nothing.

M42. Bot callback: reads the listing from ctx.user_data (lost on restart)
     or regenerates from the data captured when the button was drawn.
     Red: REG test_bot_regenerate_tapped_twice_after_restart_or_from_an_old_message.

M43. translate.retranslate_posts: change the 23/10 behaviour (translate
     only the free text, or regenerate from the template when translation
     works).
     Red: REG test_vi_hand_edit_still_retranslates_the_whole_post_and_fallback_uses_the_template.

M44. feat_write.generate_post(listing, lang) (the retranslate fallback)
     keeps the old template.
     Red: REG test_vi_hand_edit_still_retranslates_the_whole_post_and_fallback_uses_the_template.

## Mutations - mini app

M45. Post screen: no banner, or the regenerate control calls fetch directly
     / a route other than POST /api/post/<id>/regenerate.
     Red: UI test_post_screen_shows_the_banner_and_regenerates_through_the_server.

M46. Post screen: banner shown when not outdated, or a third bottom button.
     Red: UI test_post_screen_without_changes_has_no_banner_and_no_regenerate,
     UI test_post_screen_shows_the_banner_and_regenerates_through_the_server.

M47. Settings: no "Bài đăng hiện gì" row, or it goes elsewhere.
     Red: SUI test_settings_has_a_row_for_the_post_setting.

M48. Setting screen: a "Lưu" bottom button instead of saving each tap.
     Red: SUI test_post_setting_screen_shows_and_saves_every_choice.

## Mutations - owner decisions 23/10 (Q1, Q3, Q4)

M49. The assembler: keep the table casing inside a line ("Hồ bơi, Gym,
     Thang máy", "Dài hạn", "Biển").
     Red: TPL test_full_listing_vietnamese_post_matches_the_approved_frame,
     TPL test_each_switch_removes_exactly_its_part[*].

M50. The assembler: print the furnishing code or "Full" / "Đầy đủ" instead
     of "nội thất đầy đủ / cơ bản / trống".
     Red: TPL test_furnishing_reads_as_a_lower_case_phrase[*],
     TPL test_full_listing_vietnamese_post_matches_the_approved_frame.

M51. Bot setting: levels on the first screen (one screen, or levels first
     and switches second).
     Red: SET test_bot_setting_is_two_screens_switches_first_levels_second.

M52. Bot setting: the navigation button does not show the current level.
     Red: SET test_bot_setting_is_two_screens_switches_first_levels_second.

M53. Regenerate over a hand-edited post without asking (web 200 without
     confirm, mini app without PF.confirm).
     Red: REG test_regenerate_over_a_hand_edit_asks_first_on_the_web,
     UI test_post_screen_asks_before_regenerating_over_a_hand_edit[False].

M54. Always ask before regenerate (also when nothing was edited by hand).
     Red: REG test_regenerate_without_a_hand_edit_does_not_ask,
     UI test_post_screen_shows_the_banner_and_regenerates_through_the_server.

M55. Bot: over a hand edit write on the first tap, or keep the pending
     choice in ctx.user_data so the confirm fails after a restart.
     Red: REG test_bot_regenerate_over_a_hand_edit_asks_and_cancel_keeps_it.

M56. Hand-edit check compares the saved text with a build from the current
     listing (every outdated post then looks hand edited) instead of the
     text the template built for that language.
     Red: REG test_regenerate_without_a_hand_edit_does_not_ask,
     UI test_post_screen_shows_the_banner_and_regenerates_through_the_server.

## Must not happen

- The public share page /s/<token> changes because of the post setting
  (owner 20/10: /s/ is not affected).
- AI (or any translator) writes or rewrites the description or highlights
  in Vietnamese; the translator ever receives the phone, the unit number,
  private_note or a whole template line.
- The unit number appears in any post, any language, any level.
- A post changes by itself after a listing edit or a setting change; a hand
  edit is replaced without the broker tapping "Tạo lại bài".
- A hand-edited post is replaced without the broker saying yes, or the
  broker is asked when nothing was edited by hand (owner 23/10, Q4).
- A Vietnamese line shows a table label with a capital letter, or
  furnishing as a code (owner 23/10, Q1).
- A Free broker gets a paid language (ko/zh/ru) written by regenerate.
- Posts saved before REGEN show as outdated before the next edit of a
  field the template reads.
- Two post formatters live on (bot and web, or generate and regenerate,
  build different text for the same listing and setting).
- translate.py is edited by REGEN (AITRANS1 owns it); the 23/10 path
  "edit vi -> translate the whole edited vi post" changes.
- feat_write.generate_post(listing, lang) loses its 2-argument call shape
  (translate.retranslate_posts calls it as the fallback).
- A bot message has more than 6 buttons; the regenerate button is dropped
  by the cap.
- Any route answers 500 for a bad body; any route acts on another broker's
  listing.
- Rules (template, fingerprint, outdated, settings validation, regenerate)
  are written inside a Telegram handler or a webapp handler instead of a
  shared domain function (R24, G8).
- Any file in tests/acceptance/regen/ is edited, renamed, skipped or xfailed
  by Codex (R21). The only exception: the coordinator may change
  TRANSLATE_SEAM in regen_harness.py if AITRANS1 renames the public
  translation function.
