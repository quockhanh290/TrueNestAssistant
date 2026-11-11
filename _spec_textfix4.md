# TEXTFIX4 — đặc tả câu chữ en phía khách thuê (vòng 0, Opus, 11/11/2026)

Nguồn: `_backtranslate.md` (soát dịch ngược 11/11, main eb8c9ee). Mốc so sánh: main **12ecd0a**.
Test chấp nhận: `tests/acceptance/textfix4/test_textfix4.py` (R21: không sửa/skip).

## 1. Khanh quyết (popup 11/11)
- Được SỬA ĐÈ bản en, CHỈ các khoá trong bảng mục 4 — ngoại lệ luật "renter_text.py chỉ thêm dòng".
  Mọi dòng khác (vi/ru/zh/ko, mọi khoá ngoài bảng, câu chữ phía môi giới như `BROKER_VIEWING_TEXT`,
  `broker_cap`, `admin_*`) giữ nguyên từng byte so với 12ecd0a.
- Từ en thống nhất: **agent** (không broker), **offers** (không proposals), **homes**;
  "TrueNest stock" → **"More homes on TrueNest"**.
- Số ít: họ "{n} + danh từ số nhiều" viết lại dạng nhãn ("Homes: {n}", "Edits left: {left}"…), hoặc dạng nút
  "Book viewings ({n})". Không thêm khoá `_one`.

## 2. Cách làm (cho người code)
- Chỉ sửa giá trị en tại chỗ khai báo hiện có của từng khoá (khối `_*_TRANSLATIONS["en"]`, `_EN`, `_EDIT_EN`,
  `_DEBRIEF_EN`, `TEXT["en"]`/`_R_TEXT`/`_EXTRA` của share_text, `_TEXTS[k]["en"]`). Tìm theo **tên khoá**, không theo số
  dòng (RUIFIX12 đang thêm dòng vào renter_text.py ở nhánh khác).
- Một khoá có thể bị gán lại ở khối sau (`.update`): sửa ở chỗ gán CUỐI cùng có hiệu lực; test đọc bảng cuối
  `renter_text._TEXT["en"]`.
- Giữ nguyên mọi chỗ trống `{x}` (tên và số lượng). Tên chỗ trống như `{broker}`, `{brokers}` là mã, không đổi.
- share_text: `TEXT["ko"] = {**TEXT["en"], …}` và `_EXTRA.setdefault` cho ko/zh/ru có kế thừa en. Đã đo:
  6 khoá share trong bảng KHÔNG khoá nào ko/zh/ru/vi trùng giá trị en ⇒ đổi en không kéo ngôn ngữ khác. Nếu sửa
  làm một ngôn ngữ khác đổi theo, test canh sẽ đỏ: phải giữ ngôn ngữ đó ở giá trị cũ.
- Câu en trong bảng là bản đề xuất; test kiểm Ý (G10): từ khoá bắt buộc, cụm cũ phải mất, chỗ trống giữ nguyên,
  n=1 không ra "1 homes", không còn broker/proposal/stock. Viết khác chữ được nếu qua đủ các ý đó.
- Không sửa JS/py ngoài 4 tệp câu chữ. Không đổi vi/ru/zh/ko (kể cả lỗi vi ở `debrief_note_or_request_ask`,
  ghi ở mục 5 _backtranslate.md — để lượt khác).

## 3. Mục trong _backtranslate.md KHÔNG làm, và vì sao
- `prep_evening_item` ("agent {broker}"): bảng soát đề xuất đổi sang "broker"; trái luật từ Khanh chọn "agent" ⇒ giữ
  nguyên (đã đúng). `prep_questions_head` ("landlord or agent") cũng đã đúng.
- `offer_*` "proposals vs offers": soát đề xuất chọn "proposals"; Khanh chọn "offers" ⇒ đổi theo hướng offers (bảng).
- Share `selected` ("{n} homes selected for you") và `compare_n` ("Compare {n} homes"): chỉ hiện ở nhánh danh sách
  nhiều căn (share.py:1105–1118, một căn đi nhánh chi tiết riêng) ⇒ n ≥ 2, không lỗi số ít; giữ.
- `schedule_broker_many` "{n} agents", `schedule_home_many`, `prep_evening_many`: đã có biến thể `_one` chọn ở
  JS/py (pages-schedule.js:29, renter_prep.py:115). `schedule_broker_one/many` chỉ đổi từ broker → agent.
- `market_line*` "({n} listings…)": số mẫu thị trường có ngưỡng tối thiểu, không ra 1; giữ (chưa kiểm ngưỡng ở lượt này
  — thiếu bằng chứng, không phải đã xác minh).
- `contacts_reopened` "reopened {n} time(s)": đã trung tính số ít/nhiều, giữ.
- `pick_title` ("The renter wants to view {n} of your homes"): câu phía môi giới (renter_schedule.py:476 gọi với "vi") ⇒
  ngoài phạm vi.
- `hub_row_kho_sub` "More homes matching your request" nay đứng dưới tiêu đề "More homes on TrueNest" (lặp "More homes"):
  không có trong bảng soát, không vi phạm luật từ ⇒ không đổi lượt này; ghi để Khanh xem khi chụp màn trang chính.

## 4. BẢNG CUỐI (89 khoá: renter_text 81, share_text 6, offtopic_text 1, ai_budget_text 1)
Nhóm: 3 lệch NẶNG · 16 khoá họ số ít + 2 khoá số ít đo thêm (kho_sort, offer_deposit_months) · 3 khoá giờ rảnh ·
lệch VỪA/NHẸ · mọi khoá en phía khách còn broker / proposal / stock (quét bằng máy trên bảng cuối của 4 tệp: 54 khoá
renter_text + 5 share_text + 1 offtopic, bỏ phần trong `{…}`).

| # | Khoá | Tệp | en hiện (main 12ecd0a) | en mới | Lý do |
|---|---|---|---|---|---|
| 1 | `contacts_empty_body` | renter_text.py | A broker sees it only after confirming a viewing time with you. | An agent sees your contact only after confirming a viewing time with you. Once that happens, their name and the time will show here. | NẶNG: thiếu câu 2, "it" không có danh từ |
| 2 | `hub_today_keep_sub` | renter_text.py | Choose what to keep after your request | Choose which homes to keep after your request closes | NẶNG: câu cụt, thiếu "closes" |
| 3 | `debrief_hint_autoclose` | renter_text.py | Closes by itself in 2 minutes. Your note is not sent to the broker. | Closes automatically after 2 minutes if you don't tap anything. Your note is not sent to the agent. | NẶNG: thiếu điều kiện "nếu không chạm" |
| 4 | `contacts_homes_n` | renter_text.py | {n} homes | Homes: {n} | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn |
| 5 | `hub_today_viewing_sub` | renter_text.py | {n} homes · {time} | Homes: {n} · {time} | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn |
| 6 | `booked_waiting_line` | renter_text.py | {homes} homes · {n} free hours sent | Homes: {homes} · Time slots sent: {n} | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn; free hours → time slots |
| 7 | `schedule_send_count` | renter_text.py | Send {n} free hours | Send time slots ({n}) | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn; free hours → time slots |
| 8 | `offer_filter_apply` | renter_text.py | View {n} homes | Show results ({n}) | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn |
| 9 | `offer_skipped_count` | renter_text.py | Skipped {n} homes | Skipped: {n} | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn |
| 10 | `btn_schedule_n` | renter_text.py | Book viewings for {n} homes | Book viewings ({n}) | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn |
| 11 | `offer_block_meta` | renter_text.py | {n} homes · from {price} | Homes: {n} · from {price} | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn |
| 12 | `schedule_summary` | renter_text.py | {n} homes from {x} brokers | Homes: {n} · Agents: {x} | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn; broker → agent |
| 13 | `pick_available_count` | renter_text.py | {n} times available | Open time slots: {n} | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn |
| 14 | `debrief_done_count` | renter_text.py | Answered all {n} homes. | All homes answered: {n}. | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn |
| 15 | `notice_proposals` | renter_text.py | You have {n} new home proposals. | New home offers for you: {n}. | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn; proposals → offers |
| 16 | `edit_edits_left` | renter_text.py | {left} edits left ({used} used) | Edits left: {left} ({used} used) | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn |
| 17 | `edit_days_left` | renter_text.py | {days} days left | Days left: {days} | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn |
| 18 | `my_request` | renter_text.py | Your open request: budget {budget}, bedrooms {bedrooms}, area {area}. {days} days left. | Your open request: budget {budget}, bedrooms {bedrooms}, area {area}. Days left: {days}. | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn |
| 19 | `profile_viewings_sub` | renter_text.py | {viewings} viewings, {answers} answers | Viewings: {viewings} · Answers: {answers} | Số ít (họ 16 khoá): n=1 ra "1 homes"… → dạng nhãn |
| 20 | `kho_sort` | renter_text.py | {n} homes · lowest price first, best price per home | Homes: {n} · lowest price first, best price per home | Số ít, ngoài 16 khoá: pages-kho.js:106 đổ items.length, có thể =1 |
| 21 | `offer_deposit_months` | renter_text.py | {n} months | {n} mo | Số ít, ngoài 16 khoá: renter_offers.py:370, cọc 1 tháng rất thường gặp ("1 months") |
| 22 | `booked_empty_body` | renter_text.py | Choose free hours so a broker can fix a time. | Pick the times you're free so an agent can confirm one. | "free hours"/"fix a time" → chọn giờ, môi giới xác nhận; broker → agent |
| 23 | `booked_go_schedule` | renter_text.py | Choose free hours | Choose time slots | "free hours" → "time slots" |
| 24 | `booked_subtitle_waiting` | renter_text.py | No time is fixed yet. Brokers pick one of your free hours. | No time is confirmed yet. Agents pick one of your time slots. | "fixed"/"free hours" → confirmed/time slots; broker → agent |
| 25 | `contacts_phone_note` | renter_text.py | Contact {phone} · revealed when a broker confirms a time | Phone {phone} · shared when an agent confirms a time | VỪA: vi nói số điện thoại; "revealed" lạnh |
| 26 | `debrief_verdict_may_close` | renter_text.py | Could close | Might take it | VỪA: "Could close" mơ hồ |
| 27 | `offer_cheaper` | renter_text.py | Another broker has a price {gap} lower; you can negotiate. | Another agent lists it {gap} cheaper; you can negotiate. | NHẸ: tự nhiên hơn; broker → agent |
| 28 | `offer_cheaper_short` | renter_text.py | Negotiate by {gap} | Negotiate {gap} off | NHẸ: "Negotiate by" mơ hồ |
| 29 | `offer_row_negotiate` | renter_text.py | Negotiation | Room to negotiate | NHẸ: nhãn hàng bảng so sánh, giá trị là offer_cheaper_short (pages-offers.js:145) |
| 30 | `edit_property_commercial` | renter_text.py | Commercial | Commercial space | NHẸ: tính từ đứng một mình |
| 31 | `debrief_tag_damp` | renter_text.py | Damp/smell | Damp or musty smell | NHẸ |
| 32 | `offer_intent_saved` | renter_text.py | Your choice was recorded. The next step is to confirm a phone number to open contact; brokers have not been notified. | Your choice was recorded. The next step is to confirm your phone number to share your contact; no agent has been notified yet. | NHẸ: "open contact" gượng; broker → agent |
| 33 | `schedule_telegram_account` | renter_text.py | The Telegram account contact {name} will be used. | We'll use {name} from your Telegram account. | NHẸ: bị động dài |
| 34 | `notice_slots_gone` | renter_text.py | Your available times are now too close; please choose new times. | Your selected times are now too soon to book; please pick new ones. | NHẸ: "too close" thiếu nghĩa thời gian |
| 35 | `profile_pets` | renter_text.py | Pets | Has pets | NHẸ: chip chỉ hiện khi need.pets (pages-profile.js:43) |
| 36 | `contacts_session_body` | renter_text.py | Close and reopen from the bot. | Close this page and reopen it from the bot to see the list. | NHẸ: thiếu tân ngữ, thiếu mục đích |
| 37 | `greeting` | renter_text.py | Hello! TrueNest's renter service is free. Contact details go only to the broker you choose. | Hello! TrueNest's renter service is free. Contact details go only to the agent you choose. | Luật từ: broker → agent |
| 38 | `edit_locked_chosen` | renter_text.py | This request is locked after choosing a broker. | This request is locked after choosing an agent. | Luật từ: broker → agent |
| 39 | `offer_view_brokers` | renter_text.py | By broker | By agent | Luật từ: broker → agent |
| 40 | `offer_pill_brokers` | renter_text.py | Brokers | Agents | Luật từ: broker → agent |
| 41 | `offer_section_hint` | renter_text.py | Select any brokers you would like to contact. | Select any agents you would like to contact. | Luật từ: broker → agent |
| 42 | `offer_row_broker` | renter_text.py | Broker | Agent | Luật từ: broker → agent |
| 43 | `offer_confirm_body` | renter_text.py | You selected these brokers: | You selected these agents: | Luật từ: broker → agent |
| 44 | `offer_broker_fallback` | renter_text.py | TrueNest broker | TrueNest agent | Luật từ: broker → agent |
| 45 | `offer_broker_unavailable` | renter_text.py | This broker no longer has an available home. Your selection was kept. | This agent no longer has an available home. Your selection was kept. | Luật từ: broker → agent |
| 46 | `schedule_broker_one` | renter_text.py | {n} broker | {n} agent | Luật từ: broker → agent |
| 47 | `schedule_broker_many` | renter_text.py | {n} brokers | {n} agents | Luật từ: broker → agent |
| 48 | `schedule_subtitle` | renter_text.py | Choose every time that works. Brokers will confirm one. | Choose every time that works. Agents will confirm one. | Luật từ: broker → agent |
| 49 | `schedule_contact_note` | renter_text.py | Brokers only receive this contact after a viewing is confirmed. | Agents only receive this contact after a viewing is confirmed. | Luật từ: broker → agent |
| 50 | `contacts_count` | renter_text.py | brokers received your contact | agents received your contact | Luật từ: broker → agent |
| 51 | `contacts_hint` | renter_text.py | A broker keeps your number only while a confirmed viewing stands. Cancelling takes it back. This list is read-only. | An agent keeps your number only while a confirmed viewing stands. Cancelling takes it back. This list is read-only. | Luật từ: broker → agent |
| 52 | `schedule_share_note` | renter_text.py | When a broker confirms a time, your contact {contact} is revealed only to that person: {names}. Until then they cannot see it. | When an agent confirms a time, your contact {contact} is shared only with that person: {names}. Until then they cannot see it. | Luật từ: broker → agent |
| 53 | `contacts_removed` | renter_text.py | This broker no longer has your number | This agent no longer has your number | Luật từ: broker → agent |
| 54 | `contacts_ended` | renter_text.py | This request has ended: no broker keeps your number. The list stays as a record. | This request has ended: no agent keeps your number. The list stays as a record. | Luật từ: broker → agent |
| 55 | `notice_declined` | renter_text.py | A broker declined the viewing request. | An agent declined the viewing request. | Luật từ: broker → agent |
| 56 | `notice_broker_silent` | renter_text.py | A broker has not answered your viewing request. | An agent has not answered your viewing request. | Luật từ: broker → agent |
| 57 | `schedule_error_no_broker` | renter_text.py | No selected broker is available. | No selected agent is available. | Luật từ: broker → agent |
| 58 | `schedule_rebook_limit` | renter_text.py | This broker cannot be asked again. | This agent cannot be asked again. | Luật từ: broker → agent |
| 59 | `offer_viewing_pending` | renter_text.py | Awaiting broker | Awaiting agent | Luật từ: broker → agent |
| 60 | `offer_viewing_declined` | renter_text.py | Declined by broker | Declined by agent | Luật từ: broker → agent |
| 61 | `request_more_done` | renter_text.py | Five more broker slots are open. | Five more agents can now send you offers. | Luật từ: broker → agent |
| 62 | `notice_round_full` | renter_text.py | This round has received enough broker replies. You can request more. | This round has received enough agent replies. You can request more. | Luật từ: broker → agent |
| 63 | `debrief_tag_broker_helpful` | renter_text.py | Helpful broker | Helpful agent | Luật từ: broker → agent |
| 64 | `debrief_reason_broker_moved` | renter_text.py | Broker cancelled/rescheduled | Agent cancelled/rescheduled | Luật từ: broker → agent |
| 65 | `privacy_never` | renter_text.py | Brokers never see | Agents never see | Luật từ: broker → agent |
| 66 | `profile_delete_note` | renter_text.py | Deleting closes open requests and removes your renter-side data. Broker records are anonymised. | Deleting closes open requests and removes your renter-side data. Agent records are anonymised. | Luật từ: broker → agent |
| 67 | `contacts_head_sub` | renter_text.py | A record of brokers who received your number | A record of agents who received your number | Luật từ: broker → agent |
| 68 | `cannot_answer` | renter_text.py | I cannot answer this question yet. I can take your rental request, show proposals and book viewings with agents. Send /my to see your open request. | I cannot answer this question yet. I can take your rental request, show offers and book viewings with agents. Send /my to see your open request. | Luật từ: proposals → offers; brokers → agents |
| 69 | `offer_title` | renter_text.py | Compare proposals | Compare offers | Luật từ: proposals → offers |
| 70 | `btn_offers` | renter_text.py | Compare proposals | Compare offers | Luật từ: proposals → offers |
| 71 | `offer_loading` | renter_text.py | Loading proposals… | Loading offers… | Luật từ: proposals → offers |
| 72 | `offer_empty` | renter_text.py | No proposals yet. Open this screen again later. | No offers yet. Open this screen again later. | Luật từ: proposals → offers |
| 73 | `notice_no_offer` | renter_text.py | No new home proposal is available yet. | No new home offer is available yet. | Luật từ: proposals → offers |
| 74 | `deal_check_empty_body` | renter_text.py | This home is no longer in your request. Open your proposals to see the current homes. | This home is no longer in your request. Open your offers to see the current homes. | Luật từ: proposals → offers |
| 75 | `hub_row_kho` | renter_text.py | TrueNest stock | More homes on TrueNest | Luật từ: TrueNest stock → More homes on TrueNest |
| 76 | `hub_today_kho_sub` | renter_text.py | Browse the TrueNest stock | Browse more homes on TrueNest | Luật từ: TrueNest stock → More homes on TrueNest |
| 77 | `kho_page_title` | renter_text.py | TrueNest stock | More homes on TrueNest | Luật từ: TrueNest stock → More homes on TrueNest |
| 78 | `kho_loading` | renter_text.py | Looking through the TrueNest stock… | Looking through more homes on TrueNest… | Luật từ: TrueNest stock → More homes on TrueNest |
| 79 | `kho_empty_body` | renter_text.py | The stock has no home that fits your budget, area and bedrooms. Raising the budget or adding an area usually helps. | No home on TrueNest fits your budget, area and bedrooms yet. Raising the budget or adding an area usually helps. | Luật từ: TrueNest stock → More homes on TrueNest |
| 80 | `kho_error_title` | renter_text.py | Couldn’t load the stock | Couldn’t load more homes | Luật từ: TrueNest stock → More homes on TrueNest |
| 81 | `notice_no_offer_stock` | renter_text.py | No agent has sent a proposal yet. The TrueNest stock already has homes that match your request. | No agent has sent you an offer yet. More homes on TrueNest already match your request. | Luật từ: TrueNest stock → More homes on TrueNest; proposal → offer |
| 82 | `move_in` | webapp/share_text.py | Available from | Move-in | VỪA: giá trị đã là "Available from {date}"/"Available now" (share.py:573) → nhãn trùng nghĩa |
| 83 | `r_band_hint` | webapp/share_text.py | The broker will confirm the exact time within the part of day you choose. | The agent will confirm the exact time within the part of day you choose. | Luật từ: broker → agent |
| 84 | `r_sent_body` | webapp/share_text.py | The broker will contact you to confirm the exact time. Nothing is booked until then. | The agent will contact you to confirm the exact time. Nothing is booked until then. | Luật từ: broker → agent |
| 85 | `r_state_exp_body` | webapp/share_text.py | Ask the broker who sent it for a new link. | Ask the agent who sent it for a new link. | Luật từ: broker → agent |
| 86 | `r_state_nf_body` | webapp/share_text.py | The link may have expired or be mistyped. Ask the broker who sent it for a new link. | The link may have expired or be mistyped. Ask the agent who sent it for a new link. | Luật từ: broker → agent |
| 87 | `r_state_empty_body` | webapp/share_text.py | The broker updated the list. Contact the broker directly for new suggestions. | The agent updated the list. Contact the agent directly for new suggestions. | Luật từ: broker → agent |
| 88 | `others_data` | offtopic_text.py | I can't share other people's contact details. Your broker's contact will appear once your viewing is confirmed. | I can't share other people's contact details. Your agent's contact will appear once your viewing is confirmed. | Luật từ: broker → agent |
| 89 | `renter_cap` | ai_budget_text.py | Today's smart reading limit is used up. Until 0:00 (Vietnam time) I use the standard reader. | Today's smart reading limit is used up. Until midnight (Vietnam time) I use the standard reader. | NHẸ: "0:00" → midnight |

## 5. Test chấp nhận (tests/acceptance/textfix4/test_textfix4.py)
1. `test_en_rewritten[tệp:khoá]` ×89: en khác bản 12ecd0a, chỗ trống giữ nguyên, có đủ từ khoá ý, mất cụm cũ, không
   broker/proposal/stock. `test_count_of_one_reads_singular` ×88 + `test_renter_get_renders_singular_for_counted_family`
   (qua `renter_text.get`, `notice_proposals_text`, `offer_block_meta` thật): mọi chỗ trống = 1 không ra "1 homes".
2. Canh `test_no_other_key_or_language_changed` ×4 tệp: đọc 12ecd0a bằng `git show`, so mọi (ngôn ngữ, khoá) kể cả
   `BROKER_VIEWING_TEXT`, `broker_cap`, `admin_*`; chỉ en của khoá trong bảng được khác; khoá bị xoá = đỏ; khoá mới
   (ví dụ của RUIFIX12) không tính.
3. `test_renter_side_english_has_no_broker_proposal_stock`: quét toàn bộ en phía khách (>700 chuỗi) ngoài chỗ trống.
Tự kiểm: bảng khớp chính các luật ý của nó; máy quét bắt "broker"/"proposals"/"stock" và bỏ qua `{broker}`.
Lệnh: `python -m pytest -q -p no:cacheprovider tests/acceptance/textfix4` (TEMP/TMP/BOT_DB_PATH dưới thư mục tạm).

## Bổ sung (Khanh popup 11/11)
- `hub_row_kho_sub` (renter_text, en): "More homes matching your request" → "Matching your request" — bỏ lặp "More homes" dưới tiêu đề "More homes on TrueNest". Các ngôn ngữ khác giữ nguyên.
