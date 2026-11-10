# RENTERUI3 spec - renter Compare view on mock B (flat)

Round 0 by Opus, 09/11/2026, worktree TrueNestRUI3 (branch renterui3, base c6e81c8 = RENTERUI2 code, pre-gate).
Acceptance: tests/acceptance/renterui3/test_renterui3.py (strict xfail "RENTERUI3"), guards
test_renterui3_guards.py (NOT xfail, green today), harness rui3_harness.py, mutations MUTATIONS.md.
Codex reads D:\TrueNest\codex_rules.md first. Frame, DOM habits, harness and the flat rules come from
_spec_renterui2.md (sections 5, 6, 8c P7/P7b). Repo rules: CLAUDE.md.

ORDER: coded after RENTERUI2 passes its gate. If the RENTERUI2 gate changes pages-offers.js, rebase first and set
RUI2_REF in rui3_harness.py to the new RENTERUI2 head (one line, coordinator).

Mock: UI/mock-renter-2026-11-08/c/s8-compare-B.html + c/group.css (direction B, owner 08/11). The mock casts shadows
(--sh-card); P7 (owner 08/11) wins: no shadow, flat cards, no card inside a card.

## 1. Owner decisions and the test that encodes each

1. ONE bottom button on Compare (owner 09/11): "Book viewings for N homes" = main's btn_schedule_n with N = number of
   picked schedulable homes (pages-offers.js buttons(), unchanged). The mock's "Shortlist 2" + "Contact 2" pair is
   NOT built. Tap = main confirmContact (POST /shortlist {keys}, then /schedule/<rid>).
   Guard: test_owner_compare_keeps_one_bottom_button_book_n_that_sends_the_picks; xfail
   test_c5_the_pick_sits_on_the_photo_and_ticks_into_book_n.
2. COMPARE 31/10 kept: contact only records intent (no number before CB3; no tel/zalo/t.me on Compare);
   x/5 = the renter's own fit (API fit_text + fit_reason_text, never computed in JS); 3-tap exception (tick, button,
   confirm on the schedule page) unchanged; the "cheaper" row stays driven by the API (row only when the API sends
   offer_row_negotiate; value cheaper_short or a dash). Gone homes stay, faded, with their label, and cannot be picked.
   Tests: test_c2_the_negotiate_row_shows_only_when_the_api_sends_it, test_c5_a_gone_home_keeps_its_card...,
   guards::test_p5_compare_shows_no_mock_only_data; old tests compare/* and cb3 (viewing status in compare).
3. P7 flat (owner 08/11): test_c6_compare_is_flat_cards_without_shadow_or_card_in_card[light, dark].
4. R25 keep: the list view and the in-app detail render byte-identical to RENTERUI2 (guard
   test_r25_offers_list_view_and_home_detail_are_identical_to_renterui2); filter, Skip, Undo, sheet, request-more,
   view switch, summary pills and every API call unchanged.

## 2. Files

Touched: webapp/static/v2/pages-offers.js (compareView, row, cell and new helpers for the B card and the glance only;
picture()/fitLabel() may be reused, not changed - the sheet uses them), webapp/static/v2/offers.css (compare rules),
webapp/static/v2/renter.css (only if a shared piece is missing), webapp/static/v2/ui2.js (only ADD an icon if one is
missing), renter_text.py (ADD two keys, item 3.4). Nothing else (guard test_lane3_touches_only_its_files).
No server or API change: every value the view shows already comes from GET /api/renter/offers/<rid>.

## 3. Presentation decisions (taken in this spec, not owner questions)

1. Layout (mock .b-scroll/.b-card): [data-compare-scroll] = a horizontal scroll box with scroll-snap-type x; inside it
   [data-compare-table] = the track (16 px gutter); one card [data-compare-col="<home key>"] per active (not skipped)
   home in API order, 150-200 px wide (mock 184), so the second card is cut by the screen edge (it shows there is
   more; this replaces main's offer_scroll_hint line, which is no longer drawn - the key stays in renter_text).
   [data-compare-end] stays after the scroll box.
2. Card head: photo (thumb, or [data-photo-empty] block) with the pick button [data-select-home=key][aria-pressed]
   ON the photo (top right, >= 28 px, mock .pick: tick when pressed, "+" otherwise; only when home.selectable);
   under the photo the accent price strip [data-price] (price_text, Space Grotesk, tabular-nums, background an
   accent/primary token, as the list cards); then title, broker name (user icon) and area_label. The tap target
   [data-home=key] (photo/title area, not the pick) opens main's sheet. Gone: status_text in [data-home-status] on the
   card (faded), no pick; viewing state in [data-home-status][data-viewing-status] as main.
   No availability chip on the photo: the mock's colour (open / soon) would need a rule the API does not send;
   availability stays in its row.
3. Rows inside each card, in this order: price, fit, size, rooms, deposit, furnishing, pets, available, then negotiate
   when the API sends offer_row_negotiate. Each row = [data-row=<kind>] with an icon svg, [data-row-label] (text
   offer_row_<kind> from the API texts) and [data-row-value] (price_text, fit_text + " · " + fit_reason_text,
   area_text, rooms_text, deposit_text, furnishing_text, pet_text, available_text, cheaper_short or a dash; a cheaper
   value keeps [data-cheaper]; the negotiate row keeps data-row-negotiate). The broker row and the area row of main
   move to the card head (item 2). Best: [data-best] on the ROW element where the API "best" lists the home
   (price -> best.price, fit -> best.fit, size -> best.area), tinted var(--st-open-bg) with a tick svg; nowhere else
   (owner 09/11, Q-A: only these three). Count of [data-best] = sum of the API best lists (old test_best_cells... keeps this).
4. Glance (mock .glance) = the main answer: [data-glance][data-q="main"] above the cards with two tiles
   [data-glance-item="price"] (label offer_glance_cheapest, price_text and title of the FIRST key of best.price) and
   [data-glance-item="fit"] (label offer_glance_best_fit, fit_text and title of the FIRST key of best.fit). A tile is
   left out when its API list is empty. Choosing the first key of an API list is display, not a rule (R24).
   POL1 (owner approved the clean-up direction 10/11/2026): the price tile also shows the broker name of that home on a second small line
   ([data-glance-broker]); the fit tile is unchanged.
   New text keys, ADDED lines only (same way as offer_pick_home: OFFER_KINDS = OFFER_KINDS + (...)):
   offer_glance_cheapest en "Cheapest", vi "Rẻ nhất"; offer_glance_best_fit en "Best fit", vi "Hợp nhất" (words of the
   approved mock); ru/zh/ko translated, each different. No [data-best] inside the glance.
5. The best legend (offer_legend_best) stays, under the cards (mock .legend).
6. Kept above the view as RENTERUI2 draws it: read-only strip, summary pills, filter buttons, view switch (mock .seg
   restyle is allowed but [data-view-switch] stays), save error, intent saved, Undo, request-more. No page head
   "Compare / 3 homes from your brokers" (no API text; the Telegram header shows offer_title).
7. Four states: Compare is a view of Offers once data is ready; loading / empty / network / session / missing are
   the Offers states of RENTERUI2 (tests/acceptance/renterui2 test_b13_offers_states...). Nothing new here.
8. First frame (390x844): with one home picked, the glance and the first card's price strip end above the bar.

## 4. Mock block -> code

.seg -> [data-view-switch] pair (kept). .glance -> [data-glance] (3.4). .b-scroll/.b-track -> [data-compare-scroll]
/[data-compare-table]. .b-card -> [data-compare-col]. .b-hero + .pick -> photo + [data-select-home]. .b-strip ->
[data-price]. .b-title -> title + broker + area_label. .b-rows/.b-row -> [data-row]. .is-best -> [data-best].
.legend -> offer_legend_best. .actionbar -> main's single Book N bar (owner 1.1). Mock-only data not built: mock
names (Kevin Do, Linh Tran), "Free 7 Nov" chip, "Shortlist 2" / "Contact 2", best marks on rooms/deposit/pets/available.

## 5. DOM contract (tests read these; class names are free)

Kept: [data-offers-page], [data-view=compare], [data-view-switch], [data-compare-scroll], [data-compare-table],
[data-compare-col], [data-compare-end], [data-row-label], [data-best], [data-row-negotiate], [data-cheaper],
[data-select-home][aria-pressed], [data-home], [data-home-status], [data-viewing-status], [data-home-sheet].
New: data-compare-col="<key>", [data-row=<kind>] > [data-row-label] + [data-row-value], [data-price] inside each card,
[data-photo-empty] for a home without photo, [data-glance][data-q="main"] > [data-glance-item=price|fit]. Exactly one
[data-q="main"] inside the compare view.

## 6. Must not happen

1. A hex, rgb(a) or hsl(a) colour in pages-offers.js or offers.css (guard).
2. A second bottom button, a Shortlist/Contact bar, a tab bar or a FAB.
3. A best mark, score, price range or count computed in JS (R24).
4. A changed list view or detail (guard), or a changed API call / payload.
5. A shadow, or a card inside a card (allowed inside a card: photo, pick, price strip, best rows, chips, icons).
6. A number, tel:, zalo or t.me link on Compare.

## 7. Old tests that read the compare markup

Rewritten in round 0 by meaning (green on today's code, run each file alone with its own BOT_DB_PATH):

| test | old assert | new assert | reason |
|---|---|---|---|
| compare/test_compare_ui.py::test_the_table_scrolls_inside_its_own_box_with_the_label_column_pinned | first [data-row-label] stays at the left edge after scrollLeft=200 | after scrollLeft=200 a [data-row-label] with offer_row_price is inside the box | B has no pinned label column: a label on every row of every card |
| compare/test_compare_more.py::test_the_table_has_a_row_for_each_criterion | labels incl. offer_row_area, >= 9 labels | 8 labels (no area row) + every home's area_label and broker name in the table, >= 8 labels | B moves area and broker into the card head |
| compare/test_compare_gate_new.py::test_every_column_stays_on_one_line_and_none_is_empty | read '.offer-compare__row--head' | read [data-compare-col] inside [data-compare-table]; no empty column; <= 24 px after the last (16 px gutter) | class name is free; B has no head row |
| renterui2/test_renterui2_guards.py::test_r25_compare_view_is_byte_identical_to_main | outerHTML == main | same column count, picks (key + aria-pressed), [data-home] keys, [data-best] count, table hooks as main | lane 3 redraws the markup; behaviour stays |

Checked, no conflict (keep reading kept attributes): compare/test_compare_ui.py (switch, every home, best count,
bottom button alone/full width, [data-compare-end], no sideways page scroll), test_compare_round4.py (scroll kept on a
far tick via [data-compare-col] [data-select-home]), test_compare_cheaper.py ([data-row-negotiate] 0 / present),
cb3/test_cb3_ui.py, cb3/test_cb3_gate_r4.py (viewing status in compare), c2/test_c2_ui.py (switch stays).

## 8. Owner answers 09/11 (were Q-A, Q-B)

Q-A (owner 09/11): keep the three API best marks of main (price, fit, size); no new rule. Section 3.3 and test_c3
stand as written.
Q-B (owner 09/11): DO as the mock. When the Offers answer has fewer than 2 comparable homes - API summary.shown < 2
(not gone, not skipped, after the filter; read from the API, never counted in JS, R24) - the compare view draws no
glance, no cards, no table, only a state block [data-compare-empty][data-q="main"] inside [data-view=compare]: svg
icon, h2 offer_compare_empty_title, p offer_compare_empty_body, button [data-compare-back] offer_compare_back that
switches back to the list view (picks kept, nothing saved). No bottom button while this state is shown, even with a
pick ("Book viewings for 1 home" is not offered on Compare). The view switch stays visible.
New texts, ADDED lines only (OFFER_KINDS = OFFER_KINDS + (...)), 5 languages, each different:
offer_compare_empty_title en "Nothing to compare yet", vi "Chưa có gì để so sánh" (mock words);
offer_compare_empty_body en "Comparing needs at least 2 homes.", vi "So sánh cần ít nhất 2 căn." (the digit 2 in every
language; the mock's "your brokers have sent only 1" is left out because a filter or Skip can also leave one home);
offer_compare_back en "Back to homes", vi "Về danh sách căn".
Tests: test_qb_one_home_compare_says_it_needs_two_and_goes_back_to_the_list,
test_qb_skipping_down_to_one_home_shows_the_state_two_homes_show_the_cards, test_qb_texts_exist_in_five_languages.
Old tests: none pins a one-card compare (every old compare-view test uses 2+ homes; gate_new count=2 keeps the
cards), so none rewritten for Q-B.

## 9. Test counts (round 0)

test_renterui3.py: 20 strict xfail (17 + 3 Q-B) (red today with AssertionError under --runxfail). test_renterui3_guards.py: 7
green. Rewritten old tests: 4 (section 7).
