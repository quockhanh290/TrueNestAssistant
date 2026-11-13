# LEADPRIO — priority window, fixed five brokers, "request more" (spec, 02/11/2026)

Base: main e262a84 (the brief said 2f82b9b; e262a84 is PARSEFIX on top, it touches no file below).
Owner decision: memory `project-framework-v3-decisions-02-11.md`, section "S3 thiết kế cuối" (Khanh, 2/11).
Older decisions kept: D10, D11, D12, D13 in `spec-cb2.md` (section "Owner and coordinator decisions before the
CB2b tests", lines 192-202). Codex rules R1-R26 (`D:\TrueNest\codex_rules.md`) apply.
Acceptance tests: `tests/acceptance/leadprio/` (R21: do not edit them).

## 1. Context

A renter request becomes a match request owned by the virtual owner. Every broker with a matching listing gets
a private lead at the same time (D11). The slot is taken when the broker taps send (D10). Today the renter picks
how many brokers may answer (3/5/10). The owner now wants:
- listing quality decides who may send first, for 30 minutes;
- a fixed cap of 5 brokers per round;
- the renter can ask for 5 more.

The quality score already exists: `db/listing_rules.listing_quality` -> `schema.quality_score` (v5, out of 100).
50 is the same bar as the gold mark in the app and the referral rule (`db/referral.py:18`).

## 2. Rules (numbered; every test names one)

- **L1 Same time.** Every broker with a matching listing gets the lead in the same send pass. Nobody waits for
  the window. D11 stays.
- **L2 Window.** Each round has a priority window of 30 minutes. It starts when the round's first renter lead is
  really sent (`send_queue.sent_at`), not when the request was made. If that send falls in quiet hours, the
  30 minutes start at the end of quiet hours (`renter_notify.quiet_until(first_sent_at) + 1800`). While the
  window is on, only a broker who has at least one matching listing with quality >= 50 may send.
  At exactly 30 minutes (`now >= window_ends_at`) the lead is open to everyone.
  Before the round's first lead is sent, the window rule already applies (a broker who found the request on the
  board channel cannot jump it).
- **L3 One score, one constant.** Quality is `db.listing_rules.listing_quality(listing)`, called through the
  module attribute at call time (no local copy, no `from ... import listing_quality`). The bar is
  `db/lead_priority.py: PRIORITY_MIN_QUALITY = 50`, read at call time. Also there:
  `PRIORITY_WINDOW_SECONDS = 1800`, `BROKERS_PER_ROUND = 5`. No other place may hold 50, 1800 or 5 for this rule.
  `webapp/api.py` today scores with `master_schema.quality_breakdown` (api.py:1251-1252); the gate must not use it.
- **L4 One sentence for brokers under 50.** When a round has a window, a broker whose best matching listing is
  under 50 still gets the full lead, plus exactly one sentence: their current best score, the missing items of
  that listing (`listing_rules.listing_quality_missing`, all labels, schema order), and that the lead opens to
  them after 30 minutes if a slot is left. If the lead goes out in quiet hours, the sentence names the opening
  clock time in Vietnam time instead of "30 phút" (see Q2). Broker pronoun through `broker_pronoun`, like
  `match._format_refusal`. A broker at 50 or more gets no sentence. A limited D13 message gets no sentence.
  - The score is read again at submit. A broker who fills a listing up to 50 inside the window may send at once.
  - Which listings may be sent: **inside the window only the broker's matching listings at 50 or more**; after
    the window any matching listing (today's rule). A submit inside the window that contains a listing under 50
    is refused as a whole, before the slot is taken (D10), naming the weak listing(s).
  - `GET /api/propose` inside the window still answers 200 (the broker must see what to fix). It adds
    `priority: {"locked": bool, "until": ts|None, "best_score": n, "missing": [labels], "text_vi": str}` and
    `preselect_ids` holds only listings at 50 or more. JS only shows `text_vi`; no rule in JS (R24).
- **L5 Nobody at 50, no window.** The round's window exists only if, when its first lead is sent, at least one
  broker who got a full lead (not the limited D13 message, not notify-off) has a matching listing at 50 or more.
  Otherwise the round is open to all at once and nobody gets the L4 sentence. The decision is stored once per
  round; a broker at 50 who shows up later in the round does not start a window.
  A broker in debt or banned never counts for this (they cannot send; they would only block others).
- **L6 Fixed five.** The cap of a renter request is `BROKERS_PER_ROUND * round` (round 1 -> 5, round 2 -> 10).
  The stored `max_brokers` is ignored, also on old rows with 3 or 10 (see Q4).
  - The 3/5/10 choice goes away on both sides through one rule: bot `_saved_view` loses the 3/5/10 row and the
    `ask_brokers` text; the callback `rb:nb:*` from old messages changes nothing and answers with the stale text;
    `renter_rules.EDIT_FIELDS` drops `max_brokers`, so `PUT /api/renter/request` with it gets the
    unknown-field error (400); `edit_page` drops `options.max_brokers` and `fields.max_brokers`;
    `pages-request.js` drops both chip blocks. `set_max_brokers`, `edit_status.min_brokers` and the
    `below_proposed` branch go away.
  - When the round becomes full, every broker who was sent this round's lead and has no slot gets exactly one
    message: the lead is full (wording has "đủ"), no propose button. Queued, unsent leads are dropped (D12, as
    today). Brokers who sent get nothing new. A closed or expired request sends no "full" message.
- **L7 Request more.** New (no such path exists today: grep of renter_*.py, feat_renter*.py, pages-offers.js,
  api_renter.py finds nothing). One shared function `renter_rules.request_more(tg_id, request_id, now)` ->
  `{"ok": bool, "reason": ...}`:
  - allowed only for the owner, request `open`/`proposed`, not expired, and the current round full
    (held slots >= cap); otherwise `ok: False` and nothing changes;
  - effect: round + 1 (cap + 5), a new window under L2/L5 counted from the new round's first lead, among
    brokers who have no slot. Brokers who got the round-1 lead or the "full" message get the lead again;
    brokers who never got it get it too.
  - Bot: callback `rb:more:<request_id>` (<= 64 bytes, R11: double tap, old message, other user).
    Web: `webapp/api_renter.post_more(tg_id, request_id, now=None)` -> `(body, code)`, route
    `POST /api/renter/offers/{request}/more` (role renter). Both call `request_more` only.
  - `renter_offers.offers_page` adds `request.can_request_more` (True only when `request_more` would succeed);
    `pages-offers.js` shows a "Yêu cầu thêm" button from it. Text from `renter_text` in every renter language (R13).
  - When a round becomes full the renter gets one bot notice (new kind `notice:round_full`, ref = round,
    through `renter_notify.plan` and its quiet hours) with a "Yêu cầu thêm" button (`rb:more:`) and the offers
    button. See Q7.
- **L8 No money for the renter.** Nothing on the renter path reads or writes deals, fees, trials or plans.
  D13 (broker fee debt) stays exactly as today.

## 3. Code path that runs today (file:line at e262a84)

- Jobs: `bot.py:115-118` dispatch_tick every 30 s, send_tick every 1 s.
- `db/renter_scan.py`
  - `dispatch_once` 395-419: bridge new requests, then `refresh_leads` + `scan_request` for every open request.
  - `_candidate_rows` 48-63: skips brokers with a `match_notifications` or `match_responses` row
    -> a new round must let notified-but-not-sent brokers through again.
  - `scan_request` 167-203: lead when the broker's top `responder_candidates` score >= 40 (188).
  - `_limited_payload` 103-112 (D13), `_lead_payload` 120-128 (the L4 sentence goes here or at send time).
  - `_enqueue_current_lead` 138-164: `INSERT OR IGNORE` into `send_queue`; unique (request_id, broker_id, kind)
    (`db/renter.py:155`) -> round 2 needs an upsert, like `send_queue.REQUEUE_KINDS`.
  - `refresh_leads` 206-310: a second copy of the 3/5/10 cap at 261-263 -> must call `renter_owner.request_cap`.
    It already revives cap-dropped rows when room comes back.
  - `lead_still_due` 313-329 (D12).
- `db/send_queue.py send_due` 44-147: renter_lead gate 89-111; `notify.mark_notified` on success 136-138.
  **Quiet hours: none for renter leads.** Only `renter_viewing_nudge` waits (71-78, `renter_notify.quiet_until`,
  22:00-07:00 VN). Leads go out at night today. This is why L2 moves the window start, not the send.
- `feat_renter_dispatch.py send_tick` 34-61: the lead has the "Gửi đề xuất" button to `/xbroker/<mr>`; limited
  payload gets only the notify-off button.
- `db/renter_owner.py request_cap` 33-47: reads `max_brokers` in (3, 5, 10), default 5.
- `db/match.py`: `hold_slot` 1236-1299 (cap check under the write lock 1279-1284), `take_slot_on_submit`
  1301-1310, `propose_refusal` 1313-1351 (renter "full" 1331-1334), `_refusal` 1114-1123.
- `webapp/api.py`: `get_propose` 1206-1309 (upfront refusal 1219-1225, preselect 1306-1307);
  `submit_propose` 1380-1490 (refusal map ~1401-1411, candidate set 1420-1425, slot at submit 1432-1443).
  Only path that sends for a renter request (bot path unreachable, spec-cb2 D10 notes).
- Renter side: `renter_rules.py` submit_draft 180-201 (writes max_brokers=5 at 187), set_max_brokers 203-214,
  EDIT_FIELDS 218-222, edit_view 256, edit_status 420-431, edit_page 433-457 (options 453),
  edit_request 531- (below_proposed 559-563); `feat_renter.py` `_saved_view` 126-134 (3/5/10 at 128-129),
  `on_callback` rb:nb 303-318; `renter_text.py` ask_brokers 89/113 + edit_field_max_brokers;
  `webapp/static/v2/pages-request.js` 54, 65, 87-97, 130-140; `renter_offers.offers_page` 387-441;
  `renter_notify.plan` 69-144; `webapp/api_renter.py` get_offers 41-44; routes `webapp/server.py` 302-317.
- Quality: `db/listing_rules.py` listing_quality 563-571, listing_quality_missing 574-580.

## 4. Where the rule lives (R24)

- New `db/lead_priority.py`: constants (L3); `round_state(match_request_id, now)` ->
  `{round, cap, phase: "priority"|"open", window_ends_at, has_window}`;
  `broker_priority(broker_id, request, now)` -> `{best_score, best_listing_id, missing, qualifying_ids}` over the
  same candidate set submit uses (`match.request_matching_listings(req, responder_broker_id=...)`);
  `submit_refusal(broker_id, request, listing_ids, now)` -> None or a refusal (`priority_window`, 403;
  `priority_listing`, 422) with `text_vi`; `priority_note(broker_id, request, now)` -> the L4 sentence or "".
- Storage: new table `lead_rounds(match_request_id, round, opened_at, first_sent_at, has_window,
  window_ends_at, full_at, PRIMARY KEY(match_request_id, round))`, migrated like the other renter tables.
  Round 1 row created at bridge. `first_sent_at`/`has_window`/`window_ends_at` set once, in the transaction
  that marks the round's first lead sent.
- `renter_owner.request_cap` returns `BROKERS_PER_ROUND * round` for virtual requests; legacy requests keep
  `MAX_RESPONDERS` (3), untouched.
- `propose_refusal` (renter branch) calls `lead_priority.submit_refusal` before the full check, so
  `submit_propose` refuses before `take_slot_on_submit` (D10: a refused send takes no slot). `get_propose`
  reads `broker_priority`/`round_state` for the `priority` block and preselect.
- The "full" message: new send_queue kind `renter_lead_full` (payload carries the round), queued once per
  broker per round when `held >= cap`; sender text in Vietnamese, only the notify-off button.

## 5. Files Codex may change

`db/lead_priority.py` (new), `db/renter_scan.py`, `db/send_queue.py`, `db/renter_owner.py`, `db/match.py`
(renter branch of `propose_refusal` only), `db/renter.py` (migration), `db/__init__.py` (re-export if needed),
`feat_renter_dispatch.py`, `webapp/api.py` (`get_propose`, `submit_propose` refusal map only),
`renter_rules.py`, `renter_text.py`, `renter_offers.py`, `renter_notify.py`, `feat_renter.py`,
`feat_renter_outbox.py` (only if the renter notice needs it), `webapp/api_renter.py`, `webapp/server.py`
(one route), `webapp/static/v2/pages-request.js`, `webapp/static/v2/pages-offers.js`,
`webapp/static/v2/pages-more.js` (propose page: show `priority.text_vi`, REFUSAL_TITLE for the two new kinds),
`webapp/static/v2/api2.js` (the new request-more endpoint wrapper only; pages never call fetch, added 2026-11-02 after round 1),
old tests that pin 3/5/10 (list each one in the report, R2/R23).
**Do not touch** (another session holds them): `renter_schedule.py`, `webapp/static/v2/router.js`,
`platform.js`, `pages-schedule.js`, `schedule.css`, `tests/acceptance/cb3/`.

## 6. Edge cases

- Exactly 30 minutes: `now >= window_ends_at` is open; one second before is closed (test).
- Score 49 vs 50: 49 refused in the window, 50 sends (test).
- Broker with several listings: qualifies if any matching listing is >= 50; inside the window only those may be
  sent; preselect only those (tests).
- Broker fills a listing to 50 mid-window: may send at once; the score is read at submit (test).
- Request closed/expired: no window matters; D12 drops queued leads; no "full" message; `request_more` refused (test).
- Quiet hours: lead sent at 23:00 VN goes out now; window ends 07:30 VN (test). Sent at 06:50 -> 07:30.
  Sent at 21:50 -> 22:20 (quiet starts at 22:00 in `quiet_until`; the window is not paused, see Q1).
- Debt / banned broker: limited D13 message as today, no L4 sentence, never opens a window (test).
- Notify-off broker: gets nothing (as today), does not count for L5; may still send from the board link under
  the same gate.
- Already 5, renter asks more: cap 10, new window among non-senders, left-out brokers get the lead again (tests).
- Two brokers race for the last slot: still exactly-one under the write lock (hold_slot as today).
- Round 2 when nobody left has a listing >= 50: no window in round 2.

## 7. Manual check (one real phone, after the tests pass)

1. Two test brokers: A with a listing scoring >= 50, B with a matching listing under 50. Renter posts a request.
2. Both get the lead within seconds. B's lead has one sentence with B's score and missing items.
3. B taps send: refused with the reason and the minutes left. A sends: OK.
4. B adds the missing fields until the listing shows >= 50; B sends again: OK.
5. Repeat with 5 senders and a 6th: the 6th gets "lead đã đủ". Renter gets the notice with "Yêu cầu thêm";
   tap it; the 6th gets the lead again and can send.
6. Renter bot after posting: no 3/5/10 buttons. Mini app edit page: no broker-count chips.

## 8. Questions for the owner (not decided here; defaults in brackets are what the tests assume)

- Q1. Quiet hours range for the window: `renter_notify.quiet_until` is 22:00-07:00; broker reminders use
  21:00-08:00 (`feat_reminders.in_quiet_hours`). [22:00-07:00, the renter-lead family.] A window that starts at
  21:50 runs to 22:20; should it pause at 22:00? [No pause.]
- Q2. Leads still go out at night today (no quiet delay). Keep? [Keep; only the window waits.] The sentence
  then says the opening clock time ("mở cho anh lúc 07:30").
- Q3. How many "request more" rounds per request? [No limit while open; each needs the round full.]
- Q4. Open requests at deploy with max_brokers 3 or 10: [cap becomes 5 per round; if more than 5 already sent
  under 10, the round is simply full; no slot is taken back].
- Q5. "Matching listing" for the >= 50 check: the submit candidate set (hard filters, not stale) — the lead
  itself uses top score >= 40. [Submit set.]
- Q6. The window is decided once per round at the first send; a broker at 50 who appears later does not start one. [Yes.]
- Q7. The renter "round full" notice with "Yêu cầu thêm" is a new renter message. Wording and whether it also
  goes when the renter has already shortlisted. [One notice per round, only when status open/proposed.]

## 9. Acceptance tests (run only this folder, on e262a84, 02/11/2026)

`python -m pytest -q -p no:cacheprovider tests/acceptance/leadprio` with `BOT_DB_PATH` on a temp file:
**21 red, 6 green**, 27 tests, ~90 s. No import or fixture error: every red is an assertion about missing
behaviour (missing modules come through `need()`/`prod()` as AssertionError).

| Test | Rule | Today | Why |
|---|---|---|---|
| test_every_matching_broker_gets_the_lead_in_the_same_send_pass | L1 | green | guard: D11 already holds |
| test_in_window_broker_without_a_50_listing_cannot_send | L2 | red | broker at 36 sends inside the window |
| test_in_window_broker_with_a_50_listing_can_send | L2 | green | guard |
| test_window_opens_for_everyone_exactly_30_minutes_after_the_first_send | L2 | red | no window: send allowed at 29:59 |
| test_window_counts_from_the_real_send_not_from_request_creation | L2 | red | no window at all |
| test_quiet_hours_do_not_eat_the_window | L2 | red | send allowed at 23:35 |
| test_score_49_does_not_qualify_and_50_does | L2 | red | 49 sends |
| test_window_gate_reads_the_shared_listing_quality | L3 | green | vacuous today (no gate); after the change it proves the gate calls listing_rules.listing_quality |
| test_threshold_is_one_named_constant | L3 | red | db.lead_priority missing |
| test_low_broker_lead_names_score_missing_items_and_the_30_minutes | L4 | red | no score in the lead (the "no note at 50" half passes today, so the label check has no false positive) |
| test_broker_who_improves_to_50_inside_the_window_can_send_at_once | L4 | red | the 48 broker is not refused first |
| test_in_window_only_listings_at_50_may_be_sent | L4 | red | weak listing rides along |
| test_get_propose_preselects_only_50_listings_inside_the_window | L4 | red | preselect holds the 36 listing |
| test_after_the_window_every_matching_listing_may_be_sent | L4 | green | guard |
| test_no_broker_at_50_means_no_window | L5 | green | guard |
| test_debt_broker_alone_at_50_opens_no_window_and_gets_the_limited_message | L5/D13 | green | guard |
| test_cap_is_five_even_when_the_request_asked_for_ten | L6 | red | 6th broker accepted (cap 10) |
| test_full_notice_goes_once_to_brokers_who_got_the_lead_but_did_not_send | L6 | red | no "full" message |
| test_bot_offers_no_3_5_10_choice | L6 | red | rb:nb buttons present |
| test_web_offers_no_3_5_10_choice | L6 | red | options.max_brokers present |
| test_old_3_5_10_paths_cannot_change_the_cap_on_bot_and_web_alike | L6 | red | bot cap 10, web cap 3 |
| test_offers_page_shows_request_more_only_when_full | L7 | red | can_request_more missing |
| test_request_more_on_the_web_opens_five_more_slots | L7 | red | api_renter.post_more missing |
| test_request_more_on_the_bot_opens_five_more_slots | L7 | red | rb:more does nothing, cap stays 5 |
| test_request_more_is_refused_before_full_and_after_close | L7 | red | renter_rules.request_more missing |
| test_request_more_starts_a_new_window_for_brokers_who_have_not_sent | L7 | red | renter_rules.request_more missing |
| test_request_more_and_round_two_touch_no_money | L8 | red | renter_rules.request_more missing |

Harness: `leadprio_harness.py` extends the CB2b world (imports `tests/acceptance/cb2a` and `cb2b` harnesses):
temp SQLite, one fake clock (db `_now` + `vntime.now`), fake bot, real dispatch/send ticks and web routes.
Listing profiles score 36/48/49/50 through `listing_quality` (a submitted listing earns the free-from 5 points;
the harness asserts each score). Clock starts at 10:00 VN tomorrow.

## 10. Owner answers (Khanh, 2026-11-02)
- Q1/Q2: lead messages still go out at night; the 30-minute window starts at 07:00 Vietnam time when the message went out during 22:00-07:00; the notice names the opening time. A window that starts at 21:50 does not pause at 22:00.
- Q3: "Request more" has no limit; each tap needs the previous round full; it stops when no matching broker is left.
- Q4: open requests whose cap was 3 or 10 move to 5; a request already past 5 counts as full, no slot is taken back.
- Q5-Q7: the coordinator applied the defaults in section 8 (matching = the filter at submit; window decided once when the round's first message goes out; one "round full" message to the renter per round, only while the request is open).
- Gap found in round 2 (coordinator, 2026-11-03, REVISED after measuring): before the round's first lead is really sent the stored decision is unknown, and round 2 treated unknown as "priority", refusing every below-50 submit. Measured: this broke 40+ old cb2a/cb2b flows where a broker submits before the first send. Rule from now on: when the stored decision is unknown, submit_refusal (and only the submit path) computes the window decision for that moment once, exactly as L5 would at first send; if nobody reaches 50 the submit is open. Scans and refreshes never recompute (Q7, no recursion). The decision is still stored only at the first real send.
