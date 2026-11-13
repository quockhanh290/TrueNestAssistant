Read D:\TrueNest\codex_rules.md first and follow it exactly. Work tree: D:\TrueNest\TrueNestR2 (detached at main c117020). Work only in this tree. Do not commit, do not run start-all, do not touch broker_bot.db (except the one backup read in spec §4) or any other D:\TrueNest\ tree.

Task: REDESIGN R2a, 3 items only:
1. match_count per client (db/matching.py, spec §1)
2. open_clients + open_clients_total on /api/today and the hub group (db/today.py, pages-hub.js, spec §2)
3. market block in the listing detail (market.py, api.listing_detail, pages-listings.js, spec §3)

- Spec (source of truth): .coord/redesign/spec-r2a.md. Read all of it, including §0 (file rules), §4 (latency gate), §5 (out of scope) and Decisions.
- Acceptance tests: tests/acceptance/redesign/test_redesign_r2a.py + render_v2.js. Written by the coordinator; they decide pass/fail. Do NOT edit them. Now 12 red + 2 green on c117020; all 14 must be green.

Rules:
- Do NOT touch db/__init__.py (another session edits it). api.py reaches the new domain functions through the module object (spec §0).
- Colours only through tokens.css variables; no fetch/window.Telegram in UI files. The R1 tests must stay green.
- FORBIDDEN: browser scripts (playwright, selenium, headless chrome), scripts that dump or print HTML, ad-hoc probe scripts. Check your work only with pytest on the acceptance suites, quiet output (-q --no-header, failures only). The one allowed script is the latency measurement in spec §4.
- R26: before you hand in, run tests/acceptance/redesign (all files) and every test file that mentions a file you changed (grep tests/ for the file names). Put exact pass/fail counts in the report. One pytest process at a time.
- If your usage limit runs out: STOP and write in the report how far you got.

Report (write to the -o file, max 50 lines): files changed; test commands with exact counts; latency table from spec §4; anything you could not do and why; any manual merge snippet (R18).
