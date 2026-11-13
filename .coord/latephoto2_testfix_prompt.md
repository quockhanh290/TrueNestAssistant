LATEPHOTO-2 TESTFIX (tree: D:\TrueNest\TrueNestAssistant, the main tree; do NOT reset, do NOT git commit, do NOT stash).

Read D:\TrueNest\codex_rules.md first.

Context: the main tree has uncommitted LATEPHOTO-2 work. db/paste_drafts.py route_photo now returns kind "attach_recent"
when several kept pasted posts wait for photos and the NEWEST one was pasted at most LATE_PHOTO_AUTO_WINDOW (600 s) ago:
the photo goes to that newest post automatically (owner decision 5/11), with a "Không phải bài này" button.
Older acceptance tests that wait for the "which post?" question (paste:pick buttons) now fail, because they send the
photo within 10 minutes of the newest paste.

Task: fix ONLY these 9 tests so they keep testing the "ask which post" path, by moving the test clock past the window
(LATE_PHOTO_AUTO_WINDOW + 1 seconds, import the constant from db.paste_drafts, do not hard-code 600) right before the
photo/album that should trigger the question. Do NOT change the product rule, do NOT change production code, do NOT
weaken asserts.

- tests/acceptance/paste_no_photo/test_paste_no_photo_bot.py::test_second_paste_is_its_own_post_and_photo_asks_which (both params)
- tests/acceptance/paste_no_photo/test_pnp_gate_r1.py::test_album_with_several_kept_posts_completes_the_chosen_post
- tests/acceptance/paste_no_photo/test_pnp_gate_r1.py::test_second_paste_after_window_end_keeps_each_post_once
- tests/acceptance/paste_no_photo/test_pnp_gate_r2.py::test_choice_tap_on_a_cancelled_post_keeps_the_photo_for_the_other_choice
- tests/acceptance/paste_no_photo/test_pnp_r4.py::test_tap_on_a_cancelled_choice_reads_plain_vietnamese
- tests/acceptance/paste_no_photo/test_pnp_r4.py::test_old_more_button_with_two_kept_posts_still_asks_which_post
- tests/acceptance/trialfix/test_trialfix2.py::test_n3_photo_question_lists_only_real_waiting_posts_and_names_each
- tests/acceptance/trialfix/test_trialfix2.py::test_quote12a_photo_question_with_waiting_posts_replies_to_the_photo

The pnp harness has h.move_clock(seconds). test_trialfix2 runs through scripts/e2e runner in a subprocess: find how that
runner controls time; if it has no clock control, report that and propose the smallest test-only change instead of
editing production code.

Files you may edit: only the 5 test files above (and, only if trialfix2 truly needs it, a test helper under tests/ or
scripts/e2e — say so explicitly). Add a short comment at each clock move: "LATEPHOTO-2 5/11: past the 10-minute auto-attach window, so the bot asks which post."

If a test cannot be kept on the "ask" path without changing what it checks, STOP and report instead of rewriting it.

Acceptance (run before reporting, do NOT set LISTING_AI=0):
python -m pytest -q -p no:cacheprovider tests/acceptance/paste_no_photo tests/acceptance/trialfix tests/acceptance/latephoto
Expected: all green. Report in Vietnamese, at most 25 lines: files changed, the exact pytest summary line, anything odd.
