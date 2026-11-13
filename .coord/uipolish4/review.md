# UIPOLISH4 - G12 cross-check log (Sonnet, 30/10)

Result on main a4992b1: before 19 red / 8 green (27 cases); after 24 red / 8 green (32 cases). Red reasons read: no current language in the bar,
ellipsis on the sub line, grey rented-note, photo count in the head; none is an environment error.
Simulation: a rewritten HTML (five chips, wrap CSS, transparent note, count removed) made all 32 pass. Fakes tried: sub line clipped by a
fixed height with hidden overflow, and every chip bold and underlined: both were caught (7 red).

Changes
1. Language bar finder: the old one only collected a, button, role items. The spec allows the current item to be a span, so a correct
   build would have failed on names. The bar is now found by its five native names, items are the outermost element with exactly one
   name (links first). No dependence on class langs or on header.top (now plain header).
2. Lists test: order of the five names by position equals NATIVE; current by aria-current true or page; the four others must be A elements
   whose href holds the token and lang=<code> (the old guard only grepped the HTML string).
3. Chip test: the old leaf filter measured an inner span (height under 32 for padded chips, false red) and read bold and underline from
   one node. Now: weight from the text leaf, underline from the item, its ancestors up to the bar or its children; only the current item
   may be bold and underlined (all-bold fake fails); rows within 3 px.
4. Sub line: the old check passed a fix that wraps but clips the second line (overflow hidden, small height) and passed vacuously when .m
   was missing. Now clipped sideways or at the bottom, ellipsis, line clamp or nowrap overflow all fail; at least one real sub line must exist.
   Lines are counted from the text rectangles. The wrap test no longer demands that it really wrapped (a build that fits one line is allowed);
   it demands 1 to 2 lines and that the date is still there. The short example must be exactly 1 line (replaces a fragile 1.5 x line-height).
5. Rented: pill detected by closest (a child of the pill was counted), background images count as a fill.
6. Photo count: the head regex only caught vi and en words and only in .nn. New test_photo_count_does_not_change_card_text compares the card text
   of the same homes with 3,1 versus 1,3 photos in all five languages; any wording anywhere on the card is caught. Old test kept.
7. Photo guard: replaced the raw HTML match on the class th with a match on the first photo URL of each listing in an img tag.
8. Base hash updated.
Spec: counts (32 cases, 24 red / 8 green), base hash, section listing hooks and the meaning checked.

Known gaps left
- Class hooks .mc .m .nn .th .pill .rented-note data-rented stay by spec; renaming them would make some tests red or vacuous.
- Detail page language bar spacing uses the same finder; the compare table and forms are untouched and untested here.
- No test that the bar uses existing colour variables (test_share_page_layout covers hex).
- Chromium here has no network: fonts fall back, so the wrap result at 390 px is measured with fallback fonts.
