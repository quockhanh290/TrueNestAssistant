# FWDFIX: old tests

Measured on a throwaway prototype of the spec built on 8802f90: full tests/ folder, 4 workers, 5925 passed, 19 red, 44 xfail. Each red test was then sorted below. Run at 8802f90; check again on the main you start from.

## A. Old tests that must change (only these two, both follow owner question Q3)

1. tests/test_flows.py, class TestForwardHandling, test_forwarded_photo_skips_stray_question (line 396)
   Today it says a captionless forwarded photo with a recent listing skips the question and makes a draft.
   New meaning: the photo makes no listing and the stray question appears. Rename to test_forwarded_photo_with_recent_listing_asks_first. Keep the check that the photo is not lost.
   The old behaviour dates from commit 27e91bb (16/10). No owner decision was found for it in the memory files or the commit text.

2. tests/test_photos_batch.py, class TestWebPhotoBatch, test_forward_while_armed_remains_a_new_listing_import (line 84)
   Today a captionless forward during the mini app photo handoff is a new listing.
   New meaning: give the forward a real caption, and it stays a new listing with the handoff still armed. The captionless case is pinned by the acceptance test test_mini_app_photo_handoff_receives_the_forwarded_photo.

## B. Must stay unchanged, and did go red in the first prototype

- tests/acceptance/err1_clean/test_e1c_strike.py, 4 cases [forwarded]: album of ten at the limit one strike, album one reply, two single photos two strikes, single photo one reply. Owner decisions Q8 and Q11 of 23/10. The first prototype dropped the hourly gate for captionless forwards. The spec section Hourly cap fixes that. These are the guard for it.
- tests/test_pron_check.py, tests/acceptance/pronoun/test_pron_gate.py (2), tests/acceptance/pronoun/test_pron_inventory.py (1): red only because prototype text had a fixed address word. Use get_pronoun.

## C. Red only in the exported copy, not related (9 tests)

Same 9 are red on a clean export of 8802f90 with no prototype. Causes seen: no .git in the export (git show ce44d60 fails) and similar export gaps. Not checked one by one on the real repo. Compare with main before calling any of them yours.
tests/test_anthropic_workspace.py (2), tests/test_listing_edit_all_form_fields.py (2), tests/test_renter_db.py (1), tests/test_write_core.py (3), tests/test_write_routes_more.py (1).

## D. R26 list: run all of these in one pytest call before reporting

Changed file, then the tests that name it. The list comes from reading the callers; also run your own search for feat_intake, paste_drafts, utils as R26 says.
- feat_intake.py, utils.py, db/paste_drafts.py: tests/test_flows.py, tests/test_photos_batch.py, tests/test_listing_create_parity.py, tests/test_photo_rules_wired_bot.py, tests/test_write_core.py, tests/test_pron_check.py
- paste and forward paths: tests/acceptance/paste_no_photo/, tests/acceptance/err1_clean/, tests/acceptance/pronoun/, tests/acceptance/groupc/
- acceptance: tests/acceptance/fwdfix/test_fwdfix.py

tests/acceptance/paste_no_photo/test_pnp_r4.py and test_pnp_gate_r2.py parse paste:pick:<draft>:ph:<hold>. tests/acceptance/err1_clean/test_e1c_paste_held.py builds the same string. Keep that format.
The harness files under tests/acceptance/*/ and tests/test_flows.py set forward_from_chat, which production never has. Do not change them; the acceptance tests use forward_origin.

Parser tightening (decision 4): parser.py is_rental_relevant changes. Measured: no test in tests/ or the root names is_rental_relevant, so nothing pins it today except hand-paste flows (tests/test_flows.py and the paste tests). Run those and every tests/test_parser* file before reporting. A rental sentence that starts to fail is a stop-and-report, not a test to edit.
