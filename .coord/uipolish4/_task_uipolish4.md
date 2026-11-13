# UIPOLISH4 - public client page /s/<token> (UI review 30/10, item 7). Base main a4992b1 (no change to share.py or share_text.py since bbb810e). G12 cross-check done 30/10, see review.md in this folder.

Owner decisions already fixed: the page follows the language chosen when the link was sent and has a
switch; /s/ has its own look, different from the mini app (decisions 18/10 and 19/10). Do NOT touch
translate.py: lane POSTLANG4 will show the Vietnamese description plus a label when a translation is
missing; treat that as the coming state and do not design against it.

Files you may edit: webapp/share.py (HTML + PAGE_CSS), webapp/share_text.py (only to add short
fixed strings if needed), and tests listed below. Nothing else. Acceptance test (read-only for you, rule R21):
.coord/uipolish4/tests/test_uipolish4.py, to be copied by the coordinator to tests/acceptance/uipolish4/.

## Current state (measured on main, 390 px headless Chromium)

1. Language bar. share.py render_share_page builds the bar at about lines 1108-1113: a nav with class
   "langs" holding plain links for every language EXCEPT the current one (NATIVE minus lang). PAGE_CSS
   (starts about line 740) has NO rule for .langs at all, so the nav is unstyled: first link at x=0,
   no margin, the bar sits above the header. Because the current language is skipped, a Vietnamese page
   shows English / Korean / Chinese / Russian and never "Tieng Viet"; on an English page Vietnamese
   appears but English does not, and nothing says which one is current. Measured: 4 links end at
   x=165 of 390, so 5 links fit on one row.
2. Card sub line. _compact_card (share.py about lines 448-487) joins bedrooms, area, area label and
   the availability label into one span class "m" (about lines 457-467). CSS rule ".mc .m" (about line 814)
   sets white-space:nowrap, overflow:hidden, text-overflow:ellipsis. Measured width available 202 px;
   the text "3 PN, 72 m2, Ngu Hanh Son, Tu 15/01/2027" needs 240 px, the English one 252 px, so the end
   (the availability) is replaced by an ellipsis. A short one ("2 PN, 72 m2, Son Tra, Trong ngay") fits.
3. Rented card. _compact_card about line 477 adds a small element class "rented-note" with the long
   sentence (share_text rented_note = status + " - " + contact sentence), and share.py CSS about line 832 gives it
   background var(--tile): measured rgb(239,239,244) light, rgb(14,22,33) dark. Also the whole card is
   dimmed (.mc[data-rented] opacity .68) and a pill "pill-rented" already shows the status.
4. Photo count. _compact_card about line 455 builds " - N anh" (Vietnamese hard-coded, so an English
   page shows "Home 1 - 3 photos" through the fixed-string translator) and prints it in the head line
   next to "Can N". The detail gallery counter "1/N" (_detail, about line 567) is a swipe aid and stays.

Colour rule: share.py keeps its own CSS, but hex values are allowed ONLY inside the block between
"COLOR VARIABLES START" and "COLOR VARIABLES END" (copied from webapp/static/v2/tokens.css). New styles use
the existing variables (--bg --tile --ink --muted --line --brand ...). No new hex, no new colour.
tests/test_share_page_layout.py already checks this; keep it green.

## Target behaviour

A. Language bar: shown at the top inside the same side gutter as the cards (at least 12 px, use 16 px
   like .cards), nothing past the right edge at 390 px, on list pages and on one-listing pages.
   It lists ALL five languages in NATIVE order; exactly one item carries aria-current="true" and it
   is the page language; the current one is also visibly different (not by colour alone: weight or
   underline). The other four stay links to /s/<token>?lang=<code>; the current one may be a span.
   Tap target at least 32 px high. DECIDED (owner 30/10, Q2 A): one row of five chips directly under the TrueNest header line, side margin
   like the cards; current chip bold (weight >= 600) and underlined; all five on one row at 390 px.
B. Sub line: never cut by an ellipsis. DECIDED (Q3 A): wrap to at most 2 lines
   (white-space:normal, no ellipsis, e.g. line-clamp is NOT allowed since it adds an ellipsis), keep every data item;
   a short line stays on one line.
C. Rented card: no filled block inside the card except the thumbnail and the small pill. The status
   remains readable in the page language (share_text rented_status). DECIDED (Q1 A): keep the contact sentence in the rented-note element as plain muted text with a
   transparent background; the card stays slightly dim (opacity between 0.3 and 1, keep .68).
D. Photo count: remove the " - N anh" text from the card head for every language. Keep the thumbnail.
   Do not change the _detail gallery counter. Remove the hard-coded Vietnamese string, do not translate it.


## Hooks and meaning the acceptance test reads (added after the G12 review)
Class names and attributes that stay as they are today (not renamed): card .mc, sub line .m, head line .nn, thumbnail .th,
status pill .pill, rented hint .rented-note, attribute data-rented on a rented card, the header element of each page.
The language bar is found by what it shows (the five native names), not by class or tag. Meaning checked:
- Bar: all five native names, in the order of share_text.NATIVE, each item at least 32 px high, all on one row (tops within 3 px),
  under the TrueNest header line, first item at least 12 px from the left and last at least 12 px from the right at 390 px.
  Exactly one item has aria-current "true" (or page) and it is the page language; it is the only item that is both bold
  (weight 600 or more) and underlined; the other four are links (a) whose href holds the token and lang=<code>.
- Sub line: no ellipsis, no line clamp, nothing clipped sideways or at the bottom (so a fixed height with hidden overflow
  fails), at most 2 lines for the long example (one line is fine if it fits), exactly one line for the short example.
- Rented card: no element inside it except the thumbnail and the pill has a background colour or image; the rented hint
  stays with a transparent background; card opacity stays between 0.3 and 1.
- Photo count: the same two homes with photos 3,1 and then 1,3 give identical card text (thumbnail aside) in all five languages.

## Out of scope
Detail page layout, compare table, booking/report forms, translate.py, mini app files, tokens.css.

## Old tests that will change (checked by Grep over tests/)
- tests/test_small_share.py line 41 (contact sentence in the page): stays green, the sentence is kept.
- tests/test_small_share.py 32/40/42, tests/test_w5_web.py 103, tests/test_share_page_layout.py 243:
  assert the status word (rented status) is in the page: stay green as long as the pill stays.
- tests/test_share_page_layout.py hex rule (HEX outside the colour block) must stay green.
- No old test greps the langs nav, the .m line, or the photo count on the share card (Grep done).
Run before submit (R26): every test file that mentions share.py, render_share_page or share_text
(tests/test_share_*.py, test_small_share.py, test_w2_share.py, test_w5_web.py, test_sales_flow_fixes.py,
test_aitrans1.py, test_sendlink_lang_migration.py, tests/acceptance/send_share_link, b12map) plus the
new acceptance file.

## Acceptance
.coord/uipolish4/tests/test_uipolish4.py: 32 cases; on main a4992b1 24 red, 8 green (guards). After the work all 24
must pass. Measured by Chromium on the real rendered page (playwright is already in the repo).
Questions Q1-Q3 are answered (A, A, A); questions.md is closed. R26 run on a4992b1 before the change:
all listed old share test files green.
