Read D:\TrueNest\codex_rules.md first and follow it exactly. Work tree: D:\TrueNest\TrueNestR2 (R2a committed on top of main). Work only in this tree. Do not commit, do not run start-all, do not touch broker_bot.db, db/__init__.py or any other D:\TrueNest\ tree.

Task: REDESIGN R1 fix round 3, 4 small UI items the owner approved on 05/11 after the coordinator's 390px screenshots of the deployed app. Specs for the look: CLAUDE.md (design section), .coord/redesign/spec-r1.md, mock UI/mock-redesign-2026-11-05/ (in main tree D:\TrueNest\TrueNestAssistant\UI\mock-redesign-2026-11-05 if not here).

1. Quản lý căn list (/v2/listings, also select mode): rows of listings that HAVE photos show the grey camera placeholder instead of the thumbnail, while the detail page of the same listing shows the photo. Read the code path (api.listing_summary photo fields -> UI.listingRow thumbnail) and find out whether the list ever gets a usable thumbnail URL. If it is a real bug, fix it in the list path only. If the list path is correct and only the test harness lacks thumbnails, say so with the exact code lines and change nothing. Do not touch the matches screen thumbnails (that is R2 item 5).
2. Căn hợp với khách (/v2/clients/<id>/matches): the section header "N căn hợp · hợp nhất ..." is cut off and crowds the link "Chọn 3 căn hợp nhất". Make the header text and the link fit at 390px without overlap (shorter header text such as "N căn hợp", or the link on its own line; keep the idea of both).
3. Select mode on Quản lý căn: the "Huỷ" button in the "Đã chọn x/5" head is a solid primary button. Make it a text button (existing tn-btn--text style, no solid fill), so the bottom "Tiếp (n)" stays the one primary action.
4. Client card at the top of Căn hợp: the bold right-aligned word "Hồ sơ" looks out of place. Remove the word, keep the › chevron and the tap target to the client profile.

Rules:
- Colours only through tokens.css variables; no fetch/window.Telegram in UI files.
- FORBIDDEN: browser scripts (playwright, selenium, headless chrome), dumping or printing HTML, ad-hoc probe scripts. Check only with pytest, quiet output.
- R26: run tests/acceptance/redesign (all) and every test file under tests/ that mentions a file you changed; compare any failure with the base commit (git stash) and report only new ones as yours. One pytest process at a time.
- If an existing test asserts the old look (for example the exact header text or the "Hồ sơ" word), do not edit it: list it in the report with file:line.
- If your usage limit runs out: STOP and write how far you got.

Report (write to the -o file, max 40 lines): per item what you found and changed (file:line); test commands with exact counts; tests that block a change.
