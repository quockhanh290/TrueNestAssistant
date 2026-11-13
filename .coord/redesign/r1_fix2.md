REDESIGN R1 — fix round 2 (coordinator, 05/11 ~19:00 Calgary)

Measured on the tree in the real app at 390px. Left and right edges of the blocks:
- Hub: `.tn-rows` (Hôm nay, nav) = 16–374. `.tn-grp` (Khách cần căn) = 32–358.
- Listings: `.tn-search` = 16–322 (+ filter button to 374). `.tn-seg` and `.tn-grp` = 32–358.
- Matches: `.tn-grp` = 32–358.

Cause: `.tn-page` already has `padding: 0 16px`. app2.css line 732–734 copied the mock's own gutter (mock.css `.grp { margin: 0 16px }`, `.seg { margin: 4px 16px 0 }`, whose page has no padding). The result is a 32px gutter on those blocks.

Fix:
1. Inside `.tn-page`, every new redesign block must sit on the same 16px gutter as the existing blocks (`.tn-rows`, `.tn-search`, section titles).
   - Remove the horizontal mock gutter from `.tn-grp`, `.tn-seg`, `.tn-detail__hero`, `.tn-facts`, and any other `tn-` rule that copied `16px` side margins or padding from mock.css.
   - Re-derive the text insets that were tuned for a padding-less page (`.tn-cnt` padding 22/30, `.tn-hint` 30, `.tn-dh` 16). Section labels and counts must line up with the text inside the rows, as in the mock.
   - Check every screen: hub, listings (all 3 segments), select mode, matches, detail (Premium + Free), share pages, and the 4 states.
2. Detail: the "Hoạt động" heading still peeks above the bottom bar in the first frame (fix round 1, item 3). Nothing may sit visible between the end of the work group and the bar. Either the gap pushes the reference sections below the fold, or the bar area covers them. Measure: in the 390x844 first frame, no text box intersects [bar top − 16px, 844].
3. Detail hero: a white strip runs across the top of the image under the "Điểm AI" badge. Find the element and remove it.

Same rules as before. No probe scripts and no HTML dumps. `pytest tests/acceptance/redesign -q` must stay at 32 passed. Run the R26 files once at the end. Report the exact counts.

Also from your fix-round-1 report:
4. The 3 old tests that fail on their own (test_miniapp_rows_plain_icons, test_miniapp_u1c, test_quality_tip): read each one. Fix the test only where its idea still holds under the spec. Otherwise fix the product. Name the spec §10 line when a test is retired.
5. trialfix2: run those files alone in one process and give the count. If they are green alone, give the exact cause of the shared-run failure. Do not change them.
6. pregate C6, C8 and C9: fix every item that the R1 diff introduced. For an item that was already on e057afb, prove it with `git show e057afb:<file>`.
7. Do not revert CLAUDE.md. The coordinator edits it.
