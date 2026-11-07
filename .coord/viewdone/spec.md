# VIEWDONE — buổi xem đã qua: nhãn đúng trên trang liên hệ của khách, thẻ khách, danh sách lịch xem và Hôm nay

Viết 07/11/2026 (vòng 0, trước khi có code). Nhánh `viewdone`, tách từ main `b2af1ea`.
Nguồn: thử máy thật run10 (07/11), báo cáo `.coord/clientbot/tgtrial-renter/run10-data/report.md` phần C, điểm lệch 1 và 2.
Quyết định chủ dự án (popup 07/11): sửa cả hai trong một lượt nhỏ.
Sửa lần 2 (07/11, sau soát chéo G12 của Sonnet và 3 popup của Khanh):
- (a) Đóng nhu cầu trước giờ xem: trang liên hệ ghi "Nhu cầu đã đóng" (Tự áp 6 được duyệt); môi giới huỷ trước đó thì vẫn
  "Lịch đã huỷ".
- (b) Khách trả lời S9 chỉ đổi nhãn và số "đã xem"; không tự chuyển trạng thái khách, không dừng nhắc môi giới (mục 1).
- (c) Danh sách lịch xem /viewings (bot và web) và Hôm nay phía môi giới dùng cùng nhãn mới, gộp vào lượt này; cả ba
  chỗ cùng gọi một hàm tính trạng thái.

Test chấp nhận: `tests/acceptance/viewdone/` (luật R21: không sửa, không đổi tên, không skip/xfail).

## 0. Lỗi thấy trên máy thật (đã xác minh bằng đọc code)

1. Trang "Ai giữ số của bạn" (`/v2/contacts/<yêu cầu>`): nhu cầu đã đóng, số đã gỡ, mà hàng môi giới vẫn ghi
   "Lịch còn hiệu lực" cạnh "Môi giới này không còn số của bạn".
   Cơ chế: `renter_schedule.contacts_page` chỉ có ba trạng thái, lấy thẳng từ `renter_contact_intents.status`
   (`booked` → active, `cancelled` → cancelled, còn lại → pending). Đóng nhu cầu sau giờ xem không đổi intent (vẫn
   `booked`), nên ra "active". Trang JS tự đoán "còn giữ số" bằng `state === 'active' && !ended`.
2. Buổi xem đã qua giờ, khách đã trả lời "Ưng" ở S9, mà `viewings.status` vẫn `scheduled`; thẻ khách ghi "Đã hẹn" và
   "Căn đã xem 0 / chưa đi xem".
   Cơ chế: S9 ghi câu trả lời vào `renter_debrief` (theo `viewing_id`, `listing_id`), không có gì nối câu trả lời đó
   về buổi xem hay thẻ khách. Thẻ web lấy nhãn từ `status_label(v.status)`; "Căn đã xem" là độ dài cột
   `clients.viewed_listings` (cột này chỉ được thêm khi gửi căn, `send_rules.record_sent_to_client`). Thẻ bot
   (`feat_clients._client_detail_text`) liệt kê mọi buổi `scheduled`/`pending` dưới "Lịch sắp tới", kể cả buổi đã qua.
   `/api/viewings`, bot `/viewings` và Hôm nay cũng chỉ đọc `viewings.status`.
3. Hai sự thật trong code dùng để phân biệt "ai huỷ" (đã đọc; các test có điều kiện đầu kiểm lại):
   - `write_core.close_viewing(broker_id, viewing_id, "cancelled", origin=...)` đặt `viewings.status='cancelled'` rồi gọi
     `_renter_viewing_changed(..., cancelled_by=origin)`; hàm này ghi `renter_contact_intents.status='cancelled'`,
     `cancelled_by=origin`, `slot_at=NULL`. Mặc định `origin="broker"`, nên môi giới huỷ là `cancelled_by='broker'`.
     Test môi giới huỷ gọi đúng `close_viewing(L, vid, "cancelled")` và kiểm trước `cancelled_by == 'broker'`.
   - Khách tự huỷ từ trang lịch (`POST /api/renter/schedule/{yc}/cancel`) cho `cancelled_by='renter'`. Đóng nhu cầu khi
     buổi xem còn ở phía trước (`renter_rules.close_request_for`) gọi `close_viewing(..., "cancelled", origin="renter")`
     cho mọi intent `booked` có `slot_at > now` rồi mới `renter.close_request`: `viewings.status='cancelled'` ngay lúc
     đóng, intent `cancelled_by='renter'`. Hết hạn với buổi còn phía trước đi qua `renter_ended.settle` →
     `_cancel_future_visits`, cũng `origin="renter"`. Đóng/hết hạn **sau** giờ xem không đụng intent (vẫn `booked`) và
     không đụng `viewings.status`.

## 1. Phạm vi

Trong lượt:
- Trang liên hệ của khách: API `GET /api/renter/contacts/{yêu cầu}` + trang `pages-contacts.js`.
- Thẻ khách của môi giới: API `GET /api/client/{khách}` + trang `/v2/clients/:id` (`pages-lists.js`) + thẻ khách trên
  bot (`feat_clients._client_detail_text`).
- Danh sách lịch xem: `GET /api/viewings` (`api_clients_deals._viewing_item`), trang `/v2/viewings`, bot `/viewings`
  (`feat_viewings._viewings_list`; `vw_card` nếu hiện nhãn).
- Hôm nay: `db.today.today_items` (bot `feat_menu.menu_text`/`today_lines`, `/api/today` "today_items") và danh sách
  "viewings" của `/api/today` (`webapp/api.py get_today`).
- Năm ngôn ngữ cho ba chữ mới ở trang liên hệ.

Ngoài lượt (không đổi, quyết định b):
- Cách chọn buổi vào từng nhóm của `viewings_overview` (upcoming / awaiting_feedback / past) và mọi nhắc phản hồi cho môi
  giới (`unfeedbacked_viewings`, `due_feedback_viewings`, nút "Nhập feedback"): buổi khách đã trả lời vẫn ở "chờ phản hồi"
  và vẫn được nhắc; chỉ nhãn đổi.
- Trạng thái quy trình của khách (`clients.status`), không tự chuyển sang "viewed".
- Luồng môi giới bấm "Đã xem"/"Khách thích"/phản hồi (`write_core.close_viewing*`) giữ nguyên.
- Tin bot gửi khách/môi giới; luật S5 giữ/gỡ số; luật đóng S9.

## 2. Luật

### 2.1 Một buổi xem "đã xem" (dùng chung mọi nơi)
- `viewings.status = 'done'` (môi giới bấm) → đã xem, như cũ.
- `viewings.status = 'scheduled'` và có ít nhất một dòng `renter_debrief` **của chính `v.id`** với `verdict` khác
  `not_viewed` → đã xem. Câu trả lời S9 chỉ ghi được sau giờ hẹn + 1 giờ, nên điều kiện thời gian tự đủ.
- Mọi căn "Không xem được" → **không** phải đã xem. Khách đổi câu trả lời → tính lại theo câu trả lời hiện có.
- Nối theo `viewing_id`, không theo môi giới/khách/thẻ: hai buổi của cùng một thẻ không mượn câu trả lời của nhau.

### 2.2 "Đã qua giờ hẹn"
Buổi `scheduled` chưa đã xem và `now >= scheduled_at + 3600` → **đã qua giờ hẹn**. Mốc 1 giờ là mốc S9 dùng để hỏi khách
(`_home_rows`: `slot_at+3600<=now`): buổi 09:00 lúc 09:59 vẫn "đã hẹn", lúc 10:00 đúng là "đã qua giờ hẹn".
Áp cho mọi buổi `scheduled`, kể cả buổi môi giới tự đặt không qua bot khách.

### 2.3 Trạng thái một buổi phía môi giới (thẻ khách, /viewings, Hôm nay)
| lưu trong DB | điều kiện | `state` | nhãn (`status_label(state)`) |
|---|---|---|---|
| done | — | done | Đã xem |
| cancelled | — | cancelled | Đã huỷ |
| pending | — | pending | Chờ xác nhận |
| scheduled | đã xem (2.1) | done | Đã xem |
| scheduled | đã qua giờ hẹn (2.2) | past | Đã qua giờ hẹn |
| scheduled | còn lại | scheduled | Đã hẹn |

`db.viewings.status_label` thêm khoá `past`; mọi nhãn trạng thái buổi xem phía môi giới đi qua hàm này (test cũ
`tests/test_viewing_parity.py::test_today_viewings_and_bot_share_the_status_label` thay hàm này và đòi bot lẫn web đổi theo).

### 2.4 Thẻ khách (web + bot)
- Mỗi `viewings[]` có `state`; `status` vẫn là cột lưu; `status_label` theo `state`.
- "Căn đã xem" = các căn đang có trong cột `viewed_listings` (như cũ) **hợp** các căn khách trả lời S9 với verdict khác
  `not_viewed` trong mọi buổi của thẻ; mỗi căn một lần. Căn chưa trả lời hoặc "Không xem được" không tính. Buổi môi giới
  bấm Đã xem không tự cộng `listing_ids` của buổi đó (như cũ).
- Bot: "Lịch sắp tới" chỉ còn buổi `state` là `scheduled` hoặc `pending`; dòng đếm "🏠 Đã gửi/xem: n tin" dùng đúng con số
  của web (hiện khi n > 0, một số duy nhất trên dòng).

### 2.5 Danh sách lịch xem và Hôm nay (quyết định c)
- `/api/viewings`: mỗi mục thêm `state` (2.3), `status_label = status_label(state)`.
- Bot `/viewings`: dòng của buổi có `state` là `pending`, `past` hoặc `done` ghi thêm ` — <status_label>`; dòng
  `scheduled` không ghi nhãn trạng thái (như cũ).
- Hôm nay (`today_items`): mục buổi xem thêm `state`; buổi `done` hoặc `cancelled` (lưu hay tính ra) rời Hôm nay; buổi
  `past` ở lại và `sub` có nhãn "Đã qua giờ hẹn". Bot hub vẽ đúng các mục đó; `/api/today` "today_items" = `today_items`.
  `/api/today` "viewings" (mọi buổi trong ngày) thêm `state` + `status_label` theo `state`.

### 2.6 Trang liên hệ của khách
Mỗi hàng (một môi giới) có `state`, xét theo thứ tự, gặp điều kiện đầu tiên thì dừng:
1. buổi xem của hàng đã xem (2.1) → `viewed` ("Đã xem"), kể cả khi nhu cầu đóng/hết hạn sau đó và kể cả khi intent bị huỷ
   sau khi khách đã trả lời;
2. nhu cầu đã đóng hoặc hết hạn, và hàng **không** phải "môi giới huỷ" (intent `cancelled` với `cancelled_by` khác
   `renter`) → `closed` ("Nhu cầu đã đóng"). Gồm: đóng trước giờ xem, khách tự huỷ rồi đóng, đóng hoặc hết hạn sau giờ xem
   mà chưa trả lời, mọi căn "Không xem được" rồi đóng. Môi giới huỷ rồi nhu cầu đóng/hết hạn → luật 3;
3. intent `cancelled` → `cancelled` ("Lịch đã huỷ"); huỷ thắng "đã qua giờ" (luật 4 chỉ xét intent `booked`);
4. intent `booked` và đã qua giờ hẹn (2.2) → `past` ("Đã qua giờ hẹn");
5. intent `booked` → `active` ("Lịch còn hiệu lực");
6. còn lại → `pending` (như cũ).

`held` (máy chủ tính, trang không tự đoán nữa) = `state` ∈ {active, past, viewed} **và** nhu cầu chưa đóng/hết hạn.
Trang dùng `item.held` cho `data-contact-held` và dòng "Môi giới này không còn số của bạn"; chữ trạng thái là
`texts['contacts_' + state]`; `data-contact-state` là `state`.

### 2.7 Không ghi gì khi đọc
Mọi trạng thái tính lúc đọc từ `viewings`, `renter_contact_intents`, `renter_requests`, `renter_debrief`. Không đổi
`viewings.status`, không migrate; dữ liệu run10 tự hiện đúng sau khi deploy.

## 3. Vị trí logic (R24)
Một hàm thuần trong `db/` (gợi ý `db/viewings.py`: `viewing_state(viewing, now, conn=None)` → `state`, và
`seen_listing_ids(client, now)` hoặc tương đương), đọc `renter_debrief` nếu bảng có. `contacts_page`, `get_client_api`,
`_client_detail_text`, `_viewing_item`, `_viewings_list`, `today_items`, `get_today` chỉ gọi hàm đó. JS không có luật mới.

## 4. Hợp đồng dữ liệu tests đọc
- `GET /api/renter/contacts/{yêu cầu}`: mỗi `items[]` thêm `"held": bool`; `"state"` ∈
  `active|pending|cancelled|viewed|past|closed`. Các trường cũ giữ nguyên.
- `GET /api/client/{khách}`: `viewings[].state` ∈ `scheduled|pending|done|cancelled|past`; `viewed_listings` theo 2.4
  (cùng dạng item cũ `{id,title,price_vnd,status}`).
- `GET /api/viewings?scope=all`: mỗi mục có `state`, `status_label`. `GET /api/today`: `viewings[]` có `state`,
  `status_label`; `today_items[]` mục `kind="viewing"` có `state`.
- Bot: `feat_clients._client_detail_text`, `feat_viewings._viewings_list(uid)` (văn bản), `feat_menu.menu_text(uid)`.
- JS `pages-lists.js`: màu nhãn theo `v.state` (past dùng màu trạng thái có sẵn, không màu mới); giữ nguyên đoạn
  `v.status_label || v.status_vi` (test cũ `tests/test_miniapp_u1b2.py` đọc nguồn).
- Chữ mới `renter_text` (thêm vào `SCHEDULE_KINDS`, đủ 5 ngôn ngữ, không có chỗ trống `{...}`):
  - `contacts_viewed`: en "Viewed" · vi "Đã xem"
  - `contacts_past`: en "Viewing time has passed" · vi "Đã qua giờ hẹn"
  - `contacts_closed`: en "Request closed" · vi "Nhu cầu đã đóng"
  - ru/zh/ko dịch từ bản en; mỗi ngôn ngữ năm chữ active/cancelled/viewed/past/closed phải khác nhau.
- Nhãn môi giới "Đã qua giờ hẹn" chỉ tiếng Việt.

## 5. Tệp được sửa
Phía khách: `renter_schedule.py` (`contacts_page`), `renter_text.py` (3 khoá × 5 ngôn ngữ + `SCHEDULE_KINDS`),
`webapp/static/v2/pages-contacts.js` (dùng `held`; CSS lớp mới nếu cần, chỉ token).
Phía môi giới:
- `db/viewings.py` (hàm chung + `status_label` có `past`), `db/today.py` (`today_items`);
- `webapp/api_clients_deals.py` (`get_client_api`, `_viewing_item`), `webapp/api.py` (`get_today`, mục "viewings");
- `webapp/static/v2/pages-lists.js` (`vwStatusPill` theo `state`, dùng cho thẻ khách và trang /viewings); trang Hôm nay
  trong `webapp/static/v2/` chỉ nếu nó tô màu theo `status` (đọc trước khi sửa);
- `feat_clients.py` (`_client_detail_text`), `feat_viewings.py` (`_viewings_list`, `vw_card`), `feat_menu.py` chỉ khi cần.
Không sửa: `renter_debrief.py`, `db/renter_ended.py`, `write_core.py`, `renter_rules.py`, `db/clients.py`.

## 6. Test cũ được phép đổi
Không có test cũ nào phải đổi theo đo hiện tại: các test contactlog đọc `state` đều chạy trước giờ xem;
`tests/test_viewing_parity.py` chỉ dùng buổi `pending`/đã huỷ/đã xong và test thay `status_label` vẫn đúng nếu mọi nhãn đi
qua hàm đó. `scripts/e2e/scenarios/v.py` dòng 569 đọc nhãn "Đã hẹn" trong `/api/viewings` — đọc xem buổi đó đã qua giờ + 1
giờ chưa; nếu có, báo điều phối. Nếu R26 làm đỏ test cũ nào, dừng và báo, không tự đổi. Docstring
`tests/acceptance/contactlog/test_contactlog_ui.py` dòng 6 chỉ sửa khi điều phối đồng ý.

## 7. Tự áp
1. Buổi đã qua giờ mà khách chưa trả lời: "Đã qua giờ hẹn" (`past`), không tự cho là đã xem; môi giới vẫn giữ số khi nhu
   cầu còn mở (S5).
2. Mọi căn "Không xem được": cũng `past`, không có nhãn riêng.
3. Mốc "đã qua" là giờ hẹn + 1 giờ (mốc S9).
4. Tính lúc đọc, không lưu trạng thái mới, không migrate.
5. Luồng môi giới bấm "Đã xem" giữ nguyên và vẫn chạy trên buổi khách đã trả lời (cột lưu vẫn `scheduled`).
6. (Duyệt 07/11, quyết định a) Đóng nhu cầu trước giờ xem → "Nhu cầu đã đóng"; môi giới huỷ trước → vẫn "Lịch đã huỷ";
   khách tự huỷ rồi đóng → "Nhu cầu đã đóng" (cùng `cancelled_by='renter'`, không phân biệt được mà không thêm cột).
7. Căn đã xem = căn có câu trả lời khác "Không xem được"; căn chưa trả lời không tính.
8. "Đã qua giờ hẹn" áp cho mọi buổi `scheduled`, kể cả buổi môi giới tự đặt (có test).
9. Hôm nay: buổi khách đã trả lời rời Hôm nay như buổi môi giới đã bấm Đã xem; buổi đã qua giờ chưa trả lời ở lại với nhãn.

## 8. Câu hỏi còn mở
- Đã chốt 07/11: (a) (b) (c) như trên.
- Tên rỗng "Khách — đã đóng nhu cầu." (điểm lệch 3 run10) ngoài lượt này.

## 9. Kiểm khi nộp
- `test_viewdone_contacts.py`, `test_viewdone_card.py`, `test_viewdone_lists.py` xanh hết, chạy từng tệp, mỗi lệnh một
  `BOT_DB_PATH` mới trong `_e2e_run`.
- R26: `tests/acceptance/contactlog/`, `s5s12/`, `s9one/`, `s9/`, `tests/test_viewing_parity.py`,
  `tests/test_miniapp_u1b2.py`, `tests/test_send_parity.py`, test Hôm nay/menu và mọi test nhắc tệp đã sửa.
- Tìm `#[0-9a-fA-F]{3,6}` trong tệp giao diện đã sửa: không có ngoài `tokens.css`.
