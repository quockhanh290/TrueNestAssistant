Read D:\TrueNest\codex_rules.md first and follow it exactly. Work tree: D:\TrueNest\TrueNestRD (detached at main e057afb). Work only in this tree. Do not commit, do not run start-all, do not touch broker_bot.db or any other D:\TrueNest\ tree.

Task: REDESIGN R1. This round changes only the broker mini-app UI and adds no new API fields. The owner approved the redesign on 5/11.
- Spec (source of truth): .coord/redesign/spec-r1.md. Read all of it, including §10 (old tests to fix or remove) and §12 (owner decisions).
- Approved mock: UI/mock-redesign-2026-11-05/ (README.md, build.py, mock.css, shots/board-light.png).
- Acceptance tests: tests/acceptance/redesign/. These were written by the coordinator and decide pass/fail. Do NOT edit them. They are 28 red + 4 guards green on e057afb; all 32 must be green when you finish.

Rules:
- Files you may change: those listed in spec §1, plus the old tests listed in spec §10.
  - Fix an old test only where its idea still holds under the redesign.
  - Remove an old test only where spec §10 says REMOVE. For each removal, add one line to your report giving the reason from §10.
  - Do not weaken any other test.
- Do not edit CLAUDE.md. The coordinator applies spec §11.
- Colours only through tokens.css variables (no hex). window.Telegram/location only in platform.js; fetch only in api*.js. No new bottom bars except the ones the spec allows.
- Keep the existing behaviour the spec says to keep: the send flow (/send/clients, /send/review), UI.callPhone, /viewings/new, and the 4 states (loading, empty, network error, 401).
- R26: before you hand in, run every test file that mentions a file you changed (grep tests/ for the file names and the old class names). Also run the full tests/acceptance/redesign. Put the exact pass/fail counts in the report.
- Run pytest in one process only. Never run two test runs at once.

Report (write to the -o file, English or Vietnamese, max 60 lines):
- Files changed.
- Old tests fixed and removed, with a reason for each.
- Test commands and their exact counts.
- Anything in the spec you could not do, and why.
