Read D:\TrueNest\codex_rules.md first and follow it exactly. Work tree: D:\TrueNest\TrueNestDA (branch deadacts, from main bdd9c96). Work only in this tree. Do not commit, do not run start-all or bot.py, do not touch broker_bot.db, db/__init__.py or any other D:\TrueNest\ tree. Do not use git stash.

Task (one item, dead-code removal, no behaviour change):
Commit 569fa92 removed the old listing card UI.listingCard, which REDESIGN R1 replaced with UI.listingRow. Its click handler in webapp/static/v2/pages-listings.js (around lines 336-345, `[data-act]` with act === 'share' / 'book') still exists, but nothing in the web UI draws a `data-act="share"` or `data-act="book"` button any more.
1. Prove it with grep over webapp/static (js, css, html) and tests/: list every place that produces data-act="share"/"book" or calls this handler. If any live producer exists, STOP and report; do not delete.
2. If none: delete the dead branches and anything that becomes unused only because of that (e.g. a helper only those branches call, such as bookSheet or a share helper). Before deleting each helper, grep to prove it has no other caller; keep it if it does. Keep the `data-act="quality"` and `data-act="status"` paths (lines ~596, ~611) and every data-call path.
3. If an old test asserts the removed code, do not edit it: list it with file:line.

Checks (only pytest, quiet: -q --no-header -p no:cacheprovider, temp BOT_DB_PATH, one process at a time, timeout 300 s per file): tests/acceptance/redesign, tests/acceptance/err1_clean, and every file under tests/ that mentions pages-listings.js, bookSheet or the helpers you removed. Count only failures that do not also happen in D:\TrueNest\TrueNestAssistant (read-only). Also run `node --check` on every JS file you changed.
FORBIDDEN: browser scripts (playwright, selenium, headless chrome), dumping or printing HTML, ad-hoc probe scripts.
If your usage limit runs out: STOP and write how far you got.

Report (write to the -o file, max 30 lines): grep evidence, what you removed (file + lines), exact test counts, new-vs-preexisting failures.
