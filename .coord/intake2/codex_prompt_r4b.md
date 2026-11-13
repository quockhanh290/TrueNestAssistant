You work in D:\TrueNest\TrueNestNAME, the same tree with your INTAKE2 work, not committed. Do not commit. Rules in D:\TrueNest\codex_rules.md apply. This is round 4, the last one the owner allows, so fix causes, not symptoms.

Read in full first: D:\TrueNest\TrueNestAssistant\.coord\intake2\matrix\spec_r4.md (14 groups, written in Vietnamese, it is the specification and holds the design of one shared routing function, the traps and the run commands), then D:\TrueNest\TrueNestAssistant\.coord\intake2\matrix\g12_r4.md, and D:\TrueNest\TrueNestAssistant\.coord\intake2\matrix\do_r4.txt (each red cell with its failure). matrix.md holds the expected result of every cell, read it by section.

The table of states and messages: D:\TrueNest\TrueNestAssistant\.coord\intake2\tests\test_intake_matrix.py, 1153 cells, 984 green, 165 red, 4 skipped. Your target is 1149 green, 0 red, 4 skipped. Use the commands in spec_r4.md to run it from this tree.

Fix the routing in one shared function, not branch by branch. A patch per cell will fail the gate: tests/acceptance/intake2/test_intake2_r3.py::TestE7_OneRule forbids rule copies in feat_intake.py.

These must stay or turn green at the same time: tests/acceptance/intake2/test_intake2.py (60), tests/acceptance/intake2/test_intake2_r3.py (56), tests/acceptance/fwdfix, test_pnp_r4.py, tests/acceptance/pronoun/test_pron_spam.py from the tree root (two tests are red for the right reason until group 5 is done), tests/acceptance/paste_no_photo, tests/acceptance/dupweb, and every test file that names a file you changed (R26).

Do not edit any test. Do not edit the table. If a cell looks impossible or two tests truly demand opposite things, leave it red and report the two names; do not work around it, do not widen a rule. The v8 sale rule is frozen. Do not touch db/matching.py, db/renter*.py, feat_renter*.py, webapp/static/v2/forms.js, and do not stage db/__init__.py line endings. New time.time() deadlines need the # ui-timer marker.

Run with PYTHONIOENCODING=utf-8 PYTHONUTF8=1, LISTING_AI=0 and a temp BOT_DB_PATH inside _e2e_run, plus python scripts/dev/sep_check.py. A test with a red subtest still prints PASSED, so count SUBFAILED. Do not run sim or pregate, the sandbox blocks them.
If your usage limit is reached, stop and say so.
Submit in English: what changed per group, cells green/red/skipped, counts of each run including SUBFAILED, anything left red with the reason.

This tree already holds your partial round 4 work, stopped by a usage limit. Read git diff first, continue from it, do not redo it. Your last edit was in the helper that keeps a buffer on /menu.
