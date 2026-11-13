MULTICITY1, round 1. Work in D:\TrueNest\TrueNestCity, on the base commit given to you there. Do not touch any other tree.

First read D:\TrueNest\codex_rules.md, then the brief and its notes in the tree: .coord/multicity/_task_multicity1.md and .coord/multicity/old-tests.md. The brief lists the only files you may change.

Rules for this run:
- Do not commit. Leave your work uncommitted in the tree.
- Do not edit any test. tests/acceptance/multicity1/ is ACCEPTANCE (R21). If you believe a test is wrong, stop and say so with file:line and the reason.
- Do not rebuild golden_multicity1.json, old_schema_dcc232c.sql or frozen_db_2026-11-01.sql.
- Do not write to the real DB (D:\TrueNest\TrueNestAssistant\broker_bot.db) or to D:\RentInDanang. Set BOT_DB_PATH to a new temp file for every run.
- If your usage limit runs out, stop and say so. Do not switch tools or hand the work to anyone.
- Report in Vietnamese, in the form R3, R4, R19, R20, R26 ask for.

Before you report, in this order: run the acceptance file, the R26 list, the full suite, sim 114, and the mutations on a throwaway copy, as the Gate section says.

After your last edit, run the acceptance file once more and paste its final pytest summary line verbatim, as the last line of your report. A summary from before your last edit does not count.

Note: the tree is now at main, which already fixed the tie in find_street_in_text (longest first, text order breaks ties). Any line of the task or a test comment that describes that old bug is out of date; do not re-fix it, and keep the behaviour of main in locations.py.

Note: two earlier runs of this task stopped at a usage limit. The tree already holds the code and the last run was in the R26 per-file checks. Read git diff first, keep what is right, finish what is missing, then run the required checks and report. Do not reset or revert the tree. If your usage limit runs out, stop and say so.
