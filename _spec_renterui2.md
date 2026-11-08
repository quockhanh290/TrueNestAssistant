# RENTERUI2 spec - renter mini app hub, Offers list and home detail on mock B

Round 0 by Opus, 08/11/2026, worktree TrueNestRUI2 (branch renterui2, base 8903e45 = main 91ef1b2 + RENTERUI1 round 0).
Acceptance: tests/acceptance/renterui2/test_renterui2.py (19 tests, strict xfail "RENTERUI2"), guards
test_renterui2_guards.py (5 tests, NOT xfail, green today), harness rui2_harness.py, mutations MUTATIONS.md, picture
gate shots_check.py (closing round only). Codex reads D:\TrueNest\codex_rules.md first.

ORDER: RENTERUI2 is coded only AFTER RENTERUI1 is on main. It reuses RENTERUI1's shared frame file
webapp/static/v2/renter.css and the variables RENTERUI1 adds to tokens.css (--acc-*-soft, --r-photo, --r-sheet,
--r-chip, --t-price-xl/-l/-m, --t-h1, --t-h2, --sh-card, --sh-bar, --c-photo-fallback, --c-overlay, --bar-h; see
_spec_renterui1.md section 2.1). Lane 2 adds only what is missing, never renames lane 1 names. Rebase on main first.

Mock: UI/mock-renter-2026-11-08/b/s6-hub-B.html, b/s7-offers-B.html, b/s7b-home.html, b/group.css, _base/base.css.

## 1. Owner decisions and the test that encodes each (R10, R19)

1. P1 look B (owner 08/11): light grey page, rounded cards inset 16 px, photo inside the card, price strip in an accent
   colour under the photo, icon spec grid; colours only through tokens; three self-hosted fonts.
   Tests: _framed() inside test_p2_hub_rows..., test_p2_hub_today..., test_p3_offer_cards..., test_p4_detail_price...;
   accent check (computed background equals a computed accent / accent-soft / primary token) in the same tests;
   Space Grotesk on [data-price]; test_p1_index_links_shared_renter_css_after_tokens_and_no_hex_in_lane_files;
   picture gate C3, C5.
2. P2 hub rows (owner 06/11 + 08/11): rows Offers, Viewings, My request, Kho, Privacy and profile in that order; "Who
   has your number" is NOT on the hub (it lives in Privacy, lane 5); no bottom button; Back hidden; Today kept as main.
   The rows are exactly the API rows of GET /api/renter/me (renter_hub.py:177-189; Kho only when the stock has a
   matching home, item 13 (Q6). Tests: test_p2_hub_rows_are_the_api_rows_in_one_b_card_and_open_their_page (kinds,
   order, data-go = API path, nothing else on the hub, 1 tap opens Offers), test_p2_hub_today_is_the_main_question_with_no_bar_and_no_back.
   The "Booked viewings" card of mock s10 belongs to lane 4: not built here.
3. P3 Offers (owner 06/11 exception, 31/10 compare): cards per mock B, filter + Skip + Undo + per-home row
   Shortlist / Skip kept; behaviour and API exactly as main (R25), only the look changes. Tests:
   test_p3_offer_cards_follow_b_and_keep_every_home, test_p3_first_card_answers_the_main_question_in_the_first_frame,
   test_p3_shortlist_and_skip_in_the_card_row_keep_main_behaviour; old c2/compare tests keep filter, Undo, sheet, bottom
   button "Book N" (pages-offers.js:342-346). The compare view stays byte-identical to main:
   guards::test_r25_compare_view_is_byte_identical_to_main.
4. P4 detail: the main question (price + action) inside the first 390x844 frame above the bottom bar; one main
   action. Tests: test_p4_detail_price_is_the_main_answer_in_the_first_frame, test_p4_detail_spec_grid_chips_and_every_main_fact,
   test_p4_detail_contact_card_says_contact_is_hidden_and_has_no_link. The bottom action is item 8 (Q1).
5. P5 no mock-only data: market price 17M / median / +18%, x/5 scores not sent by the API, second broker name, Kevin,
   Anna, "Picked by", "Approximate area" map (home_page sends no map). A fit text "Khop x/5" IS real API data
   (renter_offers.py:366, owner 31/10) and stays. Tests: _no_mock_data() in test_p3_offer_cards... and
   test_p4_detail_spec_grid...; guards::test_p5_no_mock_only_data_on_the_three_screens.
6. P6 /kho, /request, /history later: not touched. guards::test_p6_and_other_lanes_files_untouched (also app2.css,
   pages-schedule.js, api.py owned by other lanes) and guards::test_r25_privacy_and_history_pages_are_identical_to_main
   (/me/privacy is lane 5).
7. Older binding decisions: CLAUDE.md A1 (hex only in tokens.css), A3 (Back hidden on hub, at most 2 bottom buttons,
   hub without bottom bar, Offers button-row exception 06/11), B13 four states (tests test_b13_*), A15 fonts; 2C 06/11
   (hub = Today + rows, Skip only hides for the renter, with Undo); COMPARE 31/10 (no contact before CB3: no tel/zalo/t.me
   on the detail, test_p4_detail_contact_card...); ME-MULTI picker 07/11 stays above the rows (tests/acceptance/memulti).
8. Q1 detail bottom button (owner 08/11). Exactly ONE bottom button on the detail, the main one, text key
   offer_pick_home (new in renter_text.py, five languages: en "Choose this home", vi "Chon can nay" with marks). Tap:
   go back to /offers/<rid> list view with this home ticked; earlier picks of the same request stay ticked; nothing is
   saved - the renter sends with the list's "Book N" as today (pages-offers.js:342-346, POST /shortlist with keys). No
   server change. How (spec decision): pages-offers.js keeps a module-level map pending[rid] = {key: true} (memory
   only, no sessionStorage or CloudStorage, gone on reload like main's selection); the list's load merges in_shortlist
   with pending[rid]; every tick or untick in the list updates pending[rid]. Chosen state: when the home is ticked
   (pending or in_shortlist) the button has aria-pressed="true" and the text offer_shortlisted (not ticked: aria-pressed="false" and
   offer_pick_home); tapping it only goes
   back, it never unticks (unticking stays in the list and the sheet's [data-home-unselect]). Read-only request (offers
   locked): no bottom button. Tests (test_renterui2_decisions.py): test_q1_choose_this_home_text_exists_in_five_languages,
   test_q1_detail_has_exactly_one_bottom_button_choose_this_home,
   test_q1_choose_returns_to_offers_with_the_home_ticked_and_saves_nothing_yet,
   test_q1_a_ticked_home_shows_the_chosen_state_and_tapping_keeps_the_tick.
9. Q2 broker name on the detail (owner 08/11). renter_offers.home_page adds "broker_name" = the same cleaned name the
   list sends (public_broker_name, renter_offers.py:436): name only, never phone or Zalo (numbers still open only after
   CB3 confirms a time). The contact card shows the name with an initial avatar + contact_note. Tests:
   test_q2_detail_api_sends_the_broker_name_and_no_number, test_q2_detail_contact_card_shows_the_broker_name_and_no_link.
10. Q3 hub greeting (owner 08/11). Source: first_name of the SIGNED initData user, already verified by
   webapp/server.py validate_init_data and kept as Req.auth_user (server.py:251-254 and 705-710). Measured: the other
   candidate, renter_requests.name, is always empty - its only writer passes "" (feat_renter.py:655 ->
   renter_rules.submit_draft). initDataUnsafe is never read for this. Route change: server.py:306 passes
   first_name=r.auth_user.get("first_name") to api_renter.get_me, which passes it to renter_hub.hub_state; hub_state
   returns "renter_name" (trimmed, at most 40 characters, phone numbers removed with renter_rules.redact_phones) or
   null. No name -> no greeting element at all (no "Hi there"). The page shows [data-greeting] with the name and a
   [data-avatar] holding its first letter. Tests: test_q3_hub_api_name_comes_only_from_the_signed_init_data,
   test_q3_hub_greets_by_the_server_name_and_ignores_init_data_unsafe, test_q3_no_name_means_no_greeting.
11. Q4 hub offers card (owner 08/11). hub_state returns "offers_card": null unless the request has live offers
   (offers open and offer_stats count > 0); else {path "/offers/<rid>", count = offer_stats count (live, unskipped,
   same as the Offers row), price_min_vnd and price_max_vnd over those homes, price_text = renter_text.money(min) + " - "
   + renter_text.money(max) (short=True, one value when equal; R15 existing helper), thumb = the thumb of the first
   home in offers order}. Computed in the domain (R24), never in JS. The page draws [data-offers-card] with an img of
   thumb, price_text and count, data-go = path; one tap opens Offers. Place: under Today, above the rows. Tests:
   test_q4_hub_api_offers_card_is_built_from_the_live_offers (also follows Skip), test_q4_no_offers_means_no_card,
   test_q4_hub_draws_the_offers_card_and_opens_offers_in_one_tap.
12. Q5 renter.css scope (coordinator 08/11). Every renter.css rule is written under [data-renter]; the renter screen
   roots (hub, Offers, detail; and /s/ if lane 1 links renter.css there) carry data-renter; broker screens never do.
   If RENTERUI1 shipped it unscoped, lane 2 scopes it and re-runs lane 1 tests. Tests:
   test_q5_every_renter_css_rule_is_scoped_and_matches_nothing_on_the_broker_hub,
   test_q5_renter_screens_sit_inside_the_marker[me, offers, home].
13. Q6 keep main: the Kho row only when the stock has a matching home (4 or 5 rows); test_p2_hub_rows... follows the
   API rows. Q7 keep main: a card tap opens the sheet, its button opens the detail; old compare sheet tests and the
   Q1 tests walk that path.

## 2. Files

Touched:
1. webapp/static/v2/pages-me.js - only the /me route and the helpers it alone uses. /me/privacy and /history/:id must
   render byte-identical markup (guard). If a helper (stateBlock, count, row) is shared, keep the old one for them and
   add a new one for the hub (R25).
2. webapp/static/v2/pages-offers.js - listView/homeCard/selectControl/picture-for-cards, state(), the detail route
   (detailState, paint). compareView, row, cell, filterSheet, homeSheet and every API call keep main's output and
   behaviour (guard). picture() and fitLabel() are used by compareView: if the card needs a different photo markup,
   add a new helper, do not change these two.
3. webapp/static/v2/me.css, webapp/static/v2/offers.css - screen rules, colours only var(--...).
4. renter_offers.py home_page only (Q2 broker_name); renter_hub.py hub_state only (Q3 renter_name, Q4 offers_card);
   renter_text.py offer_pick_home in five languages (Q1); webapp/api_renter.py get_me (passes first_name through);
   webapp/server.py line 306 only (the /api/renter/me route passes r.auth_user first_name). webapp/api.py is NOT
   touched. webapp/static/v2/renter.css (Q5 scope, only if lane 1 left it unscoped).
4. webapp/static/v2/renter.css (from RENTERUI1) - add missing shared components only (card, price strip, spec grid,
   chip, state block, skeleton) if lane 1 lacks them; keep lane 1 names and /s/ output unchanged (run
   tests/acceptance/renterui1 and the share tests after the change, R26).
5. webapp/static/v2/index.html - link /static/v2/renter.css after tokens.css (scope: item 12, Q5).
6. webapp/static/v2/ui2.js - only if an icon is missing (ADD to ICON, never change an existing one).
Not touched: app2.css, pages-schedule.js, webapp/api.py (other lanes), pages-kho.js, pages-request.js, kho.css,
pages-kept.js, pages-contacts.js, router.js (the bar and Back come from it as today), api2.js (no new call).
Python: only the files of item 4 above, nothing else. renter_text.py is also edited by the s9b branch: lane 2 only ADDS
new keys at the end of each language table; it never edits, moves or reorders an existing line.

## 3. Layer of every new or changed function (R24)

All changes are front-end (webapp/static/v2, DOM only). No rule is added in JS: which rows, which Today items, which
homes, their order, selectable, skipped, gone, fit text, price position, cheaper text and every label come from the
API as today. Allowed in JS: choosing an icon per row kind (display map, exists on main pages-me.js:23), choosing an
icon per spec field, skipping a spec tile whose API value is "-" (display), the rank number = position in the API list
(display only, optional). Not allowed: price ranges, counts or scores computed in JS.

## 4. Mock block -> code

Hub s6-hub-B: .hubhead greeting + avatar -> [data-greeting] with [data-avatar], only when renter_name (item 10); .pick request chips -> the ME-MULTI picker
[data-request-picker] kept (restyle only, behaviour of memulti tests kept); .newcard hero -> [data-offers-card] under Today, only when
offers_card (item 11; Today must still end inside the first 390x844 frame); .group.today -> [data-today] B card with the API today rows; .group.navg -> [data-me-nav] B card with the
API rows, each row icon tile [data-row-icon] tinted with --acc-<colour>-soft / --acc-<colour> (one colour per kind,
same kind same colour; mock colours: offers blue, schedule green, request orange, kho purple, privacy red), right
side count chip from row.count with a dot when row.new > 0 (as main), chevron.
Offers s7-offers-B: .pagehead (avatar + "Homes for you, picked by X") -> keep main texts (offer_title in the Telegram
header, summary pills, best-first + hint lines) restyled, no single-broker line (several brokers); .fbar filter chips
-> keep main filter buttons [data-filter-open] (restyle as chips) and the sheet; .ocl list -> [data-view=list];
article.oc -> [data-offer-card=key] B card: photo (thumb or no-photo placeholder [data-photo-empty]) inside the card,
optional rank chip, .oc__band -> [data-price] strip (price_text + availability), body = title / rooms + area /
area_label + broker name [data-home-broker] + fit text + price position + cheaper + gone/viewing status as main;
.oc__act -> [data-offer-actions] with [data-select-home] (aria-pressed) and [data-skip-home]; the tap target
[data-home] opens the same sheet as main. Bottom bar: main's single "Book N" button (no Compare button in the bar:
compare stays the view switch, P3). Mock chips "Sea view / Pets ok / Pool" have no API field on the list (amenities
are only on the detail): the card shows furnishing / pets / available from the API fields instead, or nothing.
Detail s7b-home: .bx-card hero -> [data-gallery] in a B card with every photo (scroll-snap row), counter n/N, status
chip only from API (gone -> status_text); .bx-pstrip -> [data-price] (price_text, Space Grotesk, accent soft) +
positionLine (KHO S6) + cheaper text; title h1 + area_label; contact card -> [data-contact] (lock icon or avatar,
contact_note text; broker_name + initial avatar, item 9); spec grid -> [data-specs] with [data-spec] tiles (svg icon + value +
label) for rooms, baths, area, floor, furnishing, pets, deposit, direction (skip "-" values); amenity chips ->
[data-chip] per home.amenities label; the rest of main's facts (available, fee, electric, water, fit text + reason) as
info rows; "Price check" group and map -> NOT built (P5: no API data).

## 5. DOM contract (attributes the tests read; class names are free)

Kept from main (old tests read them): [data-me-page] + data-me-state (loading|ready|empty|error|expired) +
data-request-id; [data-today-row][data-kind][data-go]; [data-me-row=kind][data-go]; [data-request-picker],
[data-request-option], [data-request-list]; [data-open-bot], [data-retry]; [data-offers-page] + data-offers-state
(loading|ready|empty|network|session|missing); [data-view=list|compare]; [data-broker] (first home of each broker);
[data-home=key] (opens the sheet); [data-home-broker]; [data-select-home=key][aria-pressed]; [data-skip-home=key];
[data-skipped-row], [data-unskip-home], [data-undo]; [data-filter-open], [data-filter-sheet], [data-filter-area],
[data-filter-price], [data-filter-clear], [data-filter-apply]; [data-view-switch]; [data-request-more];
[data-read-only]; [data-intent-saved]; save error strip keeps role="alert" with [data-retry]; [data-cheaper];
[data-price-position]; [data-home-status], [data-viewing-status], [data-gone]; [data-home-sheet],
[data-home-detail], [data-home-unselect]; [data-home-page] on the detail main; state messages keep role="status"
with the message in a p element (tests/acceptance/compare/test_compare_round4.py:118,133).
New (RENTERUI2): [data-today] (Today card, carries data-q="main" when Today has rows; otherwise data-q="main" sits on
[data-me-nav]); [data-me-nav] (the card holding every [data-me-row]); [data-row-icon] (icon tile with an svg);
[data-skeleton] (each loading skeleton block, at least 2); [data-state-block] (one per non-loading state: svg icon,
h2 title, p message, its buttons; it carries role="status" and data-q="main"); [data-offer-card=key] (B card per active
home, in API order; the first one carries data-q="main"); [data-photo-empty]; [data-price] (price strip; on list cards
and on the detail; accent colour on every card that is not gone, a gone card may use the muted surface); [data-offer-actions] (Shortlist + Skip row); detail [data-q="main"] wrapping [data-gallery] and
[data-price]; [data-specs] > [data-spec]; [data-chip]; [data-contact] (with svg or [data-avatar], and broker_name);
[data-greeting] > [data-avatar] (hub, item 10); [data-offers-card][data-go] with an img, [data-offers-range] and [data-offers-count] (hub, item 11); [data-renter] on
the renter screen roots (item 12); detail bottom button = the main button with aria-pressed (item 8).

## 6. Four states per screen (CLAUDE.md B13)

Hub: loading = skeleton blocks [data-skeleton] (mock s6 loading); empty (no request) = state block + [data-open-bot]
+ the two rows of main (request opens the bot, privacy); error = state block + [data-retry]; expired (401) = state block
+ [data-open-bot]. Offers: loading, empty (no brokers) without bottom button, network = [data-retry], session (401) =
[data-open-bot] and no retry, missing (404) as empty. Detail: loading, network = [data-retry], session = [data-open-bot]
and no retry, missing (404 home) = "home not found". Each non-loading state: svg icon + h2 + p, texts from the
existing server text keys (offer_* / hub_*); a new title key, if needed, is added to renter_text.py in 5 languages -
NOT allowed in this lane (Python), so the h2 reuses the existing message key and the p may repeat a shorter existing key.
Ask if that reads badly (no test depends on the words).

## 7. Must not happen

1. A hex colour or rgba/hsla in pages-me.js, pages-offers.js, me.css, offers.css, renter.css.
2. A hub row that the API did not send, a reordered row, "Who has your number" on the hub, a bottom bar or a visible
   Back on the hub.
3. More than one bottom bar or more than 2 bottom buttons on any of the three screens; a tab bar or a FAB.
4. The compare view, /me/privacy or /history rendering anything different from main (byte compare).
5. A changed API call, payload, or behaviour of Shortlist, Skip, Undo, filter, request-more, the sheet, or the bottom
   "Book N" button (tests/acceptance/c2, compare, cb3, memulti stay green).
6. Mock-only data: market price, median, percentage above, x/5 not from the API, a broker or renter name not from
   the API, a map on the detail.
7. A tel:, zalo or t.me link on the detail before CB3 releases the contact.
8. Any edit to app2.css, pages-schedule.js, api.py, /kho, /request, /history files.
9. A renter.css rule that changes a broker screen (see Q5).
10. A logic rule in JS (R24): price ranges, counts, ordering or eligibility computed in the page.

## 8. Old tests that read markup of these screens

Rewritten in round 0 (meaning kept, green on today's code; run each file alone with a fresh BOT_DB_PATH):

| file:line | old assert | new assert | reason |
|---|---|---|---|
| tests/acceptance/compare/test_compare_round4.py:48 | count .offers-save-error == 1 | count [data-offers-page] [role='alert'] == 1 | class name is free in B; role=alert is the meaning (pages-offers.js:177) |
| test_compare_round4.py:50 | tap .offers-save-error [data-retry] | tap [data-offers-page] [role='alert'] [data-retry] | same |
| test_compare_round4.py:53 | .offers-save-error not visible | [role='alert'] not visible | same |
| test_compare_round4.py:118, 133 | text of [data-offers-state=network] .offers-state p | text of [data-offers-state=network] [role="status"] p | message in a status block (pages-offers.js:54, 356) |
| test_compare_round4.py:206-207 | card height <= 96 px, photo 44-60 px (sample D) | strict xfail, reason "superseded by RENTERUI2 P1 (B look approved 08/11)" | already red on main; contradicts mock B (coordinator 08/11) |

Result after the rewrite: test_compare_round4.py 43 passed, 2 failed - the same 2 that fail on untouched main (see
below). Unchanged and still green on today's code (baseline, each file alone): c2/test_c2_ui.py 24 passed,
c2/test_c2_static.py 6 passed, compare/test_compare_ui.py 28 passed, compare/test_compare_gate_new.py 16 passed,
memulti/test_memulti_ui.py 12 passed. They read only data attributes kept in section 5.

CHANGED CRITERIA (G2; coordinator 08/11: retired now as strict xfail, row above): tests/acceptance/compare/test_compare_round4.py:207-235
test_cards_are_one_horizontal_row_per_home_like_sample_d asserts a card height <= 96 px and a photo of 44-60 px
("sample D"). It is ALREADY RED on main 91ef1b2 (vi 112 px, ru 126 px; 2 failed of 45) and the owner's 08/11 choice of
mock B (16:9 photo inside a tall card) contradicts it. Proposed: retire it at RENTERUI2 merge (strict xfail reason
"superseded by RENTERUI2 P1, owner 08/11"), test_p3_offer_cards_follow_b_and_keep_every_home replaces it. Its other
checks (area on the card, nothing runs past the right edge, no sideways scroll) are covered by _framed and picture
gate C6 except "area on the card" - test_p3 checks price; the area line stays in the card body by section 4.

## 9. Open questions

None. Q1-Q7 answered by the owner and the coordinator 08/11/2026: section 1 items 8-13.
