# REDESIGN R1 spec (round 0, Claude Opus, 05/11/2026)

Base: main dcbcf3a. Codex starts only after the other lane that edits webapp/static/v2/app2.css and webapp/static/v2/forms.js is merged; rebase on that main first and keep every line of it (R25).
Source of truth: UI/mock-redesign-2026-11-05 (README.md decisions 1-7, rule breaks P1-P5 approved by the owner 05/11), its build.py (HTML) and mock.css (sizes). Shots: shots/board-light.png, shots/vs-*.png.
Acceptance: tests/acceptance/redesign/test_redesign_r1.py (23 tests, red on main) and test_redesign_r1_guards.py (4 guards, green on purpose). Codex must not edit them (R21).
Scope: front-end only. NO new API field, NO change in webapp/api.py, db/, bot code. Where the mock shows a number the API does not have, R1 hides that element. Never print a sample number.

## 0. Layers (R24)
All changes are in webapp/static/v2 (front-end, DOM). No rule, formula or query moves into JS. UI.listingStatus mapping (ui2.js:625) is kept as on main.
Owner decision 05/11 (Q3), from the plan rules of 30/10: Free brokers see matching clients on bot and web; Premium features stay locked only until the broker taps "Dùng thử 14 ngày". The server is right (db/gate.py FEATURE_TIER auto_match = free). The front-end tier lock is the bug: R1 REMOVES the check if (tier !== 'free') at pages-listings.js:635, so Free calls GET /api/listing/<id>/clients and sees the same row as Premium. The mock UI/mock-redesign-2026-11-05/detail-free.html now equals the Premium detail. R2 adds a bot = web parity test for this (bot lclients screen vs web row, Free broker).

## 1. Files R1 changes (git log -3 on main dcbcf3a)
| File | Change | Last 3 commits |
|---|---|---|
| webapp/static/v2/ui2.js | add listingRow, rowSkeleton; keep listingCard exported unchanged (no caller left after R1 except tests; remove only in the cleanup lane) | d117cb5 2026-11-02 BF2 DB layer refuses unknown fields; 2e3645a 2026-11-01 Eight mini app items from UI review 30/10; dcc232c 2026-10-31 review step and apartment list look finished |
| webapp/static/v2/pages-listings.js | list page (segment, rows, select ring), detail page | 2e3645a 2026-11-01 Eight mini app items; 5f6a028 2026-10-30 apartment list reaches first card sooner; 0026b8b 2026-10-30 Two plans Free and Premium |
| webapp/static/v2/pages-hub.js | hub: no greeting card, Khách cần căn group, nav values | dcc232c 2026-10-31 review step; 0026b8b 2026-10-30 Two plans; 9f9cecd 2026-10-26 Small broker fixes from E2E 25/10 |
| webapp/static/v2/pages-more.js | /clients/:id/matches only (pickCard stays for /xbroker/:id) | cad8614 2026-11-03 LEADPRIO; 2e3645a 2026-11-01 Eight mini app items; dcc232c 2026-10-31 review step |
| webapp/static/v2/app2.css | new tn-cr, tn-ln*, tn-th, tn-pr, tn-st, tn-lack, tn-score, tn-sent, tn-sel, tn-seg, tn-tb, tn-bd, tn-late, tn-facts, tn-fact, tn-call, tn-dh family, tn-sec--gap rules | 0a487fb 2026-11-02 CB3FIX viewing screens; 3dfbf14 2026-11-02 MONEY2 tr/k buttons; 2e3645a 2026-11-01 Eight mini app items |
| webapp/static/v2/router.js | no change expected (bottom bar already renders secondary then main, router.js:103-118) | e6a27bd 2026-11-04 S9FIX; 0e20c18 2026-11-04 S9; 09d2d9d 2026-11-03 CONTACTLOG |
| webapp/static/v2/tokens.css | no change: every variable mock.css uses already exists (checked: c-surface-thumb, c-thumb-fg, st-attn-fg, c-good, c-scrim, c-chip-bg, c-accent-soft, chip-h, c-chevron, c-field, safe-bottom) | 0a487fb 2026-11-02 CB3FIX; bb199e7 2026-10-18 Home hub cut to one screen; 10aa22e 2026-10-18 fixed BotFather palette |
| docs/design/ (page map) | update tap counts (section 7) | n/a |

Class rule: mock classes are short (.cr, .r, .btn, .seg, .chip, .sel). In the app every new class gets the tn- prefix (.tn-cr, .tn-ln1 ...) because .btn, .seg (filter sheet) and .chip already exist. Sizes and tokens copy mock.css one to one. No hex, no rgb, colours only through var(--...).

## 2. Shared row: UI.listingRow(l, opts) in ui2.js (mock build.py lrow)
Returns, when opts.pick is undefined:
a.tn-cr[data-id=<id>][data-title=<title>] href=/v2/listings/<id> data-go=/listings/<id>, containing
- thumb: img.tn-th (first l.photos[].thumbnail or web_url, onerror falls back like listingPhoto) or span.tn-th.tn-th--none with the camera icon. No quality badge, no photo count, no status badge on the photo.
- span.tn-cr__b with three lines, each line = left span + right element:
  - span.tn-ln.tn-ln1: title (UI.listingTitle, or opts.title) | span.tn-pr price (UI.fmtPrice(l.price_vnd)); no price: span.tn-pr.is-none "Chưa có giá".
  - span.tn-ln.tn-ln2: specs (span.tn-sp with icon bed + bedroom_label, bath + "<n>WC", area + "<n> m²"; each part only when the field has a value) | span.tn-st with modifier by UI.listingStatus(l).key: open -> tn-st, soon/urgent -> tn-st tn-st--soon, rented -> tn-st tn-st--rented. Text: l.availability.label when the key is open and the label exists, else UI.listingStatus(l).label.
  - span.tn-ln.tn-ln3: [street, UI.areaLabel(l)] joined ", " or "Chưa có địa chỉ" | span.tn-lack (alert icon + "Thiếu N") where N = UI.cardMissing(l).length (server field quality_missing); nothing when N = 0. opts.right3 / opts.left3 override (used by matches). The span.tn-ln2 right cell is not drawn when opts.noStatus === true (matches screen; see section 5). Tested: test_list_row_shell_thumb_three_lines_and_missing_count (one .tn-th per row, .tn-th--none without photo, one .tn-ln3, 'Thiếu N' = len(quality_missing)).
- class tn-cr--rented when UI.listingStatus(l).quiet.
Not on the row (removed vs listingCard): data-act call/share/book/status buttons, tn-ibtn, tn-lc__gap "+ giá" chips, amenities, highlights, same-building line outside select mode, "Quá 14 ngày" button, footer. No button and no [role=button] inside the a element.

When opts.pick is a boolean (select mode), the row is NOT a link wrapping a button (invalid nesting; test uipolish5_fg test_card_has_no_button_inside_a_link): div.tn-cr.tn-cr--pick[data-id] containing button.tn-sel[data-pick=<id>][aria-pressed][aria-disabled][aria-label="Chọn <title>"] with i (check icon when on; class tn-sel--on when on) and then a.tn-cr__go (href and data-go of the detail) wrapping the thumb and tn-cr__b. Visible ring 24px, hit area 44px (mock .sel).
rowSkeleton(n): n x div.tn-cr.tn-cr--sk (64px thumb block + three sb lines) wrapped in UI.skWrap (role=status, aria-label "Đang tải").
Export listingRow and rowSkeleton on TrueNestUI. Separator: .tn-cr + .tn-cr::before inset to --sep (90px, 120px in pick rows, 70px for avatar rows). Rows sit in div.tn-grp (mock .grp, radius 12, surface).

## 3. Quản lý căn (/listings, mock list.html)
DOM order inside .tn-page:
1. nav.tn-seg role=tablist, three items, equal width, 44px: span[aria-selected=true] "Căn hộ" (current page), a href=/v2/shares data-go=/shares "Trang chia sẻ", a href=/v2/tools/marketing data-go=/tools/marketing "Bài đăng". Replaces .tn-listing-shortcuts. Tap = 1 tap as before (uipolish3 shortcut tests keep their meaning).
2. div.tn-sb: search field and filter square (unchanged ids search, filter-btn, filter-badge).
3. #chips: unchanged chip logic (QUICK filters, active chips). NO count inside a chip (per-chip counts are not in the API).
4. div.tn-cnt: left span#l-sum (unchanged text "<b>N căn</b>" from total, real); right: button.tn-tb[data-select-start] "Chọn để gửi" (moved out of the search bar) and a.tn-tb href=/v2/listings/new "+ Thêm" (hidden when total is 0, as today).
5. #listings-list: div.tn-grp of UI.listingRow(l) (one group, mock), then "Xem thêm (N căn)" [data-more] as today, #l-foot as today.
Select mode (kept behaviour, new look): Chọn để gửi -> rows render with opts.pick; the head card "Đã chọn x/max" with [data-select-cancel] "Huỷ" stays above the group (uifix tests); tap anywhere on a row toggles (capture listener keeps working on .tn-cr instead of .tn-lc); unsendable rows aria-disabled=true and dimmed; same_building_label from sendMeta shows in .tn-ln3 left in select mode only; bottom bar main "Tiếp (n)" disabled at 0 -> App.go('/send/clients', {ids}) exactly as today; BackButton leaves select mode.
Status change and "confirm still available" leave the list row: they stay on the detail page (pill data-act=status). Taps for it: list -> row -> pill = 2 to the starting screen (P1 counting). Haptics: tap on row = none (navigation), pick = PF.haptic.select, cap refused = PF.haptic.error (unchanged).
States: loading = UI.rowSkeleton(6) in #listings-list (test_list_loading_skeleton_uses_row_shape); empty = unchanged emptyState (two variants); network error = UI.errorState with [data-retry]; 401 = errorState 401, no retry (ui2.js:437).

## 4. Trang chính (/, mock home.html)
Data: Promise.all(API.profile(), API.today()) as today. Remove the greeting card (tn-greet). DOM:
1. UI.sec("Hôm nay", right = date from today.date via UI.fmtDay). Rows: today_items.slice(0, 3) exactly as today, row style .tn-r with lead icon (mock trow; time column .tn-tm when kind is viewing and item.time exists, else icon). Keep the server list and its cap of 3. The old extra "Xem tất cả" row is removed; a link "Xem tất cả ›" (data-go=/dashboard) goes in the section header right side, after the date, whenever there is at least one row. Empty states unchanged (two variants).
2. Khách cần căn: shown only when today.followups is non-empty. UI.sec("Khách cần căn", right = a data-go=/clients "Xem tất cả ›"). Do not print a total: followup_clients_for caps the list at 10 (db/today.py:50), so followups.length is not the real total. Rows: first 3 followups, each a.tn-cr[style=--sep:70px] href=/v2/clients/<id>/matches data-go=/clients/<id>/matches: avatar UI.avatar(name, 44); .tn-ln1 = name | span "<days_since_update> ngày" with class tn-late when days_since_update >= 4 (mock crow; same threshold as mock, display only); .tn-ln2 = summary (server text; no_show text included). NO "N căn hợp" badge (span.tn-bd) in R1: the field does not exist (R2). No button in the row.
3. Navigation group: the five nav rows in the same order and same labels (test_bot_menu _hub_names reads labels between function navRows and function dashboardToday: keep these function names). Right value (o.val, rendered as span.tn-row__val by UI.row) instead of sub: Dashboard none, Quản lý căn counts.listings, Quản lý khách counts.clients, Hồ sơ TIER[profile.tier] (the tier moves here from the greeting), Cài đặt none. Numbers only when the count is a number > 0.
Header links: the two section links are UI.secLink inside the .tn-sec header (UI.sec(title, rightHtml)). Same label "Xem tất cả ›" as the mock, different destinations: Hôm nay -> /dashboard, Khách cần căn -> /clients. Test test_hub_client_group_caps_at_three_links_differ_and_page_fits_one_screen reads both data-go values in DOM order (dashboard link, then clients link, then the client rows). Exactly one of each inside .tn-sec.
Tap counts: hub -> client row -> matches = 1 tap; with ONE pick: -> pick -> Gửi 1 căn -> review = 3 taps from the hub. With TWO picks it is 4 taps (section 7 row "Hub -> client -> pick 2 -> review"). Same route, the count differs only by the number of picks.
Tests: hub without followups has no Khách cần căn group (no a.tn-cr[data-go$=/matches], no heading) and no .tn-greet; Hồ sơ .tn-row__val = "Premium"; Quản lý căn / Quản lý khách .tn-row__val show counts.listings / counts.clients; Cài đặt has no value (test_hub_without_followups_has_no_client_group_no_greeting_and_nav_values). Five quiet clients -> exactly 3 rows; the page fits 390x844 (document scrollHeight <= innerHeight and the Cài đặt row bottom <= innerHeight). tn-late: 5 days -> one .tn-late; an urgent client at 0 days (followups admit urgent clients under 4 days) -> no .tn-late.
Must fit one screen at 390x844 with 3 today rows + 3 client rows + 5 nav rows; if it does not fit, cut client rows to 2 (measure in the screenshot gate). Haptics: navigation rows none (router handles). States: loading skeleton (keep skRows), unregistered card (keep data-open-bot), error = UI.blockError in the today zone and the static nav list (keep), 401 via blockError.

## 5. Căn hợp với khách (/clients/:id/matches, mock matches.html and matches-selected.html)
Data: unchanged loader API.sendListings(id) = GET /api/send/listings?client_id (pages-more.js:298). Note: the brief said /api/client/<id>/matches; the screen does not call it. Item fields available: id, title, title_plain, title_hint, price_vnd, district, bedrooms, photo, matched, match_score, warning_label, over_budget_note, pet_note, sent_at, sent_label_vi, same_building_label. NOT available: bathrooms, area_m2, status, availability, street, ward, photos[] web urls. The item field `photo` is NOT usable in R1: _send_listing_item (db/send_rules.py:124) takes photos[0].get("url"), but canonical photo entries (listing_photos.py normalize_entries) carry id, telegram_file_id, web_url and no "url" key, so `photo` is None for every normal listing (a bare string entry is a Telegram file id, not a URL either). R1 therefore always draws span.tn-th.tn-th--none here, and uses `photo` only if it starts with "/" or "http" (defensive; never a file id). R2 adds a real thumbnail field. ln2 left = bedroom label only (bedLabel(l.bedrooms)); ln2 right = nothing: call UI.listingRow(l, {..., noStatus: true}) (status cell hidden: every item here is sendable, the server already filtered); R2 adds the missing fields to _send_listing_item.
DOM:
1. div.tn-grp > a.tn-cr.tn-who href=/v2/clients/<id> data-go: UI.avatar(name, 52); ln1 = name | "Hồ sơ"; ln2 = needTags(c) joined " · " (keeps "4PN+" for clientbr_web test_cbw_four_plus). Replaces card tn-id and its three number tiles.
2. Closed client banner as today (no pick boxes, no bar).
3. UI.sec("<matched> căn hợp · hợp nhất trước", right = "Đã chọn N" when N > 0, else button.tn-tb[data-best] "Chọn 3 căn hợp nhất" when suggested_ids is non-empty). data-all "Chọn tất cả" is removed (mock decision 3; cap is 5 per send).
4. div.tn-grp[data-cards] of UI.listingRow(l, {pick: !!sel[id], noStatus: true, title: l.title_plain || title, right3: score, left3: note}) for matched items; in this screen the title in .tn-ln1 may wrap to two lines (owner 05/11 Q4: white-space normal, -webkit-line-clamp 2, never a one-line ellipsis), price stays top right; score = span.tn-score "Hợp <round(match_score)>" when finite; left3 priority: warning_label or over_budget_note or pet_note as span.tn-lack, else sent_label_vi as span.tn-sent (check icon), else title_hint, else district. All notes stay printed (matchfix_b2, groupe s9 tests read them): when two notes exist, join them with " · " in the same span.
5. Unmatched items (inventory path): UI.sec("Tất cả căn còn trống (k)") and a second group, same rows.
6. p.tn-hint "Chạm ô tròn để chọn nhiều căn, gửi chung một tin." only while nothing is picked.
7. Hidden-count notes and the stale toggle as today.
Picking: tap on .tn-sel toggles (PF.haptic.select), updates aria-pressed and tn-sel--on in place, App.refreshChrome(). Tap on a.tn-cr__go opens /listings/<id>.
Bottom bar (P2): buttons() returns {} when items is empty, the client is closed, or nothing is picked. With n > 0: main {text: "Gửi n căn cho " + clientName (just "Gửi n căn" when the name is empty), onClick: send}. send() unchanged: App.go('/send/review', {ids, client: id}). Path to review from hub: 3 taps with one pick, 4 with two (section 4).
States: loading skeleton = who-card skeleton + UI.rowSkeleton(6); empty = unchanged emptyState with "Nới tiêu chí" and "Xem tất cả căn còn trống"; network error = errorState with retry; 401 = errorState 401, no retry, no pick boxes, no bar (test_matches_401_has_no_bar_and_no_retry); tier refusal = tierPrompt as today.

## 6. Chi tiết căn (/listings/:id, mock detail.html and detail-free.html)
Data: unchanged Promise.all(API.listing(id), API.profile()). Order (mock decision 4):
1. Hero: UI.listingGallery as today, AI pill moved to the top-left chip (data-act=quality kept), counter bottom-right. Remove tn-thumbstrip.
2. div.tn-dh: div.tn-dp = span.tn-num price (UI.fmtPrice or "Chưa có giá") + small "/tháng" + status pill button (data-act=status kept, class by listingStatus key); p.tn-dt terms line built only from present fields: "HĐ tối thiểu <min_lease_months> tháng", "Điện <money(electricity_price, unit)>", "Phí QL <money(management_fee)>" joined " · " (omit the line when none); h2.tn-dn title; p.tn-da = [address, ward, district] present parts joined ", ". NO market line (span.tn-mk): get_market_insight is not in the detail API (R2).
3. div.tn-facts: four div.tn-fact (or button.tn-fact when missing, carrying data-field and data-edit-field like the old tn-spec__it so furn_ui and detail layout tests keep their meaning): bed bedroom_label, bath "<n>", area "<n> m²", sofa labels.furnishing; missing -> "Chưa rõ" muted with the data-tip of detailTip. Floor, pet, alley, house floors move to Thông tin thêm.
4. Contact group div.tn-grp: one row "Số trong tin" + span.mono d.phone + button.tn-call[data-call=<phone>][aria-label="Gọi số trong tin"]; click via UI.bindCalls (PF.haptic.tap, UI.callPhone). No phone: row "Số trong tin · Chưa có" with a data-edit-field=primary_phone link, no call button. NO "Chủ nhà" row (landlord_phone is R2).
5. Work group div.tn-grp:
   - Every tier (Free and Premium alike, Q3): a.tn-r href=/v2/listings/<id>/clients data-go, icon users, "Khách hợp với căn này", small = first two items "<name> hợp <score>" (from the listingClients reply, filled after it arrives), right [data-match-count] "<count> khách" (real count; removed on error or tier refusal as today). No lock icon, no "Premium", no /profile/upgrade link on this row (test_detail_free_sees_the_match_row_like_premium).
   - a.tn-r data-go=/listings/<id>/edit "Sửa thông tin", right span.tn-lack[data-edit-field=<missing_required[0].field>] "Thiếu N mục" with N = missing_required.length (nothing when 0). The span carries data-edit-field, the row does not: tapping the span opens /listings/<id>/edit?field=<first missing field> through the existing [data-edit-field] click handler of renderDetail (pages-listings.js:565-580, stopPropagation); tapping elsewhere on the row opens the form without a field. Tested: test_detail_missing_count_opens_the_form_at_the_first_missing_field (replaces the matchfix_b2 banner Bổ sung test). Exactly one edit data-go on the page except data-edit-field buttons (test_miniapp_gallery test_sua_link_is_before_bai_dang). Replaces the warn banner.
   - Photo bot link (Q5, owner 05/11): when d.photos_deep_link exists and d.photo_count == 0 (threshold: only when there is no photo at all; no "few" rule in R1), a small text link "Thêm ảnh qua bot" (data-photo-link, PF.openTelegramLink as the old chip) sits in the Sửa thông tin area, directly under that row, inside the same group. It replaces the "+ ảnh" chip removed from the list row.
   - a.tn-r data-go=/listings/<id>/post "Bài đăng", right = post_langs mapped with the LANGS names of pages-more.js (vi Tiếng Việt, en English, ko, zh, ru) joined ", "; nothing when empty. post_langs exists in listing_detail (api.py), so this is real data, not a sample.
6. UI.sec("Hoạt động") with class tn-sec--gap (40px top): the existing "Khách đặt xem qua link" bookings block. No "Đã gửi N lần" row (no field; R2 candidate).
7. UI.sec("Thông tin thêm"): the existing Vị trí, Điều kiện thuê, Chi phí rows, map, amenities, highlights, description, private note, unchanged content, plus floor/pet/alley/house floors rows.
Remove: tn-banner--warn, tn-detail-actions (Gọi, Sửa, Bài đăng tiles, data-tile), tn-thumbstrip, UI.sec("Thông số") grid tn-spec.
Bottom bar (P3, same for Free and Premium): secondary {text "Hẹn xem", onClick book} then main {text "Gửi cho khách", onClick share}. Router renders secondary first (left), main second (right). book = bookSheet -> /viewings/new with listing_ids; share = App.go('/send/clients', {ids: id}).
Tap counts (P1): list -> row (1) -> Gọi / Hẹn xem (2). Gửi to a client from the detail: row (1) -> Gửi cho khách (2) -> client (3) -> review.
Haptics: call and bottom buttons impactOccurred (bindCalls, router), status sheet results notificationOccurred (unchanged).
States: loading detailSkeleton (update to hero + tn-dh + tn-facts shape), not found notFoundState listings, network error retry, 401 no retry; tier errors not applicable.

## 7. Page map and tap counts (docs/design)
Tap table (counted to the screen where the action starts, owner 05/11; Q1 accepted 05/11: one extra tap on the two list send paths):
| Path | Main dcbcf3a | R1 |
|---|---|---|
| Hub -> list -> Gọi | 2 (card call button) | 3 raw, 2 to the detail screen that holds Gọi |
| Hub -> list -> Hẹn xem | 2 | 3 raw, 2 to the detail screen |
| Send from list to a client, ending on review (multi test_path_listing_first_five_taps) | 5 | 6 (accepted Q1) |
| Send from list without a client (test_send_without_client_three_taps) | 3 | 4 (accepted Q1) |
| Hub -> client row -> matches | n/a (Gửi căn button) | 1 |
| Hub -> client -> pick 1 -> review | n/a | 3 (section 4 count) |
| Hub -> client -> pick 2 -> review | n/a | 4 (same route, one more pick) |
| Client first path (test_path_client_first_six_taps) | 6 | 6 |
Update the page map: hub -> Khách cần căn row -> /clients/:id/matches (1); /listings -> row -> detail (1) -> Gọi / Hẹn xem (2); /clients/:id/matches -> pick -> Gửi n căn cho X -> /send/review (2 from matches, 3 from hub). Counted to the screen where the action starts (owner 05/11).

## 8. Guards (green on main on purpose)
test_redesign_r1_guards.py: no hex colour in v2 .js/.css except tokens.css; window.Telegram, location., fetch( only in platform.js and api*.js. They must stay green after R1.

## 9. Acceptance run on main dcbcf3a
See the round 0 report: command python -m pytest tests/acceptance/redesign -q -p no:cacheprovider with BOT_DB_PATH on a temp file. Measured 05/11 on main dcbcf3a (372 s, one process): 23 failed, 4 passed. All 23 fail on AssertionError raised by the harness or the test (new selectors absent: .tn-cr, .tn-seg, .tn-sel, .tn-facts, .tn-cr--sk); none on import, fixture or Playwright errors (the 401 test was fixed to one browser per test and rerun: AssertionError). The 4 passing tests are the guards of section 8, green on purpose.
Rerun after the G12 fixes, 05/11 on main e057afb (459 s, one process): 28 failed, 4 passed. All 28 fail on AssertionError (harness m.wait or the test's own assert; the Playwright TimeoutError appears only as the chained cause inside m.wait). New tests: test_list_row_shell_thumb_three_lines_and_missing_count, test_hub_client_group_caps_at_three_links_differ_and_page_fits_one_screen, test_hub_without_followups_has_no_client_group_no_greeting_and_nav_values (its setup asserts followups == [] pass, it fails on .tn-greet), test_detail_has_four_facts_and_price_header, test_detail_missing_count_opens_the_form_at_the_first_missing_field. Guards: 4 green.
Note: test_hub_* need the clock moved 5 days (followups = quiet more than 3 days); test_list_loading_skeleton holds GET /api/listings unanswered on purpose.

## 10. Old tests R1 turns red (inventory by Sonnet, 05/11, read-only; paths under tests/)
Rule for Codex: these are listed by the brief, so R2 (keep tests unchanged) does not apply to them; fix FIX items to the new selectors keeping the asserted meaning (and add a "rows >= N" assert where a selector loop could become empty), delete REMOVE items with the reason in the commit. Acceptance files of other lanes are normally R21; the coordinator authorises these edits in the brief.
FIX (meaning still true):
- acceptance/multi/test_multi_ui.py: test_path_listing_first_five_taps and test_send_without_client_three_taps (entry via Chọn để gửi + .tn-sel; taps become 6 and 4, accepted by the owner 05/11 Q1: change the expected numbers and the test names/docstrings, cite the decision), test_path_client_first_six_taps (bar label), test_unsendable_cannot_be_picked (aria-disabled on .tn-sel).
- acceptance/uifix/test_uifix.py: test_ring_small_dot_in_photo_corner (drop the photo-corner rule, keep 44px hit), test_ring_states_use_tokens, test_ring_rules_have_no_hex (tn-sel), test_unsendable_ring_dim_and_inert, test_tap_anywhere_on_card_toggles_without_opening (drop its Hẹn part), test_pick_updates_only_that_card and test_pick_at_cap_refused_without_rebuild (selector loops would become empty: add count asserts), test_more_while_selecting_keeps_selection, test_cancel_button_exits_like_back.
- acceptance/uipolish1/test_uipolish1.py: test_gap_choose_to_send_button_and_group_above (.tn-seg), test_gap_no_blocks_stuck (add .tn-cr, .tn-seg, .tn-facts to BLOCK_SEL).
- acceptance/uipolish3/test_uipolish3.py: test_shortcuts_reachable_in_one_tap, test_shortcuts_on_one_line (.tn-seg items keep href/data-go), test_first_card_in_top_part_of_screen, test_first_card_gain_does_not_hide_the_tools (two defs with the same name: keep one), three same_building tests (.tn-cr, select mode only).
- acceptance/uipolish5/test_uipolish5_fg.py: test_card_without_missing_fields_has_no_chip (.tn-lack absent), test_card_has_no_button_inside_a_link, test_card_rows_stay_inside_the_card_at_390, test_card_title_tap_opens_detail, test_tap_on_free_space_of_the_info_area_opens_detail.
- acceptance/uipolish5/test_uipolish5.py: test_matches_tile_and_count_line_are_one_number_nine (count part only), test_matches_groups_are_headed_and_other_group_counts_three, test_no_match_has_no_select_all_no_count_line_no_match_heading, three card-title tests (.tn-ln1, two lines allowed, see Q4 below).
- acceptance/multi/test_multi_gate_r5.py: test_client_first_picker_header_tells_the_truth (drop the tn-id__stats assert).
- acceptance/uistates/test_uistates_empty_matches.py test_client_matches_empty_links_to_edit_this_client and test_uistates_gate_r1.py test_client_without_criteria_can_still_pick_the_listing (drop "main in buttons at 0 picks").
- test_listing_card_fields.py: test_card_availability_keeps_unknown_text_and_omits_missing_value, test_card_status_badge_replaces_confirmation_row, test_card_status_badge_has_fresh_stale_and_rented_labels (rented/open part), test_amenity_chip_means_empty_and_shared_labels_reach_card (API part), rewrite test_card_renders_full_rows_and_omits_bare_rows on listingRow.
- test_miniapp_gallery.py test_detail_gallery_renders_all_urls_with_live_counter (card part: .tn-th img).
- test_err1_clean_sites.py cases plistings_46_call_error (mount detail, .tn-call) and plistings_63_status_sheet_error (detail pill).
- test_detailfix.py test_spec_tiles_are_two_lines_icon_with_number_then_label (4 .tn-fact); test_listing_detail_layout.py test_real_render_detail_handles_full_bare_types_tooltip_and_score_sheet and test_detail_field_icons_are_unique_except_the_same_field (.tn-fact keeps is-missing and tip); acceptance/furn_ui/test_furn_ui.py helper _grid_cell and its 4 tests (furnishing fact keeps data-field, span label, b value).
- test_free_no_clients_call.py test_free_detail_shows_pro_line_without_clients_request: FIX by inverting it (reason: plan decision 30/10, owner 05/11 Q3: Free sees matching clients): Free now makes exactly one listingClients call (detailClients == 1) and the html keeps data-go /listings/<id>/clients; rename to test_free_detail_shows_matching_clients_like_pro. test_pro_detail_keeps_clients_request_and_shows_matching_list and test_free_server_still_refuses_listing_clients stays as code (checked: it asserts status 200 for a Free broker, i.e. the server ALLOWS Free; the name says the opposite). FIX: rename only, to test_free_server_allows_listing_clients, body unchanged.
- Any other test that pins "Free does not call /clients" or a Free lock on the detail match row: Codex greps tests/ for detailClients, tier !== 'free', tier: 'free' with listingClients, and lists each hit; each is FIX (invert) or REMOVE, reason plan decision 30/10.
- acceptance/uipolish5/test_uipolish5.py three card-title tests: FIX, the title in matches rows may wrap to two lines (owner 05/11 Q4: .tn-cr--pick .tn-ln1 white-space normal, max two lines, no ellipsis; row height grows), not one-line chat style.
- Conditional (only if R1 renames what they read): test_miniapp_hub_nav.py, test_bot_menu.py _hub_names, test_small_miniapp.py o4/o5, test_web_wiring_19_10.py test_today_api_returns_the_shared_today_items, acceptance/matchfix_b2/test_mf2_gate_r3.py hub missing-info line, multi/test_multi_gate_r7.py (send() kept; delete shareListing if it has no caller left).
- Rerun (text readers, no class pins): clientbr_web test_cbw_four_plus and gate_r1, groupe s7 and s9, matchfix_b2 gate_r1, pet_note, reasons, uistates after_ab, test_uipolish7, pronoun_web inventory (new strings must hold no fixed anh/chị/bạn).
REMOVE (meaning replaced by P1-P5):
- multi/test_multi_ui.py test_card_share_enters_select_mode; uifix test_card_share_button_in_select_mode_keeps_dom (P1: no Chia sẻ on the row).
- uipolish5_fg: test_no_missing_mark_on_the_photo, test_each_missing_field_has_exactly_one_chip_in_its_own_row, test_chip_looks_like_the_row_dashed_small_and_tappable, test_chip_tap_opens_its_own_field_not_the_first_missing_one (row has "Thiếu N" only). test_photo_chip_keeps_the_bot_link: FIX, not remove (Q5): the same bot link must be reachable from the detail Sửa thông tin area (data-photo-link).
- uipolish5: test_matches_screen_prints_client_name (tn-id gone; the name is covered by test_redesign_r1 hub test), test_select_all_picks_only_matching_and_toggles_off_keeping_hand_picks (Chọn tất cả removed).
- multi/test_multi_gate_r3.py test_client_first_picker_main_button_reads_xem_lai (P2: "Gửi n căn cho X", covered by test_redesign_r1).
- test_listing_card_fields.py card part of test_card_missing_chips_photo_layout_footer_and_form_focus (keep its router data-edit-field and forms focus part as a new test), "Quá 14 ngày" line of the stale test.
- matchfix_b2/test_mf2_gate_r3.py test_gate_r3_detail_banner_bo_sung_opens_the_edit_form_at_the_field and test_gate_r3_detail_banner_lists_missing_labels_and_none_when_complete (banner replaced by "Thiếu N mục"). Coverage moves: "Bổ sung opens the form at the field" -> test_redesign_r1 test_detail_missing_count_opens_the_form_at_the_first_missing_field (tap .tn-lack[data-edit-field=first] -> /edit?field=first); "lists missing labels" -> the count N in test_detail_old_tiles_and_banner_are_gone_missing_count_on_edit_row; "none when complete" -> the else branch of that test (no "Thiếu" on the row).
- test_listing_detail_layout.py card part of test_detail_chips_are_neutral_14px_and_card_icons_stay_12px; furn_ui test_guard_listing_card_chip_words_unchanged (row ln2 has no furnishing word).

## 11. Proposed CLAUDE.md text (coordinator pastes; Codex and this round do not edit CLAUDE.md)
Replace in "Thiết kế giao diện", the sentence that starts "Trang chính = Hôm nay (tối đa 3 dòng) cùng năm dòng điều hướng", with:

  Trang chính = Hôm nay (tối đa 3 dòng), nhóm "Khách cần căn" (tối đa 3 dòng khách, chạm cả dòng mở màn Căn hợp với khách đó) và năm dòng điều hướng Dashboard, Quản lý căn, Quản lý khách, Hồ sơ, Cài đặt, vừa một màn hình. Mọi danh sách (căn, khách) dùng một kiểu dòng giống danh sách chat của Telegram: ảnh hoặc avatar bên trái, ba hàng chữ, cột phải ghi giá/số ngày, trạng thái/huy hiệu, nhãn cảnh báo; dòng không có hàng nút (chủ dự án duyệt 05/11/2026, mẫu UI/mock-redesign-2026-11-05).

Replace in A3 the bullet "Trang chính và trang danh sách không có nút đáy; nút thêm đặt trong nội dung." with:

  Trang chính và trang danh sách tra cứu không có nút đáy; nút thêm đặt trong nội dung. Ngoại lệ: màn chọn để gửi (Căn hợp với khách, chế độ Chọn để gửi ở Quản lý căn) được có nút đáy, và chỉ hiện khi đã chọn ít nhất một mục (chủ dự án duyệt 05/11/2026, P2).

Replace in A3 the bullet "Mọi hành động thường dùng đạt được trong ≤ 2 chạm từ trang chính" with:

  Mọi hành động thường dùng đạt được trong ≤ 2 chạm từ trang chính, đếm tới màn bắt đầu hành động (ví dụ Gọi: Quản lý căn → dòng căn → chi tiết có nút Gọi = 2 chạm), không đếm chạm thao tác trong chính màn đó (chủ dự án quyết 05/11/2026, P1); thêm màn mới thì cập nhật bản đồ trang trong docs/design/.

Same change in the gate list: "đếm chạm từ trang chính tới mọi hành động thường dùng: không cái nào > 2" becomes "đếm chạm từ trang chính tới màn bắt đầu mọi hành động thường dùng: không cái nào > 2".

## 12. Owner decisions 05/11 (answers to round 0 questions)
Q1. Accepted: one extra tap; list-first send path 5 -> 6, no-client path 3 -> 4 (table in section 7).
Q2. R1 uses followups as they are. R2 adds a server list of every open client, clients to call back first (r2-outline section 1b).
Q3. The question was wrong: Free sees matching clients on bot and web (plan rules 30/10); the server gate is right, the front-end lock at pages-listings.js:635 is removed in R1 (section 0 and 6). R2 checks bot = web parity here.
Q4. A: the listing title in the matches rows may wrap to two lines.
Q5. A: the photo bot link moves to the Sửa thông tin area of the detail page (section 6).
Q6. A: in R1 a client may appear both in Hôm nay and in Khách cần căn.
