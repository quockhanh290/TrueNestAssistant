DUPUPDATE launch note (5/11 21:45 Calgary). Read this first, then .coord/dupupdate/codex_prompt.md (in D:\TrueNest\TrueNestAssistant).

OVERRIDES the reset instruction in codex_prompt.md: do NOT git fetch, do NOT reset, do NOT stash in D:\TrueNest\TrueNestDUP.
The coordinator already prepared that tree: detached at main c117020 PLUS the uncommitted LATEPHOTO-2 + AREAACCENT changes
(locations.py, db/paste_drafts.py, db/__init__.py, feat_intake.py, tests/test_area_accent_shape.py and test edits under
tests/acceptance/latephoto, paste_no_photo, trialfix). Those changes will be committed to main as they are; build DUPUPDATE
on top of them and do not revert or reformat them (R25). Keep the untracked tests/acceptance/dupupdate/ folder.

Known reds you must ignore: tests/acceptance/fwdfix/test_fwdfix_r5.py N2 (line ~225, red on main), and
tests/acceptance/multicity1 two golden tests (AREAACCENT intended change, golden update in progress elsewhere).
Do NOT git commit. Report in Vietnamese, at most 40 lines.
