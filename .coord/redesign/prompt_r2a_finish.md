Read D:\TrueNest\codex_rules.md first and follow it exactly. Work tree: D:\TrueNest\TrueNestR2 (detached at main c117020, with uncommitted R2a changes). Work only in this tree. Do not commit, do not run start-all, do not touch the live broker_bot.db except the one backup read below, or any other D:\TrueNest\ tree.

Context: REDESIGN R2a (spec .coord/redesign/spec-r2a.md) was implemented by another worker; see .coord/redesign/r2a_sonnet_report.md. Changed files: db/matching.py, db/send_rules.py, db/today.py, market.py, webapp/api.py, webapp/static/v2/app2.css, pages-hub.js, pages-listings.js. tests/acceptance/redesign is all green (R1 + R2a). Do NOT edit any acceptance test. Do NOT touch db/__init__.py.

Your job, 4 items:
1. Review the R2a diff (git diff) against spec-r2a.md §0-§3 (R24 spy-able module calls, R25 keep main lines, no second count formula). Fix only real deviations, keep it minimal.
2. R26 regression, scoped: run the test files under tests/ (not .coord/) that mention any of: today.py, followup_clients_for, get_today, client_matches, send_listing_options, listing_detail, get_market_insight, market.py, pages-hub, pages-listings. Run them first on your branch; for every failure, check whether it fails on c117020 too (git stash; run that file; git stash pop). Only failures that are new on your branch count. Fix those in product code; if a failure means an old test idea is superseded by spec-r2a, do not edit the test: list it in the report. One pytest process at a time, -q --no-header -p no:cacheprovider, per file or small batches, timeout 300 s each. Also report whether the 11 collection errors (FileNotFoundError: bf2, fwdfix, intake2, intake_matrix, intake3_gaps, trialfix_r6) also happen on c117020.
3. Latency gate spec §4 (thresholds already fixed there). A draft script exists at C:\Users\quock\AppData\Local\Temp\claude\22bc2b4d8afdcdbd\49dbc9f3-05c4-49e4-b606-4c958282f80c\scratchpad\lat.py (args: tree path, path of the DB copy). Make the DB copy with the sqlite3 backup API from D:\TrueNest\TrueNestAssistant\broker_bot.db into a temp folder. Measure c117020 (git stash) and your branch. Over the threshold: switch to client_match_counts (one listings load) and measure again.
4. Run tests/acceptance/redesign once at the end; must be all green.

FORBIDDEN: browser scripts (playwright, selenium, headless chrome), dumping or printing HTML, ad-hoc probe scripts other than the latency script.
If your usage limit runs out: STOP and write how far you got.

Report (write to the -o file, max 50 lines): files changed by you; per item what you found/did; exact test counts; new-vs-preexisting failures table; latency table (before p50/p95, after p50/p95, broker open-client count, listing count).
