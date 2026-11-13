First read D:\TrueNest\codex_rules.md and follow it. Then read D:\TrueNest\TrueNestAssistant\.coord\brokerfin\bf2\spec.md: it is the full task.

Tree: ________ (coordinator fills this in). Work only there. Do not commit. Do not edit any test. Do not touch D:\TrueNest\TrueNestNAME or any real DB. If your Codex quota runs out, STOP and say so.

Before handing out, the coordinator must have settled the old tests the spec lists under Task 1 and Task 4 (and the matrix expectations under Task 5 and 6). If they are not settled, those tests stay red for that reason only: name them in your report, do not change them.

Files you may edit: db/listings.py, schema.py, webapp/api.py, db/listing_rules.py, parser.py, db/paste_drafts.py, feat_intake.py, bot.py, config.py, db/brokers.py, db/gate.py, db/__init__.py, webapp/static/v2/ui2.js, webapp/static/v2/api2.js, docs/flows/flows-2026-10-18.md, docs/design/api-writes-2026-10-17.md. Nothing else.

Do tasks 1 to 7 of the spec. Do not change the frozen sale rule, the renter rule or the 40 and 120 limits. The price fix is the narrow rule of task 7 only: dropping every ** was measured and it breaks real posts. If a test seems wrong, do not work around it: write CHANGED CRITERIA with the reason and stop.

Test (must go green; run from the tree root)
python -m pytest D:\TrueNest\TrueNestAssistant\.coord\brokerfin\bf2\test_bf2.py -q -p no:cacheprovider
Expected: 66 passed (40 are red before your change). Then run every test file that names a file you changed (R26), and report any red with its reason.

In the report list each new or changed function with its layer (R24). After your last edit, paste verbatim the last summary line of the BF2 test run.
