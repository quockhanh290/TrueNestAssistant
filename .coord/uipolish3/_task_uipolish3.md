# UIPOLISH3 - three mini app list-screen fixes (UI review 30/10, items 5, 6, 16)

Base: main a4992b1 (no change to webapp/static/v2 or db/share.py since bbb810e; line numbers below still hold).
Round 0 by the coordinator side (Sonnet). Status: READY FOR CODEX. Owner decided on 30/10: Q1 A, Q2 A, Q3 A, Q4 B,
Q5 A (see questions.md). Parts A, B and C below are all in scope. Rule G12 cross-check done 30/10 (see review.md in this folder).
Acceptance tests: .coord/uipolish3/tests/test_uipolish3.py (Claude owns it, rule R21: do not edit it).
Read /d/TrueNest/codex_rules.md first. Design rules: repo CLAUDE.md (no bottom button on list pages, add action
inside the content, no FAB, at most 2 taps from the hub to any usual action, the main question of a screen visible
in the first screen without scrolling) and docs/design/navigation-2026-10-17.md.

No backtick is used in this file on purpose.

## 1. Present state, read from code (file:line are on main bbb810e)

All paths are under webapp/static/v2/ unless stated.

### 1.1 Item 5: the add action is repeated

Screen Can ho (route /listings), pages-listings.js:
- line 109: a row "Them can" (UI.row with icon plus, action true) inside the group "Quan ly can". First control.
- line 117: a small soft button "Them can" with a plus icon, inside the count line (div tn-count, next to the
  total count). Second control.
- line 248: in the empty state of an empty inventory, a full button "Them can". Third control (only when the
  inventory is empty, so the empty screen shows three).
Measured in headless Chromium 390 x 844: with items 2 controls (tops 94 and 400), empty 3 controls (94, 400, 642).
Other places that offer the same action are other screens and stay as they are: pages-hub.js:18 (empty Today),
pages-more.js:731 (no listing matches a client), pages-tools.js:217 (no listing for posts), pages-static.js:18
(help text).

Screen Khach (route /clients), pages-lists.js:
- line 35: row "Them khach" in the group "Quan ly khach". First control.
- line 51: soft link "Them khach" in the count line (UI.countLine with UI.softLink), only when the list has clients.
- line 62-63: full button "Them khach" in the empty state (the count line does not render when empty).
Measured: with clients 2 controls (tops 94 and 414), empty 2 controls (94 and 426).

Nothing else in these two screens may be touched: the group rows Lich xem and Deal va hoa hong stay.

### 1.2 Item 6: the first card starts too low

Screen Can ho, order from the top, pages-listings.js:106-121 (heights measured at 390 px):
1. group title "Quan ly can" and three rows: Them can (line 109), Trang da chia se (110, to /shares),
   Bai dang san (111, to /tools/marketing). The group takes about 44 px of title plus 3 x 44 px.
2. a button "Chon de gui" (line 121, inserted before the search bar by insertAdjacentHTML; hidden in select mode).
3. search box and filter button (line 112-115).
4. chip row (id chips, line 116, fed by renderChips lines 140-163; quick chips Con trong, Pet friendly, Da thue).
5. count line (line 117) with the total and the second add button.
6. the cards.
Measured: first card top at 442 px of 844 (this is the number the acceptance test limits).
The two shortcut destinations are also in the navigation document docs/design/navigation-2026-10-17.md line 19
(Quan ly can: Them can, Trang da chia se, Bai dang san, then the board) and line 154 and 145.

### 1.3 Item 16: the card

Card renderer: ui2.js function listingCard (line 655 and on), shared by the list, the send picker and other lists.
- Missing strip: ui2.js:683 renders a div tn-lc__missing with the label "Thieu" and one chip per missing field.
  Fields come from the server (cardMissing ui2.js:693-700, API field quality_missing from webapp/api.py:151/226;
  labels gia, anh, phong ngu, WC, dien tich, tien ich, ngay trong). Each chip is a button that opens the edit
  form on that field (missingChip ui2.js:701-704, photo chip uses photos_deep_link). fitMissingChips
  (ui2.js:706 on) hides chips that do not fit and shows a "+N" link. Every card whose listing is not fully filled
  shows the strip, so in a typical list it repeats on every card.
  Where else the strip text exists: only this renderer. The detail screen has its own banner "Thieu thong tin"
  (pages-listings.js:444-448) and per-field "Chua ro" tiles; those are separate and stay.
  Old tests that touch the strip: tests/test_listing_card_fields.py:250-255 (counts tn-lc__missing-chip, edit
  field and path hooks, absence of the strip when quality_missing is empty).
- "Cung toa": the word is made on the server, db/share.py:54 (annotate_same_building, label "Cung toa" for
  listings of one building among the send-picker items). Delivered by webapp/api.py:964 in the response of the
  send-listings route. The page stores it in sendMeta (pages-listings.js:122) and merges it into EVERY card of the
  list, not only in select mode (pages-listings.js:132 and the card render), and ui2.js:681 draws it as a line
  with a building icon under the highlights. So it appears on the plain list as soon as two listings share a
  building name. Other uses: scripts/e2e/seed_data.py (seed only), test tests/test_w5_web.py:62-69 asserts the
  exact string. The bot and the public page /s/ do not use this label (searched all .py, .js, .html outside
  tests and .coord: only db/share.py:54 contains the string).
- "Pet friendly": pages-listings.js:94 (quick chip label, always visible in the chip row), :142 (active chip
  label), :208 (button inside the filter sheet, group Khac). Other occurrences outside the mini app list screen:
  none in the bot or in /s/ (only static mock files under stitch_ui/ and ui/, not shipped). The card itself shows
  the Vietnamese pet policy label from the server (ui2.js:663, labels.pet_policy), which is already Vietnamese.
  Hooks to keep: data-q pet on the quick chip, data-k pet on the active chip, id f-pet, API parameter
  pet_friendly (do not rename).

## 2. Target behaviour

### PART A - add action, exactly one control per screen (item 5)
A1. Screen Can ho shows exactly one visible control whose text or aria-label contains "Them can", both with
    items and with an empty inventory. Screen Khach shows exactly one "Them khach" control, with and without
    clients. DECIDED (Q1 A): with items the small soft button in the count line stays; the row in the top group
    (pages-listings.js:109, pages-lists.js:35) goes. With an empty list only the big button of the empty state
    stays and the count line is not drawn (Can ho: hide the count-line button when there are no items).
A2. The one control still opens /listings/new or /clients/new in one tap (no menu).
A3. No new bottom bar, no FAB, no new route.

### PART B - Can ho first screen (items 6 and 16 pet label)
B1. The two shortcuts Trang da chia se and Bai dang san become ONE line (two tappable parts side by side, for
    example two chips or one row with two links). Each destination stays one tap from Can ho and visible in the
    first screen without opening a menu or sheet, so hub to destination stays 2 taps (navigation rule). No third
    row. Which shortcuts remain is Q2.
B2. First listing card top at 360 px or higher up at 390 x 844 with 4 listings (measured 442 now). Allowed means:
    DECIDED (Q2 A): one line with two side by side parts for Trang da chia se and Bai dang san, and the button
    Chon de gui moves onto the same line as the search box or onto the count line. Computed from measured
    heights (group title 64-86, row 44, gap 12, search 56, chips 34, count 32, gaps 12): one shortcut line at 94,
    search at 150, chips at 218, count at 264, first card at 306. The test limit is 330 (306 plus 24 slack).
    If Chon de gui stays on its own line the card lands at about 354 and the test fails on purpose. Do not shrink tap targets below 44 px height for rows and 32 px for chips.
B3. The words "Pet friendly" no longer appear anywhere on the list screen, in the filter sheet or on the active
    chip. DECIDED (Q3 A): "Nuoi thu cung" (with Vietnamese marks). Hooks listed in 1.3 stay.

### PART C - card (item 16, decided)
C1 (Q4 B). The "Thieu" strip is gone from the card. In its place a small tappable mark sits on the photo with a
    number: the count of missing fields (same server list, quality_missing, same dedupe as cardMissing). Shown
    only when the count is above 0. One tap opens the edit form of that listing (/listings/<id>/edit), focusing
    the first missing field (reuse data-edit-field of missingChip; keep the photo deep link behaviour when the
    first missing field is photos if that is how missingChip works today). Remove fitMissingChips and the
    "+N" link since there are no chips left. Mark must be at least 32 px square tap area, below 60 percent of the
    photo width, colour only from tokens (a state or accent token). The word "Thieu" must not be drawn on the card
    outside the photo (an aria-label on the mark may say it). The photo badge photo_badge (ui2.js:683, class
    tn-lc__photo-badge) is a different thing: keep it, do not merge it with the mark.
    The detail screen banner and tiles are untouched.
C2 (Q5 A). The same-building hint is drawn on a card ONLY in select mode (after the button Chon de gui is
    tapped); on the plain list nothing is drawn even when the server sends the label. The text becomes
    "Cung toa voi can khac" (with Vietnamese marks). Change the server label in db/share.py:54 to that text, or
    keep the server label and map it in the page, but exactly one place owns the words. If the server text
    changes, tests/test_w5_web.py:68-69 must be updated by the coordinator.


## 2b. What the acceptance test reads (added after the G12 review; keep these, they are not renamed)
Hooks that already exist and stay: card element .tn-lc with attribute data-id, photo area .tn-ph, quick chip
data-q="pet", active chip data-k="pet", filter sheet buttons id f-pet and id f-apply, filter button with aria-label
starting "Bo loc" (with marks), the search input of type search, the button with the text "Chon de gui", the
cancel button of select mode ("Huy" with marks), the form row attribute data-row on the edit form, links with
href or data-go ending /shares and /tools/marketing, hooks data-edit-field and data-edit-path on the mark.
What the test checks, in words (so a different build of the same idea passes, a fake does not):
- Add: exactly one visible control with the text or label "Them can" (or "Them khach"), in all four states.
- Shortcuts: both destinations visible, on one line (tops within 6 px), side by side without overlap, each at least 32 px high.
- First card: top at 330 px or higher at 390 x 844 with 4 listings. Measured on main with the layout of B2 done by hand:
  354 px after the add row goes and the two shortcuts share one line, 306 px after the Chon de gui button leaves its own
  line. So 330 passes only if the button also leaves its own line. Search, filter, the pet chip and the Chon de gui
  button must all still be visible above the first card (no gain by hiding), chips and the button at least 32 px high.
- Pet wording: no "pet friendly" in any spelling (also pet-friendly, pet_friendly) on the list, on the quick chip, in the
  filter sheet (the sheet must really open and show the switch f-pet) and on the active chip; each of the three carries
  the key words "thu cung" (Nuoi thu cung). Applying the switch from the sheet must give the active chip.
- Missing mark: per card, the number on the photo equals the number of fields the server lists in quality_missing for that
  listing; a listing with an empty list has no mark; no strip, no field chip and no "Thieu" word outside the photo;
  the mark is smaller than 60 percent of the photo width and has a tap area of at least 32 px (checked by hit testing
  around its centre, so a bigger invisible hit area is fine, something covering it is not).
  Tapping it: first missing field is not photos -> the edit form of that listing opens with that field focused;
  first missing field is photos and the server gave a photo deep link -> that link is handed to Telegram (no route change needed).
- Same building: plain list shows nothing; in select mode both listings of one building show a hint that contains the
  words for "same building" and "with another listing", a listing alone in its building shows none; after Huy the hint is gone.

## 3. Files Codex may change
- webapp/static/v2/pages-listings.js
- webapp/static/v2/pages-lists.js
- webapp/static/v2/ui2.js (only listingCard, cardMissing, missingChip, fitMissingChips; part C)
- webapp/static/v2/app2.css (rules of the touched blocks only; colours only through tokens)
- db/share.py (only the label text, part C2)
- docs/design/navigation-2026-10-17.md (rows 19, 20 and the page map lines 130, 139, 145, 154, and the tap table if
  the shortcut line changes; keep every usual action at 2 taps)
Not allowed: webapp/api.py behaviour, other screens, bot code, tokens.css, any tests listed as Claude-owned.

## 4. Old tests that name these places (to be changed by the coordinator, not by Codex, and only with the check kept)
- tests/test_miniapp_u1c.py:19-25 test_hub_has_posts_row_before_tools: finds the string "to: '/tools/marketing'"
  in pages-listings.js and asserts the label 'Bai dang san' within 200 characters. Breaks if the row syntax is
  replaced by chips. Check to keep: the destination is reachable from Can ho.
- tests/test_miniapp_u1c.py:27-36 reads the navigation document: row 38 and 39 must end with "| 2 |" and contain
  "Trang chinh, dong Bai dang san", and the doc must contain two fixed phrases. If the shortcut becomes a chip the
  phrase "dong" in the document must change with it.
- tests/acceptance/uipolish1/test_uipolish1.py:192-210 spacing of the Chon de gui button against the group above
  and the search bar below. Breaks or needs the new neighbours if Chon de gui moves.
- tests/acceptance/uifix/test_uifix.py:201-343 and tests/acceptance/multi/test_multi_ui.py:54-126 and
  tests/acceptance/multi/mt_harness.py:703-704 tap the text "Chon de gui". Safe as long as the text stays.
- tests/acceptance/groupc/test_gc_v1_booking_taps.py:130-134 clicks "Them can" inside the booking form
  (a different screen). Not affected, but listed because it greps the same text.
- tests/test_small_miniapp.py:64 expects "Them can dau tien" in a branch (hub empty state). Not affected.
- tests/test_listing_card_fields.py:250-255 (counts tn-lc__missing-chip, edit-field hooks, absence of the strip when
  quality_missing is empty): WILL BREAK with C1 (decided). Check to keep: edit path and field hook exist on the mark,
  no mark when nothing is missing.
- tests/test_w5_web.py:62-69 asserts the exact server label "Cung toa": WILL BREAK if the server text changes (C2).
- Not found by search: any old test that names "Pet friendly" in a test file (search of tests/ found none).

## 5. Gates for Codex before handing in
- Run the acceptance file and every test listed in section 4 that is not Claude-owned (R26).
- Search the touched files for hex colours, window.Telegram, fetch( : none new.
- Take 390 px pictures of Can ho (with items, empty) and Khach (with clients, empty) and attach the measured top
  of the first card.
