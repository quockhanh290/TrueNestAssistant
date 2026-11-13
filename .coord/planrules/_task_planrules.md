# PLANRULES - two plans (Free, Premium) in every bot and mini app path (spec for Codex, round 0 draft)

ACCEPTANCE: .coord/planrules/test_planrules.py (copy to tests/acceptance/planrules/ before round 1). Rule R21: do not edit it.
Read first: D:\TrueNest\codex_rules.md (R1-R26), D:\TrueNest\gate_rules.md, repo CLAUDE.md (colors only through tokens.css, four UI states, bot = web parity).
Measured base: main f350a6f. M1 measurement: .coord/planrules/m1-result.md. Older research: .coord/tiers/proposal-2026-10-30.md (sections 2 and 4), .coord/clientbot/plan-rules-2026-10-29.md (33 rules, M1-M7).
Never open the real broker_bot.db. Never touch port 8765, cloudflared or Telegram. Do not write production data fixes in this lane (section 5).
Status: round 0b. The owner answered the open questions on 30/10; the answers are in section 1b and in section 10. Where section 1b and an older line disagree, section 1b wins.

## 1. Owner decisions, copied word for word from the memory notes

From project-tier-decisions-30-10 (popup of 30/10/2026, from .coord/tiers/proposal-2026-10-30.md):
- "Hai gói Free + Premium; Max gộp vào Premium. Premium 149.000đ/tháng (99k "hơi thấp"; không có nguồn cho con số, mức khác đo sau khi có tín hiệu)."
- "Dùng thử 14 ngày theo từng người, chỉ sau khi hết đợt thử chung hiện tại, báo trước người đã dùng; hết hạn về Free, giữ dữ liệu."
- "Free gửi căn qua /s/ 10 lượt/tháng, mỗi lần 1 căn [SUPERSEDED 30/10 later: up to 5 listings per send like Premium; see section 1b]. Thay M2 của project-plan-rules-decisions-29-10 (Free không gửi khách)."
- "Free có gợi ý làm mới tin cũ."
- "Rủi ro chính vẫn là chưa có tiền lệ môi giới cho thuê VN trả thuê bao. Đo theo mục 6 của đề xuất; dưới 50 người Free chỉ là tín hiệu."
- "Chủ dự án 30/10: khi sửa gói phải đồng nhất ở mọi luồng, mọi nơi trong cả bot và mini app. Đề bài PLANRULES liệt kê mọi nơi chặn/hiện gói (cổng gói, thẻ gói, câu chạm hạn mức, tin hết hạn, trang admin, tin bot); luật nằm trong một hàm dùng chung; có test đối chiếu bot = web cho từng tính năng và quét chữ Pro/Max còn sót."

From project-plan-rules-decisions-29-10 (M2 is REPLACED by the 30/10 rule above):
- "M3: giữ hai luật nhận lead trong MỘT hàm - khách thuê trực tiếp: mọi MG có căn khớp; liên MG: theo gói (Pro/Max không giới hạn, Free còn lượt thử)." After the merge: Premium unlimited, Free while trial uses remain.
- "M4: đợt thử mở cả đăng yêu cầu liên MG (chỉ tính năng broadcast, phần còn lại vẫn Pro)." After the merge broadcast is Premium, so any Premium-level period (global pilot, personal trial) opens it.
- "M5: sau đợt thử, Free từng dùng thử ĐƯỢC tạo deal mới - thay chỉ còn xem, không tạo mới của 21/10." After the merge deals are Free for everybody, so this rule becomes the general rule.
- "M6 (coordinator applied): giữ chữ không giới hạn + câu báo khi chạm trần 10 tin/giờ."
- "M1 (mẫu tin Pro, thống kê Max chưa thấy chặn) -> Sonnet thử API bằng tài khoản Free trước khi quyết." Done: see m1-result.md.

From project-pilot-mode-21-10 (still valid unless replaced above):
- Global trial switch: admin only, bot command and admin web page, one shared function, effective at once, every change logged.
- When switched off every broker returns to the real plan, data is kept, each broker who used it gets one notice per round. Opening the mini app counts as use, bot reminders do not.
- Fees on deals recorded during a pilot stay waived for ever. Free gets unlimited cross-broker leads while the pilot is on.
- The name is "chế độ dùng thử", never confused with ?demo=1.

From feedback-bot-web-parity: every rule lives in one shared function (db/ or *_core.py); bot and web are thin shells; every feature in both gets a bot = web test.

## 1b. Owner answers of 30/10 (round 0b) and coordinator choices

Owner decisions (copied in meaning):
- Whole table of 13 features in section 2 is approved.
- Matching: Free sees the match list on BOTH bot and web (open the web route GET /api/client/{id}/matches to Free). The automatic notice when a matching listing appears stays Premium. Tests cover bot = web.
- Personal 14-day trial: locked features stay locked until the broker presses a Trial button ("Dùng thử"); only then the 14-day clock starts, like a freemium app. It never starts by itself at registration or on touching a feature. Section 4 item 10 defines the button.
- Send size: Premium sends up to 5 listings at once (SEND_MAX_LISTINGS goes from 4 to 5, equal to PROPOSE_MAX_LISTINGS in db/match.py:758). The button "Chọn 3 căn hợp nhất" keeps 3. The too_many sentence in db/send_rules.py (lines 320 and 342 area) must not hard-code the number 4 (build it from the limit). Existing tests that pin 4 must be reported under G2 (list each, do not edit).
- Screenshot gate for the lane: the 5-listing comparison table on /s/ at 390 px width must be captured and checked (the table was built for at most 4 sends).

Coordinator choices (applied by the coordinator, the owner can reverse them):
- OQ-2: drop the analytics key and the statistics line on the plan card; detailed statistics wait for a later lane.
- OQ-4: no gate for viewing reminders; remove those words from the table.
- OQ-6: Premium hourly listing cap is 30.
- OQ-7: no automatic money conversion; this lane keeps every end date.
- OQ-9: one send = one new share page; a cancelled page still counts.
- OQ-10: no warning on the 9th send.
- OQ-11: referral reward grants Premium days.
- OQ-12: the older notes listed in OQ-12 of the previous draft are treated as replaced.
- Owner change of 30/10 (later, wins over every older line): Free sends like Premium, up to 5 listings per send (the same SEND_MAX_LISTINGS, no separate Free cap). The only Free difference is the 10 sends per month; during the 14-day trial sends are unlimited. NO Free-specific handling of the buttons Chọn 3 căn hợp nhất and Chọn tất cả: they behave as for Premium. NO server rule rejecting 2 or more listings from Free. A send of 5 listings counts as ONE send. The 11th send of the month is blocked whatever the number of listings.

## 2. Target plan table (proposal section 2, adopted by the owner popup; rows marked OQ depend on section 10)

| Feature | Free | Premium |
|---|---|---|
| Add listings (bot, mini app, paste), photos, Vietnamese + English posts | yes, 300 listing limit and hourly cap as today | yes, hourly cap 30 |
| Korean / Chinese / Russian posts (AI translate) | no | yes |
| Client management, follow-up reminders | yes | yes |
| Client-to-listing matching | sees the same computed match list as Premium on bot and web | adds the instant notice of a new matching listing (new gate key match_notice) |
| Send listings to a client (/s/ link) | 10 sends per VN calendar month, up to 5 listings each | unlimited sends, up to 5 listings each |
| Viewing calendar | create and list | yes |
| Deals and commission | yes (platform fee rules unchanged) | yes |
| Cross-broker: answer requests, hold slot, propose | 3 trial uses as today | unlimited |
| Cross-broker: post a client request | no | yes (3 per day, 10 per week as today) |
| Message templates | the 3 built-in templates only | edit and create own templates |
| Stale-listing refresh suggestion | yes | yes |
| Natural-language search (bot) | no | yes |
| Price | 0 | 149.000 VND per month |
Enterprise (more than 300 listings) is outside this lane and stays exactly as it is.

## 3. Feature to gate to places (every place found by Grep on main f350a6f; do not trust this list blindly: re-Grep before editing, R1)

Single gate function for all rows: db/gate.py feature_refusal (and requires_tier, a thin bool over it). Rows that need a quota use one new shared function in db/ (section 4). No handler adds its own if-rule (R24, G8).

| Key | New rule | Gate calls (bot, web, domain) | Plan-card text, limit text, admin, notices |
|---|---|---|---|
| natural_query | Premium | bot.py:834-836 | db/gate.py:30,49 names |
| auto_match | Free for everybody (the list); the push notice moves to a NEW key match_notice = Premium | feat_clients.py:1768,2049; webapp/api.py:384,453; db/listing_match_notice.py:25 (switch to match_notice); db/matching.py:613 (receiver rule, see M3: use the plan, not auto_match); feat_match.py:673; feat_sendclient.py:191 | feat_clients.py:1519 hint text; webapp/static/v2/pages-listings.js:442-443 row text "Pro mới xem khách khớp"; db/brokers.py:478 card |
| fb_multilang | Premium | db/listing_rules.py:610,699,744; feat_write.py:855 | db/listing_rules.py:581 |
| viewings (list) | Free for everybody; remove the readonly/pilot_was_used special case | bot.py:1143-1146; feat_viewings.py:520-527; webapp/api_clients_deals.py:568 | webapp/static/v2/pages-lists.js:225 comment, :442 comment |
| commission / deals | Free for everybody (M5 becomes general) | db/deals.py:34; feat_deals.py:84-88,117-118; webapp/api_clients_deals.py:650; write_core.py:499 | db/gate.py:275 |
| templates | create / update / delete = Premium; list and built-ins = Free | NEW gate calls needed: webapp/api_templates.py create_template_api (line 99), update, delete; feat_templates.py custom-template buttons; routes at webapp/server.py:451-458 | db/brokers.py:478 card |
| refresh | Free for everybody | bot.py:1232-1235; feat_stale.py:377-378,468 | feat_stale.py:20,202 comments |
| send2client | Free: 10 sends per month, up to 5 listings each; Premium: unlimited sends, up to 5 listings | db/send_rules.py:10,149,189,202,309,319-320,342 (SEND_MAX_LISTINGS, send_listing_options returns max_listings and suggested_ids per plan, send_client_options, send_refusal); feat_sendclient.py:249,320-323 (bot picker limit); bot.py:1332-1335; feat_sendclient.py:208-214; feat_remind_backlog.py:34; webapp/api.py:939-990 (send_listings, send_clients, send_preview, create_share) | db/trial.py:8 TRIAL_LIMITS send2client (the old fake "3 trial uses"); webapp/api_clients_deals.py:52-58 trials map; feat_notify.py:140-160 the "1/3" notice (send2client part); webapp/api.py:1313 |
| broadcast | Premium | db/gate.py:36 (was max); bot.py:1366-1371 | db/gate.py:52 name; db/brokers.py:479 card |
| analytics | REMOVED (coordinator OQ-2) | no gate call exists | delete the key at db/gate.py:39,53 and the card line at db/brokers.py:479 |
| xbroker trial (answer / hold / propose) | Free 3 uses, Premium unlimited, any Premium-level period unlimited | db/trial.py:7,113-130; db/match.py:1145-1148,1226-1253; db/matching.py:605-620; feat_match.py:673-690; webapp/api.py:874-927,1288-1313,1387-1395 | db/match.py:985 text "Nâng gói Pro"; webapp/api.py:1313,1390,1395; webapp/static/v2/pages-lists.js:617-618; feat_notify.py:145-160 |
| hourly listing cap | Free 10; Premium one value (OQ-6) | db/listing_rules.py:297; config.py:17-22 (RATE_LIMITS_PER_HOUR keys) | M6: keep the wording "không giới hạn số tin" on the Free card and keep the cap message (listing_rules.py:305) |

Plan cards, labels and prices (one catalogue, three consumers): db/brokers.py:178 (TIER_ORDER), :184 (TIER_PRICE_VND), :470-480 (plan_cards); feat_premium.py:23-27 (TIER_LABEL, prices), :103-160 (gate text, plans text, plans keyboard), :195-215, :287 (request flow), :337-366 (admin test tier buttons); webapp/static/v2/pages-more.js:445-489 (admin sheet, test tier), :565-623 (upgrade page), webapp/static/v2/pages-lists.js:656-667 and pages-hub.js:5-9 (tier name map), webapp/static/v2/ui2.js:156,447-451 (tier prompt "Cần gói Pro"); bot.py:130,141 (help text); db/gate.py:295-312 (premium_gate_text, label default "Pro").
Expiry and pilot notices: db/premium.py:11-28 (expired_pro_brokers selects only tier = pro, so a max account never got an expiry notice); feat_reminders.py:24-37 (text "Gói Pro ... đã hết hạn"); feat_payment.py:92-96 (pilot_ended_text); feat_match.py:1025-1034 and 991-1001 (pilot ended and premium-activated DMs, label map); feat_premium.py:48 (pilot toggle message).
Referral reward: db/referral.py:21,304,318-335 (grants Pro days); feat_referral.py:4,44,49,195 (texts "1 tháng Pro miễn phí").
Admin and requests: db/brokers.py:233 (set_test_tier accepts free/pro/max), :323 (create_premium_request), :458-462 (premium_request_refusal), :244-262 (Pro to Max day conversion: remove or make unreachable); webapp/api_clients_deals.py:1003-1022 (request_premium_api), :942-946 (pilot mode api); webapp/server.py:446-448,468-469.
Scripts that pin the old behaviour (not under tests/; update only if the coordinator says so): scripts/e2e/scenarios/p.py:141-275, s.py:205-216, v.py:584.

## 4. Design (what Codex builds; layer per R24)

All names below are pinned because the acceptance test uses them. Other names are free.
1. DOMAIN db/brokers.py + db/gate.py. TIER_ORDER becomes free 0, premium 1, enterprise 3. One function normalizes any stored value: pro and max read as premium (an alias table in ONE place, no DB write on read). effective_tier and real_tier return only free, premium or enterprise. set_tier and set_test_tier accept free, premium, and still accept the legacy words pro and max (the 100+ existing harnesses call set_tier with pro and max, rule R2): they store premium. The Pro to Max conversion (db/brokers.py:244-262) is removed.
2. DOMAIN db/gate.py. FEATURE_TIER values become free or premium (or enterprise for enterprise_volume). Features that become Free are removed from the table or set free; feature_refusal keeps its payload shape and kind tier_required, with required_tier premium. The readonly parameter stays accepted and ignored. premium_gate_text names Premium and the real price from plan_cards.
3. DOMAIN db/gate.py (or a new db/quota.py imported by gate). Free send quota: one function, called by BOTH send entry points in db/send_rules.py (so the bot and the web share it). A "send" is one NEW row in share_pages for the broker (create_share_page, db/share.py:98); reusing a usable session page (db/send_rules.py:255) is not a new send. The window is the Vietnam calendar month (db/vntime), counted from share_pages.created_at. Free over the limit: refusal kind send_quota_exhausted, web HTTP 402 with error send_quota_exhausted, same for 1 or 5 listings, text says the limit (10) and that it resets next month, no plan name in the text, plus the upgrade button as today. The listing count per send is the same for both plans (SEND_MAX_LISTINGS = 5); a quota refusal does not depend on the number of listings.
4. DOMAIN db/gate.py. Personal 14-day trial: column brokers.trial_ends_at (REAL, epoch seconds, migration in db/core.py next to the tier column at line 524). effective_tier returns premium when the stored plan is free and trial_ends_at is in the future; real_tier ignores it. When trial_ends_at is past, nothing is deleted and nothing is written. The global pilot keeps working as today (effective_tier lifts Free to premium) and wins when both exist. A trial starts only through the Trial button (item 10).
5. DOMAIN db/trial.py. TRIAL_LIMITS keeps xbroker_match: 3. send2client is removed from TRIAL_LIMITS and TRIAL_TIER (it is a monthly quota now); every reader of the old send2client trial is updated (list in section 3). TRIAL_TIER xbroker_match becomes premium.
6. DOMAIN db/matching.py receiver_may_get_lead stays the ONE function for the lead rule (M3): Premium (any Premium-level period) returns (True, None); Free returns (True, remaining) while uses remain and (False, 0) after.
7. DOMAIN db/premium.py. expired_pro_brokers is renamed or widened so that an expired stored premium, pro or max account gets the one expiry notice; the text says Premium. premium_expiry_suppressed stays.
8. UI layers (bot, web handlers, JS) only call the functions above and render. No JS or handler decides a plan rule (G8). Mini app and bot texts come from the one catalogue; the words Pro and Max must not appear in any text a broker can read (test section G).
10. DOMAIN db/gate.py: one function start_personal_trial(broker_id) used by the bot and the web. Pinned surfaces: bot callback data premium:trial, web POST /api/premium/trial. Outcomes (web): 200 started with trial_ends_at = now + 14 days; 409 error trial_used when the broker already had a trial (running or ended; pressing again never extends, never restarts); 409 error already_premium when the stored plan is paid (pro, max or premium, not expired); 409 error pilot_active while the global pilot is on (the button is closed during the pilot). Each broker gets one trial for ever. Nothing else starts a trial: not registration, not touching a locked feature, not opening the plan screen (tests j11). GET /api/premium/status returns trial_available true or false by the same function; the bot plan screen (callback menu:premium) shows the button premium:trial only when trial_available is true. The end-of-pilot notice (feat_match.py:1025-1034, text in feat_payment.py:92-96) carries the premium:trial button, so the notice is the advance warning that the owner asked for; it names no plan as Pro or Max. The mini app upgrade page (webapp/static/v2/pages-more.js:574-623) shows the same button and calls the route.
11. DOMAIN db/send_rules.py: one send limit for every plan, SEND_MAX_LISTINGS = 5 (feat_sendclient.py:249,320-323 and webapp/api.py:939-990 read it). The too_many text is built from the limit, never a typed digit. No per-plan branch in send_listing_options or in the picker.
12. BOT QUOTA STEP. The bot refuses an exhausted Free quota right at the callback send2client:start: it shows the quota answer (the limit 10 as a number, the reset next month, the upgrade path, no plan-locked screen, no old plan name) and does NOT open the picker, so no send2client:toggle button is shown. The web answers the same state with HTTP 402 and error send_quota_exhausted. Both call the one quota function of item 3 (tests d7, j3c).
13. ALREADY PREMIUM REQUESTS. POST /api/premium/request with the body key tier equal to the string premium (the same value test a6 pins; no other spelling) from an account that is already Premium, including a stored legacy pro or max and an active trial, answers HTTP 409 with a plain already-on-it error in Vietnamese. Never 400 bad_tier, never a conversion or downgrade message (test h4).
14. TRIAL BUTTON ERROR ORDER. When more than one refusal applies the order is: paid first (409 already_premium), then global pilot (409 pilot_active), then used (409 trial_used). Examples: paid and used gives already_premium; free, used and pilot on gives pilot_active; free, used and pilot off gives trial_used. A broker who used the global pilot but never pressed the button can still press it after the pilot ends (OQ-14, proposal yes). Tests j6, j7, j8, j9, j10, j10b, k7.
15. PINNED CONTRACTS OF OTHER LAYERS (do not rename). The expiry notice: RS.send(kind, broker_id, keys, text, markup=None, pref=None, now=None) is the recorder signature test g3 calls through feat_reminders.premium_expiry(rs, now). db.set_tier(broker_id, tier, days=30, stack=False, path=None) keeps returning the new expiry as epoch seconds (None when days=0); test h3 reads that value for set_tier(premium). The referral reward (db/referral.py grant_referral_reward) grants Premium days and stacks: its branch that extends an active period must treat a stored premium like pro and max (test k5). A legacy pro or max row keeps its stored tier text and its expiry date byte for byte (test k6).
9. Messages. Quota and cap messages come from one place (db), with the number from the constant, not typed twice.

## 5. Legacy data (no production write in this lane)

Stored tier values today: free, pro, max (and enterprise). Mapping, applied on READ only through the one alias table: pro to premium, max to premium. The expiry date of a legacy account is not touched by code, so a Pro account paid at 99k keeps its end date and now has the full Premium feature set (the price change to 149k applies at the next renewal, owner to be told before it, OQ-7). A Max account keeps its end date; whether its remaining days are converted or refunded is a money question (OQ-7) that this lane does not decide and does not execute. Test a4 proves a read never rewrites a legacy row. A later one-off script may rewrite pro/max to premium after the owner decides; it is not part of this lane. Existing premium_requests rows with tier_requested pro or max are read as premium.

## 6. Files that may change

db/gate.py, db/brokers.py, db/trial.py, db/premium.py, db/matching.py, db/match.py (texts and trial tier only), db/send_rules.py, db/share.py (count helper only), db/listing_rules.py (cap lookup and texts), db/deals.py (readonly arg), db/referral.py (set_tier call and texts), db/listing_match_notice.py, db/core.py (trial_ends_at column), config.py (RATE_LIMITS_PER_HOUR keys), db/__init__.py (re-exports), feat_premium.py, feat_payment.py, feat_match.py, feat_notify.py, feat_reminders.py, feat_referral.py, feat_clients.py (texts, gate calls), feat_sendclient.py, feat_viewings.py, feat_deals.py, feat_stale.py, feat_templates.py, feat_write.py, feat_remind_backlog.py, bot.py, webapp/api.py, webapp/api_clients_deals.py, webapp/api_templates.py, webapp/server.py (only if a route needs a gate argument), webapp/static/v2/ui2.js, pages-more.js, pages-lists.js, pages-hub.js, pages-listings.js, write_core.py (comment/label only), plus new tests under tests/ for new helpers.
Also may change: hints.py (line 51, the text of the menu:premium hint, shows the old plan name Gói Pro and must say Premium; test g4 lints this file).
webapp/share.py may change ONLY for the layout of the comparison table on the public page /s/ so that 5 listings show at 390px width (owner answer 30/10, screenshot gate). Nothing else in that file changes: no text, no plan rule, no font name (the font name Be Vietnam Pro is not a plan name; leave it).
Do NOT touch: broker_bot.db, tests/acceptance/* of other lanes (R21/R25), db/gate.py pilot tables and the pilot fee-waiver logic, Enterprise gating, scripts/e2e (report which scenarios now disagree, do not edit).
Existing tests that pin the old behaviour (about 104 files mention tier_required, set_tier(, requires_tier, feature_refusal, effective_tier): most are harnesses that only call set_tier with pro or max, which section 4 keeps working). Tests that assert a Free account is LOCKED out of viewings, deals, refresh or send (for example tests/acceptance/groupe/test_ge_s6_pro_lock.py, hoian gate files, multi gate r7, uistates gate r1, xbcommit) will go red by design: list every test that is red after your change and green on main, with the reason; do not edit or skip them (R2, R21). The coordinator decides each one.

## 7. Negative constraints and MUST NOT HAPPEN

1. No plan rule inside a Telegram handler, HTTP handler or JS (G8). No second copy of the 10 limit, the 149000 price or the alias table.
2. No write to the database when only reading a tier (a4). No change to a legacy row in this lane.
3. A Free broker never loses data: listings, clients, deals, viewings, templates already created stay readable after a trial ends or a pilot ends.
4. The words Pro and Max never reach a broker (bot text, button label, mini app text, notice, error_vi, plan card). The font name Be Vietnam Pro is not a plan name. Internal code identifiers pro and max may remain only as the alias table keys.
5. Free quota never counts another broker's sends, never counts last month, never counts a reused session page.
6. The Free quota refusal is not tier_required and does not show a plan-locked screen; it shows the limit and the upgrade path.
7. Bot and web never disagree for the same account state: viewings, deals, templates create, natural search, send quota (test sections C and D).
8. Pilot behaviour of 21/10 is unchanged: switch, audit log, one notice per round, fee waiver for pilot deals, unlimited cross-broker leads for Free while on.
9. Enterprise gate (more than 300 listings) unchanged. Hourly cap for Free stays 10 with the message naming 10.
10. No real Telegram call, no real DB, no network in any test (R7, R9).

## 8. Acceptance tests and mutation list

Tests: .coord/planrules/test_planrules.py (see the counts in the round 0b report; sections A-J). Run: PYTHONUTF8=1 python -m pytest .coord/planrules/test_planrules.py -q -p no:cacheprovider.
Lint note: test g4 scans quoted strings AND one-line docstrings of the listed source files (hints.py included) for the words Pro and Max; only the body lines of a multi-line docstring and comment lines are skipped. A one-line docstring that names the old plan is a leftover and must be reworded even though no broker reads it. Test g4b proves the lint does this.
Added after review (30/10): k1 cancelled share page still counts; k2 Free creates a deal and a viewing through bot and web; k3 the choose-3-best list keeps exactly 3 of 5 for both plans; k4 multilang post web = bot (broadcast has no web route on main, so k4b pins the bot only); k5 referral reward gives Premium; k6 old accounts keep their expiry; k7 pilot users can still press the trial button; k8 the end-of-pilot notice is one per round and only for who used the pilot.
Mutations to prove the tests can fail (R5), each must turn the named tests red:
- M-A alias table maps pro to free (or removed): test_a1, b1b, c1, d6.
- M-B Free quota counts 11 instead of 10 (off by one): test_d1, d9.
- M-C quota window uses UTC month, or counts everything ever: test_d4.
- M-D quota counts reused session pages: test_d10.
- M-E quota counts other brokers: test_d5.
- M-F templates create ungated again: test_b2, c2.
- M-G viewings or deals gate back to premium for Free: test_b1, c1.
- M-H effective_tier ignores trial_ends_at: test_e3, e4, e7.
- M-I trial overrides paid or beats the pilot incorrectly: test_e5.
- M-J premium_expiry still selects tier = pro only: test_g3.
- M-K a leftover Pro or Max string in a plan file: test_g1, g4.
- M-L receiver_may_get_lead counts Premium uses: test_f1, f3.
- M-M broadcast stays above Premium: test_b5, e2.
- M-N send2client trial counter still decremented for Free: test_d1, d9.
- M-O SEND_MAX_LISTINGS stays 4, or the too_many text keeps the digit 4: test_j1, j2.
- M-P a Free-only cap on listings per send comes back: test_j3, d2.
- M-P2 a 5-listing send counts as more than one send, or the 11th send passes when it has several listings: test_j3, j3b, j3c.
- M-Q trial button extends on a second press, or restarts after expiry: test_j6, j7.
- M-R trial starts by itself on a locked feature: test_j11.
- M-S trial button open during the pilot or for a paid account: test_j8, j9.
- M-T match list still closed for Free on web or bot: test_b6a, b6b.
- M-U match_notice open to Free: test_b6a.

## 9. Order of work for Codex (R20 pregate at the end)

1. Alias table + TIER_ORDER + effective_tier/real_tier/set_tier (tests a, h3). 2. FEATURE_TIER and every gate call (tests b, c, f). 3. Send quota + too_many + messages (tests d). 4. trial_ends_at read rule + migration (tests e). 5. Texts, cards, JS maps, admin, expiry, referral (tests g, h). Run all test files naming a changed file (R26). Report in Vietnamese.

## 10. Decisions and remaining questions

All of OQ-1 to OQ-12 of the previous draft are answered (section 1b): OQ-1, OQ-3, OQ-5, OQ-8 by the owner; OQ-2, OQ-4, OQ-6, OQ-7, OQ-9, OQ-10, OQ-11, OQ-12 by the coordinator.
Questions that arose from the answers (not decided, do not choose silently; each has a proposal):
OQ-13 The "advance notice before the global pilot is switched off": this spec uses the existing end-of-pilot notice plus the Trial button, sent when the admin switches off, not a separate message sent earlier. Proposal: keep that; if the owner wants a message before the switch-off, it needs a separate admin step. Test j13 encodes the proposal.
OQ-14 Existing brokers who already used the global pilot: they get the Trial button like everybody (one trial each). Proposal: yes.
OQ-15 Statistics: the card line and the analytics key are removed now. If the owner wants the words kept on the card until a later lane, the test a5 line about statistics must be dropped.
OQ-16 The 5-listing comparison table on /s/ at 390 px: the screenshot gate needs a reviewer to compare against the 4-listing view; no automatic test is written for the picture.
