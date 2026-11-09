# RENTERUI4 spec - renter "Book viewings" (Đặt lịch) and new "Booked viewings" (Lịch đã đặt) on mock B

Round 0 by Opus, 08/11/2026, worktree TrueNestRUI4 (branch renterui4, base main e7a5240).
Acceptance: tests/acceptance/renterui4/test_renterui4.py (strict xfail "RENTERUI4", raises=AssertionError),
guards test_renterui4_guards.py (NOT xfail, green today), step-4b tests test_renterui4_4b.py (skipped with a reason),
harness rui4_harness.py (builds on tests/acceptance/cb3/cb3_harness.py), mutations MUTATIONS.md.
Codex reads D:\TrueNest\codex_rules.md first. Repo rules: CLAUDE.md (A1-A7, B8-B16, gate list).
Frame conventions (renter B frame, data-renter, four states, flat P7: no box-shadow, flat cards, no card inside a
card): D:\TrueNest\TrueNestRUI2\_spec_renterui2.md sections 5, 6, 8c. Business rules: CB3 (tests/acceptance/cb3),
S8 (two messages before a viewing), S5, SALEFIX, CONTACTLOG - all unchanged by this lot.

Mock (approved 08/11, direction B): UI/mock-renter-2026-11-08/d/s9-schedule-B.html, d/s10-booked-B.html, d/group.css.
The mock is a layout reference; where it differs from section 1 below, section 1 wins (the mock still has a map, a
meeting point, a bottom bar on s10, a big "9" band on s9 and the homes list at the bottom of s9).

## 1. Owner decisions (08/11/2026) and the test that encodes each

D1. "Booked viewings" is its OWN screen: path /v2/booked/<rid>, startapp code bk_<12 hex> -> /booked/rr:<hex>.
    "Book viewings" (/v2/schedule/<rid>) only picks free hours. Book viewings stays 1 tap from the hub (hub row
    "schedule", unchanged). Tests: test_b2_own_route_with_back_and_no_bottom_bar, test_b2_startapp_code_opens_the_booked_screen,
    test_s1_book_viewings_only_picks_hours_no_booking_cards_and_links_to_booked, test_static_router_maps_bk_and_marks_booked_as_a_renter_page,
    test_static_page_map_lists_the_booked_screen.
D2. The booked screen has NO bottom bar. Each booking card has a Call button (full broker number) and "Can't make it"
    ("Mình không đi được"), which asks showConfirm (text schedule_cancel_confirm) before cancelling through the existing
    POST /api/renter/schedule/<rid>/cancel. The broker number is shown in full on the card.
    Tests: test_b2_cards_nearest_first_with_time_broker_full_number_and_homes, test_b2_call_dials_the_full_number_through_the_platform,
    test_b2_cant_go_asks_first_then_cancels_only_that_booking, test_b2_saying_no_keeps_the_booking,
    test_b2_a_failed_cancel_is_told_and_the_card_stays.
D3. No map and no "meeting point" in this lot (no Google Static image, no "Approximate area", no lobby line).
    Test: test_b2_cards_... (text + no map element).
D4 (coordinator, from the owner's notes):
  a. Read-only list "waiting for the broker to fix a time" on the booked screen: one row per broker still asked
     (intent status 'pending'), with name, number of that broker's shortlisted homes, and "sent N free hours" where
     N = the number of hours that broker can still pick = count of state "free" in that broker's
     GET /api/renter-viewing/<rid> (renter_schedule.broker_page) - one rule, no second count. No broker number in a
     waiting row (numbers open when the time is fixed). No button or link in a waiting row.
     Tests: test_b1_waiting_rows_count_the_hours_each_broker_can_still_pick, test_b2_waiting_list_one_read_only_row_per_broker_with_hours_sent.
  b. No fixed viewing yet but brokers waiting -> the screen is "ready" with the waiting list, NOT the empty state.
     Test: test_b2_nothing_fixed_yet_shows_the_waiting_list_not_the_empty_state.
  c. Book viewings KEEPS phone input + four channels + "Use Telegram number" + the share note right above the send
     button (CB3, CONTACTLOG C4, SALEFIX B5 - their tests stay as they are).
  d. Book viewings gains the list of homes to view at the TOP of the screen (above the board): every shortlisted home,
     photo (or a no-photo placeholder [data-photo-empty]), price_text and title exactly as the Offers API gives them,
     and the broker's name. Test: test_s2_the_homes_to_view_head_the_screen_with_photo_price_and_broker.
  e. The 7 days x 3 parts board (Morning / Afternoon / Evening) is always open: all 7 day rows and 21 part cells are
     rendered; the exact hours of ONE day are shown without any tap (default: the first day that has a free hour);
     [data-day-open] on a day row shows that day's hours; tapping the open day again keeps them shown (no fold).
     Test: test_s3_the_seven_by_three_board_is_always_open.
  f. One number only: the count of chosen hours, on the send button ("Gửi {n} khung rảnh"). No big number band
     (the mock's "9" block is dropped); no other leaf element shows that count; no digits-only text at >= 24 px.
     The homes/brokers summary stays as small text (class schedule-pill kept, SALEFIX C3 reads it).
     Test: test_s4_one_number_the_chosen_hours_on_the_send_button.
  g. Locked state (closed/expired request) and the "this broker cannot be asked again" error stay on Book viewings
     (cb3 tests unchanged).
  h. The two S8 lists are OPEN on the booking card: the 7 questions folded to the first 3 with a control
     [data-pack-more] "Xem cả 7" that shows all 7, and the 4 checks (30-minute list) shown in full. Content =
     renter_prep.build_texts(lang, "schedule:tips") (same function as the bot: Bot = mini app). Only the NEAREST card
     carries the pack (the same text is not repeated on every card). Each question on its own line, numbered "1." ..
     "7.", each check prefixed with the check mark used today. Test: test_b2_the_s8_lists_are_open_on_the_nearest_card_questions_folded_to_three,
     test_b1_the_pack_is_the_s8_function_in_the_request_language.
  i. Nearest viewing first. Test: test_b1_bookings_are_nearest_first_..., test_b2_cards_nearest_first_...
  j. Four states on the new screen (CLAUDE.md B13) + locked. Tests: test_b2_loading_..., test_b2_empty_..., test_b2_network_error_retries,
     test_b2_session_state_..., test_b2_closed_request_is_locked_with_no_cards.

Spec decisions taken in round 0 (no owner question needed, adjustable): the pack sits on the nearest card only (h);
a link [data-booked-link] on Book viewings opens Booked viewings (so it is <= 2 taps from the hub before step 4b);
after a successful send Book viewings reloads in place as today (no automatic jump); a booking is listed while
slot_at >= now (same rule as GET schedule "bookings" today).

## 2. Files (scope)

May change: webapp/static/v2/pages-schedule.js (ONLY the renter route '/schedule/:id'; the '/pick/:id' block stays
byte-identical, guard G1), NEW webapp/static/v2/pages-booked.js (route '/booked/:id'), webapp/static/v2/router.js
(bk_ code, '/booked/' in RENTER_PAGES), webapp/static/v2/api2.js (renterBooked), webapp/static/v2/index.html (load
pages-booked.js), webapp/static/v2/schedule.css (both screens; may be used by pages-booked.js), renter_schedule.py
(booked_page + homes list in schedule_page), webapp/api_renter.py (get_booked), webapp/server.py (one route),
renter_text.py (ONLY new keys, guard G3: no line removed or reworded), docs/design/navigation-2026-10-17.md (page map:
/booked/, bk_, tap counts).
Must NOT change: renter_hub.py (lane 2), feat_renter_outbox.py (branch s9b), share.py, renter.css/tokens.css beyond
what lane 1/2 already merged (tokens only if a token is truly missing - say so in the commit), any test outside
tests/acceptance/renterui4.

## 3. Layer of each new or changed function (R24, CLAUDE.md B8)

- renter_schedule.booked_page(tg_id, request_id, now=None, path=None) -> dict | None (domain; owns every rule:
  ordering, waiting N via the broker_page rule, ownership, ended). None when the request is not this renter's.
- renter_schedule.schedule_page: adds "homes" (domain). Keeps every current field, including "bookings" (guard G2).
- webapp/api_renter.get_booked(tg_id, request_id, now=None) -> (body, status): 404 when None (thin).
- webapp/server.py: Route("GET", "/api/renter/booked/{request}", ..., role="renter").
- api2.js: renterBooked(id) -> GET /api/renter/booked/<id> (the only network call of the new page).
- pages-booked.js: UI only (no fetch, no window.Telegram, no location, no storage); Call goes through UI/PF
  ([data-call] + UI.bindCalls -> PF.openTel); confirm through PF.confirm; haptics through PF.haptic.
- router.js: fromStartParam bk_ -> '/booked/rr:' + hex; '/booked/' added to RENTER_PAGES (renter token).

## 4. Data contract

GET /api/renter/booked/<rid> (renter token; another renter -> 404; broker token -> not 200; no phone in the error):
{ "lang", "texts": public_schedule_texts(lang), "request": rid, "ended": bool,
  "bookings": [ { "key": broker offer code (same as GET schedule bookings / cancel key), "broker_name",
                  "broker_phone" (full), "slot_at",
                  "homes": [ { "key": offers home key, "title", "price_text", "thumb" (null when none) } ] } ]
              - status 'booked', slot_at >= now, ordered by slot_at ascending;
  "waiting": [ { "key", "broker_name", "homes_count", "sent_count", "thumb" (first home photo or null) } ]
              - intents with status 'pending'; declined / cancelled / booked brokers are not here; no phone;
  "viewing_tips": renter_prep.build_texts(lang, "schedule:tips") }
Home titles/prices/keys come from the same functions as the Offers API (renter_offers safe_title, renter_text.money,
_opaque_code), so a home reads the same on both screens.
GET /api/renter/schedule/<rid> gains "homes": [ { "key", "title", "price_text", "thumb", "broker_name" } ] for every
shortlisted home, grouped by broker in shortlist order. Everything else unchanged.

## 5. DOM contract (attributes the tests read; class names are free unless listed)

Book viewings (kept from main, old tests read them): [data-schedule-page][data-schedule-state=loading|ready|empty|
error|session|locked]; [data-day=YYYY-MM-DD] exactly 7 (only on the day rows, not on cells); inside each row
[data-band=morning|afternoon|evening] (aria-pressed true|false|mixed, disabled when no hour is left) and
[data-day-open]; [data-slot=ts] (data-slot-state); [data-channel=...] x4; [data-contact-input]; [data-share-phone];
[data-share-note] above the main button; [data-retry]; [data-back-offers]; [data-schedule-error][role=alert];
[data-contacts-link] (CONTACTLOG); classes .schedule-pill (summary, SALEFIX C3) and .schedule-legend (cb3 polish).
Loading uses UI.skeleton (.skels .skel). The day label stays one line (cb3 polish reads the first child's first child).
New: [data-renter] on the screen root; [data-schedule-home=<home key>] per home row (img or [data-photo-empty]),
all rows above the first [data-day]; [data-booked-link] (data-go '/booked/<rid>') when the request has a booking or
a waiting broker. Gone from this screen: [data-booking], [data-cancel-booking], [data-viewing-tips], [data-pack], [data-call].
Main button: one, "send N" with N = chosen free hours, disabled when N = 0 (as today).
Booked viewings: [data-booked-page][data-renter][data-booked-state=loading|ready|empty|error|session|locked];
[data-booking=<key>] per card in API order; inside: [data-booking-time] (time + date strip, may use an accent
colour), broker name, full number, the homes (title + price_text, photo), [data-call=<full number>],
[data-cancel-booking=<key>]; on the first card only [data-pack] with [data-pack-question] x7 (3 visible until
[data-pack-more] is tapped), [data-pack-check] x4 visible; [data-waiting=<key>] per waiting row (no button/link
inside); [data-booked-error][role=alert] on a failed cancel (text schedule_error_send); empty state has an svg icon,
an h2 title, a message and [data-go-schedule] (opens /schedule/<rid>); error state has [data-retry]; session state
(401) says "mở lại" and has no retry; locked shows schedule_locked. No .actionbar button is visible in any state;
BackButton is shown.

## 6. Four states, layout and frame

Booked: loading = skeleton, no bar; empty = no booking AND no waiting row (times not sent yet, or every broker
declined); error = network; session = 401; locked = request closed/expired (no cards, nothing to cancel).
First 390x844 frame on Booked: the nearest card's time strip, the broker number and its Call button.
Flat (RENTERUI2 8c): no computed box-shadow on either screen (light and dark); no card inside a card ("card" =
shown, non-transparent background, radius >= 8 px, width >= 60 % of 390 px; the time strip is allowed inside);
Book viewings has at most 4 cards (homes, board, hours of the day, contact). Colours only through tokens (no hex in
pages-booked.js / schedule.css), Space Grotesk tabular numbers for prices and times as the B frame does. Page width
<= 390 px.

## 7. Step 4b (after RENTERUI2 lane 2 and branch s9b are on main) - tests written, SKIPPED now

- renter_hub.py: the Today "viewing" row path becomes "/booked/<rid>" (1 tap from the hub); the "schedule" row stays
  "/schedule/<rid>".
- feat_renter_outbox.py: the S8 "View schedule" button (evening + 30-minute messages) and the "booked" notice button
  open "/booked/<rid>".
Tests: test_renterui4_4b.py (4 tests, skip reason names the lane). At 4b the coordinator removes the skip marks and
rewrites by meaning these older lines, which pin "/schedule/" for those two places:
tests/acceptance/c2/test_c2_hub_api.py:128, tests/acceptance/memulti/test_memulti_api.py:94,
tests/acceptance/s8/test_s8.py:48 and :135. Round 0 verified the four 4b tests are red today with AssertionError
(run once with the skip removed).

## 8. Older tests checked (G2 - only direct conflicts rewritten)

Scanned every test that opens /v2/schedule or reads the schedule markup: cb3 (test_cb3_ui 11 uses, polish 4,
polish2 1, gate_r4 7), compare_round4/compare_ui (1 each), contactlog notice_entry (8) / ui (4), s8 (3), salefix
a1/a2/b5/b9/c2/c3 (14), s5s12 (API only), test_kbbar_keyboard_only (marker only). Rewritten by meaning (marked strict
xfail "RENTERUI4: ... moved ...", red today with AssertionError, green once the booked screen exists):

| test | was | now | why |
|---|---|---|---|
| cb3/test_cb3_gate_r4.py::test_the_renter_cancels_one_booking_on_the_schedule_page | [data-booking]/[data-cancel-booking] on /v2/schedule | same steps on /v2/booked | D1/D2: bookings left Book viewings |
| cb3/test_cb3_gate_r4.py::test_saying_no_to_the_question_keeps_the_booking | same | same on /v2/booked | same |
| salefix/test_salefix_b9_booking_row.py::test_booking_row_has_the_day_and_a_home_title | row on /v2/schedule | card on /v2/booked | same |
| s8/test_s8.py::test_schedule_card_opens_the_tips | tap [data-viewing-tips] on /v2/schedule opens the panel | [data-pack] open on the booking card, [data-pack-more] shows all 7 | D4h |

Not rewritten (no direct conflict, contract kept in section 5): every [data-day]/[data-band]/[data-day-open]/
[data-slot] test (the board keeps them; cb3_ui:137 taps [data-day-open] then a slot - still valid), .schedule-pill
(SALEFIX C3), .schedule-legend (polish), the API tests of GET schedule "bookings" (gate_r4:721, salefix b9 API test -
the field stays, guard G2), the contacts link (CONTACTLOG), share note above the button (CONTACTLOG C4), locked /
error / session / empty states of Book viewings (cb3_ui), S5 cancel route (API). The brief's "about 85 places" counted
every mention of the schedule screen; only the 4 above contradict the owner decisions.

## 9. Must not happen

A second count of "free hours" outside broker_page; a phone number in a waiting row; a bottom bar on Booked; the
pack repeated on every card; a map or meeting point; fetch/Telegram/location in pages-booked.js; any change to the
/pick block, renter_hub.py or feat_renter_outbox.py; an edited or removed renter_text line.

## 10. Open questions

None blocking. For the owner, optional: keep the pack on the nearest card only (spec) or on every card.
