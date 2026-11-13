# CB2 spec: renter request to brokers (written 30/10/2026, base main 63fea7d, round 0)

Status: spec only. No test, no product code yet. Acceptance tests wait for the PLANRULES commit because that lane is editing the same files.
Labels: [MEASURED] ran it, [READ] read in code at the given line, [DECIDED] owner decision, [UNCHECKED] nobody has checked it. Section 12 = open questions.
Where this spec disagrees with CB2 in inventory-2026-10-29.md, this spec wins (owner decisions of 29/10 and 30/10 override the old group-posting idea).
Out of scope (CB3/CB4): telling the customer about proposals, choosing a broker, phone, opening contact for the chosen broker, the compare screen, customer reminders.

## 1. What CB2 does, in one paragraph

A saved renter request (CB1 queued kind renter_request_created) becomes one match_requests row owned by the virtual owner (broker_id -900000001). The platform then (a) sends a private bot message to every broker who has listings matching it and is allowed to receive it, (b) posts one masked board message in a followable channel, and (c) lets those brokers open the mini app with matching listings preselected (max 5) and send ONE proposal per request. The virtual owner never receives any message. Closing is synchronised both ways between renter_requests and match_requests. The old broker group does not receive renter requests and does not take replies for them.

## 2. Measurements

2.1 [MEASURED 29/10, C:\tmp\scanbench\bench.py] notify_matching_brokers is sequential and the DB calls are synchronous inside async code: 50 brokers 0.66 s, 500 brokers 6.5 s, 5000 brokers 64 s, all blocking the bot. About 80 percent of the time is per-broker side queries. A send failure with 429 is dropped, never retried.

2.2 [READ] Nothing in main creates a match_requests row for a renter request: create_match_request is called once, feat_match.py:434, with a real user id. Nothing consumes renter_message_queue (grep of bot.py and feat_*.py: no reader). db/renter.py add_match_request (line 207-218) links a match request id and flips renter status open to proposed at link time (so "proposed" means "linked", not "someone proposed"; CB1 and expire_requests treat open and proposed the same, so this is safe, but CB3 must not read it as a proposal).

2.3 [READ] Close is NOT synchronised in either direction. db/renter.py expire_requests (152-161) and _finish (168-181) only touch renter_requests and the virtual client. db/match.py expire_old_requests (547-557) closes match_requests older than 7 days by created_at and never touches renter_requests. Result today: a customer who closes a request leaves the broker side open for up to 7 days, and a match request closed by age leaves renter status open. The inventory said "not checked"; now checked by reading, not run. [UNCHECKED: no run on a real flow, because no flow exists yet; the CB2 acceptance test is the run.]

2.4 [READ] Where the virtual owner leaks (phantom-scan-2026-10-30.md, run with phantom_probe.py): 16 functions, listed in section 5 with the fix. The probe is the acceptance test base: every line printed [LO ] must become [AN TOAN], list_requests_for included (owner decision of 30/10, D8).

2.5 [READ] The Free-plan trap, two places, not one:
- feat_match.py:673 requires the REQUESTER to pass requires_tier(requester, "auto_match"). The virtual owner has no plan, so it is Free, so notify_matching_brokers returns 0 and no broker is ever told about a renter request, unless the global pilot is on (pilot lifts everyone to pro). [READ, phantom scan row 21]
- db/match.py:1145-1148 hold_slot calls check_trial(broker_id, "xbroker_match") for EVERY request. A Free broker with no trial use left is refused with trial_exhausted even on a renter request. consume_first_proposal_trial already exempts renter requests (1232-1234), but hold_slot runs first, so the exemption is never reached for that broker. [READ]
Both contradict the decision "the receiver rule decides, never the poster's plan, and renter requests cost no trial use".

2.6 [READ] Slot model: MAX_RESPONDERS = 3 (db/match.py:544), a 4th broker is put on a waitlist (hold_slot 1167-1172), a held slot lasts 60 minutes, and the third proposal flips the match request to matched and sends the full summary to the owner (feat_match.py:617-622). This conflicts with a customer who picks any number of brokers from a compare screen. See question 1.

2.7 [READ] PLANRULES work in worktree D:\TrueNest\TrueNestNAME (not committed): db/matching.py line 613 changes to gate.tier_allows(broker_id, "premium"); db/match.py is only text and a SQL string split; feat_match.py only plan labels and a trial button; webapp/api.py 27 lines; bot.py 8 lines; config.py and db/core.py small. Its brief (_task_planrules.md line 106) keeps receiver_may_get_lead as THE lead rule function and quotes M3 ("direct renter request: every broker with a matching listing; broker-to-broker: by plan"), but its text describes only the Free and Premium branch; it does not say it adds the renter branch. [READ: grep of the brief for renter or virtual returns nothing.] So CB2 must add the renter branch and must wait for the PLANRULES commit (R25: keep PLANRULES lines, add beside them).

2.8 [READ] CB1 redaction: renter_rules.redact_phones removes digit runs of 9 or more digits (spaces, dots, dashes, plus allowed). A budget typed as 100.000.000 has 9 digits and would be removed; 15.000.000 (8 digits) survives. It does not touch Zalo words, @username or links. [READ from spec-cb1.md section 6; the code does not exist yet.] This is the "number masker eats the budget" bug in a new place. CB2 uses a separate mask function (section 6).

## 3. Decisions fixed by the owner (not reopened)

D1 One shared mechanism for renter requests and broker-to-broker requests: private bot message to brokers with matching listings plus one board channel people can follow. The button "Gui de xuat" opens the mini app with matching listings preselected. The old group stops taking replies. (CB2 builds it for renter requests; moving the broker-to-broker flow onto it is question 4.)
D2 Each broker sends one proposal per request, at most 5 listings (PROPOSE_MAX_LISTINGS = 5 already, db/match.py:758).
D3 The send scan runs in the background, prefilters in SQL, sends through a paced queue and retries on 429. Gate: 500 brokers under 2 seconds of blocked bot time, and the bot still answers during the scan.
D4 The post hides phone, Zalo and @username in the customer free text. The broker post is always Vietnamese, built from the fields the reader found, also when the customer wrote ru, zh or ko.
D5 The virtual owner never gets a message. Every message about a renter request goes to the renter bot queue (renter_message_queue). Contact opening only for the broker the customer picks (CB3); CB2 blocks negative ids in _reveal_contacts.
D6 Close sync: a renter request expires after 7 days or when the customer closes it, and the linked match request closes with it. A broker who proposed and was not chosen gets one message when the request closes or expires.
D7 A renter request costs no trial use. The receiver is decided by the receiver rule, not by the poster's plan.
D8 [DECIDED 30/10] Renter requests are HIDDEN from the broker-to-broker request list (list_requests_for and every equivalent screen, bot and mini app). Brokers reach a renter request only through the private message and the board channel (the Gui de xuat button opens the proposal page by request id; hold_slot and propose accept a renter request by id even though it is not listed).
D9 [DECIDED 30/10] The reader of customer needs will change (possibly AI for every language). CB2 depends only on the STORED fields of the request (renter_requests.parsed_fields and the virtual client row: max_price, bedrooms, district, ward, areas, move_in, pets), never on how they were read. No call to client_request in CB2 code or tests; tests seed parsed_fields directly.

## 4. Split decision

CB2 in one round is too large (about 9 files, a new table, a new process job, a Telegram channel, a perf gate, plus 16 safety fixes). Split into two rounds of at most 4 rounds each. CB2b depends on CB2a and on the PLANRULES commit.

CB2a: safety, bridge, close sync, receiver rule, send queue (no message to brokers yet)
Files: db/renter.py (additive), new db/renter_owner.py (pure), db/match.py (small edits), db/matching.py (receiver rule), feat_match.py (route through owner_delivery; guard _reveal_contacts), db/core.py (get_metrics_summary filter), db/__init__.py (re-exports only), new db/send_queue.py, scripts/dry_run_studio_migration.py.
Done when: phantom_probe shows no [LO ] line except the allowed one; section 7 close tests green; section 8 receiver tests green; send queue unit tests green (pacing, 429 retry, give-up after 5 tries, one row per broker per request).
CB2b: scan, private message, channel board, mini app button
Files: new renter_post.py (pure), new db/renter_scan.py (domain), feat_renter_dispatch.py (new, Telegram UI), bot.py (register jobs only), config.py (one new env var), webapp/api.py and webapp/static/v2 only if preselect needs a change (section 9.4 says check first).
Done when: section 9 and 10 gates pass, including the 500 broker timing and the bot-still-answers test, and one hand run on a real test channel.

## 5. Virtual owner safety (CB2a)

New in db/renter.py (data/identity): is_virtual_owner(broker_id) -> bool (broker_id == PLATFORM_BROKER_ID); REAL_BROKER_SQL = "user_id > 0".
New module db/renter_owner.py (pure, no telegram): owner_delivery(request_row) -> {"route": "broker", "chat_id": id} for a real owner, {"route": "renter_queue", "renter_telegram_id": n} for the virtual owner, or {"route": "skip"} when the renter request cannot be found. Every place that sends to the owner of a match request calls it; no place compares ids itself.
What goes where for a virtual owner in CB2: closed, relay_closed, sync_owner, change_limit, new-response heads-up, full summary, decline notice: route renter_queue but NOTHING is enqueued in CB2, because R14 forbids enqueuing a kind before its dispatcher exists and the customer-side sender is CB3. CB3 derives "expired" and "someone proposed" from the DB status and match_responses rows, not from these notices. The only kinds CB2 touches in renter_message_queue are renter_request_created (consumed) and none new. State this in the CB3 brief: the outbox row propose_submitted is marked done after one tick, so CB3 must not depend on it.

Layer table (R24):

| # | Function | File | Layer | Change |
|---|---|---|---|---|
| 1 | _close_notice_rows | db/match.py:251 | data/domain | skip owner rows via owner_delivery; keep notices to responders who SUBMITTED listings (see D6) |
| 2 | pending_close_notices | db/match.py:519 | data/domain | inherits #1; also must not re-claim rows whose owner is virtual forever |
| 3 | sync_requirement_change | db/match.py:337 | data/domain | no notice rows when owner is virtual |
| 4 | process_outbox_notifications (tick) | feat_match.py:773 | UI | the group post of the closed text and the sync edit are skipped when owner is virtual (lines 789-798, 810-823) |
| 5 | _reveal_contacts | feat_match.py:1424 | UI | first lines: if renter_owner.is_virtual_owner(requester_id): log and return, before bump_match_stats and both sends. CB3 replaces it with the real path |
| 6 | _notify_new_response | feat_match.py:617 | UI | return early when owner is virtual; the matched flip at n >= MAX_RESPONDERS is decided by question 1 |
| 7 | _send_full_summary | feat_match.py:369 | UI | same early return |
| 8 | match_connect_decline notice | feat_match.py:1395 | UI | same early return |
| 9 | expire_old_requests | db/match.py:547 | domain | after closing, call renter_owner.sync_close_from_match(rows) so the renter row closes |
| 10 | list_open_requests | db/match.py:475 | data | keep (feeds the sync loop); the loop must not message the virtual owner (covered by #3, #4) |
| 11 | list_requests_for | db/match.py:1256 | data | HIDE every request whose broker_id is the virtual owner (D8): AND mr.broker_id > 0 in its SQL; same for every screen that lists requests: webapp get_xbroker_requests (api.py:1289) and the home count xbroker_pending (api.py:1517) read through it, so one filter covers bot, web and counts; test both |
| 12 | list_open_xbroker_requests | db/match.py:897 | data | same filter (no caller today, still must be safe) |
| 13 | top_match_requesters | db/match.py:200 | data | AND user_id > 0 |
| 13b | create_match_request | db/match.py:400 | data | do not call bump_match_stats when the owner is virtual (this removes the root of #13 and the stat in #14) |
| 14 | match_overview_stats | db/match.py:171 | data | count only broker_id > 0 for the broker totals; add a separate renter request count |
| 15 | get_metrics_summary | db/core.py:1139 | data | 3 queries get REAL_BROKER_SQL; renter requests counted in their own line |
| 16 | dry_run_studio_migration | scripts/dry_run_studio_migration.py:23,29 | script | client id not like renter-client:% |

Mutation checks the later test must include: remove the filter in top_match_requesters; remove the early return in _reveal_contacts; both must turn a test red.

## 6. Post text (CB2b, pure layer)

New file renter_post.py (pure, no telegram import). build_broker_post(request_row) -> Vietnamese text built only from the STORED fields (D9) (budget, bedrooms, area, move-in if found, pets if found), the same summary line the broker flow uses (request_summary_line in module xmatch [UNCHECKED: confirm its file when writing the task]). It never contains the customer name, id, phone or the original text unless question 3 says otherwise. No phone, Zalo, @username, link, no raw "rr:" id.
mask_contacts(text) -> text: removes (1) phone-like digit runs of 9 or more digits, EXCEPT a run that is grouped money (matches one to three digits followed by two or more groups of dot or comma and three digits, for example 100.000.000 or 12,500,000) and any digits followed by tr, trieu, k, m, nghin; (2) the words zalo, viber, whatsapp, telegram, tele, fb, facebook with the number or handle after them; (3) @handle (4 or more characters); (4) links (http, https, t.me, zalo.me, wa.me); (5) email. Acceptance: 12 budget strings (15tr, 15 trieu, 15.000.000, 100.000.000, 12,5tr, 500k, 15tr-20tr, 2PN 15tr, 1.5 ty) all survive; 8 phone strings (0905123456, +84 905 123 456, 0905.123.456, 090 512 3456 and four in zalo and @name forms) are removed. This function is used by the post only if question 3 allows a note; it also protects the channel text.

## 7. Close sync (CB2a, domain)

One function in db/renter_owner.py: sync_closed(now) -> counts. In one transaction order: (1) expire renter_requests past expires_at (existing renter.expire_requests); (2) for every renter request in closed or expired status, close each linked match request (status closed, closed_reason "expired" or "closed_by_customer"); (3) for every match request owned by the virtual owner that is closed (by age or otherwise) while its renter request is still open or proposed, close the renter request. It runs inside expire_old_requests and at the start of each outbox tick. Customer close (CB1 close_request_for) calls it directly so the broker side closes at once, not after 30 seconds.
Edge: match request created_at is a little later than renter created_at (dispatch delay), so by age the match side would live minutes longer; the renter row decides, step (2) closes it in the same call.
Notice to brokers: only responders who have a submitted proposal (non-empty listing_ids) and are not the chosen broker get ONE message "request closed" (existing _close_notice_rows text, reason expired or closed). A broker who only held a slot and never proposed gets none (the slot-expiry notice already covers them). Claimed once through close_notified_at, so restart never repeats it.
Acceptance: expire at 7 days, customer close, and each direction of the mismatch produce matching statuses in both tables; the second run changes nothing; message counts per broker are exactly 1 or 0 as above.

## 8. Receiver rule, one function shared with PLANRULES (CB2a)

Decision: do not add a second rule. Extend the single function PLANRULES keeps: db/matching.py receiver_may_get_lead(broker_id, request=None). With request None or a real owner: exactly main's behaviour after the PLANRULES commit (R25: keep their lines). With a request whose broker_id is the virtual owner: return (True, None) for any broker (Free with zero trial uses included), no tier check, no count. The "notify_match" preference of the broker still applies; the lead is not sent to a broker who already engaged or has no matching listing (responder_candidates, floor of 40 points).
Requester side: feat_match.py:673 "requester needs auto_match" moves into a second shared function in db/matching.py, requester_may_send_leads(requester_id), True for the virtual owner and otherwise whatever main requires after PLANRULES (premium or match_notice, do not hard-code). This answers the phantom-scan question 21: renter requests notify brokers with the pilot on or off, and the poster's plan is never read for them.
hold_slot (db/match.py:1145): skip the check_trial call when the request owner is virtual; consume_first_proposal_trial stays as is. webapp/api.py legacy branch (1388-1399) is already guarded.
Acceptance (bot and web agree): a Free broker with 0 trial uses, a Free broker with 3 uses, a Premium broker and a pilot-period Free broker all (a) get the lead for a renter request, (b) can hold a slot, (c) can propose, and (d) trial counters stay unchanged. For a broker-to-broker request the same four brokers behave exactly as before. The test lists both paths in one table so a drift is visible.

## 9. Scan, private message, mini app (CB2b)

9.1 Trigger: dispatcher job in the bot process every 30 s (existing outbox tick or a new job) reads unsent renter_message_queue rows of kind renter_request_created only (new optional argument kinds on fetch_unsent_messages, default None = unchanged output). For each: bridge (create the match request with broker_id = virtual owner, summary, urgency normal; renter.add_match_request; set expiry), mark the queue row sent, then start the scan. Idempotent: a second pass finds the row already sent; a crash between bridge and mark must not create two match requests (check renter match_request_ids first).
9.2 Scan (db/renter_scan.py, domain): select candidate brokers in SQL, not in Python: real brokers (user_id > 0), notify_match not off, not already notified, with at least one submitted listing whose parsed JSON passes the cheap hard filters (district, price not above the budget with the matcher's tolerance, bedrooms) [UNCHECKED: the exact tolerance lives in db/matching.py; the SQL prefilter must be a SUPERSET of the Python matcher, never stricter; the test compares prefilter to the full matcher on a seeded set and requires zero false negatives]. Then rank with responder_candidates only for the survivors, take the top 5 as the preselected set. The scan runs in a worker thread (asyncio.to_thread) and enqueues rows; it never sends.
9.3 Send queue (CB2a table send_queue in db/renter.py migrate): id, kind, request_id, broker_id, payload, status (queued, sent, failed), attempts, next_try_at, sent_at. Sender: at most 25 messages per second overall (Telegram allows about 30) and one per chat per second; on RetryAfter wait the given seconds and put next_try_at later; on Forbidden or chat not found mark failed without retry; give up after 5 attempts. One row per (request, broker, kind): unique index. Sender is a job that sends a slice per tick, never a loop that holds the event loop.
9.4 Message to the broker: Vietnamese, same shape as the current lead text (title, summary, up to 3 matching listing lines, notify-off button), button "Gui de xuat" as an inline web_app button to /xbroker/<request id> (private chat, so web_app is valid). The preselect of the top 5 listings in the proposal form: [UNCHECKED] the current page may show candidates without selecting them; CB2b step 1 is to read webapp/static/v2 xbroker page and api get_xbroker_requests/submit path and report; if it needs a change it is one opt-in parameter (R25), and it collides with PLANRULES static/v2 edits.
9.5 Board channel: one channel id in a new env var (name in question 5), read in config.py. The bot posts one message per request (masked, Vietnamese, summary only) with a url button t.me/<bot>?startapp=<short code> (an inline web_app button is not valid in a channel; reuse the existing group helper _group_xbroker_url pattern). Followers get no per-user logic. If the variable is empty: skip the channel, still send private messages, log one line. A failed channel post never blocks private messages and never loses the request. When the request closes, edit the channel message to "closed" (best effort).
9.6 Layers: renter_post.py pure; db/renter_scan.py and db/send_queue.py domain; feat_renter_dispatch.py Telegram only (send, edit, button layout); bot.py registers jobs; no rule inside the Telegram file.

## 10. Gates for CB2b (set before building)

G1 Timing: with 500 brokers (20 listings each, as in bench.py), the time the scan spends on the event loop is under 2 s in total, and the scan wall time plus enqueue is reported. Baseline to beat: 6.5 s blocked.
G2 Responsiveness: while the scan of 500 brokers runs, a fake command handler is answered with a maximum event-loop stall under 0.5 s.
G3 Send pacing: 500 queued messages are sent at no more than 25 per second (fake bot clock), 429 on 5 percent of sends is retried and all arrive, no duplicate message per broker.
G4 Safety: zero messages to a negative id across the whole run (fake bot records every chat id).
G5 Prefilter: zero false negatives against the full matcher on a seeded 200 broker set; report how many brokers the prefilter removes.
G6 Masking: section 6 acceptance sets.
G7 Parity: the same renter request seen through bot message and mini app list shows the same summary text (R24 shared function).
Mid rounds check only the item that changed; the full set only in the closing round (cost rule).

## 11. Collisions with PLANRULES (files)

| File | PLANRULES | CB2a | CB2b |
|---|---|---|---|
| db/matching.py | line 613 | receiver rule (add beside) | no |
| db/match.py | texts, SQL string split | owner-aware edits | no |
| feat_match.py | labels, trial button | owner_delivery routing, _reveal_contacts guard | no |
| db/core.py | trial_ends_at column | get_metrics_summary filter | no |
| db/__init__.py | re-exports | re-exports | no |
| webapp/api.py | 27 lines | no | maybe |
| webapp/static/v2/* | yes | no | maybe (preselect) |
| bot.py | 8 lines | no | job registration |
| config.py | RATE_LIMITS keys | no | one env var |
| db/renter.py | no | new table and functions | no |
New files (no collision): db/renter_owner.py, db/send_queue.py, db/renter_scan.py, renter_post.py, feat_renter_dispatch.py.
Rule: start CB2a only after the PLANRULES commit; if db/__init__.py or db/core.py collide, put the new code in new modules and make the edit in the shared file one line.

## 12. Open questions (paste into the owner popup, Vietnamese)

1. Một yêu cầu của khách cho tối đa bao nhiêu môi giới gửi đề xuất? Hiện tại hệ thống cho 3 người giữ chỗ (người thứ 4 phải chờ), giữ 60 phút, người thứ 3 gửi xong thì yêu cầu chuyển sang "đã ghép". Khách lại được chọn không giới hạn môi giới để liên hệ, nên 3 là trần quá chặt.
   A. Giữ 3.  B. 10 môi giới.  C. Không giới hạn.
   Đề xuất: B (10). Số đo: số Nhà Tốt cho thấy môi giới 3 đến 29 căn chỉ 6,6% nhu cầu có từ 5 căn khớp, nên một yêu cầu thường khớp ít môi giới, 10 hiếm khi chạm trần mà màn so sánh vẫn gọn. Đây là ước lượng, chưa đo trên dữ liệu thật; đo lại số môi giới đề xuất mỗi yêu cầu sau tuần thử đầu.
2. Môi giới Free đã hết lượt thử vẫn nhận và trả lời yêu cầu của khách thuê (đã chốt theo luật phía nhận, không trừ lượt). Cần xác nhận: nếu người đó đã tắt thông báo "lead phù hợp" thì có vẫn gửi không?
   A. Tôn trọng nút tắt như hiện nay.  B. Luôn gửi.
   Đề xuất: A (nút tắt đã nằm sẵn trong tin; bắt buộc nhận sẽ làm môi giới chặn bot).
3. Tin gửi môi giới có kèm đoạn chữ gốc của khách (đã che số, Zalo, @) hay chỉ dùng các trường đã đọc (ngân sách, số phòng, khu, ngày dọn, thú cưng)? Khách gõ tiếng Nga, Trung, Hàn thì môi giới không đọc được đoạn gốc, và bộ che số từng ăn mất ngân sách.
   A. Chỉ dùng trường đã đọc, không kèm chữ gốc.  B. Kèm ghi chú đã che, chỉ khi khách gõ tiếng Việt.  C. Kèm ghi chú đã che cho mọi ngôn ngữ.
   Đề xuất: A cho bản đầu (không còn rủi ro lộ số, không phụ thuộc bộ che); thêm B sau khi đo được tỉ lệ tin có ghi chú hữu ích.
4. Chuyển luôn yêu cầu liên môi giới (môi giới đăng yêu cầu lên nhóm) sang cơ chế này trong CB2b, hay làm ở lượt riêng sau PLANRULES? Chuyển luôn sẽ đổi match_broadcast_send và on_group_reply, nơi khoảng 55 bài kiểm đang ghim hành vi nhóm (12 + 7 + 12 + 14 + 10 bài ở các tệp test xbroker, theo kiểm kê 29/10).
   A. CB2 chỉ cho khách thuê, lượt riêng cho liên môi giới.  B. Làm luôn trong CB2b.
   Đề xuất: A (nhóm cũ chạy song song, không đụng 55 bài kiểm).
5. Cần Khanh tạo một channel Telegram làm bảng tin, thêm bot làm quản trị viên (quyền đăng và sửa bài), rồi đưa mã channel để lưu vào biến môi trường (tên đề xuất BOARD_CHANNEL_ID). Không có channel thì hệ thống vẫn nhắn riêng môi giới, chỉ bỏ bảng tin. Khi nào tạo?
   A. Tạo trước khi CB2b chạy.  B. Chạy CB2b không channel, thêm sau.
   Đề xuất: A.
6. Thông báo hết hạn cho khách ("yêu cầu hết hạn, đăng lại nhé") làm ở CB2 hay CB3? Luật quy trình cấm đưa loại tin vào hàng đợi trước khi có bên gửi (kênh khách thuộc CB3). Không mất gì vì trạng thái suy ra được từ cơ sở dữ liệu.
   A. CB3.  B. Thêm vào CB2 một bên gửi đơn giản.
   Đề xuất: A.

## Owner and coordinator decisions after this draft (30/10, these win over the text above)
- Question 1 (cap on brokers per renter request): no fixed cap. After confirming the request the renter chooses how many brokers to hear from (buttons 3 / 5 / 10, default 5) and is told each broker sends at most 5 listings. CB2 reads this per request value instead of MAX_RESPONDERS for renter requests. MAX_RESPONDERS stays for broker requests.
- Question 2: respect the broker lead-notification off switch.
- Question 3: messages to brokers use stored fields only, never the renter original text.
- Question 4: moving broker-to-broker requests to the new mechanism is a separate later lane; they stay in the old group until then.
- Question 5: the owner creates the channel and adds the bot as admin before CB2b.
- Question 6: expiry notice to the renter belongs to CB3.
- Renter fields may come from an AI reader (demand_ai.py, CB1); CB2 depends only on stored fields.

## Coordinator addendum before the CB2a tests (30/10, wins over the text above)
- Line numbers above are from 63fea7d. Tests are written against main 560f804 plus the uncommitted PLANRULES work, because PLANRULES is green and in its gate. receiver_may_get_lead there still takes one argument, so the request argument is still CB2a's to add.
- [READ] The renter's chosen number is parsed_fields["max_brokers"] (renter_rules.py:159 default 5, set_max_brokers:175, buttons 3/5/10). For a virtual-owner request, CB2a uses it instead of MAX_RESPONDERS in every place the cap decides something: hold_slot's slot count (db/match.py:1167) and the flip to matched in _notify_new_response (feat_match.py). Missing or invalid value means 5. Broker-to-broker requests keep MAX_RESPONDERS unchanged. A broker past the cap goes on the waitlist as today.
- [READ] Row 13b is incomplete: db/match.py:431 and :685 also call bump_match_stats on the request owner. No stat row may ever change for the virtual owner, on any path.
- CB2a sends no Telegram message for a renter request and enqueues no new kind in renter_message_queue.

## Coordinator decisions after the CB2a test draft (30/10, wins over the text above)
- Interface: db.send_queue.enqueue(kind, request_id, broker_id, payload=None, *, now=None, path=None) returns truthy for a new row; db.send_queue.send_due(send, *, now=None, path=None) calls `await send(chat_id, payload)`, never sleeps, paces from `now`. Table send_queue with the columns of 9.3. A 429 sets next_try_at inside [t+seconds, t+seconds+1]. sync_closed(now) returns free form; a second call changes no row and any returned dict is all zeros. closed_reason on the match side is "expired" or "closed_by_customer".
- "Free 3 uses" in section 8 means 3 uses still left; "Free with zero trial uses" means all used. Test both.
- Row 3: a change of the customer's needs sends no notice to the virtual owner, and brokers holding a slot or having proposed keep getting it as they do today. Renter fields can only change through the planned edit screen, so this path is future-facing but must not be cut.
- The separate renter request count key is `renter_requests` in both match_overview_stats and get_metrics_summary.
- A stored max_brokers that is a digit string may read as its number or as 5; every other invalid value reads as 5.
- A negative id other than the virtual owner: is_virtual_owner False, excluded by the > 0 filters, requester rule treats it as Free.
- The send queue never sends to the virtual owner.
- sync_closed does not need one single transaction. renter.expire_requests commits on its own first; a crash before the next step leaves a match request open until the next call, which repairs it because step 2 is idempotent. Accepted 30/10 instead of section 7's "in one transaction".
- A renter request expires exactly at expires_at (expires_at <= now).
- [READ] Requester check today: feat_match.py:673 requires_tier(requester, "broadcast"), not auto_match. requester_may_send_leads keeps whatever main requires.

## Owner and coordinator decisions before the CB2b tests (30/10, main bbb810e, wins over the text above)
- [READ] Dead end found: propose_refusal refuses no_slot, the only caller of API.holdXbroker is the list page (pages-lists.js:644), and D8 hides renter requests from that list. Without a change, every broker tapping the private message gets refused and has no way to hold a slot. Reading only, not run; the acceptance test is the run.
- OWNER DECISION D10: for a renter request the slot is taken at submit. Tap the message button, see the preselected listings, tap send: 2 taps. Opening the page takes no slot and a GET changes nothing. Broker-to-broker requests keep the hold step exactly as today.
- D10 details (coordinator): the rule lives in a shared db function, webapp/api.py only calls it (R24). All checks that can refuse run before the slot is taken, so a refused send takes no slot. If saving fails the slot is released. For a renter request a broker with no slot row, or with an empty slot row left past 60 minutes, is not refused with no_slot or slot_expired; a resend replaces the earlier list as today. It stays exactly-one under the write lock when two brokers race for the last slot, and the cap is renter_owner.request_cap.
- When a renter request is already full (held count reaches the cap) and this broker has no row: submit returns kind "full" with a Vietnamese error_vi saying enough brokers have answered, status 410; nothing saved, no trial touched. GET /api/propose returns the same refusal so the form never opens. A broker who already proposed can still open and resend. The waitlist row hold_slot writes is harmless and stays.
- GET /api/propose adds hold_on_submit (true only for a renter request) so the page does not show "Chua giu cho". The page adds a title for kind "full" in REFUSAL_TITLE. No new rule in JS.
- Preselect (answers 9.4, read by Sonnet): the page preselects only already sent listings today (pages-more.js:707-709), so preselect does not exist. GET /api/propose adds preselect_ids: for a renter request where this broker has not proposed, the first PROPOSE_MAX_LISTINGS ids of the ranked listings; otherwise an empty list. The server chooses, JS only applies it when nothing was sent. Broker-to-broker pages stay unchanged (Question 4 lane).
- The hard-coded 3 (list_requests_for, get_xbroker_requests max_responders, the n/3 text in _notify_new_response) needs NO change: every one of those paths is unreachable for a renter request (D8 filter, route check at feat_match.py:628). Do not touch them.
- G7 changes, because D8 hides the request from the list: the same renter request must show the same summary text in the private message and in GET /api/propose request.summary. The board channel post uses it too.
- requirements_raw of the match request created by the bridge is empty or derived from stored fields, never the renter's original text (Question 3). GET /api/propose must expose no renter name, phone or original text.
- OWNER DECISION D11: every broker with a matching listing is told, no cap and no batches. The renter's cap only decides who may answer.
- OWNER DECISION D12: a lead message still queued when its request has closed or reached its cap is dropped, not sent. The check is one shared domain rule run at send time; a dropped row is marked so it is never retried. A broker who has already proposed is exempt from the cap part only; a closed or expired request drops the lead for everyone, because that broker gets the closing notice instead.
- OWNER DECISION D13: a broker with unpaid fee debt who has a matching listing still gets a message. It says there is a lead, but because the fee is unpaid the lead details are not sent. It carries no summary, no listing lines, no renter data and no propose button; the notify-off button stays. Debt is read by has_unpaid_debt, the same fact _broker_refusal uses.
- Coordinator addition to D13: the 7-day propose ban comes from reporting a listing status wrongly 3 times, not from a fee ([READ] db/match.py:1008), so a banned broker gets the same limited message with the true reason and the end date, never the words about an unpaid fee. A broker with both reads as debt, the same order as _broker_refusal.
- OWNER DECISION on mask_contacts (30/10, measured): the grouped money exception of section 6 applies only when the run has no leading +, does not start with 0, and its last group is 000. Everything else with 9 or more digits is a phone, so "+84.905.123.456", "905.123.456" and "090.512.300" are removed, while 100.000.000, 12,500,000 and 1.250.000.000 stay. Measured on 9,960 RID listings: 73 grouped runs of 9 or more digits; 55 end in 000, of which 54 have a money word nearby; 17 end otherwise, none with a money word nearby, and the samples read as mobile numbers without the leading 0. "905.123.000" stays as money, accepted.
- The env var is BOARD_CHANNEL_ID (config.py). The posting bot is the broker bot (bot.py). A run of G1 and G2 uses the seeding recipe of C:\tmp\scanbench\bench.py, which is outside the repo; copy the recipe into the test harness.
