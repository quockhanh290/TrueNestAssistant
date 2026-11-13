# GROUPC round 0 spec (gate, 25/10/2026, main 57668a7)

Report in Vietnamese only. Read D:\TrueNest\codex_rules.md (R1-R26) and D:\TrueNest\gate_rules.md
before coding. Items: T2, T3, V1, V11, L1, L2, L7, E1 of docs/reviews/e2e-gaps-ranked-2026-10-25.md
(rows 6, 7, 8, 25), plan rows in docs/reviews/e2e-sim-plan-2026-10-25.md (L1 :95, L2 :96, L7 :101,
E1 :115, V1 :177, V11 :187, T2 :194, T3 :195), check specs D:\TrueNest\TrueNestE2E\docs\e2e-checks\
(R_V.md V1 :250, V11 :459; E_S.md E1 :23; T_P.md T2/T3 :22-35), review
docs/reviews/bot-ux-review-2026-10-24.md (3.4, 4.7, 6.3). Owner order 25/10: C "bớt tin/chạm"
runs after A (XBFIX-1, DECIDE25) and B (GROUPB-1, GROUPB-2). Acceptance tests:
tests/acceptance/groupc/ (written by the gate, rule R21; Codex never edits that folder).

## 0. Split (recommendation)

13 product files (section 7) > 12, so three lanes, each small:

- GROUPC-1 "nhập và sửa căn" (L1, L2, L7, E1): 4 files, bot only. Can start after DECIDE25
  (feat_intake.py) and GROUPB-1 (feat_listings.py if R4 touched it).
  Tests: test_gc_l_paste_messages.py, test_gc_e1_price_confirm.py.
- GROUPC-2 "lịch xem" (V1, V11): 4 files incl. the mini app listing sheet, so the CLAUDE.md UI
  gate applies (390px shots light/dark, Telegram device). After GROUPB-2 (feat_viewings.py,
  db/viewings.py) and CLIENTGENDER (pages-forms.js). Tests: test_gc_v1_booking_taps.py,
  test_gc_v11_empty_viewings.py.
- GROUPC-3 "trần 3 tin" (T2, T3): 5 files, bot only. After DECIDE25 and GROUPB-2
  (feat_remind_digests.py, db/remind_digests.py). Test: test_gc_t_daily_cap.py.
Order: C-1, then C-3, then C-2 (C-3 is the daily annoyance; C-2 has the UI gate).

## 1. Measurements on main 57668a7 (real paths, fresh temp DB, harness gc_harness.py)

- T2/T3: every automatic message goes through feat_reminders.ReminderSender.send
  (feat_reminders.py:33-78): viewing_pre, viewing_feedback (feat_remind_viewings.py:92-115),
  morning_brief, digest_midday, digest_evening (feat_remind_digests.py:255-264).
  feat_remind_backlog.run sends nothing (feat_remind_backlog.py:95); its lines ride in the
  morning brief (rows "client_backlog" in reminder_log are ledger rows, not messages).
  No daily cap exists anywhere. Probe of one busy day (client silent 6 days, 15:00 viewing,
  nothing new after the brief), ticks every 30 min 07:30-22:30: sent kinds = morning_brief,
  digest_midday, viewing_pre, viewing_feedback, digest_evening (5 messages, 3 counted
  under Q1 = B, section 12). _midday (feat_remind_digests.py:150-177) goes whenever any viewing today,
  any open follow-up or a new listing exists, new or not ("• N khách cần gọi" for the old
  follow-ups told at 08:00); _evening (:180-220) lists every unfinished feedback/refresh/call
  every day, so an old task is named every evening for ever (sim T3: 35 messages/week,
  5/day). in_quiet_hours (feat_reminders.py:87) is defined and unused (DECIDE25 owns it).
- V1: card button "📅 Đặt lịch xem" = vw:c:<client> (feat_viewings.py:89-102) -> date picker
  ("Đặt lịch cho <b>…</b> — Chọn ngày xem:", 4 days + "➡️ Xem thêm" + "❌ Hủy", :749-762)
  -> time (:771-786, buttons only, VIEWING_TIMES) -> listing picker with toggles
  "⬜ Căn 1..3" + "✅ Xong, tiếp tục" (:246-283) -> "✅ Xác nhận" (:310-352) -> vw_confirm
  (:387-437) writes through write_core.schedule_viewing. 6 taps with one listing, 5 without.
  Picker order _picker_candidates (:221-243): client's viewed listings, else
  db.search_listings(status active, limit 12) = newest first. The fit order exists:
  db.matching.client_matches (db/matching.py:509), served by GET /api/client/<id>/matches.
  Mini app /viewings/new (pages-forms.js:653-) uses the shared sheet forms.js:393-430, which
  loads API.listings({q, limit: 30}) (newest first) even when a client is chosen.
- V11: menu:viewings, no viewing: "Chưa có lịch xem nào sắp tới." + only "☰ Menu"
  (feat_viewings.py:808-810). "Đặt lịch mới" (vw:c:new -> vw_new_from_more, bot.py:1170-1172)
  is reachable only behind "Thêm thao tác" when a viewing exists (:867-872). The mini app
  empty state already links "Đặt lịch xem" -> /viewings/new (pages-lists.js:395-398).
- L1 (full post of 12 fields incl. pets + album of 3): 5 new messages, 3 taps:
  reply "Em nhận text rồi! Đang đợi ảnh..." (bot.py:884-895) ; send "Em nhận được 1 đoạn
  text + 3 ảnh rồi. Anh gửi đủ chưa ạ? 🤔" (feat_intake.py:268-286) ; tap "Đủ rồi" -> edit
  "Ok, em đang xử lý" (:317) ; send summary + "✨ … thêm điểm nào" + "➡️ Bỏ qua, tiếp tục"
  (utils.py:838) ; tap -> edit summary + "✅ Đúng rồi, lưu tin" ; tap -> edit "Đã lưu ✅ (…)
  Nhập tiếp căn nữa không?" (feat_intake.py:819) ; send "Gợi ý bổ sung sau …" ; send
  "✅ Đã lưu! 💡 Bấm ✍️ Viết bài đăng…". "Đã lưu" twice; summary has no Cọc and no Thuê tối
  thiểu line although both were read (review 3.4).
- L7: "đủ chưa" is asked whenever the buffer holds text AND photos at the end of the window;
  db/paste_drafts.should_keep_buffer (db/paste_drafts.py:153-156) already keeps every other
  case (text only, photo only). Photo then text 0.1 s later: asked as well.
  After the summary a photo goes to _handle_confirm_photo (feat_intake.py:1872-1874, :1430) of the
  listing being confirmed, so asking "đủ chưa" protects nothing.
- L2 (same post without "cọc 1 tháng", 1 photo): same 3 taps, then "Ok anh, em lưu nháp rồi
  nhé. Còn thiếu chút thông tin:" and "Cọc bao nhiêu tháng ạ?" (feat_intake.py:1492) with 4
  chips; no listing name, no price. Typed "cọc 1 tháng" saves (submitted, deposit 1) and the
  two extra messages follow. The sim's pet question came from its post having no pets.
- E1: card -> "edit:<id>:0:s:a" -> "💰 Giá thuê" -> typed "10tr" = 2 taps + 1 text (<= 3 met).
  Prompt "Giá hiện tại là 9.5tr/tháng." (feat_listings.py:964). Answer = _edit_confirm_text
  (:1207-1209) + "\n\n" + the full _detail_content card (:1289-1299, 16 lines).
  utils.fmt_price (utils.py:679-684) -> "9.5tr"; the mini app writes "9,5 tr" (ui2.js:17-23).
  Side note, not in scope: the bot edit menu has 20 buttons (> 6).

## 2. T2, T3 (GROUPC-3)

Behaviour:
1. Counted automatic messages per broker per Vietnam day: morning_brief, digest_midday,
   digest_evening (Q1 = B, section 12). Not counted and always sent: viewing_pre (owner
   25/10), the post-viewing question viewing_feedback (owner Q1 = B, 25/10), event
   messages sent at the moment something happens (outbox: client booking from /s/, /s/ report,
   S8 match notice, liên môi giới), answers to the broker's own taps.
2. Cap 3 (owner 24/10). The cap holds only the noon and evening digests: before sending
   either, if 3 counted messages were already sent today, record "skipped_cap" and do not
   send; what it would have said stays for the next digest (the morning brief picks up
   today's unfinished tasks, as the brief already reads db.today). The morning brief is never
   held (first of the day). viewing_feedback is not counted and never held (time-bound,
   like viewing_pre) and uses no slot. Each counted kind goes at most once a day, so the cap
   holds a digest only when extra counted rows exist for the day (e.g. a digest sent twice).
3. Noon and evening only when new (owner 24/10): an item = a key (viewing:<id>,
   client:<id>, feedback:<viewing id>, refresh:<listing id>, listing:<id>). The noon digest
   goes only if at least one item is not in an earlier digest of the same day, and its text
   names only those new items (no "N khách cần gọi" for follow-ups told in the morning). The
   evening digest goes only if it has at least one item not yet in an earlier digest today,
   and it lists unfinished items with the rule of point 4.
4. One item is named in at most 2 automatic messages (any kind, across days); from the
   third time it folds into one line "• Còn {n} việc cũ" + a button to Hôm nay in the mini app
   (or the existing Today screen), in the morning brief and the evening digest.
   Text with {Pn}/{pn} from db.brokers.broker_pronoun (no fixed "anh").
5. Rule location (R24): db/remind_budget.py (new, domain): COUNTED_KINDS, DAILY_CAP=3,
   counted_today(broker, now), may_send(broker, kind, now), mention_count(broker, key),
   record_mentions(broker, keys, now) on reminder_log (kind "digest_item", ref key, window
   = Vietnam date; no new table). feat_reminders.ReminderSender.send asks may_send for
   digest_midday/digest_evening; feat_remind_digests builds texts from the new/old split;
   feat_remind_backlog folds its lines through mention_count.

Files: db/remind_budget.py (new), feat_reminders.py, feat_remind_digests.py,
feat_remind_backlog.py, db/remind_digests.py.

## 3. V1 (GROUPC-2)

Behaviour (Q2 = A): "📅 Đặt lịch xem" from a client opens the LISTING step first:
"Đặt lịch cho <b>{name}</b> — chọn căn:" with up to 3 listing buttons, best fit first
(db.matching.client_matches order, then the remaining active listings newest first;
keep the client's viewed listings at the top only when they are in the fit list), one
"Không gắn căn" button, one web_app button "Chọn nhiều căn trong app" (/viewings/new with
client_id), "❌ Hủy" (<= 6 buttons). One tap on a listing picks it and opens the existing
date picker; the date opens the time picker; the TIME TAP SAVES through
write_core.schedule_viewing (same rules, overlap warning kept) and the message
"Đã đặt lịch xem 1 căn ✓ — {Thứ}, {d/m} lúc {HH:MM}" offers "❌ Huỷ lịch" (vw:del:<id>) and
"🕙 Đổi giờ" (existing reschedule) plus Menu. The "Xác nhận" step goes away for this path;
vw:lpick:*, vw:ok stay working for old buttons (R25: never a silent callback).
From a listing card (vw:lc) the flow keeps client -> date -> time and the time tap saves.
Shared rule (bot = mini app): db/viewings.viewing_listing_candidates(broker, client_id)
returns the ordered ids; the bot uses it, and GET /api/client/<id>/matches stays the server
order the mini app reads. The mini app sheet (forms.js pickSheet) of /viewings/new, when a
client is chosen and the search box is empty, lists the API.clientMatches order first
(pages-forms.js passes the chosen client to the field); typing a search keeps
API.listings.

Files: feat_viewings.py, db/viewings.py, webapp/static/v2/forms.js,
webapp/static/v2/pages-forms.js.

## 4. V11 (GROUPC-2)

The empty bot screen keeps its text and gets "📅 Đặt lịch mới" (vw:c:new, the existing
client chooser vw_new_from_more) above "☰ Menu". The mini app already has its link.
File: feat_viewings.py.

## 5. L1, L2, L7 (GROUPC-1)

Behaviour:
1. No "đủ chưa" when, at the end of the window, the buffer holds text AND photos (manual,
   not guided): process at once (the path that "✅ Đủ rồi" runs today). Rule in
   db/paste_drafts.py (buffer_ready(texts, photos, guided) next to should_keep_buffer).
   "buf:done"/"buf:more" keep answering for old buttons. Guided photo step unchanged.
   Photos that arrive after the summary keep going to the listing being confirmed.
2. At most 3 new bot messages and 2 taps for a full post + album: one receipt line, one
   summary with the save button, one "Đã lưu" message. The highlight question becomes a
   button on the summary ("✨ Thêm điểm nổi bật") instead of its own step; "Ok, em đang xử
   lý" is an edit (allowed); "Gợi ý bổ sung" and "Bấm ✍️ Viết bài đăng" go into the single
   "Đã lưu" message (one message, "Đã lưu" once). The summary shows "💵 Cọc: N tháng" and
   "📆 Thuê tối thiểu: N tháng" when read.
3. One missing field (owner 20/10: up to 2 question messages stay in the bot): one question
   that names the listing and its price, e.g. "🏠 {building} · 12tr — {Pn} cho em xin số tháng
   cọc nhé?" (chips kept); the answer saves at once and gives the single "Đã lưu" message;
   no further question when nothing else is missing. Two missing fields: unchanged count
   rule; 3+ -> mini app form (unchanged).
Files: feat_intake.py, db/paste_drafts.py, utils.py (summary builder utils._confirm_summary,
utils.py:733-840).

## 6. E1 (GROUPC-1)

utils.fmt_price writes a decimal comma: 9_500_000 -> "9,5tr", 14_500_000 -> "14,5tr",
12_000_000 -> "12tr", under 1 million unchanged ("850.000"). The price edit answers one line
"Em cập nhật giá {old} → {new}/tháng rồi nhé ✓" (old from the row before the write), no card,
with one button back to the listing (callback carrying the id, e.g. the existing detail
callback) and Menu. Other fields keep their one-line confirm and also stop resending the
card. While confirming a new listing (ctx.user_data["confirming"]) the summary is re-rendered
as today (feat_listings.py:1275). Files: feat_listings.py, utils.py.

## 7. Files, overlap with lanes in flight

| File | Item | Lane in flight that also edits it |
|---|---|---|
| db/remind_budget.py (new) | T | none |
| feat_reminders.py | T | none known (DECIDE25 may call in_quiet_hours) |
| feat_remind_digests.py | T | DECIDE25, GROUPB-2 (E4) |
| feat_remind_backlog.py | T | none |
| db/remind_digests.py | T | GROUPB-2 (E4) |
| feat_viewings.py | V1, V11 | GROUPB-2 (V5) |
| db/viewings.py | V1 | GROUPB-2 (V5) |
| webapp/static/v2/forms.js | V1 | none known |
| webapp/static/v2/pages-forms.js | V1 | CLIENTGENDER |
| feat_intake.py | L | DECIDE25 |
| db/paste_drafts.py | L | none |
| utils.py | L, E1 | none known |
| feat_listings.py | E1 | GROUPB-1 (R4, maybe) |

Existing tests that will change (G2, the gate rules each one): "đủ chưa"/buf:done flows in
tests/test_flows.py, tests/test_high_fixes.py, tests/test_paste_no_photo_round2.py,
tests/test_intakereq.py, tests/test_listing_create_parity.py, tests/test_listing_quality.py and
tests/acceptance/paste_no_photo/* (pnp_harness taps buf:done); "9.5tr"-style prices in
tests/test_remind1_core.py, tests/test_rent_price_parser.py, tests/acceptance/dataloss/
test_dl_e10_stale_edit.py, matchfix_b2/test_mf2_budget_*.py, send_share_link gate r1;
"Em cập nhật giá thành" in tests/acceptance/e2efix3/test_e3_z10_paste_while_editing.py;
vw:lpick:done flows in tests/test_btn6_gate_round4.py, tests/test_client_flow_fixes.py,
tests/test_viewing_parity.py; midday digest in tests/test_morning_brief.py,
tests/test_remind_digest_html.py, tests/test_reminder_promises.py. R26 applies.

## 8. Tests (tests/acceptance/groupc/, strict xfail through XF, red on main by AssertionError)

Harness gc_harness.py imports the GROUPB harness (bot, web server, node runner) and adds a
one-loop runner for messages/photos/taps with the real buffer timers (windows shortened) and
a reminder-day runner (reminder_tick every 30 min, Vietnam clock pinned). gc_page.js is
gb_page.js plus platform.query() returning the route params (pages-forms.js:654).

| Test | Item | main |
|---|---|---|
| t::test_busy_day_with_nothing_new_after_morning_stays_within_three | T2 | XF |
| t::test_noon_digest_names_only_what_is_new_since_morning | T2, 24/10 | XF |
| t::test_cap_holds_the_evening_digest_and_carries_its_new_task_to_next_morning | T2, Q1 B | XF |
| t::test_viewing_feedback_is_sent_past_the_cap_and_uses_no_slot | T2, Q1 B | XF |
| t::test_week_with_half_the_work_done_stays_within_the_targets | T3 | XF |
| t::test_viewing_reminder_is_never_held_by_the_cap | 25/10 | green |
| v1::test_first_screen_offers_listings_best_fit_first | V1 | XF |
| v1::test_four_taps_book_listing_day_and_time | V1, Q2 A | XF |
| v1::test_booking_without_listing_also_takes_four_taps | V1 | XF |
| v1::test_bot_listing_order_equals_the_server_fit_order | bot = web | XF |
| v1::test_mini_app_listing_sheet_puts_the_best_fit_first | mini app in node | XF |
| v1::test_mini_app_form_saves_a_viewing_with_the_same_row | control | green |
| v11::test_empty_viewings_screen_offers_booking, ..._starts_booking_for_a_client | V11 | XF |
| v11::test_mini_app_empty_viewings_page_links_to_the_form | mini app node, control | green |
| v11::test_screen_with_a_viewing_keeps_its_list | control | green |
| l::test_full_post_with_album_takes_three_messages_and_two_taps | L1 | XF |
| l::test_summary_shows_deposit_and_minimum_lease | L1 (3.4) | XF |
| l::test_text_and_album_together_are_not_asked_if_complete | L1, L7 | XF |
| l::test_photo_then_text_within_the_window_is_not_asked_if_complete | L7 | XF |
| l::test_one_missing_field_is_asked_once_naming_the_listing_and_saves_on_answer | L2 | XF |
| l::test_missing_field_question_speaks_with_the_broker_pronoun | L2, pronoun | XF |
| l::test_photo_alone_still_waits_for_the_text, test_text_alone_is_kept_until_photos_come | controls | green |
| e1::test_price_confirm_is_one_line_with_old_and_new_price | E1 | XF |
| e1::test_price_confirm_does_not_resend_the_card_but_offers_the_way_back | E1 | XF |
| e1::test_price_prompt_and_shared_formatter_use_a_comma | E1, 6.3 | XF |
| e1::test_price_edit_saves_in_two_taps_and_one_text, ..._pre_save_summary_... | controls | green |

## 9. Mutations (G1; each against its own test file, G7)

- may_send always True -> t cap and week tests red.
- noon digest built from all items (no new/old split) -> t busy-day and noon tests red.
- mention_count ignored (no fold) -> t week test red (a name in 3+ messages in a row).
- viewing_pre added to COUNTED_KINDS and held -> t viewing reminder control red.
- viewing_feedback added to COUNTED_KINDS (counted or held) -> t viewing_feedback test red.
- viewing_listing_candidates returns newest first -> v1 best-fit, parity and node tests red.
- time tap shows a confirm screen again -> v1 four-taps tests red.
- forms.js sheet ignores the chosen client -> v1 node test red.
- empty viewings keyboard back to menu only -> v11 tests red.
- buffer_ready always False -> l "not asked" tests red; highlight step restored -> l1 taps red.
- missing-field question without the listing name -> l2 test red; answer asks pets again
  although pets were read -> l2 test red.
- fmt_price with "." -> e1 comma test red; _edit_confirm_text without the old price -> e1
  one-line test red; card appended again -> e1 card test red.

## 10. Must not happen

- A viewing reminder (viewing_pre) is held or delayed by the cap; an event message (booking,
  report, S8, liên môi giới) is counted or held.
- A task disappears: a held or folded item must still be reachable (next brief, the "việc cũ"
  line, Hôm nay). The morning brief gets a 7th button.
- V1 saves without a client, for another broker's client or listing, or twice on a double tap
  of the time button (same idempotence as vw_confirm); an old vw:ok / vw:lpick button goes
  silent.
- L: a paste with text and photos makes two listings, or a late photo starts a new listing
  while one is being confirmed; a post missing 3+ fields is asked in the bot instead of the
  mini app form; "Đã lưu" said when not saved.
- E1: the price is written but the confirm shows the new price as old; a price under 1 million
  changes format; posts/shared pages change other than the decimal comma.
- Rules in feat_*.py, webapp handlers or JS (R24): the cap, the new/old split, the fold, the
  candidate order and buffer_ready live in db/; sentences take {Pn}/{pn}.

## 11. Questions for the owner (open points only)

Q1 (T2, T3) Trần 3 tin/ngày tính những tin nào? Đã quyết: nhắc trước giờ xem không tính (25/10),
tin S8 không tính. Còn mở: câu hỏi "khách thấy sao" sau buổi xem, và tin báo việc lúc nó xảy ra.
A: tính bản tin sáng, trưa, tối và câu hỏi kết quả buổi xem; không tính nhắc trước giờ xem và tin
báo việc ngay lúc xảy ra (khách đặt lịch qua /s/, khách báo tin sai, căn mới khớp khách, liên môi
giới); khi đủ 3 thì giữ bản tin trưa/tối, việc dồn sang bản tin sáng hôm sau (đề xuất) ·
B: câu hỏi kết quả buổi xem cũng là "nhắc lịch xem", không tính (trần gần như không bao giờ chạm,
chỉ còn luật "chỉ khi có việc mới") · C: tính mọi tin tự gửi trừ nhắc trước giờ xem.
Q2 (V1) Đặt lịch trên bot còn 4 chạm (Đặt lịch xem → căn → ngày → giờ) thì phải bỏ bước "Xác nhận"
và bỏ chọn nhiều căn trên bot. A: chạm giờ là lưu luôn, tin "Đã đặt lịch" có nút Huỷ lịch và Đổi giờ;
chọn nhiều căn qua nút "Chọn nhiều căn trong app" (đề xuất) · B: giữ chọn nhiều căn bằng tích + nút
Xong (5 chạm), bỏ Xác nhận · C: giữ nguyên 6 chạm, chỉ đổi thứ tự căn trước và căn hợp nhất đứng đầu.

## 12. Owner answers (25/10)

- Q1 = B: the post-viewing question (viewing_feedback) is NOT counted in the 3/day cap; it is
  always sent (outside the cap). Counted kinds: morning_brief, digest_midday, digest_evening.
  Not counted: viewing_pre, viewing_feedback, instant event messages. Sections 1, 2 and 8 that
  say "Q1 = A" are superseded by this line.
- Q2 = A (recommended): saving on the time tap, confirm message with Huỷ / Đổi giờ, several
  listings at once go through the mini app.
