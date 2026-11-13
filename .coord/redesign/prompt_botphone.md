Read D:\TrueNest\codex_rules.md first and follow it exactly. Work tree: D:\TrueNest\TrueNestBP (branch botphone, from main 022028b). Work only in this tree. Do not commit, do not run start-all or bot.py, do not touch broker_bot.db, db/__init__.py or any other D:\TrueNest\ tree. Do not use git stash.

Owner decision 06/11 (replaces spec .coord/redesign/spec-r2b1.md section 1.4): the landlord phone (landlord_phone) is edited ONLY in the mini app. The bot must not offer it.
1. Bot edit menu (feat_listings.py ~line 970): the "📱 Liên hệ" button goes straight to `editfield:<lid>:primary_phone:<page>:<filt>` again (1 tap, like before R2b-1, commit f0ec688 added the editphone sub-menu). Remove the editphone sub-menu handler (feat_listings.py ~1366) and its route in bot.py (~1692).
2. An `editphone:` button left in an old chat message must not crash: route it to the same primary_phone edit (or a short "menu đã cũ" answer). It must never open a landlord prompt.
3. Remove landlord_phone from the bot's own edit paths (feat_listings.py ~985, ~1028, ~1117, ~1238) ONLY where it exists just for the bot prompt. Keep the domain rule (db/listing_rules / db/validate) and everything the web uses unchanged; the web form still edits landlord_phone, and the stored value rule stays one shared function.
4. Keep R24: no new logic in bot.py; keep the edit menu ≤ 6 buttons.

Acceptance (written by the coordinator, do NOT edit): tests/acceptance/redesign/test_redesign_r2b1.py::test_bot_edit_menu_has_no_landlord_phone_and_keeps_one_tap_contact is red now and must turn green; the rest of tests/acceptance/redesign must stay green.
Checks (only pytest, quiet: -q --no-header -p no:cacheprovider, temp BOT_DB_PATH, one process at a time, timeout 300 s per file): tests/acceptance/redesign, and every file under tests/ that mentions editphone, landlord_phone, or the feat_listings edit functions you changed. If an old test asserts the removed bot sub-menu, do not edit it: list it with file:line. Count only failures that do not also happen in D:\TrueNest\TrueNestAssistant (read-only). If a whole file errors at setup (e.g. browser cannot start) say so plainly; do not count that as passing or as pre-existing without running the same file in the base tree.
FORBIDDEN: browser scripts you write yourself, dumping or printing HTML, ad-hoc probe scripts.
If your usage limit runs out: STOP and write how far you got.

Report (write to the -o file, max 30 lines): files changed + one line each, exact test counts, new-vs-preexisting failures, old tests blocked.
