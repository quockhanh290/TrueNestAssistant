# UIPOLISH7 round 1 - mini app polish, 8 items from the UI review of 30/10 (items 10, 12, 15+29, 18, 19, 20, 22 and N1). Base main 21604db (re-measured 1/11 on D:\TrueNest\TrueNestBF: main changed no file of this task since e4f6515, so all 8 items are still open and every line number below is still right).

Measurements: .coord/uipolish7/probe.json and probe2.json (made by probe.py, probe2.py in the same folder, on a clean tree at e4f6515). Older notes: .coord/uipolish6/measure.md (its line numbers were measured at dcc232c and are re-measured below).
Rules: D:\TrueNest\codex_rules.md. The acceptance test is read-only for you (R21): .coord/uipolish7/tests/test_uipolish7.py, copied by the coordinator to tests/acceptance/uipolish7/.
Mock images (owner approves the look before you start; if one is still marked PENDING in the brief you got, wait): .coord/uipolish7/mock/.

Files you may edit (nothing else): webapp/static/v2/pages-more.js, pages-listings.js, pages-lists.js, pages-tools.js, ui2.js, app2.css, and the old tests listed in old-tests.md.
INTAKE2 is editing feat_intake.py, bot.py, db/paste_drafts.py, utils.py, feat_listings.py, feat_payment.py, parser.py: this task touches NONE of them and must not. Owner decisions 1/11: the donut uses option A (ring radius 38, stroke 10, label stays "đang bật"); the three mocks are approved, nothing is PENDING.
Do NOT touch: forms.js, pages-forms.js, index.html, router.js, api2.js, platform.js (the client session edits three of these), share.py and the /s/ pages, the renter screens, feat_intake.py, parser.py, db/paste_drafts.py, db/core.py. Colours only through tokens (no hex, no new colour). Server-side labels stay as they are (see item 6).

## 1. Post language bar wraps (owner chose 31/10: two rows, no sideways scroll)
Measured: on /listings/:id/post the bar (class tn-chips, attribute data-langs, pages-more.js about line 307) has scrollWidth 664 in a 390 box; five chips, the 3rd is cut at x=406 and the 4th and 5th are outside the screen. Each chip is 34 px high; widths 139, 121, 114, 101, 125 with an 8 px gap; with a 16 px gutter they fit in exactly two rows.
Change: this bar only wraps onto a second row. No part leaves the 390 px screen and nothing scrolls sideways. Other tn-chips bars on other screens keep scrolling (do not change the shared rule for them: use a modifier class on this bar). Keep the current chip look, the selected state, the small text "chưa có" and the tap behaviour.

## 2. "Không xác định" becomes "+ Chưa có" and opens its field (owner chose 31/10); margins 14 px
Measured on the broker detail page (pages-listings.js lines 423 and 472): the words "Không xác định" appear in 9 places: the empty rows of Thông tin thêm (price_vnd, min_lease_months, pet_policy, deposit_months, electricity_price, water_price, management_fee; on an apartment also unit_number, balcony_direction, view) and the empty description card. Today a tap on such a row opens a small tip (data-tip); management_fee is not even a button.
Which field each tap can open (measured by opening /listings/ID/edit?field=NAME on an apartment): all 9 open a form row with the same name, so nothing is missing: price_vnd, min_lease_months, deposit_months, electricity_price, water_price, management_fee, unit_number, balcony_direction, view, description, pet_policy. The text boxes (price, lease, deposit, electricity, water, management fee, description) also get the cursor; the chip and select fields (pet_policy, view, balcony_direction) are scrolled into view without a cursor, because forms.js focuses only inputs. That is existing behaviour of forms.js; do not change forms.js and do not invent fields.
Change, broker mode only:
- The words become "+ Chưa có" (plus sign first), in the accent colour of the palette (token), still a button.
- A tap navigates to /listings/ID/edit?field=NAME (the route that pages-listings.js line 448 already uses). The old tip popup is not used for these rows any more. management_fee becomes a button like the others. The description card is a button too and opens field description.
- The spec tiles (grid Thông số) keep "Chưa rõ" and their tips: not part of this item.
- Client or public mode of the same renderer (no editing): do not show a plus or a link; show a plain muted "Chưa có".
- The text "Thêm tên đường để có vị trí gần đúng." (class tn-map-hint) and the text of the Mô tả card are 14 px from the left edge of their box, the same as the row text (hint: measured from the left edge of the tn-rows block above it; description: from the card edge). Today both are 0 px (hint 16 against a 16 px edge, description padding 0). Keep font size 14 px. Padding top and bottom of the description card about 12 px so it does not look glued.

## 3. /send/clients without ids (item 10)
Measured: pages-more.js lines 108 and 121 call App.go('/listings') while the page is being built, so the router pushes the list and then pushes an empty page on top (URL ends on /listings but the screen shows only the title). Real users arrive here only by an old link or a typed address.
Change: without ids the page stays on /send/clients and shows an empty state with the words "Chưa chọn căn nào" and one button back to the list (a link with data-go="/listings"). No App.go during the build. Same for /send/review without ids or client (line 121): same state with the same words, no redirect while building. With ids nothing changes.

## 4. Duplicate share cards (item 18)
Measured: /shares shows two cards with the same title "Căn cho Khách Thử 02"; the second line is "cho Khách Thử 02 · tạo 31/10" on both, so it repeats the name that is already in the title and does not tell them apart (pages-lists.js line 545).
Change: when two or more cards on the page have the same title, their second line is "tạo dd/mm hh:mm · N căn" (Vietnam time, same date helper family as ui2.js; N is listing_count). A card with a unique title keeps today's line. The client name is not repeated when the title already contains it.

## 5. Template page text (item 19)
Measured: on /tools/templates the empty block says "chị chưa có mẫu riêng. Mẫu riêng giúp gửi nhanh câu chị hay dùng." with a lower-case first letter (pages-tools.js line 261 uses UI.address() directly). The other lines already start with a capital letter.
Change: every sentence on this page starts with a capital letter. Build the text with the existing addressText mechanism (the __ADDRESS__ marker, which already capitalises at the start of a sentence) instead of joining UI.address() by hand. Messages that go to clients stay as they are (em, anh/chị).
DRAFT WORDS for owner to read (implement as written unless the brief you got says otherwise):
- Context line with nothing chosen: "Chưa chọn khách" / "Chỗ cần điền sẽ để [ ]. Bấm để chọn khách hoặc căn." (was "Chỗ trống sẽ để [ ]...").
- Copied-with-blanks toast: "Đã sao chép. Còn N chỗ cần điền." (was "chỗ trống chưa điền").
- On each template card the red "Còn N chỗ trống" label becomes "Còn N chỗ cần điền" and is not red: use the existing neutral state key, not the urgent one.
Reason: "chỗ trống" also means a free place; the red label looks like an error but only counts blanks. Not covered by the acceptance test except the capital letters; if the owner does not approve, keep the old words and do only the capital letter.

## 6. Donut label and two notification names (item 20)
Measured with real geometry on /profile/notifications at 7/7 (donut in ui2.js, viewBox 88, radius 34, stroke 12): the ring hole has radius 28. The words "đang bật" (11 px, box 49.6 x 14, y 49 to 63) have their lower corners 31.2 from the centre, so the text box overlaps the ring by 3 px. The number "7/7" is inside.
Change (owner chose A on 1/11): ring radius 38, stroke 10 (hole radius 33), label stays "đang bật". Do not do B. Either way every text box in the donut stays at least 1 viewBox unit inside the hole. The donut is shared (Dashboard and others): the change must keep every other donut correct; the legend must still add up to the centre (uipolish5 test).
Names: the notification names "Lead phù hợp" and "Lượt dùng thử" come from the server (db/core.py NOTIFY_PREF_LABELS) and are also used by the bot, so do not change the server. In the mini app only, show other words by key: notify_match shows "Khách khớp căn đang có", notify_trial shows "Sắp hết lượt thử miễn phí" (DRAFT WORDS for owner). Keep the small description lines as they are. The empty /xbroker page says "nếu bật thông báo Lead phù hợp" (pages-lists.js line 636): use the new name there. The error text trial_exhausted in ui2.js ("Lượt dùng thử đã hết...") stays: it is a sentence, not a name, and test_err1_clean_sites pins it. Open point for the owner, not for you: the bot menu still shows the old names until db/core.py changes in a later round.

## 7. Avatar letter (item 22)
Measured: TrueNestUI.avatar("Khách Thử 02") returns "0" (it takes the first character of the last word). Same for "Anh 2" and "Nguyễn Văn 3".
Change: words made only of digits are skipped when picking the letter, so "Khách Thử 02" gives T. If every word is digits, any single character is fine (do not crash). "Thu Hà" stays H, "Lan" L, "Phòng 101 B" B, "2BR" stays 2 (not digits only). The colour still comes from the whole name.

## 8. First stat tile is 12 px taller than the other two (N1)
Cause found (measured, not guessed): the tiles are not different. On /dashboard the tops are 164, 176, 176 and the heights 148, 136, 136; on /shares 56, 68, 68 and 164, 152, 152; bottoms equal. The page spacing rule at app2.css lines 357 to 363 puts margin-top 12 px (!important) between neighbouring cards inside a page block; its exception list excludes cards inside a card or a list, but not cards inside tn-tiles. So tiles 2 and 3 get a 12 px top margin, and the grid stretches the first tile to fill the row. It is the first tile on every screen that uses tn-tiles, not only "Lịch xem".
Change: tiles inside tn-tiles get no extra top margin (for example exclude tn-tiles children in that rule, or set margin-top 0 !important for tn-tiles > tn-card with higher specificity). The three tiles start at the same top and have the same height; the spacing between the tile row and the next block stays at least 8 px.

## Acceptance
.coord/uipolish7/tests/test_uipolish7.py (25 tests with their parameters; see counts in the brief). All red must pass, guards stay green. Layout tests run in light and dark.
Old tests: .coord/uipolish7/old-tests.md. Run R26 on those files before you submit, and R3 per file.

## Re-measure 1/11 (main 21604db)
Main changed only pages-offers.js, pages-request.js, offers.css, api2.js, forms.js, pages-forms.js, index.html, platform.js, router.js under webapp/static. None is in the edit list. New renter files are not to be touched. Acceptance: 25 test cases in test_uipolish7.py (on main 21604db: 18 red, 7 green guards); run with TN_ROOT set to the tree under test. Tests need Playwright (the coordinator runs them if the Codex sandbox blocks Node). Old test line numbers in old-tests.md may have moved (tests/test_err1_clean_sites.py grew by 31 lines): find by text, not by line.
