# GROUPE round 0 spec (gate, 25/10/2026, main 57668a7)

Report in Vietnamese only. Read D:\TrueNest\codex_rules.md (R1-R26) and D:\TrueNest\gate_rules.md
before coding. Items: S7, S9 (send screens) and C1, C4 (client entry) of
docs/reviews/e2e-gaps-ranked-2026-10-25.md (rows 15 and 10). Parts that wait for an owner answer
(S6, C2) have NO tests yet (owner rule 25/10, section 9). Plan rows in
docs/reviews/e2e-sim-plan-2026-10-25.md (C1 :130, C2 :131, C4 :133, S6 :150, S7 :151, S9 :153),
check specs D:\TrueNest\TrueNestE2E\docs\e2e-checks\E_S.md (S6 :186, S7 :197, S9 :214), review
docs/reviews/bot-ux-review-2026-10-24.md (4.1, 4.2). Acceptance tests: tests/acceptance/groupe/
(written by the gate, rule R21; Codex never edits that folder). Tests assert data fields,
buttons and callback data, tap counts and keywords, never whole sentences; dates come from one
clock (the stored sent_at, formatted by the Vietnam calendar function), no hard-coded date.

## 0. How group E was picked

Gap codes of the ranked doc already owned by a spec: DATALOSS (E3, E5, E6, E10, V6, Z12),
E2EFIX3 (Z4, Z8, Z10), XBFIX-1 (X3-X6, X8), DECIDE25 (T5 evening quiet hours, L11, C5 "thêm khu"),
CLIENTGENDER (S12), GROUPB (S8, R4, V5, E4), GROUPC (T2, T3, V1, V11, L1, L2, L7, E1), GROUPD /
LANG (C6, S1, S5, R9). Dropped by the owner: T4, P5, T5 morning part. Remainder, by level then
frequency: C1/C2/C4 (row 10, daily), S6/S7/S9/S10/S11 (row 15-16, daily), P6, O4, O5, Z9, P7 (rare
or cosmetic). Picked: S7, S9, C1, C4 (daily, B-level, the fix is measurable) plus S6 and C2 as
owner questions.

Not picked, with reason: S10 (order and titles across send, booking, deal pick) - the viewing
order is already GROUPC-2 (V1), and the reference rule "mục 4.5" of the plan could not be found,
so the target order is undefined; S11 ("Bài đăng sẵn" 2 taps) - needs a tap count on the
templates route and an owner call on what the page row is; P6, O4, O5, Z9, P7 - rare or cosmetic,
next group.

## 1. Split (recommendation)

Two lanes, small, run one after the other (both edit feat_clients.py):

- GROUPE-1 "màn gửi khách" (S7, S9): 5 files, bot + mini app, so the UI gate of CLAUDE.md
  applies (390px shots, light/dark, Telegram device). After LANG-1 (same send files).
  Tests: test_ge_s7_no_match_next_steps.py, test_ge_s9_sent_label.py.
- GROUPE-2 "nhập khách" (C1, C4): 5 files, bot + web handler, no new screen in the mini app.
  After CLIENTGENDER and LANG-1 (client_rules, clients). Tests: test_ge_c1_paste_summary.py,
  test_ge_c4_duplicate_clients.py.
Order: E-1 then E-2 (E-1 is the daily send screen).

## 2. Measurements on main 57668a7 (real paths, fresh temp DB, harness ge_harness.py)

- S7: client wanting 6 bedrooms under 2 million, one free 2PN listing. Bot `client:match:<id>`
  -> _nomatch_content (feat_clients.py:1546-1570): sentence "Em chưa tìm thấy tin nào ... Thử
  nới nhu cầu ra nhé?" and ONE button, Back (with BROKER_GROUP_ID set: group post, Thôi, Back).
  The invitation to widen has no button. `send2client:start:<id>` already opens a picker of all
  free listings (feat_sendclient.py:200-232), `client:edit:<id>` the need editor. Web: GET
  /api/send/listings?client_id= -> empty_state "no_match"; the mini app page (pages-more.js:193,
  :210) shows "Sửa nhu cầu" and the list "Tất cả căn còn trống" (checked in node, green).
- S9: clients.sent_listings keeps {"id","sent_at"} (db/clients.py:611-645). The bot picker
  (feat_sendclient.py _render_picker :235-270), the items of GET /api/send/listings
  (db/send_rules.py _send_listing_item :29-46) and the mini app page carry no sign of it
  (both listings print the same "⬜ 🏠 2PN Sơn Trà, 9.5tr/tháng 🟢 mới"). Sending again is not
  blocked (control test).
- S6 (no test, owner question): Free broker, bot `send2client:start` -> "🔒 Gửi tin cho khách là
  tính năng Pro 💎 (99k/tháng). Anh nâng cấp để dùng nhé" with buttons "💎 Xem các gói"
  (premium:plans) and "⬅️ Menu"; web 402 {"error":"tier_required","error_vi":"Gửi tin cho khách
  cần gói Pro.","required_tier":"pro"} (one code, matches the check). Missing: a hand-copy path.
  The Free manual picker exists (feat_clients._manual_picker_content :1481, client:manual:<id>:0).
- C1: post "Khách Hàn tên Kim 0905111222 cần 2PN dưới 15tr ở Sơn Trà, dọn vào 15/11, có nuôi mèo,
  thuê 12 tháng, gấp" -> parse and bot confirm: name "Khách Hàn Tên"; bedrooms, max_price,
  district and move_in_date read; pets and lease_months NOT read (parse_client_extras
  db/client_rules.py:493 reads pets "mèo" and lease 12 but has no caller in the paste path);
  confirm screen lines: Tên, SĐT, Phòng, Ngân sách, Khu vực, Dọn vào, Độ gấp. Saved row: pets "",
  lease_months None, move_in_date set. "Khách Nga 2 người ..." -> name "Khách Nga Người".
  "Đúng rồi" is one tap (clients:pasteok); then a second message asks for extra requirements.
  Bot and POST /api/clients/parse share db.client_rules.read_client_requirements, so both miss.
- C2 (no test, owner question): guided flow `clients:addmode:guided` -> name, phone, then
  "Khách cần tìm gì? (vd: 2PN Sơn Trà dưới 15tr) - gõ “giữ nguyên” ..." with NO button
  (feat_clients.py:615-619; the "giữ nguyên" hint appears for a new client too, review 4.2).
- C4: two open clients with the same phone. Web POST /api/clients -> 409 duplicate_client with
  candidates for BOTH (webapp/api_clients_deals.py:294-304). Bot, guided (feat_clients.py:672-685)
  and paste (:824-833): "Em thấy có khách đang mở trùng thông tin..." + "Dùng khách cũ" +
  "Vẫn tạo mới"; "Dùng khách cũ" opens duplicates[0] only (:675, :752). The broker never sees who
  is duplicated and cannot pick the second one. Nothing is lost: "Vẫn tạo mới" creates (control).

## 3. S7 and S9 (GROUPE-1)

S7. The no-match bot screen keeps its sentence (the group post and Thôi stay) and gets two
steps: "✏️ Sửa nhu cầu" (callback client:edit:<id>) and "📋 Xem tất cả căn còn trống" (callback
send2client:start:<id>, which lists the free listings). Total buttons <= 6 (BTN6) also with the
group set; if over, cap_rows with the existing mini app link. The sentence "Thử nới nhu cầu ra
nhé?" stays only together with the edit step. Mini app: no change (control tests pin it).

S9. One shared function in db/send_rules.py builds the label from the stored sent_at:
`sent_label_vi` = "đã gửi ngày dd/mm" (Vietnam calendar via db.vntime.fmt, "%d/%m"), empty when
never sent. Contract of GET /api/send/listings?client_id=: each item gets `sent_at` (epoch or
null) and `sent_label_vi` ("" when never sent). The bot picker line of a sent listing carries
that label (a suffix after the listing line, still inside the 52-character cut or after it as the
lane chooses, but visible); the mini app row of /clients/:id/matches prints it under the row.
Sending again stays allowed (no block, no extra confirm). A listing never sent has no label.
Files: feat_clients.py (_nomatch_content), feat_sendclient.py (_render_picker),
db/send_rules.py (item fields + label function), db/clients.py (read sent_at map if needed),
webapp/static/v2/pages-more.js (label). webapp/api.py passes the items through (no change
expected; list it if it does).

## 4. C1 and C4 (GROUPE-2)

C1. The one shared reader (db.client_rules.read_client_requirements) also reads `pets`
(string, the animal text) and `lease_months` (int) through parse_client_extras (no second
reader, R15; fix its pattern so "không nuôi mèo" / "không có chó" / "không cho nuôi mèo" read
nothing: must-stay-empty probes, R17). The name rule moves to db/client_rules: "tên X" gives
X ("Khách Hàn tên Kim" -> "Kim"); a trailing people count ("2 người") is never part of the name
("Khách Nga 2 người" -> "Khách Nga" or any name without "người"). The bot confirm screen shows a
line for pets and one for lease when read (keywords only are tested); one tap "Đúng rồi" saves
pets, lease_months and move_in_date exactly as POST /api/clients/parse returned them (bot =
web). The web parse puts the keys in fields.requirements (the test also accepts them one level up).
Files: db/client_rules.py, feat_clients.py (_paste_confirm_text and the save call, thin),
webapp/api_clients_deals.py (parse response; POST already stores pets and lease_months).

C4. The duplicate screen lists every duplicate as its own row (name, phone tail, status), each
row opens that client's card and creates nothing; "Vẫn tạo mới" stays one tap and creates the new
client; no button picks a duplicate without naming it (the old "Dùng khách cũ" for the first one
goes away; with exactly one duplicate its row is that button). At most 6 buttons: up to 4
duplicates, "Vẫn tạo mới", "Hủy"; over 4 duplicates: the rest through the existing mini app
link. Same on the guided and the paste path. The list is the one db.client_rules.find_duplicate_clients
returns, i.e. the web candidates (bot = web test). The row text is built in db/client_rules (one
function for bot and web `status_vi`), the sentence takes {Pn}/{pn}.
Files: feat_clients.py, db/client_rules.py.

## 5. Files, overlap with lanes in flight

| File | Item | Lane in flight that also edits it |
|---|---|---|
| feat_clients.py | S7, C1, C4 | CLIENTGENDER (item 4), LANG-1 |
| feat_sendclient.py | S9 | LANG-1 |
| db/send_rules.py | S9 | LANG-1 |
| db/clients.py | S9 (optional) | CLIENTGENDER, LANG-1, DATALOSS (touch_contact) |
| webapp/static/v2/pages-more.js | S9 | LANG-1 |
| db/client_rules.py | C1, C4 | CLIENTGENDER, LANG-1 |
| webapp/api_clients_deals.py | C1 | CLIENTGENDER, GROUPB-2 (V5), LANG-1 |
| DECIDE25, XBFIX-1, GROUPB-1, GROUPC-1/2/3, LANG-2 | none of these files | - |

E-1 has 5 files, E-2 has 4 (feat_clients.py shared across the two lanes, hence the order).
Existing tests that may change (G2, the gate rules each): tests/test_client_parity.py and
tests/test_match_parity.py ("Dùng khách cũ", "Thử nới nhu cầu", "Em chưa tìm thấy tin nào"),
tests/acceptance/clientgender/test_cg_reader.py and tests/acceptance/hoian/hoian_harness.py
(_paste_confirm_text), tests/acceptance/wardform/test_wardform_gate_r1.py (paste confirm).
R26 applies.

## 6. Tests (tests/acceptance/groupe/, strict xfail through XF, red on main by AssertionError)

Harness ge_harness.py imports the GROUPC harness (bot, web server, node runner gc_page.js) and
adds mark_sent (writes sent_listings with a chosen age) and sent_label_for (the expected label
from the same sent_at). Run time about 17 s.

| Test | Item | main |
|---|---|---|
| s7::test_no_match_screen_has_an_edit_need_step | S7 | XF |
| s7::test_no_match_screen_has_a_step_to_see_every_free_listing | S7 | XF |
| s7::test_all_listings_step_opens_the_picker_with_the_free_listing | S7 | XF |
| s7::test_screen_stays_within_six_buttons_when_the_group_is_set | S7 | XF |
| s7::test_group_post_step_is_kept_today, test_web_reports_the_same_empty_state_as_a_fact | controls | green |
| s7::test_mini_app_empty_page_has_both_steps | node real page, control | green |
| s9::test_api_item_of_a_sent_listing_carries_the_sent_time_and_label | S9 | XF |
| s9::test_api_item_never_sent_has_no_label_while_the_sent_one_has_the_key | S9 | XF |
| s9::test_bot_picker_marks_only_the_sent_listing_with_the_shared_label | S9, bot | XF |
| s9::test_mini_app_matches_page_shows_the_label_in_node | S9, mini app in node | XF |
| s9::test_sent_listing_is_still_listed_and_previewable | control | green |
| c1::test_parse_reads_pets_and_lease_months | C1 | XF |
| c1::test_bot_confirm_summary_shows_pets_and_lease | C1 | XF |
| c1::test_one_tap_saves_pets_lease_and_move_in_like_the_parse | C1, bot = web | XF |
| c1::test_real_name_after_the_word_ten, test_people_count_is_not_part_of_the_name | C1 names | XF |
| c1::test_a_negated_pet_is_never_stored_as_a_pet (3 probes) | R17 | green, must stay |
| c1::test_move_in_date_of_the_paste_is_already_read | control | green |
| c4::test_every_duplicate_has_its_own_row (guided, paste) | C4 | XF x2 |
| c4::test_each_duplicate_row_opens_that_client_and_creates_nothing | C4 | XF |
| c4::test_no_button_silently_picks_the_first_duplicate | C4 | XF |
| c4::test_bot_rows_equal_the_web_candidates | bot = web | XF |
| c4::test_new_client_is_one_tap_away_and_saves, test_web_lists_both_duplicates | controls | green |

Pending an owner answer (no test written): S6 (Q1), C2 (Q2).

## 7. Mutations (G1; each against its own test file, G7)

- _nomatch_content without the edit step or without the all-listings step -> s7 tests red.
- send_listing_options drops sent_at / label -> s9 api, bot and node tests red; label built for
  every listing -> s9 never-sent test red; label built with the host date instead of the Vietnam
  calendar -> s9 label tests red when the host zone differs (run once with TZ shifted).
- read_client_requirements ignores pets / lease -> c1 parse, summary and save tests red; pets
  pattern accepts "không nuôi mèo" -> c1 negation probes red; name rule back to the first
  capitalised words -> c1 name tests red.
- duplicate screen lists only duplicates[0] -> c4 rows and bot = web tests red; a listed row
  creates a client -> c4 "creates nothing" test red; "Vẫn tạo mới" removed -> c4 control red.

## 8. Must not happen

- S9 blocks or asks twice before sending a listing sent before; a never-sent listing gets a label;
  the label date uses a clock other than the Vietnam calendar.
- S7 loses the group post step, goes over 6 buttons, or shows "Sửa nhu cầu" for a client who has
  matches.
- C1 stores a pet for a negated phrase, overwrites a typed value of the form with the reader on
  edit, or makes a second reader (parse_client_extras is the one, called from the shared reader).
- C4 creates a client when a duplicate row is tapped, opens another broker's client (the row
  callback goes through require_owned_client), or lists a rented/cancelled client as duplicate.
- Rules in feat_*.py or JS (R24): the label, the name rule, pet and lease reading, the duplicate
  list live in db/; sentences take {Pn}/{pn}.

## 9. Questions for the owner (open points only; A recommended)

Tests waiting on an answer: S6 (Q1), C2 (Q2). Everything else above rests on the plan rows and the
review 4.1, 4.2 which were approved; contradiction check against memory notes done (section 10).

Q1 (S6, wording and hand copy) Màn khoá gói Pro của bot nói "là tính năng Pro 💎 (99k/tháng)" với
hai nút "Xem các gói" và "Menu"; kế hoạch muốn "Gửi tin cho khách cần gói Pro." và một nút
"Nâng cấp" cộng đường sao chép tay. Đợt thử mở Pro cho mọi môi giới (21/10) nên màn này chỉ hiện
khi đợt thử tắt. A: giữ câu và nút "Xem các gói" của mã, thêm nút "📋 Sao chép tay" dẫn tới bộ chọn
tay có sẵn của gói Free (client:manual) (đề xuất) · B: đổi câu theo kế hoạch, một nút "Nâng cấp"
và nút sao chép tay · C: giữ nguyên, không thêm đường sao chép.
Q2 (C2, câu nhu cầu có nút) Khi thêm khách từng bước, câu "Khách cần tìm gì?" chỉ nhận chữ. A:
thêm một hàng 5 nút số phòng (Studio, 1PN, 2PN, 3PN, 4PN+) và nút "Mở form trong app"
(tối đa 6 nút); bấm số phòng thì lưu số phòng rồi hỏi khu và ngân sách bằng chữ; khu vẫn gõ
(đề xuất, hợp luật ≤ 6 nút và việc dồn nhập nhiều sang mini app) · B: A cộng nút 4 khu hay dùng
nhất của môi giới · C: chỉ nút "Mở form trong app", không nút số phòng. Cùng lúc: câu "gõ giữ
nguyên" chỉ hiện khi có giá trị để giữ (review 4.2), không cần hỏi.

## 10. Cross-check with owner decisions (rule 3 of 25/10)

- DATALOSS/GROUPC decisions touch pets: none. CLIENTGENDER owns the gender field in the same
  reader; E-2 must merge after it (R25: keep its reader code byte for byte).
- READERFIX/SMALLFIX (23/10): "k" is not a negation, one price reader: untouched; the pet probes
  only add must-stay-empty cases (R17).
- Decision 20/10 "thiếu nhiều -> mini app" and 24/10 "bot ≤ 6 nút": C4 caps at 6 buttons with
  the mini app link; C2 option A keeps 6.
- Decision 21/10 trial mode (Pro for all): S6 only matters when the trial is off; stated in Q1.
- Test fixed during the check: the first draft of the S7 node control asserted the edit link
  path; the page encodes the id (%3A), so it now asserts the visible "Sửa nhu cầu" and "/edit".

## Owner answers (26/10 VN)

- Q1 (S6) = A: keep the current lock sentence and the "Xem các gói" button, add a "Sao chép tay" button that opens the existing Free manual picker.
- Q2 (C2) = A: one row of 5 bedroom-count buttons + "Mở form trong app" (≤6 buttons); area stays typed.

## Lanes for the answered tests (26/10 VN, round 0)

- S6 -> GROUPE-1 (send-to-client screens). Test: tests/acceptance/groupe/test_ge_s6_pro_lock.py.
  Product files: feat_sendclient.py (s2c_start lock branch, refusal keyboard) and
  feat_premium.py (premium_gate_kb) or db/send_rules.py if the keyboard is built there; the
  picker callback client:manual:<id>:0 already exists in feat_clients.py (no change needed).
  Extra file: bot.py only if the new button needs a new route (it does not with client:manual).
- C2 -> GROUPE-2 (client intake). Test: tests/acceptance/groupe/test_ge_c2_requirement_buttons.py.
  Product files: feat_clients.py (step "req" keyboard, new callback for the bedroom tap) and
  bot.py (route for that callback). Extra file: db/client_rules.py only if a shared
  bedroom-count writer is needed so tap and typed answer store the same fields.
