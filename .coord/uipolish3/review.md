# UIPOLISH3 - G12 cross-check log (Sonnet, 30/10)

Result on main a4992b1: before 13 red / 4 green (17 cases); after 16 red / 5 green (21 cases). Red reasons read, all are the
missing feature (two add controls, 442 px, English label, strip still drawn, no mark), none is an environment error.
Simulation: a scratch DOM surgery that builds a correct part C (mark with number, strip removed, edit attributes) made the 4 part-C
tests pass, including the photo deep link recorded by the Telegram stub and the focus on the first missing field (scratch file not kept).
Threshold 330: measured by hiding rows on main: 442 -> 354 (add row gone, shortcuts one line) -> 306 (Chon de gui off its own line).
Matches the spec arithmetic (306 plus 24 slack); 330 passes only if the button also leaves its own line. Reasonable.

Changes
1. test_shortcuts_on_one_line: empty pass when a shortcut was missing (tops list of 1 gave max-min=0). Now both must exist,
   not overlap, side by side, each at least 32 px high (spec B2 tap size).
2. New test_first_card_gain_does_not_hide_the_tools: 330 could be met by hiding the search, chips or the select button with CSS.
   Search, filter, pet chip and select button must be visible above the first card, chip and button at least 32 px.
3. Pet label: regex covers pet-friendly and pet_friendly; each of the three places must carry the Vietnamese key words (thu cung);
   the filter sheet branch is now proven reached (f-pet visible); new test_pet_filter_via_sheet_makes_active_chip
   (apply from the sheet gives the active chip, hooks kept).
4. Missing mark, the biggest fixes:
   a. test_card_missing_mark_opens_edit_form used harness listings whose first missing field is photos. By spec C1 that mark opens the
      bot photo link, not the edit route, so a correct build would have been red. Fixture now has 4 photos and misses area, amenities, WC.
   b. Mark number must equal the count the server lists (api.listing_summary quality_missing), per card, over three cards (0, 1, 3 missing);
      the complete card has no mark (this is the missing gap: no mark when complete). Fixture drift is asserted.
   c. Strip check also looks for field chips (data-edit-field outside the photo) and the label pattern of chips, so removing only the
      word Thieu fails.
   d. Tap area 32 px by hit test around the mark centre (an invisible bigger hit area is fine, a covered mark is not).
   e. Edit test also asserts the first missing field row is focused (data-row, existing form hook).
   f. New test_card_missing_mark_photo_first_keeps_bot_link (spec: keep deep link behaviour). Not runnable green on main by nature;
      verified green with the surgery simulation.
5. Same building: three listings (two share a building, one alone); asserts per card (both shared cards have the hint with the words
   for same building and with another listing; the lonely card has none); new test for the hint going away after Huy.
   Select mode cancel is found by label; fails loudly if absent (no skip).
6. Plain list hint check kept on whole view text (user-visible).
7. Backtick removed from a comment; base hash updated.
Spec: added section 2b (hooks the test reads, what each test checks in words), updated status line.

Known gaps left
- Class hooks .tn-lc, .tn-ph and data-id are read by the test (written in spec 2b).
- Dark mode, token-only colours of the mark and the pixel look are not tested here (gate: hex scan and screenshots by Codex).
- Whether Chon de gui sits on the search line or the count line is not forced, only that it is above the first card.
- Harness cannot start the real bot; the photo deep link uses a fake BOT_USERNAME set by the test.
