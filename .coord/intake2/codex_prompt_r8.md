Read D:\TrueNest\codex_rules.md first and follow it. Work only in this tree (D:\TrueNest\TrueNestNAME, detached at main c65946c plus the uncommitted INTAKE2 work of rounds 1-7). Do not commit, do not reset or revert the tree, do not write to any real DB.

Round 7 passed the mid gate for B1-B5 (D:\TrueNest\TrueNestAssistant\.coord\intake2\gate\gate_r7.md). New acceptance file written by a checker: tests/acceptance/intake3/test_intake3_gaps.py. Do not edit, rename or skip it. Today 2 tests are red (G1a, G2a with two params); all must be green and the 7 green ones must stay green.

Owner rule: the broker flow must cover every case; no photo or post may be lost silently or land on the wrong home.

## Fix
G2a (blocker, wrong data). A late album photo that arrives AFTER the broker pressed a duplicate button and the held draft became a listing is added to the OLD listing. Cause: feat_intake.py _append_to_album_target (about lines 67-78): db.add_photos_to_draft returns nothing because the draft is now a listing, and the code falls to the forward_join branch that points at the original saved listing. When a held draft becomes a listing, the album entry must point at the new listing (target_kind "listing" with its id), or the draft must be resolved to its listing id. If that listing was deleted, the broker gets exactly one sentence that the photo was not saved because the post is gone; never add it to another listing.
G1a. The "Gộp" choice for a held post (paste_duplicate_links) lives only in ctx.user_data (written at feat_intake.py about 2004 and 2131, read at about 186), so a bot restart between the tap and the photo loses the link. Store it durably with the draft in the DB (db/paste_drafts.py; a new column must be added in the same idempotent way the file already migrates columns) and read it from there; keep the user_data path only if it is the same value.

## Checks to run yourself (PYTHONIOENCODING=utf-8 PYTHONUTF8=1 LISTING_AI=0), paste summary lines verbatim, each file alone
- tests/acceptance/intake3/test_intake3_gaps.py, tests/acceptance/intake2/test_intake_matrix_taps.py, tests/acceptance/intake2/test_intake_r7_extra.py: 0 failed.
- every other file in tests/acceptance/intake2/, tests/test_flows.py, tests/test_high_fixes.py, tests/test_listing_create_parity.py, tests/acceptance/fwdfix/: 0 new failures.
- every other test file that mentions paste_drafts, paste_duplicate_links or _append_to_album_target (grep): no new failures.
Do NOT run the full suite; the coordinator runs it, the sim and the matrix outside the sandbox.

Report in English: files changed, G1a and G2a, verbatim summary lines. If your usage limit runs out, stop and say so.
