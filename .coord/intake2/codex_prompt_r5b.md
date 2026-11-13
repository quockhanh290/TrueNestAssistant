Tree: D:\TrueNest\TrueNestNAME, detached 30cbdaa, round 4 work uncommitted. Read D:\TrueNest\codex_rules.md, then .coord spec D:\TrueNest\TrueNestAssistant\.coord\intake2\matrix\spec_r4.md. Do not commit. Do not edit any test file. If your usage limit is reached, stop and say so.

Your round 4 report said matrix 1149 green, 0 red. An independent run of the tree as you left it gave 1143 green, 6 red, plus 9 more regressions. Your last edits came after your last full matrix run. Fix exactly these 15 reds. Every one is green on the round 3 code or in your own earlier run, so they are regressions of round 4, not disagreements with the spec, unless you prove otherwise with the test line and a decision line.

1. test_intake2_r3.py TestE5_HourlyLimit::test_e5_photo_with_caption_while_the_bot_asks_a_field and test_e5_album_with_caption_while_the_bot_asks_a_field.
Your statement that they contradict the matrix is wrong. The matrix counts only spam_content events (Matrix.strikes), a rate_limit violation is not one. Cause: feat_intake.py near line 3186 answers with the listing_create_gate text and records nothing, while every other door goes through listing_rules.listing_rate_limit_attempt, so the broker gets no warning on this door and an album can be told once per photo. Use listing_rate_limit_attempt with album_key=mg_id or f"photo:{file_id}" and subject="Ảnh", respect already_recorded. Both the e5 tests and S34__p_sale, S34__a_sale must be green.
2. test_intake_matrix.py Matrix: S25__p_sale (sale photo at the hourly cap with a listing waiting: must report the cap, no sale refusal, no content strike), S30__p_full, S30__p_renter, S30__p_sale, S30__p_short (a captioned photo with unpaid debt must ask the receipt question first; the caption routing at feat_intake.py near line 3192 now runs before it), B19 (IndexError).
3. tests/acceptance/err1_clean/test_e1c_paste_held.py::test_choosing_a_post_for_held_photos_at_the_limit_keeps_the_draft
4. tests/test_flows.py TestFreeformIntake::test_album_reassembly, TestForwardHandling::test_duplicate_forward_suggests_not_blocks
5. tests/test_high_fixes.py TestGuidedPhotoStepText::test_text_at_the_photo_step_is_not_swallowed
6. tests/test_listing_create_parity.py TestBotIntakeMissingAndReferral::test_bot_photo_still_missing_after_two_asks_stays_pending, ::test_hourly_limit_does_not_refuse_photo_for_existing_listing
7. tests/test_paste_no_photo_round2.py TestPasteNoPhotoRound2::test_photo_then_text_uses_one_collection_path

For the old tests in 3 to 7: if an owner decision in spec_r4.md changes the behaviour a test pins, do not edit the test. Name the test, the assert line and the spec line, and leave the behaviour as the spec says. Everything else must go green by a code change.

Do not touch tests about dates: small29, simgap, test_send_parity, test_small_intake, test_gd_r9_share_page, and test_anthropic_workspace are outside this task.

Before you submit, after your LAST edit, with no code change afterwards, run all of these and paste the final summary line of each verbatim:
- all six matrix batches from spec_r4.md, serially, and report the total
- tests/acceptance/intake2/test_intake2.py and test_intake2_r3.py
- tests/acceptance/fwdfix, tests/acceptance/pronoun/test_pron_spam.py, tests/acceptance/err1_clean, tests/acceptance/dupweb, tests/test_flows.py, tests/test_high_fixes.py, tests/test_listing_create_parity.py, tests/test_paste_no_photo_round2.py, every file under tests/ whose name holds paste_no_photo
Submit in English: the cause of each of the 15, the fix, and those lines.

Two simulator scenarios also went red in round 4. You cannot run the simulator; find the cause from the code path and tell me what you found.
- Q2: after onboarding a resend must add 1 listing with 4 photos. Now 0 added, the resent listing has no photos.
- Q7: forwarding the same post again no longer shows the duplicate question with a merge choice; it says "Tin này đã lưu rồi ạ ✓". After choosing merge one listing was left and duplicate_of was empty. The owner rule in spec_r4.md is: same content within 10 minutes makes no second copy and says it was received, a different photo shows the duplicate screen. Check whether the rule covers a forward and whether Q7's script predates it. If the rule covers it, say so with the spec line; do not change behaviour against the rule, and do not edit the simulator.

This tree already holds your partial round 5 work, stopped by a usage limit. Read git diff first and continue, do not redo.
