First read D:\TrueNest\codex_rules.md and follow it. Then read D:\TrueNest\TrueNestAssistant\.coord\brokerfin\bf2\spec.md: it is the full task.

Tree: D:TrueNestTrueNestBF2 (detached at main cec17f3, which already holds INTAKE2, MULTICITY1, MONEY2, CB3). Work only there. Do not commit. Do not edit any test. Do not touch D:\TrueNest\TrueNestNAME or any real DB. If your Codex quota runs out, STOP and say so.

Before handing out, the coordinator must have settled the old tests the spec lists under Task 1 and Task 4 (and the matrix expectations under Task 5 and 6). If they are not settled, those tests stay red for that reason only: name them in your report, do not change them.

Files you may edit: db/listings.py, schema.py, webapp/api.py, db/listing_rules.py, parser.py, db/paste_drafts.py, feat_intake.py, bot.py, config.py, db/brokers.py, db/gate.py, db/__init__.py, webapp/static/v2/ui2.js, webapp/static/v2/api2.js, docs/flows/flows-2026-10-18.md, docs/design/api-writes-2026-10-17.md. Nothing else.

Do tasks 1 to 7 of the spec. Do not change the frozen sale rule, the renter rule or the 40 and 120 limits. The price fix is the narrow rule of task 7 only: dropping every ** was measured and it breaks real posts. If a test seems wrong, do not work around it: write CHANGED CRITERIA with the reason and stop.

Test (must go green; run from the tree root)
python -m pytest D:\TrueNest\TrueNestAssistant\.coord\brokerfin\bf2\test_bf2.py -q -p no:cacheprovider
Expected: 66 passed (40 are red before your change). Then run every test file that names a file you changed (R26), and report any red with its reason.

In the report list each new or changed function with its layer (R24). After your last edit, paste verbatim the last summary line of the BF2 test run.

Coordinator notes (2/11):
- The old tests of Task 1, Task 4 and the 12 matrix cells of Task 5/6 are settled in this tree (uncommitted edits in tests/test_bottom_bar.py, tests/test_share_page_full_info.py, tests/test_sales_flow_fixes.py, tests/test_gate.py, tests/test_money_premium.py, tests/acceptance/planrules/test_planrules.py, tests/acceptance/intake2/test_intake_matrix.py). Do not edit them. The 12 changed matrix cells are red now and must go green: run `python -m pytest tests/acceptance/intake2/test_intake_matrix.py -q -p no:cacheprovider` (expected after your change: 1149 passed, 4 skipped).
- tests/test_share_page_full_info.py also plants private_note past the DB layer; private_note keeps its own branch in update_listing_field as the spec says.
- city is a column (tg_listings.city), not a parsed key; it needs no entry in the allowed set.
- Line numbers moved on this main: feat_intake.py:877 is now ~937-939; feat_intake.py:1565/1585 are now ~1643-1665; config.py enterprise is line 20; db/__init__.py ENTERPRISE_LISTING_THRESHOLD 44/374, requires_enterprise_tier 67/397. Others in the spec still match. Find by content when in doubt.
