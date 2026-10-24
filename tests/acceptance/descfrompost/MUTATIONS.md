# DESCFROMPOST fixed mutation list (gate round 0, rule G1)

Written by the gate before any code. From round 1 the gate applies each
mutation below to Codex's implementation (in process: monkeypatch, or a code
edit re-applied after importlib.reload) and runs ONLY the named test file(s).
Each named test must turn red. A mutation that leaves every named test green
fails the round. Codex may not edit this file or the tests in this folder
(R21). DESCFROMPOST is built on top of REGEN (it needs REGEN's assembler and
the input snapshot stored with each post); run it after REGEN is merged.

Test files:
  DFP = tests/acceptance/descfrompost/test_descfrompost.py
  UI  = tests/acceptance/descfrompost/test_descfrompost_web_ui.py (node)

Names used below (spec _spec_descfrompost.md section D; Codex names the real
functions in the report):
  "the extractor"  returns the free text of a post, given the post text and
                   the template rebuilds - pure, no DB.
  "the use function" reads the post, calls the extractor, writes the
                   description through listing_rules.edit_listing_field.

## Mutations

M1. The extractor: drop lines that start with an emoji (guessing) instead
    of matching rebuilt template lines.
    Red: DFP test_a_brokers_own_emoji_line_is_free_text.

M2. The extractor: rebuild only with the current inputs and setting (not
    the snapshot the post was written with).
    Red: DFP test_a_line_from_an_older_template_build_is_removed_too,
    DFP test_phone_line_written_before_the_setting_changed_is_still_removed,
    DFP test_inbox_line_written_with_phone_hidden_is_removed_after_phone_is_shown.

M4. The extractor: rebuild with the description filled in, so the old
    description line is dropped as a template line.
    Red: DFP test_free_text_is_kept_in_order_and_every_template_line_goes.

M5. The extractor: keep the highlights line ("⭐ Nổi bật: ...").
    Red: DFP test_free_text_is_kept_in_order_and_every_template_line_goes.

M6. The extractor: sort, dedupe or join the free lines with spaces (order
    or line breaks lost).
    Red: DFP test_a_brokers_own_emoji_line_is_free_text,
    DFP test_free_text_is_kept_in_order_and_every_template_line_goes.

M7. The extractor: keep runs of blank lines or the leading/trailing blank
    lines.
    Red: DFP test_free_text_is_kept_in_order_and_every_template_line_goes.

M8. The use function: write an empty description when no free text is left
    (instead of 400 with error_vi).
    Red: DFP test_a_post_with_only_template_lines_is_refused_and_nothing_changes.

M9. Route: 500 (or 200) for a bad body, an unknown lang or a listing with
    no saved post.
    Red: DFP test_no_saved_post_or_a_bad_body_is_400_not_500.

M10. Route or bot callback: drop the owner check.
     Red: DFP test_another_broker_cannot_use_the_post_on_web_or_bot.

M11. Bot: write the description on the first tap (no question).
     Red: DFP test_bot_asks_first_and_cancel_changes_nothing.

M12. Bot: cancel button also writes, or the question has no cancel.
     Red: DFP test_bot_asks_first_and_cancel_changes_nothing.

M13. Bot confirm: keeps the extracted text in ctx.user_data (lost on
     restart) instead of recomputing from the saved post.
     Red: DFP test_bot_confirm_tapped_twice_or_after_restart_does_not_double_the_text.

M14. Bot confirm: appends the free text to the current description instead
     of replacing it.
     Red: DFP test_bot_confirm_tapped_twice_or_after_restart_does_not_double_the_text,
     DFP test_regenerate_after_use_never_duplicates_a_line.

M15. Bot and web use two extractors (bot keeps its own rule).
     Red: DFP test_bot_confirm_writes_the_same_description_as_the_web.

M16. The use function writes parsed.description directly (db.update_listing
     _field) and skips edit_listing_field, so the edit is not seen by the
     outdated check.
     Red: DFP test_use_marks_the_change_like_any_description_edit.

M17. Regenerate after use puts the free text in the post twice (description
     block plus an extra block).
     Red: DFP test_regenerate_after_use_never_duplicates_a_line.

M18. Mini app: writes without PF.confirm, or after a "no".
     Red: UI test_the_control_asks_first_and_only_yes_writes[False].

M19. Mini app: calls fetch directly or a different route; a third bottom
     button.
     Red: UI test_the_control_asks_first_and_only_yes_writes[True].

M20. Route: accept lang "en" (or any non-vi language) and write the
     description from that post.
     Red: DFP test_only_the_vietnamese_post_can_become_the_description.

M21. Bot: show "Dùng làm mô tả căn" on the post view of another language.
     Red: DFP test_only_the_vietnamese_post_can_become_the_description.

(M3 was withdrawn in round 0: no test could turn it red.)

## Mutations added by the gate, rounds 2 and 3 (24/10)

Q8a. The extractor: no template-icon rule (owner Q8). Red: test_descfrompost_q8_gate_r2.py (4 tests).
Q8b. The icon set misses one icon (price). Red: test_an_edited_price_line_is_dropped.
Q8c. A template icon anywhere in a line drops it. Red: test_other_emoji_and_mid_line_icons_stay_free_text and the must-stay probe.
Q8d. Any emoji at line start drops it. Red: test_must_stay_without_any_edit_other_emoji_and_mid_line_icon_are_kept.
L1. Legacy post: the current build keeps the listing description (the round 3 bug, spec A1). Red: test_descfrompost_legacy_gate_r3.py (2 strict xfails until fixed).
X1r. Legacy posts refused again (owner answer A undone). Red: the legacy tests.
X1b. can_use_post_as_description is true for any Vietnamese saved post, ignoring no_free_text. Red: test_control_follows_the_real_rule_hidden_without_free_text_shown_with_it (gate_r3b).
JX2. Mini app confirm without the preview text. Red: test_mini_app_confirm_names_the_whole_replacement_and_shows_the_new_text, test_mini_app_confirm_cuts_a_long_preview_at_200_code_points (gate_r3b).
JX3. Mini app cut at 2000 instead of 200 code points. Red: test_mini_app_confirm_cuts_a_long_preview_at_200_code_points (gate_r3b).
JX4. Mini app: a failed preview (no_free_text at tap time) opens the confirm anyway. Red: test_mini_app_no_free_text_at_tap_time_shows_the_server_sentence_and_no_confirm (gate_r3b).
M2 (again). Only the current build: the icon-less furnishing-only specs line from the older build stays. Red: test_a_template_line_without_icon_from_the_older_build_is_removed (gate_r3b).
M5 is equivalent since Q8 (the star line always starts with a template icon). M16 (direct db write instead of edit_listing_field) is caught since gate round 4: test_descfrompost_gate_r4.py (a legacy post gets its baseline meta and reads outdated after use). L1 is caught by test_descfrompost_legacy_gate_r3.py (marks removed in round 4) and test_descfrompost_gate_r4.py.

## Must not happen

- The description is taken from a post in a language other than
  Vietnamese (owner 23/10, Q9).

- Any AI or translator writes the description (owner 20/10: the broker's
  own words only).
- The description is replaced without the broker confirming (bot question
  or PF.confirm / showConfirm).
- A template line (title, price, address, specs, view, amenities,
  highlights, costs, terms, phone or Inbox) ends up in the description,
  from the current build or from the build the post was written with.
- A free line is dropped because it starts with an emoji.
- Regenerate after "Dùng làm mô tả căn" shows any line twice.
- The phone, unit number or private note is copied into the description
  unless the broker typed it as free text.
- A route answers 500 for bad input or acts on another broker's listing.
- The rule lives inside a Telegram or webapp handler instead of a shared
  domain function (R24, G8).
- Any file in tests/acceptance/descfrompost/ is edited, renamed, skipped or
  xfailed by Codex (R21).
