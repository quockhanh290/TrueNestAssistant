# XBFIX round 0 spec (gate, 25/10/2026, main dce9b81)

Report in Vietnamese only. Read D:\TrueNest\codex_rules.md (R1-R26) before coding.
Authoritative design for the cross-broker part: docs/design/xbroker-v1-spec-2026-10-21.md
(parts 2-5, texts N1-N10, D1-D6, K1-K7, T1-T7) with owner answers H1-H15 (21/10) and
the 20/10 ten decisions. This file does not repeat those texts; it names files, functions,
tests and what is still open.

## 0. Split (recommendation)

Product files measured: XBFIX items 1-3 need 8 Python files plus 2 mini app files; the
four 25/10 decisions need 5 other files. 15 > 12, so two lanes:

- XBFIX-1 (items X5, X8, X4/X6/X3): tests/acceptance/xbfix/ plus the 46 existing strict
  xfail tests listed in 3.1. Size L (it is the old XB2-XB5 queue of the 21/10 spec,
  never coded). Internal order if the coordinator wants two Codex rounds:
  XBFIX-1a = X5 connect + X8 trial (feat_match connect handlers, db/trial.py, db/match.py
  hold_slot, webapp/api.py submit_propose) then XBFIX-1b = X4 sync + X6/X3 close.
- DECIDE25 (quiet hours, viewing reminder outside the cap, add-area, Hội An listing):
  tests/acceptance/decide25/. Size S-M. Shares no file with XBFIX-1.

## 1. Measurements on main (rule: measure before saying)

- X5: request ids are "mr:" + 12 hex (db/match.py:212). "mresp:connect:mr:<hex>:<uid>"
  splits into 5 parts; feat_match.match_connect_request returns when len(parts) != 4
  (feat_match.py:1223-1225) after answer(): nothing written, nobody told. Accept and decline
  return when len(parts) != 3 (feat_match.py:1273, 1298). No code builds a mresp:connect
  button: _responses_text_kb (feat_match.py:327-356) gives only "Nhắn tin (Môi giới N)".
  bot.py:1387-1392 already routes mresp:connect/accept/decline. The shared parser
  _parse_mresp_cb (feat_match.py:275-278) already handles the colon id (mr_id = parts[2]:parts[3]).
- X8: db/trial.py:14 TRIAL_TIER["xbroker_match"] = "max"; check_trial (db/trial.py:113-130)
  gives Pro (True, 3). submit_propose does not consume; hold_slot does not check the trial.
  db/matching.receiver_may_get_lead (db/matching.py:604-617) already lets Pro receive leads.
- X4: db/clients.update_client never touches match_requests; requirements_summary is a
  snapshot at creation. X6: match_request_close (feat_match.py:538) only edits the group post;
  the relay (feat_match.py:1109-1215) never checks the request status. X3: the old button
  after release says REFUSAL_TEXT_VI["no_slot"] ("... chưa giữ slot ...") once the tick has
  deleted the row, "Hết giờ rồi ạ" before.
- T5: quiet hours < 08:00 or >= 21:00 (feat_reminders.py:87-89); evening digest window
  21:00-22:30 (feat_remind_digests.py:262-264): always inside quiet hours.
- Cap 3 automatic messages/day: not in code (no daily count in feat_remind*.py or
  db/remindlog.py). Lane C (T2/T3) adds it; DECIDE25 only adds a guard test.
- C5: read_client_requirements("thêm Hải Châu") = {"district": "Hải Châu"};
  merge_requirements (db/client_rules.py:452-455) replaces district/ward and empties
  accepted_areas. Also "Hải Châu hoặc Sơn Trà" reads only Hải Châu (not in scope, noted).
- L11: parser.parse_listing gives ward "Hội An"; db.validate.catalog_location rejects it;
  feat_intake._process_buffer (feat_intake.py:557-561) prints "Phường/xã chưa hợp lệ. Bạn
  kiểm tra ...". Side finding, not in scope: that field error says "Bạn" to a broker who chose
  "anh" (bot_field_error_message called without broker_id, feat_intake.py:174-176): pronoun leak.

## 2. XBFIX-1

### 2.1 Files (grep confirmed) and layer (R24)

- feat_match.py (bot UI): _responses_text_kb adds "🤝 Kết nối (Môi giới N)" for proposers
  only (K1); match_connect_request / accept / decline parse through _parse_mresp_cb (or one
  new shared parser) and call the db rule; close handler and the outbox loop send D1-D6 and
  N1-N10 from the work list the db functions return; relay refuses after close (D6).
- db/match.py (domain): may_connect(request_id, owner_id, responder_id) -> kind
  ("ok" / "not_owner" / "not_proposer" / "closed"); close_request(request_id, reason) ->
  list of notices (one close function for every path: owner tap, client status, expiry, N8);
  sync_requirement_change(request_id, now) -> notices (H1, H4-H8, 5-minute batching H5);
  hold_slot refuses with kind "trial_exhausted" (H15); consume_first_proposal_trial.
- db/trial.py (domain): TRIAL_TIER["xbroker_match"] = "pro" (H14); refund on failed save.
- db/matching.py (domain): only if receiver_may_get_lead must read the new tier rule; today
  it already passes Pro.
- db/clients.py (domain): update_client marks the open request "changed" when a
  requirement field changes (not name/phone/notes) and closes it on status rented /
  cancelled / deposit / signed (H10). Hook only; the rule lives in db/match.py.
- db/core.py (schema): columns for the snapshot, change count, pending-sync flag, last
  change time, per-response hold expiry, struck listing ids, close time, close-notified time,
  trial-consumed pair table.
- webapp/api.py (web handler): submit_propose calls the consume function; hold refuses with
  the same kind and text as the bot (T7); get_xbroker_requests returns trial remaining (-1 for
  Pro/Max) and required tier "pro".
- webapp/static/v2/pages-more.js, pages-lists.js: T2-T4 lines and struck listings: only if
  owner Q5 = A (UI gate of CLAUDE.md applies).
- bot.py: NOT touched if N8 reuses mreq:close (spec 2d option 2). Keep it that way.

### 2.2 Texts (Vietnamese, pronoun through db.brokers.broker_pronoun, {Pn}/{pn})

Use the texts of docs/design/xbroker-v1-spec-2026-10-21.md 2d, 3d, 4d, 5d verbatim with
"anh" replaced by {pn} / {Pn} of the reader. Fixed by this spec:
- K3 invitation: "🤝 Môi giới đăng yêu cầu [tóm tắt] muốn kết nối với {pn} về các căn {pn} đã đề xuất. Đồng ý thì hai bên nhận số liên hệ của nhau." buttons "✅ Đồng ý" (mresp:accept:<id>) and "❌ Từ chối" (mresp:decline:<id>).
- K6: "Nút này không dành cho {pn}." K7: "Yêu cầu này đã đóng, không kết nối được nữa."
- D1 must contain the words "đã đóng" and the request summary; D6 to the sender after close:
  "Yêu cầu này đã đóng, em không chuyển tin được nữa."
- T7: "{Pn} đã dùng hết 3 lượt thử Match liên môi giới. Nâng gói Pro để trả lời tiếp nhé." (bot and web, one function).
- X3 old button after release: waits for owner Q1.

### 2.3 Tests

New, tests/acceptance/xbfix/ (strict xfail through XF; red on main by AssertionError):

| Test | Item |
|---|---|
| test_xbfix_x5_connect::test_owner_response_screen_offers_connect_to_the_proposer_only | X5, K1 |
| ...::test_owner_connect_tap_with_real_request_id_records_owner_consent | X5 |
| ...::test_proposer_receives_invitation_whose_accept_records_consent_and_reveals | X5, K3, K4 |
| ...::test_proposer_decline_with_real_request_id_tells_the_owner | X5, K5 |
| ...::test_relay_button_with_real_request_id_still_opens_the_prompt | control |
| ...::test_stranger_connect_tap_records_nothing_and_tells_nobody | control, K6 |
| test_xbfix_x8_trial_tiers::test_pro_broker_has_unlimited_cross_broker_matching | X8, H14 |
| ...::test_pro_trial_status_on_web_is_unlimited_and_names_pro | X8, H14, bot = web |
| ...::test_max_broker_stays_unlimited, test_free_broker_still_starts_with_three_trials | controls |
| test_xbfix_x6_close_bot_path::test_owner_close_tells_the_holder_and_the_proposer_exactly_once | X6, D1, H11 |
| ...::test_relay_text_after_close_is_not_forwarded | X6, H12, D6 |
| ...::test_relay_text_while_open_is_forwarded | control |

Existing strict xfail tests whose marks the lane REMOVES (named here, so R2 allows it; each
must then pass): tests/test_xbroker_requirement_change.py (16 tests: X4, H1-H8, bot = web),
tests/test_xbroker_close.py (12: X6, H10-H12, N8), tests/test_xbroker_connect.py (7: X5,
H8, H13), tests/test_xbroker_trial.py (10: X8, H14, H15), tests/test_html_escape.py::
test_match_html_requirement_summary_escapes_real_request_id (1). Under --runxfail on main
all 46 fail (45 AssertionError, test_failed_save_refunds fails on "assert 0 == 1").
Not in scope, stay xfail: the 3 XB1 leftovers in tests/test_xbroker_one_source.py.

Existing tests that may change because behavior changes: none known green test asserts
Pro = 3 trials (grep xbroker_match in tests: test_match_parity.py, test_pilot_mode.py,
test_xbroker_parity.py stay valid). Rule R26 applies to every file named above.

### 2.4 Mutations (G1)

- db/trial.TRIAL_TIER["xbroker_match"] back to "max" -> both X8 Pro tests red.
- connect parser back to len(parts) != 4 -> X5 consent, invitation, decline tests red.
- drop the Kết nối button in _responses_text_kb -> K1 test red.
- close function without notices -> D1 test red; relay without the closed check -> H12 test red.
- update_client hook removed -> tests/test_xbroker_requirement_change.py write-path tests red.

### 2.5 Must not happen

- A holder who proposed nothing gets Kết nối; a stranger's tap invites anyone.
- Free trial spent on re-submit, on release and re-hold, or on a renter-bot request.
- A closed request still relays text or accepts Connect.
- A new outbox kind queued without its bot dispatcher in the same lane.

## 3. DECIDE25

### 3.1 Files (grep confirmed) and layer

- feat_remind_digests.py (job, bot side): evening window moved out of quiet hours (owner Q2),
  using feat_reminders.in_quiet_hours as the one quiet rule. feat_remind_viewings.py keeps
  sending viewing_pre in quiet hours (no change; its private _in_quiet_hours duplicate
  may be replaced by the shared one).
- db/client_rules.py (domain): merge_requirements adds the area when the edit text says
  "thêm <khu>": result district None, ward None, accepted_areas = old areas + new area
  (no duplicates). "đổi sang <khu>" and a bare area keep today's replace. Owner Q4 for wards.
- db/listing_rules.py (domain): one function listing_area_notice(fields, broker_id) using
  db.client_rules.outside_area_place and the shared sentence head of area_outside_text;
  returns the cleaned fields (outside ward/district removed) and the notice.
- feat_intake.py (bot UI): _process_buffer prints the notice instead of the field error for an
  outside place.
- webapp/api_clients_deals.py (web handler): parse_text_api("listing", ...) returns
  notice_vi from the same function (bot = web).

### 3.2 Texts

- Listing notice: "{Pn}, Hội An chưa có trong danh mục khu vực; " + second half per Q3
  (proposal: "em lưu căn không lọc khu vực nhé."). The client sentence stays as is.

### 3.3 Tests, tests/acceptance/decide25/

| Test | Decision |
|---|---|
| test_d25_quiet_hours::test_only_viewing_reminders_go_out_in_quiet_hours | T5 |
| ...::test_evening_digest_goes_once_before_quiet_hours | T5 (time open, Q2) |
| ...::test_early_morning_viewing_reminder_still_goes_in_quiet_hours | control, viewing always goes |
| ...::test_viewing_reminders_go_out_on_a_busy_day | guard: viewing outside the 3/day cap |
| test_d25_add_area::test_them_hai_chau_keeps_son_tra_and_adds_hai_chau | C5 |
| ...::test_added_area_matches_listings_in_both_districts | C5, matching |
| ...::test_add_area_keeps_budget_and_bedrooms | C5 |
| ...::test_doi_sang_hai_chau_still_replaces_the_area, test_them_without_an_area_leaves_the_area_alone | controls, R17 |
| test_d25_hoian_listing::test_hoian_paste_gets_the_shared_area_notice_not_a_ward_error | L11 |
| ...::test_mini_app_listing_paste_gives_the_same_notice | L11, bot = web |
| ...::test_hoian_paste_still_saves_the_listing, test_da_nang_paste_gets_no_area_notice | controls |

Existing tests that will turn red because the evening time moves (G2, named so the lane may
change only their clock values): tests/test_remind_digests.py (the evening tests run at
21:00/21:30: test_evening_digest_is_sent_once_per_day and the ones at lines 114, 129, 148,
181, 220, 237), tests/test_remind1_core.py (lines 121, 146, _now(21, 0)). Codex lists any other
hit of R26 (test_reminder_promises.py, test_remind_viewings.py, test_morning_brief.py).

### 3.4 Mutations

- evening window back to 21:00-22:30 -> both T5 tests red.
- merge_requirements "thêm" branch removed -> three C5 tests red.
- listing_area_notice returns no notice -> both L11 tests red.

## 4. Overlap with lanes in flight

- DATALOSS (db/clients.py, db/core.py, db/deals.py, db/today.py, feat_listings.py,
  feat_viewings.py, photo_rules.py, photos.py, write_core.py, webapp/api.py,
  webapp/server.py, api2.js, forms.js, pages-forms.js, pages-listings.js):
  XBFIX-1 shares db/clients.py, db/core.py, webapp/api.py. DECIDE25 shares none.
- CLIENTGENDER (db/core.py, db/clients.py, db/client_rules.py, db/send_message.py,
  templates_core.py, feat_clients.py, bot.py, webapp/api_clients_deals.py,
  pages-forms.js, db/share.py, webapp/share.py): XBFIX-1 shares db/core.py, db/clients.py;
  DECIDE25 shares db/client_rules.py, webapp/api_clients_deals.py.
- So XBFIX-1 starts after DATALOSS and CLIENTGENDER merge; DECIDE25 after CLIENTGENDER
  (or now, if only the reminders part is taken: feat_remind_digests.py is free).

## 5. Questions for the owner (open points only)

Q1 (X3) Nút cũ sau khi suất đã nhả nói gì? A: một câu cho mọi lúc "Suất của {pn} cho yêu cầu này đã hết giờ và mở lại cho người khác." (đề xuất) · B: giữ hai câu như hiện tại ("Hết giờ rồi ạ" rồi "chưa giữ slot").
Q2 (T5) Bản tin tối gửi lúc nào? A: 20:00-21:00 (đề xuất) · B: 19:30-21:00 · C: bỏ bản tin tối, việc dồn vào bản tin sáng.
Q3 (L11) Căn ở Hội An xử lý thế nào? A: lưu căn, để trống khu, câu báo "{Pn}, Hội An chưa có trong danh mục khu vực; em lưu căn không lọc khu vực nhé.", không hỏi lại khu (đề xuất) · B: câu báo rồi vẫn hỏi chọn khu Đà Nẵng · C: giữ nháp, không cho đăng.
Q4 (C5) Khách đang có phường (vd P. Hòa Cường) rồi "thêm Sơn Trà"? A: giữ phường thành một mục, cộng thêm quận Sơn Trà (đề xuất) · B: nới phường lên quận cũ (Hải Châu) rồi cộng.
Q5 (X8, X4) Phần mini app (dòng lượt thử T2-T4, căn bị gạch trên màn đề xuất) làm ở đâu? A: trong XBFIX-1, kèm cổng giao diện · B: lượt riêng sau XBFIX-1, XBFIX-1 chỉ máy chủ + bot (đề xuất; H9 đã cho bản 1 chỉ bot).
