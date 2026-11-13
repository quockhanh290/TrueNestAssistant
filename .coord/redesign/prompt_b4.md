Read D:\TrueNest\codex_rules.md first and follow it exactly. Work tree: D:\TrueNest\TrueNestB4 (branch b4row, from main f66b985). Work only in this tree. Do not commit, do not run start-all or bot.py, do not touch broker_bot.db, db/__init__.py or any other D:\TrueNest\ tree. Do not use git stash. Follow the UI rules in this tree's CLAUDE.md (colours only via tokens, no hex outside tokens.css; Be Vietnam Pro text, Space Grotesk prices/numbers).

Owner decision 07/11 after an iPhone run ("list view dày quá"): the listing row becomes design B4. Mock: UI/mock-density-2026-11-07/list-b4.html (light + dark: shots/b4-light.png, shots/b4-dark.png; README.md section B4). Read the mock HTML/CSS for spacing and sizes; the app must match it, not copy its markup.

Row = UI.listingRow (webapp/static/v2/ui2.js ~line 655-680) + CSS .tn-cr / .tn-ln / .tn-th … (webapp/static/v2/app2.css ~line 733 and the R2FIX lines ~757). Every list using it changes: Quản lý căn, its "Chọn để gửi" mode (pick column), Căn hợp với khách (pages-more.js; its right column stays the match score).
- Photo .tn-th square 92 px (as tall as the four text lines).
- Line 1: title (may ellipsize) … price (.tn-pr, Space Grotesk).
- Line 2: the three spec slots PN · WC · m² (keep the R2b-2 markup: .tn-sp, tn-sp--none + '?', never clipped) … the 'Thiếu N' warning in short form: icon + N only (.tn-lack), with aria-label="Thiếu N mục" (also title). Count stays UI.cardMissing.
- Line 3: address (may ellipsize) … status (.tn-st, dot + label, never clipped).
- Line 4 (new): the listing's amenities from the list API (`amenities` labels / `amenity_codes`, already in /api/listings and /api/send/listings), each item = UI.amenityIcon icon + label in an element with attribute data-amenity; as many whole items as fit on one line, then an element with data-amenity-more whose text is '+N' (N = the rest); never cut inside a label, no '…'. Measure widths at render (one shared function in ui2.js, re-run on resize); no layout loop. No amenities -> the muted text 'Chưa có tiện ích' (no data-amenity elements).
- Row height 120 px at 390 px wide.
Keep: no buttons in the row, the select pick column, the photo fallback, data-id and every attribute existing tests read.

Acceptance (written by the coordinator, do NOT edit): tests/acceptance/redesign/test_redesign_b4.py — 3 red now, 1 guard green; all 4 green. tests/acceptance/redesign/test_redesign_r2fix.py (8) and the rest of tests/acceptance/redesign stay green. These are Playwright tests; Chromium started in your sandbox last round — if it cannot start, say so plainly and do NOT count them as passing.
If an older test asserts the old 3-line row, the 64 px photo or 'Thiếu N' as visible text in the row, do not edit it: list it with file:line and the line it asserts.
Checks (only pytest, quiet: -q --no-header -p no:cacheprovider, temp BOT_DB_PATH, one process at a time, timeout 300 s per file): tests/acceptance/redesign, then every file under tests/ that mentions listingRow, tn-cr, tn-lack, tn-th, tn-sp or amenityIcon. Count only failures that do not also happen in D:\TrueNest\TrueNestAssistant (read-only, same file).
Self-check: grep changed files for #[0-9a-fA-F]{3,6} (none outside tokens.css), window.Telegram, location.search, fetch( (none new). No !important.
FORBIDDEN: browser scripts you write yourself, dumping or printing HTML, ad-hoc probe scripts.
If your usage limit runs out: STOP and write how far you got.

Report (write to the -o file, max 30 lines): files changed + one line each, how line 4 fits items, exact test counts, new-vs-preexisting failures, old tests blocked.
