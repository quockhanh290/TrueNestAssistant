Read D:\TrueNest\codex_rules.md first and follow it exactly. Work tree: D:\TrueNest\TrueNestR2B (detached at main 25dc18b). Work only in this tree. Do not commit, do not run start-all, do not touch broker_bot.db, db/__init__.py or any other D:\TrueNest\ tree. Do not use git stash (this tree's git index may be read-only); to compare with the base, run the same test in D:\TrueNest\TrueNestProd (read-only, at 25dc18b) with a temp BOT_DB_PATH.

Task: REDESIGN R2b round 1, 3 items (spec .coord/redesign/spec-r2b1.md is the source of truth; read all of it):
1. landlord_phone: editable field (web form + bot edit menu via editphone), "Chủ nhà" row on the detail, never filled by intake/parser/AI/AI supplements, never shown to clients on any surface (R13 list in the spec).
2. phone_is_own: pure domain function + detail flag + label.
3. 6b: bot = web for clients matching a listing (same ids, same order, same cap, ≤ 6 buttons per message, Free not refused).

Acceptance tests (written by the coordinator, they decide pass/fail; do NOT edit them): tests/acceptance/redesign/test_redesign_r2b1.py, render_form_v2.js, and test_redesign_r1.py. Set R2B_ROUND=1 for every pytest run in this round (it skips the round-2 tests). Now on 25dc18b with R2B_ROUND=1: 14 red (13 r2b1 + 1 R1 landlord row); all must be green.

Rules:
- R24: logic in domain functions (db/listing_rules.py etc.); web and bot only call them through the module object (tests spy on them). db/ must not import webapp.
- Colours only through tokens.css variables; no fetch/window.Telegram in UI files; ui form component changes are opt-in only (R25).
- FORBIDDEN: browser scripts (playwright, selenium, headless chrome), dumping or printing HTML, ad-hoc probe scripts. Check only with pytest, quiet output (-q --no-header -p no:cacheprovider, failures only).
- R26: before you hand in, run tests/acceptance/redesign (R2B_ROUND=1) and every test file under tests/ that mentions a file you changed. Count only failures that do not also happen in TrueNestProd. One pytest process at a time, timeout 300 s per file.
- If an old test asserts behaviour the spec replaces, do not edit it: list it with file:line.
- If your usage limit runs out: STOP and write how far you got.

Report (write to the -o file, max 50 lines): files changed; per item what you did; exact test counts; new-vs-preexisting failures; blocked old tests; manual merge snippet (R18) if any.
