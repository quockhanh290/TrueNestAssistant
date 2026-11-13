Read D:\TrueNest\codex_rules.md first and follow it exactly. Work tree: D:\TrueNest\TrueNestR2B (branch redesign-r2b2 at main f0ec688, R2b-1 merged). Work only in this tree. Do not commit, do not run start-all, do not touch broker_bot.db, db/__init__.py or any other D:\TrueNest\ tree. Do not use git stash; to compare with the base run the same test in D:\TrueNest\TrueNestProd (read-only, at f0ec688) with a temp BOT_DB_PATH.

Task: REDESIGN R2b round 2. Spec .coord/redesign/spec-r2b2.md is the source of truth; read all of it. Five items:
1. 5a: status_group_counts (db/listing_rules.py, reuse listing_status_counts) and the chip numbers on Quản lý căn.
2. 4b: listing row always shows 3 spec parts (bed, WC, area); a missing one keeps its icon, gets tn-sp--none (muted via var(--c-muted)) and "?".
3. 5b: listing_summary_fields(row) in db/listing_rules.py shared by api.listing_summary and db/send_rules._send_listing_item (db/ must not import webapp); the Căn hợp rows and the bot picker get the same specs, status and thumbnail; ≤ 6 buttons per bot message.
4. 5c: listing activity line "Đã gửi N lần · N lượt xem trang · N lịch hẹn" from one domain function.
5. Bot list of open clients with match counts (db.today.open_clients_for + db.matching.client_match_count), 3 clients a page, entry from the Quản lý khách menu.
Plus the latency gate in the spec (thresholds fixed there; build the data in a temp DB, never the live DB).

Acceptance tests (coordinator's; do NOT edit): tests/acceptance/redesign/ (all files, including test_redesign_r2b2.py and test_redesign_r1.py). Run WITHOUT R2B_ROUND (do not set it). Now on f0ec688: r2b2 red + 1 R1 chip test red; all of tests/acceptance/redesign must be green at the end.

Rules:
- R24: logic in domain functions; web and bot call them through the module object (tests spy on them).
- Colours only through tokens.css variables; no fetch/window.Telegram in UI files.
- FORBIDDEN: browser scripts (playwright, selenium, headless chrome), dumping or printing HTML, ad-hoc probe scripts (only the latency script is allowed). Check only with pytest, quiet output.
- R26: run tests/acceptance/redesign and every test file under tests/ that mentions a file you changed; count only failures that do not also happen in TrueNestProd. One pytest process at a time, timeout 300 s per file.
- If an old test asserts behaviour the spec replaces, do not edit it: list it with file:line.
- If your usage limit runs out: STOP and write how far you got.

Report (to the -o file, max 50 lines): files changed; per item what you did; exact test counts; new-vs-preexisting failures; blocked old tests; latency table.
