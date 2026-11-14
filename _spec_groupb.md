# GROUPB round 0 spec (gate, 25/10/2026, main dce9b81)

Report in Vietnamese only. Read D:\TrueNest\codex_rules.md (R1-R26) before coding.
Items: S8, R4, V5, E4 of docs/reviews/e2e-gaps-ranked-2026-10-25.md (rows 9, 17, 18, 14),
plan rows in docs/reviews/e2e-sim-plan-2026-10-25.md (S8 :152, R4 :165, V5 :181, E4 :118),
check specs D:\TrueNest\TrueNestE2E\docs\e2e-checks\E_S.md (E4 :59, S8 :207) and R_V.md
(R4 :110, V5 :329). Owner order 25/10: B runs after A (XBFIX-1, DECIDE25), DATALOSS and
CLIENTGENDER. Acceptance tests: tests/acceptance/groupb/ (written by the gate, rule R21).

## 0. Split (recommendation)

15 product files in total (section 6) > 12, so two lanes:

- GROUPB-1 "báo việc mới" (S8, R4): 6 files, bot side only, no mini app file.
  Tests: test_gb_s8_match_notice.py, test_gb_r4_report_buttons.py.
- GROUPB-2 "kết quả buổi xem và tin cũ" (V5, E4): 10 files, includes the mini app
  viewings sheet, so the CLAUDE.md UI gate applies (390px shots, Telegram light/dark).
  Tests: test_gb_v5_viewing_result.py, test_gb_e4_stale.py.
Both add one function each to write_core.py (different functions); run them one after the
other, GROUPB-1 first (S8 is the sales item).

## 1. Measurements on main (rule: measure before saying)

Probe run on main dce9b81 through the real paths (bot.on_callback, feat_intake._process_buffer,
webapp/server.py on 127.0.0.1, feat_match.process_outbox_notifications), fresh temp DB:

- S8: every publication goes through write_core.submit_listing (write_core.py:29). On
  "submitted" it queues only "referral_check" (write_core.py:133). Bot save (paste, then
  cfm:hl_done, then cfm:save) and web PUT /api/listing/<id>/status {"status":"submitted"}
  (webapp/api.py:617 -> db/listing_rules.py:307-314 -> submit_listing) both leave outbox
  ['referral_check']; the poller then sends the broker 0 messages with two fitting clients.
  The rule "which of my clients fit this listing" already exists: db.matching.listing_clients
  (db/matching.py:527), used by the bot screen "khách hợp với căn này" (feat_clients.py:
  2008-2064, send buttons client:send:<client>:<listing> at :2053-2055, full list
  lclients:<listing>:<page>) and GET /api/listing/<id>/clients (webapp/api.py:381). Automatic
  matching is a Pro feature on bot and web (gate feature "auto_match", feat_clients.py:2015).
  POST /api/listings with photo_add_urls of fake /media/ paths answers 400 photos invalid, so
  the web test publishes a complete draft through PUT status.
- R4: POST /s/<token>/report (webapp/share.py:1053-1079) -> db.share.create_listing_report
  (db/share.py:314-347): one "listing_report" outbox row per listing per Vietnam day. Payload
  db/share.py:294-311: text "⚠️ <b>Khách báo cáo tin</b>\n\n🏠 <name>\nLý do: <b><reason></b>",
  button_text "Mở căn". Poller feat_match.py:835-848 sends one web_app button. Probe: 1
  message, buttons ['Mở căn']. The report is gated by notify_booking ("Khách đặt lịch"), noted,
  not changed. The status writers already exist: listing_rules.change_listing_status
  (db/listing_rules.py:294) and listing_rules.refresh_listing (db/listing_rules.py:322), behind
  the listing detail callbacks rented:<id>:<page>:<filter> (feat_listings.py:522-538) and
  refresh:<id>:<page>:<filter> (feat_listings.py:502-519), routed at bot.py:1475-1480; both
  check ownership through usable_listing.
  Decision gap: the plan says "Đã cho thuê / Vẫn còn (quyết định 21/10)", but the 21/10 record
  (memory project-e2e-decisions-21-10) says only "kèm nút mở căn để sửa". Label: not proven
  either way; owner question Q1.
- V5: the result question (feat_remind_viewings.py:60-66, buttons :74-80) has "✅ Đã xem",
  "🚫 Khách không đến", "❌ Huỷ lịch", "Tắt loại này"; it goes once (max_attempts=1, :112;
  measured: 16:55 none, 17:05 one, 17:10/18:00/20:30 none). "✅ Đã xem" (vw:seen,
  feat_viewings.py:551-557) opens the typing flow; the viewing stays "scheduled" after the tap.
  The prompt text is fixed "Hôm qua {pn} dẫn ..." (feat_viewings.py:607 and :619); probe at
  17:05 for a 15:00 viewing the same day: "Hôm qua anh dẫn <b>...</b> xem 1 căn." The right
  word already exists: feat_remind_viewings._day_part (feat_remind_viewings.py:44-57). Mini app
  sheet (pages-lists.js:285-317): "Bỏ qua, chỉ ghi đã xem" posts /api/viewing/<id>/done {}
  (2 taps, no typing) or typed text; server rule write_core.close_viewing_with_feedback
  (write_core.py:324), which refuses "_all" when the viewing has listings.
- E4: the only live reminder is one line of the morning brief "• Tin cần làm mới — N căn quá
  14 ngày" (db/remind_digests.py:77-80) plus "Xử lý tin cũ" (stale:more:0, :93-94), as the owner
  decided 21/10. The brief already has 6 buttons: up to 5 specs (db/remind_digests.py:105) plus
  Dashboard (feat_remind_digests.py:142-143). "Xử lý tin cũ" shows one listing at a time with
  "1 ✅ / 1 ❌ / 1 ❓ / ➡️ Bỏ qua" (feat_stale.py:255-272): 2 taps for the first listing, 1 for
  each next. feat_notify.sweep_stale_listings (feat_notify.py:264) is never scheduled (only
  tests/test_backend_hardening.py:941) and uses its own 14-day loop, not db.today: dead code,
  noted, not in scope.

## 2. S8 (GROUPB-1)

Behaviour: when a listing of a Pro (or pilot) broker becomes "submitted" through
write_core.submit_listing, the bot sends ONE message naming the broker's open clients that fit
it (db.matching.listing_clients, same rule as the C9 screen), one send button per client. A
(listing, client) pair is announced at most once: later edits, re-publication after a status
round trip, or a second submit never repeat it. No fitting client: nothing is sent. Other
brokers' clients never appear. At most 6 buttons.

Files and layer (R24):
- db/listing_match_notice.py, NEW (domain): new_listing_match_notice(broker_id, listing_id,
  now_ts) -> None or {"text", "buttons": [{"text", "callback_data"}]}. Reads
  gate.feature_refusal(broker_id, "auto_match"), the notify pref (Q2), calls
  matching.listing_clients(broker_id, {"id": listing_id}, limit=None), keeps only clients not
  yet claimed with db.remindlog.claim("listing_match", listing_id, client_id, broker_id,
  now_ts) (no schema change), renders S8-T1..T3. Pattern: db/remind_digests.build_morning_brief.
- write_core.py (domain): submit_listing queues db.queue_notification("listing_match",
  payload={"broker_id", "listing_id"}) next to referral_check, only when kind is "submitted".
- feat_notify.py (bot UI): send_listing_match_notice(ctx, payload) turns the spec into an
  InlineKeyboardMarkup and sends it.
- feat_match.py (bot UI): one elif "listing_match" in process_outbox_notifications that calls
  feat_notify (dispatcher and kind land in the same lane, R14).

Texts (Vietnamese, pronoun of the reader through db.brokers.broker_pronoun):
- S8-T1 first line: "🏠 Căn vừa đăng {tên căn} hợp với {n} khách của {pn}:" then one line per
  shown client "{i}. {tên khách} — {tóm tắt nhu cầu}" (reuse the C9 line and its pet / over
  budget notes).
- S8-T2 buttons: "{i}. Gửi cho {tên khách}" -> client:send:<client>:<listing> (existing send
  flow) for at most 4 clients; when more fit: "👥 Xem cả {n} khách" -> lclients:<listing>:0.
- S8-T3 last button: "Tắt loại này" -> notify:off:<pref of Q2>.

## 3. R4 (GROUPB-1)

Behaviour (Q1 option A): a report with reason "rented" reaches the broker as today plus two
buttons: "🏠 Đã cho thuê" and "✅ Vẫn còn"; "Mở căn" stays. One tap on Đã cho thuê sets the
listing rented through listing_rules.change_listing_status, no second question, and the result
offers "Ghi deal" (owner DATALOSS Q3/Q5, 25/10). One tap on Vẫn còn calls
listing_rules.refresh_listing(..., "available", source="bot"). The report row stays in the admin
queue (reviewed stays 0). Another broker's tap changes nothing. Other reasons keep only "Mở căn".
Reusing the detail callbacks rented:<id>:0:s:a and refresh:<id>:0:s:a is allowed and preferred
(R15): one handler, one result text, ownership already checked.

Files and layer:
- db/share.py (domain): format_listing_report_notification adds "buttons" (list of {"text",
  "callback_data"}) for reason rented; keeps text_html and button_text.
- feat_match.py (bot UI): the listing_report branch renders payload buttons in front of the
  "Mở căn" web_app button.
- feat_listings.py (bot UI): only if mark_rented still lacks "Ghi deal" after DATALOSS merges.

## 4. V5 (GROUPB-2)

Behaviour: the result question gets "👍 Đã xem, khách thích"; one tap closes the viewing done
with feedback {"_all": "Khách thích"} (V5-T1), records contact and moves an early client to
"viewed" exactly as close_viewing does, leaves no typing step open; a second tap or an old
message answers the existing closed sentence (write_core.VIEWING_CLOSED_TEXT path), another
broker's tap changes nothing. "✅ Đã xem" keeps the typing flow, and its prompt says the real
day: "Sáng nay / Chiều nay / Tối nay / Hôm qua / Thứ N, dd/mm" from one shared function using
the Vietnam clock (vntime.now, R12). Web: POST /api/viewing/<id>/done {"liked": true} (V5-T2)
gives the same row. Mini app (Q4 option A): the feedback sheet gets a "👍 Khách thích" button
that posts {"liked": true}; "Bỏ qua, chỉ ghi đã xem" and typed feedback stay as they are.

Files and layer:
- db/viewings.py (domain): day_part(scheduled_at, now) (moved from feat_remind_viewings._day_part,
  same output).
- write_core.py (domain): VIEWING_LIKED_TEXT = "Khách thích"; close_viewing_liked(broker_id,
  viewing_id) -> close_viewing(..., "done", feedback=json {"_all": VIEWING_LIKED_TEXT}).
- feat_remind_viewings.py (bot UI): the new button (vw:liked:<id>, 5 buttons in total);
  _day_part delegates to db.viewings.day_part.
- feat_viewings.py (bot UI): vw_liked handler; _begin_feedback uses db.viewings.day_part.
- bot.py (bot UI): act "liked" in the vw: branch (bot.py:1148-1200). One line.
- webapp/api_clients_deals.py (web handler): close_viewing_api accepts "liked" (bool) besides
  "feedback"; "liked" true calls close_viewing_liked; anything else stays unknown_field 400.
- webapp/static/v2/api2.js (front): doneViewing passes {liked:true} when asked.
- webapp/static/v2/pages-lists.js (front): the sheet button; no rule in JS.

## 5. E4 (GROUPB-2)

Behaviour (Q3 option A): keep the 21/10 flow and the 6 buttons; the brief line names the oldest
stale listings, at most 3, oldest first: "• Tin cần làm mới — 3 căn quá 14 ngày: Toà A, Toà B,
Toà C" (names from the existing listing label helper; same count from db.today). Nothing else
changes. If the owner picks B or C, the gate rewrites test_gb_e4_stale.py first.

Files and layer:
- db/remind_digests.py (domain): build_morning_brief takes stale_names (default empty: old
  output byte for byte, R1/R25).
- feat_remind_digests.py (bot UI): passes db.today.listings_to_refresh(broker, limit=3) labels.

## 6. Files, overlap with lanes in flight

| File | Item | Lane in flight that also edits it |
|---|---|---|
| db/listing_match_notice.py (new) | S8 | none |
| write_core.py | S8, V5 | DATALOSS |
| feat_notify.py | S8 | none |
| feat_match.py | S8, R4 | XBFIX-1 |
| db/share.py | R4 | CLIENTGENDER |
| feat_listings.py (maybe) | R4 | DATALOSS |
| db/viewings.py | V5 | none |
| feat_remind_viewings.py | V5 | DECIDE25 |
| feat_viewings.py | V5 | DATALOSS |
| bot.py | V5 | CLIENTGENDER |
| webapp/api_clients_deals.py | V5 | CLIENTGENDER (per _spec_xbfix.md part 4) |
| webapp/static/v2/api2.js, pages-lists.js | V5 | DATALOSS (webapp/static/v2/*) |
| db/remind_digests.py | E4 | none |
| feat_remind_digests.py | E4 | DECIDE25 |

So GROUPB-1 starts after XBFIX-1, DATALOSS and CLIENTGENDER merge; GROUPB-2 after DATALOSS,
CLIENTGENDER and DECIDE25. That matches the owner order (A, then B).

## 7. Tests (tests/acceptance/groupb/, strict xfail through XF, red on main by AssertionError)

Harness gb_harness.py (bot, web server, node page runner gb_page.js, outbox poller, pinned
Vietnam clock, morning brief builder). gb_page.js is dataloss/dl_page_r1.js plus two runner
fixes for sheets (header comment).

| Test | Item | main |
|---|---|---|
| s8::test_bot_saved_listing_announces_both_fitting_clients_in_one_message | S8 | XF |
| s8::test_notice_speaks_with_the_broker_pronoun | S8, S8-T1 | XF |
| s8::test_web_published_listing_gets_the_same_notice | S8, bot = web | XF |
| s8::test_editing_or_republishing_the_listing_does_not_announce_again | S8 | XF |
| s8::test_many_fitting_clients_stay_within_six_buttons_and_offer_the_full_list | S8-T2 | XF |
| s8::test_no_notice_when_no_client_fits, test_free_broker_gets_no_match_notice | controls (Q2 A) | green |
| r4::test_rented_report_offers_rented_and_still_available | R4 | XF |
| r4::test_one_tap_rented_marks_the_listing_rented_and_offers_the_deal | R4, DATALOSS Q3 | XF |
| r4::test_one_tap_still_available_confirms_the_listing_and_keeps_the_report | R4 | XF |
| r4::test_another_broker_cannot_use_the_report_buttons | R4, R11 | XF |
| r4::test_bot_rented_tap_and_web_status_change_give_the_same_row | bot = web | XF |
| r4::test_second_report_same_listing_same_day_sends_nothing_more | control | green |
| r4::test_wrong_price_report_gets_no_status_buttons | control (Q1 A) | green |
| v5::test_result_question_offers_one_tap_liked | V5 | XF |
| v5::test_one_tap_liked_closes_the_viewing_without_typing | V5, V5-T1 | XF |
| v5::test_liked_tapped_twice_or_by_another_broker_changes_nothing | R11 | XF |
| v5::test_web_liked_gives_the_same_row_as_the_bot | bot = web, V5-T2 | XF |
| v5::test_mini_app_sheet_records_liked_in_one_tap | mini app in node | XF |
| v5::test_mini_app_sheet_skip_records_seen_without_feedback | mini app control | green |
| v5::test_seen_prompt_for_a_viewing_earlier_today_says_chieu_nay | V5 day word | XF |
| v5::test_seen_prompt_uses_vietnam_date_when_host_date_differs | R12 | XF |
| v5::test_seen_prompt_for_yesterday_still_says_hom_qua, test_result_question_goes_once_that_evening | controls | green |
| e4::test_brief_line_names_the_old_listings_oldest_first | E4 (Q3 A) | XF |
| e4::test_brief_counts_three_and_keeps_at_most_six_buttons, test_one_tap_confirms_the_shown_listing_and_drops_the_count, test_bot_confirm_and_web_refresh_give_the_same_count | controls, bot = web | green |

Existing tests that may change: none known. R26 applies to every file of section 6 (for
example tests that import feat_remind_viewings, feat_match, db.share, remind_digests).

## 8. Mutations (G1; each against the named test file only, G7)

- submit_listing without the listing_match queue -> s8 bot and web tests red.
- new_listing_match_notice without the remindlog claim -> s8 no-repeat test red.
- listing_match_notice shows every client (no cap of 4) -> s8 six-button test red.
- format_listing_report_notification without "buttons" -> r4 offer test red.
- the Vẫn còn button wired to change_listing_status(..., "rented") -> r4 still-available test red.
- close_viewing_liked returns ok without writing -> v5 one-tap and web parity tests red.
- db.viewings.day_part always "Hôm qua" -> v5 Chiều nay and R12 tests red; ignoring the pinned
  clock (datetime.now of the host) -> R12 test red.
- pages-lists.js "Khách thích" button posting {} -> v5 mini app liked test red.
- build_morning_brief ignoring stale_names -> e4 names test red.

## 9. Must not happen

- A notice lists another broker's client, a closed client (deposited, contracted, rented,
  cancelled) or a client outside the listing's hard rules; the same pair announced twice.
- A Free broker with the pilot off gets the S8 notice (unless Q2 says otherwise).
- A report button changes a listing of another broker, or clears the admin review flag.
- "khách thích" closes a viewing of another broker, reopens a closed one, or stores text that
  is not V5-T1.
- The morning brief gets a 7th button; the stale count of the brief differs from /api/today.
- Business rules in feat_*.py, webapp handlers or JS (R24): matching, the once-per-pair claim,
  the day word and the liked feedback live in db/ or write_core.

## 10. Questions for the owner (open points only)

Q1 (R4) Tin khách báo "đã cho thuê" có nút gì? Bản ghi quyết định 21/10 chỉ nói "nút mở căn để
sửa"; kế hoạch sim ghi thêm "Đã cho thuê / Vẫn còn" và gán cho 21/10.
A: lý do "đã cho thuê" có ba nút Đã cho thuê / Vẫn còn / Mở căn, lý do khác chỉ Mở căn (đề xuất)
· B: mọi lý do đều có ba nút · C: giữ một nút Mở căn, R4 coi là đạt.
Q2 (S8) Báo căn mới khớp khách cũ: ai nhận, công tắc nào, có tính vào trần 3 tin/ngày?
A: chỉ Pro và đợt thử (như màn khách hợp với căn này), công tắc "Lead phù hợp", không tính vào
trần vì là phản hồi việc môi giới vừa làm, chỉ báo cặp căn-khách chưa báo (đề xuất) · B: công
tắc "Nhắc việc tồn" và tính vào trần · C: Free cũng nhận một dòng mời nâng gói.
Q3 (E4) "1 chạm mỗi căn ngay trong tin nhắc" không làm được nếu giữ quyết định 21/10 (một dòng +
nút Xử lý tin cũ) và luật 6 nút (bản tin đang đủ 6 nút). Hiện tại: căn đầu 2 chạm, mỗi căn sau
1 chạm. A: giữ luồng, dòng tin cũ nêu tên tối đa 3 căn, E4 coi là đạt do quyết định (đề xuất) ·
B: thêm tin nhắc tin cũ riêng mỗi tuần một lần với 3 nút "✅ <tên> còn trống", tính vào trần 3
tin/ngày · C: trong bản tin thay nút Tắt bằng nút ✅ cho căn cũ nhất.
Q4 (V5) "Khách thích" có trên mini app không? A: có, thêm nút "👍 Khách thích" trong bảng ghi kết
quả ở Lịch xem, cùng hàm máy chủ (đề xuất, luật bot = mini app) · B: chỉ bot, mini app giữ
"Bỏ qua, chỉ ghi đã xem".

## Owner answers (25/10, popup): Q1 = A, Q2 = A, Q3 = A, Q4 = A. Tests as written stand.
