# RENTERUI1 spec - shared renter frame (direction B) + public page /s/<token> on mock B

Round 0 by Opus, 08/11/2026, worktree TrueNestRUI (branch renterui1, base main 91ef1b2).
Acceptance: tests/acceptance/renterui1/test_renterui1.py (27 tests, strict xfail "RENTERUI1"), harness rui_harness.py,
mutations MUTATIONS.md, picture gate shots_check.py (closing round only). Codex reads D:\TrueNest\codex_rules.md first.

## 1. Owner decisions and the test that encodes each (R10, R19)

1. Q1 direction B, colours only via tokens, three self-hosted fonts, no outside URL except signed Google Static map:
   test_q1_no_hex_in_page_and_renter_css_only_tokens, test_q1_three_self_hosted_fonts; picture gate C3, C5, C6.
2. Q2 one renter stylesheet webapp/static/v2/renter.css, new variables in tokens.css, app2.css untouched; /s/ follows
   prefers-color-scheme: test_q1_no_hex... (link order tokens.css then renter.css, every var used is defined),
   test_q2_scheme_follows_os_preference.
3. Q3 list = broker card + chat-style rows (photo left, three text lines, right column price + status chip); language
   switch stays an a href /s/<token>?lang=xx (kept by tests/acceptance/uipolish4 and groupd/test_gd_r9_share_page);
   texts from share_text, not data-en/data-vi: test_q3_list_broker_card_and_chat_rows, test_q6_band_labels_come_from_client_text_map.
4. Q4 comparison table kept for 2 or more listings, redrawn in a B card: test_q4_q10_compare_in_b_frame_no_tabbar
   (plus the rewritten tests/test_share_page_layout.py and test_share_page_full_info.py for its rows).
5. Q5 detail: gallery in card, price strip, icon spec grid (4 or more), amenity chips, description, GMAP map as today,
   insight label kept when data exists; full phone visible; bottom bar exactly Book (main) + Call (tel:, secondary);
   Zalo + full number inside the broker card in content; price + contact/book in the first 390x844 frame:
   test_q5_detail_bar_exactly_book_and_call, test_q5_no_phone_means_book_only,
   test_q5_broker_card_full_phone_and_zalo_in_content, test_q5_price_strip_is_main_question_and_spec_grid; gate C1, C4.
6. Q6 booking: 7 day chips x 3 bands (morning, afternoon, evening), a band is selectable only when its start is at least
   4 hours after now in Vietnam time (refined by Q13: at least one hour of the band); server re-checks (400 + Vietnamese reason, R14), stores the band with the booking,
   broker still picks the exact time, broker notice shows day + band; one domain rule shared with CB3 (R24); "sent" is
   its own state: test_q6_grid_seven_days_three_bands_vietnam_clock (3 clocks, two with host date != Vietnam date, R12),
   test_q6_server_checks_band, test_q6_same_rule_as_cb3_mini_app (3 clocks), test_q6_broker_notice_has_day_and_band,
   test_q6_q8_form_sent_and_failure_states.
7. Q7 report: exactly the 5 reasons of db/share.py REPORT_REASONS, no detail box: test_q7_report_exactly_five_reasons_no_detail_box.
8. Q8 states: rented card, link cancelled/expired and unknown (icon, title, guidance), empty (all listings removed),
   network error only inside the booking/report forms with a retry button: test_q8_status_pages,
   test_q8_rented_single_is_status_card_without_bar_or_form, test_q6_q8_form_sent_and_failure_states.
9. Q9 mock-only data never enters the app (market price 17M, x/5, second broker name, "14 days left", masked phone,
   "Message broker" button, "you will get the time in this chat" callout): test_q5_broker_card_full_phone... (no bullet,
   no xx-mask), test_q5_detail_bar_exactly... (only book + call), test_q9_no_mock_only_data_one_broker_card_per_view,
   test_q9_no_zalo_means_no_zalo_link_and_list_card_unmasked, section 6 Must not happen.
10. Q10 solid buttons in the palette button colour (--c-accent / --c-accent-text), old teal gone; no tab bar, no FAB:
   gate C4, test_q4_q10_compare_in_b_frame_no_tabbar, test_q1 (no hex).
11. Q11 (owner popup 08/11) a booking with a date and no band (page cached before deploy) is still accepted and
   stored as the whole day (preferred_band all_day, preferred_from empty); the broker notice shows the day, no band, no
   hour: test_q11_date_only_booking_is_whole_day.
12. Q12 (owner popup 08/11) a link past its 30-day TTL returns 410 and its own expired screen (guidance: ask the broker for
   a new link), like a cancelled link; an unknown token stays 404 not_found; the two screens differ by
   data-page-state, not by sentences: test_q12_naturally_expired_link_is_410_expired_not_404, test_q8_status_pages.
13. Q13 (owner popup 08/11) partial bands: a band is selectable when at least ONE of its hours is accepted by the CB3
   server rule; the chip shows the earliest valid hour ("from 10:00"); the server stores that hour and the broker notice
   prints it: test_q13_partial_morning_opens_from_ten, test_q6_grid_seven_days_three_bands_vietnam_clock,
   test_q6_same_rule_as_cb3_mini_app, test_q6_server_checks_band, test_q6_broker_notice_has_day_and_band.
14. Q14 (coordinator 08/11) no-JS theme: tokens.css adds @media (prefers-color-scheme: light) with :root:not([data-scheme])
   carrying exactly the light palette of :root[data-scheme="light"] (hex stays only in tokens.css; mini app always sets
   data-scheme so it is unchanged): test_q14_tokens_light_palette_twice_identical.
15. Q15 (owner popup 08/11) the broker card on top of the /s/ list shows the full number, a tel: link and the Zalo link,
   same rule as the detail: test_q15_list_broker_card_full_phone_and_zalo.
16. Older decisions still binding: CLAUDE.md A1 (hex only in tokens.css), A15 fonts, B13 four states, R13 client texts only
   from share_text, CB3 01/11 popup 3 (bands + 4 hours notice), GMAP 08/11 (signed URL per view, picture + dark source),
   SHAREBOOK1 (rate limits, duplicate booking -> ok duplicate), contact rule 18/10 (full number + tel:).

## 2. Files touched

1. webapp/static/v2/tokens.css - ADD only (R25: every existing variable keeps its value; mini app output unchanged):
   radii --r-photo 14px, --r-sheet 20px, --r-chip 9999px; type --t-price-xl / -l / -m (Space Grotesk 700, 34/38, 24/28,
   18/22), --t-h1, --t-h2; shadows --sh-card, --sh-bar (color-mix on --c-text, no hex); --c-photo-fallback, --c-overlay,
   --acc-blue-soft ... --acc-teal-soft (color-mix 16 percent of the accent); --bar-h 76px. List from .gap_s.md section 1.
   No new hex value: every new variable is a color-mix or var() over existing tokens.
2. webapp/static/v2/renter.css - NEW, the shared renter frame (light grey page, 16px gutter cards, photo inside card,
   price strip on --acc-blue-soft, icon spec grid, chips, broker card, chat-style row, action bar, form, states). Only
   var(--...) colours, no hex, no url() except /static/v2/fonts if needed. Renter mini app screens later link the same file.
3. webapp/share.py - PAGE_CSS removed (or reduced to zero colour rules; no hex left in share.py), _page links
   /static/v2/tokens.css then /static/v2/renter.css and emits the scheme script (section 4.4) before them; render
   functions redrawn per section 5; booking handler calls the band rule.
4. webapp/share_text.py - new keys for band labels (morning/afternoon/evening), day-chip weekday short names, sent state,
   network error + retry, broker-card line, state page texts; 5 languages each (R13: client text map only).
5. db/viewing_bands.py - NEW domain module (section 4).
6. renter_schedule.py - HOURS and MIN_NOTICE imported from db/viewing_bands (same values; R25 output byte-identical).
7. db/share.py + db/core.py migration - share_bookings gains preferred_band TEXT (nullable); create_share_booking_with_pending
   and the booking_created payload carry preferred_band.
8. db/viewings.py format_share_booking_lines - "Muon xem" line = date text + band word in Vietnamese when a band exists.
9. webapp/server.py - no route change (GET /s/{token}, POST /s/{token}/book, POST /s/{token}/report stay); static
   serving of renter.css already covered by /static/.
NOT touched: webapp/static/v2/app2.css (other lane), pages-schedule.js (CB3 lane; its JS BANDS stays as a display hint).

## 3. Layer of every new or changed function (R24)

1. db/viewing_bands.py (domain, imports datetime/zoneinfo/db.vntime only): VIEW_HOURS = (9,10,11,13,14,15,16,18,19);
   MIN_NOTICE_S = 4*3600; BANDS = morning (9,10,11), afternoon (13,14,15,16), evening (18,19) (copied from
   pages-schedule.js:5 and renter_schedule.py:17-18); band_start_ts(day, band); band_choices(now, days=7) ->
   list of {date: YYYY-MM-DD, bands: [{band, start_ts, ok}]} starting at the Vietnam date of now;
   band_choices bands carry {band, first_hour (HH:MM or None), ok}; check_band(date_text, band, now) ->
   (ok, first_hour, error_code) with codes invalid_band, invalid_date, band_out_of_range, band_too_soon.
2. webapp/share.py _handle_booking_raw (web handler): parses "band", calls check_band, maps error_code to 400 + error_vi
   from share_text (Vietnamese reason, localized by handle_booking as today). No rule inside the handler.
3. webapp/share.py render functions (web UI, server-rendered HTML): call band_choices(now) and render it; no time rule.
4. PAGE_JS (front-end): toggles chips, posts the form, shows sent/error states; it may disable a band by its own clock
   as a hint only; the server is the authority.
5. db/share.py create_share_booking_with_pending (domain): stores preferred_band. db/viewings.py
   format_share_booking_lines (domain text for the bot): prints the band.

## 4. Booking rules (Q6)

1. Grid: 7 day chips starting at the Vietnam date of now (never the host date), each with the 3 bands.
2. (Q13) A band (day, band) is selectable iff at least one of its hours h satisfies hour_ts(day, h) >= now +
   MIN_NOTICE_S; its first_hour is the earliest such hour. This equals: CB3's server (renter_schedule._valid_slots,
   renter_schedule.py:32) accepts at least one hour of the band. test_q6_same_rule_as_cb3_mini_app checks the equality
   and the stored hour at 05:30 (morning open from 10:00), 14:30, 23:50.
3. POST /s/<token>/book body adds "band" (string). Validation order after name and phone (unchanged):
   band present without preferred_date -> 400 invalid_band or invalid_date; band not one of the three (or not a string)
   -> 400 invalid_band; date outside the 7-day window -> 400 band_out_of_range or invalid_date; start too soon -> 400
   band_too_soon. Each 400 carries error_vi in Vietnamese and counts toward the invalid-input rate limit as today.
   Valid -> 200 as today; share_bookings.preferred_band and preferred_from (first_hour, HH:MM Vietnam) stored and put
   in the booking_created payload; the broker notice prints day + band word + first_hour; pending viewing unchanged
   (broker picks the exact time).
4. Without band and without date the booking is accepted as today (old tests). (Q11) Date without band: accepted,
   preferred_band all_day, preferred_from empty; notice prints the day only.
5. Theme (Q2, Q14): an inline head script with data-role="scheme" sets data-scheme="light" or "dark" on the html element from
   matchMedia("(prefers-color-scheme: light)") and updates it on change; it sits before the stylesheet links so the first
   paint is right. Q14: tokens.css also gets @media (prefers-color-scheme: light) { :root:not([data-scheme]) { ...
   the light palette, identical variable by variable, plus color-scheme: light } } so a visitor without JavaScript still
   gets the light palette; the mini app always sets data-scheme, so its output is unchanged (R25). Hex stays only in
   tokens.css. The meta color-scheme "light dark" stays.

## 5. Mock block -> render function, and DOM contract (attributes the tests read; class names are free)

1. Kept hooks (exist on main, must stay): view containers id v-list (2+ listings), v-can-N, v-so-sanh; list rows are
   a elements with href #can-N and data-go can-N; rented row data-rented="1"; compare entry data-go so-sanh; compare
   table header links href #can-N; language links a href /s/<token>?lang=xx with aria-current on the current one;
   tel: and https://zalo.me/ links; map block data-map-level + picture + source media prefers-color-scheme dark;
   inputs name=name, name=phone, textarea name=note; report radios valued by REPORT_REASONS; meta color-scheme.
2. s1 list (render_share_page multi branch + _compact_card): header (brand + language links), title (selected n),
   broker card [data-broker-card] (avatar initial, name, full phone text, tel: link, Zalo link if any; Q15), rows: photo img left, title /
   area-bedrooms / distinguishing line as three text lines, right column [data-price] (price text) and
   [data-status] chip with value open | uncertain | rented; no button inside a row; compare entry (Q4); foot note.
   No [data-actionbar] in v-list or v-so-sanh.
3. s2 detail (_detail): [data-gallery] with every photo img in a card + counter; [data-q="main"] price strip (price in
   Space Grotesk, per month, status chip); h1 title; location line; [data-specs] grid, each child = svg icon + value
   + label (bedrooms, bathrooms, area, floor, furnishing; empty ones skipped); amenity chips; highlights; description +
   more; GMAP map block (unchanged contract); insight label (_insight_badge, only when data exists, style from accent
   soft tokens); info blocks; [data-broker-card] with name, full phone text, tel: link and Zalo link; report entry.
   Bottom: exactly one [data-actionbar] inside each v-can-N (not rented): children a/button in this order:
   [data-action="book"] (button, main, palette button colour) then [data-action="call"] (a href tel:digits) when the
   broker has a phone. No other a/button in the bar.
4. s3 booking (inside v-can-N): form [data-form="book"] with day chips [data-day=YYYY-MM-DD] (7, in order), band
   buttons [data-band=morning|afternoon|evening][data-day=...] (21), bands with no valid hour carry disabled or
   aria-disabled true, selectable bands carry data-from=HH:MM (first_hour) and show that hour in their label (Q13); name, phone, note inputs; no input type=date; [data-state="sent"] (hidden until success, own block with
   summary slots [data-slot=day] and [data-slot=band] filled by PAGE_JS from the request it sent) and [data-state="error"] (hidden, message + button [data-action="retry"]).
5. s4 report: form [data-form="report"] with exactly 5 radios in REPORT_REASONS order, no textarea, an inline
   [data-state="error"] block with a [data-action="retry"] button; sent confirmation in the form.
6. s5 states: _error_page renders a block [data-page-state] = expired (cancelled link or 30-day TTL passed, both 410,
   Q12; guidance to ask the broker for a new link), not_found (unknown token, 404), empty (all listings removed, 410), each with an svg icon, h1 and p; same stylesheet links, no hex. Rented
   single listing: v-can-1 shows a card with [data-status="rented"], the broker card, no action bar, no booking form.
7. Mapping of the four states of CLAUDE.md section 13 to /s/: loading = none at page level (server-rendered; images
   lazy with photo fallback colour); empty = data-page-state empty; network error = only in booking/report forms
   ([data-state=error] + retry); session ended (401) = link expired/cancelled (data-page-state expired) or not_found.

## 6. Must not happen

0. Binding constraint for Codex (R25): the broker side of a /s/ booking stays byte-for-byte as on main - the pending
   viewing created by booking_pending_viewing, pending_viewing_time / pending_viewing_no_time_note, and the flow where
   the broker picks the exact time. RENTERUI1 only adds preferred_band / preferred_from to the stored booking, the
   outbox payload and the notice line. Every existing tokens.css variable keeps its value and app2.css is untouched
   (test_q2_new_tokens_present). Lane must not change app2.css or the value of an existing token: checked by the gate on the lane diff.

1. A hex colour anywhere in the /s/ HTML, in webapp/share.py, or in renter.css (only tokens.css holds hex).
2. A masked phone (bullets, xx) or a hidden broker number on /s/.
3. More than 2 a/button in an action bar, more than one action bar per view, an action bar on the list or compare view,
   a Zalo or "message broker" button in the bar, a tab bar or a FAB.
4. A report reason outside the 5 of REPORT_REASONS, or a detail textarea the server ignores.
5. A band with no hour at least 4 hours from now accepted by the server (Q13), a stored hour earlier than the first valid one, or day chips that start on the host date.
6. A /s/ rule different from the CB3 server for the same moment (two copies of the hours or the 4-hour notice).
7. PAGE_JS or any page script calling or loading an outside URL; any stylesheet or font from outside /static/v2/.
8. Mock-only data in the app: market price figures not computed by market.py, x/5 scores, "days left" chip, second
   broker, "you will get the time in this chat" callout.
9. A change of output for the mini app from tokens.css edits (existing variables keep their values).
10. Vietnamese band words on a page rendered in another language (R13).

## 7. Old tests rewritten in round 0 (meaning kept, green on main today)

Helper added: tests/share_html_helpers.py (cut a view by id, visible text without tags, count #can-N links, read compare
rows, collect inline + linked /static/v2 CSS, read font faces). Runs on the worktree (main code), each file alone with a
fresh BOT_DB_PATH: test_share_page_layout 13 passed; test_share_page_full_info 11 passed; acceptance/uipolish4 32 passed;
test_w2_share 4 passed; test_sharebook1_regressions 19 passed; test_miniapp_font 12 passed; test_w5_web 9 passed;
test_small_share 4 passed; acceptance/gmap 27 passed (not edited: its asserts are kept hooks).

| file:line (approx.) | old assert | new assert | reason |
|---|---|---|---|
| test_share_page_layout:84-98 | class gal, >1/2<, class price, id v-can-1 | v-can-1 present, no v-list/v-so-sanh; 2+ img; 1/2; price then trieu in order | meaning kept |
| test_share_page_layout:100-122 | count class mc == 3; thead 4 th; th labels; back text | distinct #can-N in v-list == [1,2,3]; 3 header links; rent row 3 cells; each label has a row; back + Can 2/3 inside v-can-2 | meaning kept |
| test_share_page_layout:~130 | h1 Can cho chi Lan | title in v-list text, not in v-can-1 | meaning kept, no tag |
| test_share_page_layout:~137 | count class mc == 3 next to rented | cards [1,2,3]; data-rented=1 only on card 2; table 3 cells | meaning kept |
| test_share_page_layout:~160-175 | class bar; Goi ngay present/absent | word Goi present/absent with phone; tel: and https zalo kept | meaning kept (label may become Goi, Q5) |
| test_share_page_layout:~176 | regex .bar{env(safe-area)} in PAGE_CSS; body.style.paddingBottom | env(safe-area-inset-bottom) in inline+linked CSS; viewport-fit=cover | meaning kept; JS detail dropped |
| test_share_page_layout:~190 | PAGE_CSS has hex; one COLOR VARIABLES block; dark inside it | no hex in page after removing a COLOR VARIABLES block if any; CSS bundle has prefers-color-scheme dark; meta color-scheme | "PAGE_CSS has hex" contradicts Q1 - removed |
| test_share_page_layout:~215 | submitBooking(event,1,id), openReport(1,id) | listing id on page present, foreign id absent | meaning kept, no JS names |
| test_share_page_full_info:~129-299 (13 asserts) | h3 titles, p class loc, span k / b v pairs, ul/p desc order, symbol i-a-NAME, class price, chips-check | same facts read on visible text of v-can-N in order; icon use href before each amenity; each icon defined; h1 text | meaning kept |
| acceptance/uipolish4:~180 | /s/token?lang=code substring | a href /s/token?lang=code | meaning kept, stricter |
| acceptance/uipolish4:200-395 (Playwright) | .mc, .m, .mc[data-rented], .nn, .th, .rented-note, >1/3< | #v-list a[href^=#can-]; smallest element holding area + bedrooms; a[data-rented=1]; text-based lookups; 1/3 in v-can-1 text | meaning kept |
| test_w2_share:36,41,81 | count class dist == 3; single page no dist | each of 3 cards has label + floor number in order 3, 8, 12; 2-listing page of different buildings has no floor line | meaning kept (single page has no card) |
| test_sharebook1_regressions:349-351 | PAGE_JS has timeZone Asia/Ho_Chi_Minh, input.min=min, try/catch | form has name, phone inputs and note textarea | the date input is replaced by Q6 grid - VN-date rule moved to test_q6_grid_seven_days_three_bands_vietnam_clock |
| test_w5_web:104, test_small_share:33 | id="form-1" not in page | name="phone" not in page | meaning kept |
| test_miniapp_font:36-37 | len(font_urls(PAGE_CSS)) == 11 | page CSS bundle has font urls, all /static/v2/fonts/ and on disk | meaning kept; the 3-family rule is in test_q1_three_self_hosted_fonts (main has 2 families inline) |
| test_miniapp_font:112 | font-family Be Vietnam Pro in _page() | font-face of the bundle has Be Vietnam Pro | meaning kept |

Note for Codex: tests still call share._info_blocks, share._facts, share.amenity_icon, share._page directly; keep these
names (or keep thin wrappers) when redrawing.

## 8. Open questions

None. The five round-0 questions were answered on 08/11 (section 1 items 11-15).
