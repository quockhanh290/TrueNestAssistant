# DEAL30 spec (round 0) - item 4 of the renter flow: TrueNest-sourced deals, 30% fee, broker closing report

Written 07/11/2026 on deal30 (from main 0ab7a90). Spec only; no product code in this round.
Acceptance tests: tests/acceptance/deal30/ (red on main by AssertionError; see MUTATIONS.md there).
Sources: owner popup 07/11 (points 1, 2, 8, 9, 10 of .coord/clientbot/decisions-s9b-4-4c-2026-11-07.md),
coordinator note 07/11 (ADMINCFG settings store), codex_rules R1-R26, gate_rules G1-G12.

DEPENDENCY: DEAL30 code starts after ADMINCFG lands its settings store (db/settings.py, part "kho cai dat").
DEAL30 does not build any admin screen; the fee switch, the rate and the bank/MoMo text are read through
settings.get(key) and written (by the admin page of ADMINCFG, or by tests) through settings.set(key, value, actor).

## 0. What main does today (measured by reading, file:line on 0ab7a90)

- config.py:67 PLATFORM_FEE_RATE = 0.20 from env; feat_payment.py:75 platform_fee_for uses it for EVERY deal.
- db/deals.py:113 create_deal has no link to the renter flow; the deals table (db/core.py:194) has no source column.
- write_core.py:510 record_deal is the one deal writer for bot (feat_deals.py:552) and web
  (webapp/api_clients_deals.py:792). It marks a pilot waiver (write_core.py:554) and always returns
  enqueue_deal_fee_instructions True on success.
- webapp/api_clients_deals.py:813 queues deal_fee_instructions when gate.fee_is_shown(broker) (pilot off), for any deal.
- db/gate.py:256 fee_owed_for_deal = commission > 0 and not waived and not paid. db/deals.py:406 unpaid_deals,
  :425 has_unpaid_debt. renter_schedule.py:251 save_schedule drops a broker with debt from the brokers who get the
  renter's free slots (this lock stays as is).
- Pilot: db/gate.py:68 pilot_mode_status, :232 mark_deal_fee_waived (durable per deal, table pilot_fee_waivers).
  Admin switch PUT /api/admin/pilot-mode (webapp/server.py:510) and bot /pilotmode.
- A renter viewing is linked to the broker: renter_schedule.py:378 confirm sets renter_contact_intents.status=booked,
  contact_released_at, client_id (a client row created in the broker's book) and viewing_id (a normal viewings row).
  renter_shortlist(request_id, broker_id, listing_id) holds the homes.
- Broker viewing feedback: feat_remind_viewings.py:55-80, sent once (max_attempts=1) 2 h to 3 days after the viewing
  (db/remind_viewings.py:31), buttons vw:seen, vw:liked, vw:noshow, vw:cancelrem, off. Same for every viewing.
- "Rented" status: db/listing_rules.py:786 change_listing_status, called by feat_listings.py:490 (setstatus:),
  :530 (mark_rented), feat_stale.py:435, feat_refresh.py:57, webapp/api.py:791 set_status. After a change both sides
  call db/deals.py:31 offer_deal_after_status (a "Ghi deal" offer, no renter question).
- Renter notices: renter_notify.py:29 _add queues into renter_message_queue; :340 outbox_batch applies quiet hours
  22:00-07:00 (renter_notify.py:17 quiet_until); ENDED_KINDS (:235) are the only kinds sent after a request closed.

## 1. Rules (numbered; each rule names the acceptance test that fails when it is removed, R19)

D1 TrueNest source. A deal is TRUENEST-sourced when the broker received a TrueNest renter's contact for it:
   a renter_contact_intents row with this broker_id and contact_released_at not null (status booked, or cancelled
   after release; a cancel after release does not remove the link), AND either the deal's client_id equals the
   intent's client_id (the card renter_schedule.confirm made), or the broker reported "closed" for this listing on
   that renter's viewing (D6 button or D7 "yes"), AND the release is inside the attribution window (Q4 = A:
   90 days). Otherwise the deal is OWN. A home that was only on the renter's shortlist does not make a
   deal TrueNest by itself: the broker's word decides (khung v3 "deal chi tinh khi moi gioi bao da chot"); D7 asks.
   One shared function decides it: db/deal_source.truenest_link(broker_id, client_id=None, listing_id=None, path=None)
   -> None or {"request_id", "viewing_id", "renter_name", "client_id"}. Every deal writer goes through record_deal,
   so a broker who records the deal by hand on the client card still gets source truenest (no bypass).
   Tests: test_deal30_fee.py::test_truenest_client_deal_charges_30_percent,
   ::test_closed_report_makes_another_card_truenest, ::test_own_client_deal_has_no_fee.
D2 Fee terms are decided once, when the deal is created, and stored on the deal (like the pilot waiver):
   new deals columns source TEXT ('truenest'|'own'), renter_request_id TEXT, viewing_id TEXT, fee_rate REAL,
   fee_vnd INTEGER, fee_reason TEXT. One function db/deal_source.fee_terms(broker_id, client_id, listing_id,
   commission_vnd, path=None) returns these fields. Table:

   | source   | settings TRUENEST_FEE_ENABLED | pilot at creation | fee_rate        | fee_vnd           | fee_reason  | debt | bank text sent |
   |----------|---------------------------|-------------------|-----------------|-------------------|-------------|------|----------------|
   | own      | any                       | any               | 0               | 0                 | own_client  | no   | no             |
   | truenest | any                       | on                | 0 (Q1 = A)      | 0                 | pilot       | no   | no             |
   | truenest | off                       | off               | 0               | 0                 | switch_off  | no   | no             |
   | truenest | on                        | off               | settings rate   | round(comm*rate)  | charged     | yes  | yes            |

   Changing the switch or the rate later never changes an existing deal (test ::test_switch_change_does_not_touch_old_deals).
   Editing the commission of a charged deal recomputes fee_vnd with the STORED fee_rate (db/deals.update_deal), also in
   deal_audit fee_old/fee_new. Rounding: fee_vnd = round(commission_vnd * fee_rate) to whole VND (Python round; the
   tests avoid .5 cases). Pilot is checked before the switch: pilot on gives fee_reason pilot whatever the switch says.
   Tests ::test_commission_edit_uses_the_stored_rate, ::test_odd_commission_rounds_to_whole_vnd,
   test_deal30_decided.py::test_pilot_on_switch_off_is_pilot_reason.
D3 Rate and payment text come from the ADMINCFG store (D:/TrueNest/TrueNestADMIN/.coord/admincfg/spec.md:47-49):
   settings.get("TRUENEST_FEE_ENABLED") (bool, default False), settings.get("TRUENEST_FEE_RATE") (float, default 0.30,
   range 0-0.5), settings.get("PAYMENT_BANK"), settings.get("PAYMENT_MOMO") (text). Order of truth is the ADMINCFG one:
   a valid DB row wins over the env variable of the same name, env is only the default, then the code default.
   PLATFORM_FEE_RATE (old 20%) no longer applies to anything new: an own-client deal pays 0, a TrueNest deal pays
   TRUENEST_FEE_RATE. Its only remaining use is the value written into deal_audit for rows with fee_rate NULL (none
   exist, see Q2). The audit of a new deal writes the deal's stored fee_rate.
   Tests ::test_rate_comes_from_settings, ::test_commission_edit_uses_the_stored_rate.
D4 Fee owed: db/gate.fee_owed_for_deal reads the stored fee_vnd > 0 (and not paid, not waived). has_unpaid_debt and
   the renter_schedule.py:251 lock are unchanged code paths; they now only see charged TrueNest deals.
   Tests ::test_truenest_client_deal_charges_30_percent (debt, then [Da nhan tien] clears it),
   ::test_own_client_deal_has_no_fee, ::test_switch_off_records_deal_without_asking_money.
D5 Payment flow for a charged deal is the existing one: feat_payment.payment_instructions_text shows the stored rate
   (30%), the stored fee_vnd, the settings bank/MoMo and the short id; the broker sends the bill photo; the admin taps
   [Da nhan tien] (pay_confirm_cb -> mark_deal_paid). For a deal with fee_vnd 0: only "Da ghi nhan deal" (no bank, no
   amount), and record_deal returns enqueue_deal_fee_instructions False; the web create route queues
   deal_fee_instructions only when the deal's fee_vnd > 0 and returns "fee": null otherwise. The "fee" block of
   POST /api/deals (and of each deal in GET /api/deals) is {"platform_fee_vnd": int, "rate": the stored fee_rate as a
   fraction (0.30), "paid": bool, "bank": text, "momo": text, "transfer_note": text}; the mini app shows the rate.
   Tests ::test_web_and_bot_record_the_same_terms, ::test_switch_off_records_deal_without_asking_money.
D6 Broker closing report, TrueNest viewings only (viewing_id present in a released intent). The R2 feedback message
   for such a viewing first asks whether the viewing happened: [Co, da xem] (new callback, prefix dov:),
   [Khach khong den] (vw:noshow: as today), [Huy lich] (vw:cancelrem: as today), off button. After "yes", one question
   per home of the viewing with four buttons: [Khach da chot] [Dang tien toi chot] [Khach con can nhac] [Khach da loai]
   (outcome codes closed, closing, considering, dropped). Callback data (fixed, the tests find buttons by it, never by
   label): happened yes = dov:y:{viewing_id}; per home = dol:{outcome}:{viewing_id}:{i} (i = index in
   viewing.listing_ids); after closed the bot offers one button deal:tn:{viewing_id}:{i} that opens the existing deal
   flow at the commission step with the renter's client card and that home already chosen (the prompt names both). An OWN viewing keeps main's message and buttons
   byte for byte (R25). Shared domain: db/deal_outcome.record_happened(broker_id, viewing_id, happened, source) and
   record_listing_outcome(broker_id, viewing_id, listing_id, outcome, source); read listing_outcomes(viewing_id)
   -> {listing_id: code}. Web: POST /api/viewing/{viewing}/outcome with {"happened": true} or
   {"listing_id": id, "outcome": code}. "closed" offers the deal form prefilled (client from the intent, listing,
   source truenest); the deal itself is still written by record_deal (D1-D5).
   Tests: test_deal30_outcome.py.
D7 Rented question (bot = web). When change_listing_status returns changed to rented, both the bot handlers and
   webapp/api.py set_status call ONE function db/deal_outcome.rented_by_candidates(broker_id, listing_id, path=None)
   -> list of {"request_id", "renter_name", "viewing_id"} (TrueNest renters who had this home in a released intent,
   newest first, at most 3). Bot: a message "Co phai khach {ten} thue can nay khong?" with one [Dung, khach {ten}]
   button per candidate and [Khong, khach khac]. Web: set_status returns "ask_renter": [{"request_id", "name"}]
   ([] when none). Answer: db/deal_outcome.answer_rented_by(broker_id, listing_id, request_id or None, source);
   yes = outcome closed for that viewing and listing (same effect as D6 closed). Web route
   POST /api/listing/{listing}/rented-by {"request_id": str|null}.
   Tests: test_deal30_rented.py.
D8 Neutral renter question. When the broker reports closed or closing (D6, D7), queue ONE renter notice kind
   notice:deal_check per (request, listing) (renter_notify._add, ref = listing_id). Text from renter_text kinds
   deal_check_ask {home}, deal_check_deposited, deal_check_negotiating, deal_check_not_renting, deal_check_thanks in
   en, vi, ru, zh, ko. The text never says what the broker said: no broker name, no word for closed/confirmed/reported.
   Answer codes deposited, negotiating, not_renting go to renter_deal_checks (request_id, listing_id, answer,
   answered_at) through renter_deal_check.record_answer(renter_tg, request_id, listing_id, answer) (a renter who does not
   own the request is refused); read back with renter_deal_check.answers(request_id) -> {listing_id: answer}. The deal and its
   fee never change from the renter's answer. notice:deal_check joins ENDED_KINDS (sent even if the request closed).
   Only closed, closing and a D7 answer (yes, or "khach khac" per D12) queue it; considering, dropped, a no-show and
   happened = False never do.
   Tests: test_deal30_renter_check.py (incl. ::test_other_outcomes_do_not_ask_the_renter).
D9 Renter cadence: notice:deal_check is not sent between 22:00 and 07:00 Vietnam time and not within 3 hours after any
   earlier renter_message_queue message SENT to the same renter; it is never repeated (renter silence has no effect).
   Test ::test_deal_check_waits_for_quiet_hours_and_three_hours, ::test_renter_is_asked_once.
D10 Broker silence. The D6 question goes at the first R2 time (viewing + 2 h, outside quiet hours), then again at
   first ask + 24 h and + 72 h, only while something is unanswered. At first ask + 96 h with no answer, write a
   silence event (db/deal_outcome, one per viewing). This 96 h point is the spec's choice for "then record silence"
   (owner said: ask, +24 h, +72 h, then silent); the coordinator may move it. A late answer is always accepted (bot
   button or web); its silence event then carries answered_late = 1. An answer stops the nudges for what it answers
   (all homes answered, or a no-show / cancel = nothing left); while some homes are unanswered the nudge asks only
   those. db/deal_outcome.silence_flag(broker_id, now) is True when the
   broker has >= 3 silence events in the last 90 days; db/deal_outcome.silence_events(broker_id, since_ts) -> list of
   {"viewing_id", "at", "answered_late"} (0 or 1). The flag is only shown to the admin (the morning message to
   Khanh is a later lane); it never touches matching, scheduling, debt or tier (owner points 9, 10).
   Tests: test_deal30_silence.py (incl. ::test_answer_stops_the_nudges).
   Clock: every product path here takes time from time.time / db.core._now / db.vntime.now (the tests fake these
   three with one clock); never datetime.now() directly.
D12 Flag for Khanh, never automatic: see section 5 Q5.
D11 Not in DEAL30 (owner point 10): no rate reduction when the renter confirms, no ban, no score penalty, no morning
   digest for Khanh, no renter move-in date. S9b renter progress questions stay in their own lane.

## 2. Layers (R24)

Domain (no telegram, no webapp import): db/settings.py (ADMINCFG), db/deal_source.py (new), db/deal_outcome.py (new),
db/deals.py, db/gate.py, db/core.py (migration of the six deals columns and the new tables deal_outcomes,
deal_silence, renter_deal_checks), db/remind_viewings.py (due outcome questions), write_core.record_deal,
renter_notify.py (deal_check cadence, ENDED_KINDS), renter_deal_check.py (new: content + record_answer), renter_text.py.
Bot UI: feat_payment.py (text only, reads stored terms), feat_remind_viewings.py, feat_viewings.py (dov:, dol:),
feat_listings.py, feat_stale.py, feat_refresh.py (rented question, dlr: callbacks), bot.py dispatch,
feat_renter_outbox.py (send notice:deal_check, rdc: callbacks).
Web handlers: webapp/api.py set_status, webapp/api_clients_deals.py create_deal_api, new outcome + rented-by routes in
webapp/server.py. Front end (webapp/static/v2): the rented-by sheet and the outcome sheet need a mock approved by the
owner first (CLAUDE.md design rules); until then the web side is API only.
config.py: DEAL_FEE_ENABLED, DEAL_FEE_RATE defaults only.

Every place that computes a fee today multiplies the commission by config.PLATFORM_FEE_RATE through
feat_payment.platform_fee_for. All of them must read the deal's stored fee through ONE domain function
db/deal_source.deal_fee_vnd(deal) (fee_vnd of the row; for an edit preview, the new commission times the stored
fee_rate): db/deals.py:199-206 (month_summary), :347-348 and :383 (audit fee_old/fee_new), feat_deals.py:175, :232-233,
:287, feat_payment.py:107, :214, webapp/api_clients_deals.py:821, :834. Test
test_deal30_fee.py::test_month_summary_and_web_list_count_only_charged_fees.

## 3. Draft texts

Renter (English first; vi below; ru/zh/ko translated from en and back-translated before merge):
- deal_check_ask: en "How is it going with {home}?" / vi "Căn {home} của bạn giờ thế nào?"
- deal_check_deposited: en "Deposit paid / signed" / vi "Đã đặt cọc / ký"
- deal_check_negotiating: en "Still negotiating" / vi "Đang thương lượng"
- deal_check_not_renting: en "Not renting it" / vi "Không thuê"
- deal_check_thanks: en "Thanks, noted." / vi "Cảm ơn bạn, mình đã ghi lại."

Broker (Vietnamese, pronoun from get_pronoun):
- happened question: "💬 {Hôm nay/Hôm qua} {anh} dẫn {tên khách} (khách từ TrueNest) đi xem:\n{các căn}\n\nBuổi xem có diễn ra không ạ?"
  buttons "✅ Có, đã xem", "🚫 Khách không đến", "❌ Huỷ lịch".
- per home: "Căn {tên căn}: khách thế nào ạ?" buttons "🔑 Khách đã chốt", "⏳ Đang tiến tới chốt", "🤔 Khách còn cân nhắc", "👋 Khách đã loại".
- nudge (+24 h, +72 h): "Nhắc nhẹ: buổi xem với {tên khách} hôm {ngày}, {anh} cho em biết kết quả nhé." + the same buttons.
- rented question: "Có phải khách {tên} thuê căn này không ạ?" buttons "✅ Đúng, khách {tên}", "Không, khách khác".
- closed: "🔑 Ghi deal luôn để TrueNest tính phí nhé?" button "📝 Ghi deal" (prefilled).
- fee text (charged): existing payment_instructions_text with "{rate}%" from the deal; uncharged: "Đã ghi nhận deal."

## 4. Old tests that must change because of owner decision 1 (listed, not edited; R2 needs the brief to name them)

Measured by grep on 0ab7a90; each one asserts a fee or a debt for a deal with no TrueNest renter:
- tests/test_deal_edit_db.py:38, :121, :186-192 (fee_old/fee_new at 20% and fee_rate == .2 for own deals).
- tests/test_write_core.py:104 (enqueue_deal_fee_instructions True for an own client).
- tests/test_e2efix1_merged.py:144 (same flag True).
- tests/test_write_routes.py:120 (deal_fee_instructions queued for an own client via POST /api/deals).
- tests/test_pilot_mode.py:243-247 (after pilot off an own deal owes a fee and queues instructions).
- tests/test_pilot_bot_handlers.py:61-72 (expects "con no: 4.000.000d" = 20% of an own 20tr deal); :166-170 should stay green.
- tests/test_api_reads.py:49-52 ("owed" own deal) - check after the change.
- tests/acceptance/cb2b/cb2b_harness.py:196-197 (debt made by an own deal; the harness assert turns red, and every
  cb2b test that uses this debt helper with it) - acceptance file, the coordinator must rewrite its helper to make a
  TrueNest deal or monkeypatch has_unpaid_debt.
- scripts/e2e/scenarios/x.py:494 and z.py:191 (e2e debt made by own deals).
Tests that monkeypatch has_unpaid_debt (tests/acceptance/cb2b/test_cb2b.py:1003) are not affected.

## 5. Decided by Khanh 07/11 (popup)

Q1 = A. While pilot is on, every TrueNest fee is waived (fee_reason pilot, fee 0, no debt); the deal is still recorded
   with source truenest. The switch TRUENEST_FEE_ENABLED only matters once pilot is off. The waiver is frozen on the deal:
   turning pilot off later does not make it a debt. Test test_deal30_decided.py::test_pilot_waives_truenest_fee_and_stays_waived.
Q2 = no question needed. The coordinator counted the real DB read-only on 07/11: table deals has 0 rows (0 debts).
   No old data to migrate; rows with fee_rate NULL do not exist. Code still reads a NULL fee_rate as no fee (safe default, R14).
Q3 = A. Turning the switch off does not touch existing debts: they stay owed and keep the scheduling lock; the switch only
   applies to new deals. Test ::test_switch_off_keeps_existing_debt_and_lock.
Q4 = A. Attribution window 90 days from contact_released_at to the deal's creation. Test ::test_attribution_window_is_90_days.
Q5 (added by Khanh) -> rule D12: a home the broker showed to a TrueNest renter (released intent, home in that renter's
   shortlist, inside 90 days) where the broker answers "khach khac" to the D7 question, or records the deal on another
   client card without a closed report, is FLAGGED for Khanh: db/deal_outcome.review_flags(since_ts=0) -> list of
   {"broker_id", "listing_id", "request_id", "reason"} with reason "other_client" or "other_card", one per
   (request, listing, reason). No fee, no penalty, nothing automatic. The renter still gets the D8 neutral question
   (notice:deal_check) so the answers can be compared. Tests ::test_other_client_answer_is_flagged_and_renter_still_asked,
   ::test_deal_on_another_card_is_flagged_not_charged.
Silence point at first ask + 96 h (D10): accepted by Khanh.
