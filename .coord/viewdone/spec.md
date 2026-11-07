# VIEWDONE — buổi xem đã qua: nhãn đúng trên trang liên hệ của khách và thẻ khách của môi giới

Viết 07/11/2026 (vòng 0, trước khi có code). Nhánh `viewdone`, tách từ main `b2af1ea`.
Nguồn: thử máy thật run10 (07/11), báo cáo `.coord/clientbot/tgtrial-renter/run10-data/report.md` phần C, điểm lệch 1 và 2.
Quyết định chủ dự án (popup 07/11): sửa cả hai trong một lượt nhỏ.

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

## 1. Phạm vi

Trong lượt:
- Trang liên hệ của khách: API `GET /api/renter/contacts/{yêu cầu}` + trang `pages-contacts.js`.
- Thẻ khách của môi giới: API `GET /api/client/{khách}` + trang `/v2/clients/:id` (`pages-lists.js`) + thẻ khách trên
  bot (`feat_clients._client_detail_text`). Bot và web dùng chung một hàm.
- Năm ngôn ngữ cho ba chữ mới ở trang liên hệ.

Ngoài lượt (không đổi):
- Danh sách lịch xem `/api/viewings`, màn `/viewings` của bot, "Hôm nay", nhắc phản hồi cho môi giới
  (`viewings_overview`, `unfeedbacked_viewings`, `due_feedback_viewings`). Hàm `status_label(status)` giữ nguyên.
- Trạng thái quy trình của khách (`clients.status`), không tự chuyển sang "viewed".
- Luồng môi giới bấm "Đã xem"/"Khách thích"/phản hồi (`write_core.close_viewing*`) giữ nguyên.
- Tin bot gửi khách/môi giới; luật S5 giữ/gỡ số; luật đóng S9.

## 2. Luật

### 2.1 Một buổi xem "khách đã xem" (dùng chung cho cả hai phía)
Buổi xem `v` có lưu `status = 'scheduled'` được coi là **đã xem** khi có ít nhất một dòng `renter_debrief` của
`v.id` với `verdict` khác `not_viewed`. Câu trả lời S9 chỉ ghi được sau giờ hẹn + 1 giờ, nên điều kiện thời gian tự đủ.
- Mọi căn "Không xem được" (`not_viewed`) → **không** phải đã xem.
- Khách đổi câu trả lời (ví dụ từ Ưng sang Không xem được) → tính lại theo câu trả lời hiện có.
- Buổi có lưu `status = 'done'` (môi giới đã bấm) → đã xem, như cũ.

### 2.2 "Đã qua giờ hẹn"
Buổi `scheduled` chưa được coi là đã xem và `now >= scheduled_at + 3600` → **đã qua giờ hẹn**. Mốc 1 giờ là mốc S9
dùng để hỏi khách (`_home_rows`: `slot_at+3600<=now`). Trước mốc đó (kể cả 09:59 cho buổi 09:00) vẫn là "đã hẹn".
Áp cho mọi buổi `scheduled` trên thẻ khách, kể cả buổi môi giới tự đặt (không có câu trả lời S9 thì không bao giờ "đã xem"
tự động, chỉ "đã qua giờ hẹn" cho tới khi môi giới bấm Đã xem).

### 2.3 Thẻ khách của môi giới (web + bot)
Mỗi buổi xem trên thẻ có `state`:
| lưu trong DB | điều kiện | `state` | nhãn |
|---|---|---|---|
| done | — | done | Đã xem |
| cancelled | — | cancelled | Đã huỷ |
| pending | — | pending | Chờ xác nhận |
| scheduled | đã xem (2.1) | done | Đã xem |
| scheduled | đã qua giờ hẹn (2.2) | past | Đã qua giờ hẹn |
| scheduled | còn lại | scheduled | Đã hẹn |

"Căn đã xem" của thẻ = các căn đang có trong `viewed_listings` (như cũ) **cộng** các căn khách trả lời S9 với verdict khác
`not_viewed` trong mọi buổi xem của thẻ đó; mỗi căn một lần. Căn chưa trả lời hoặc "Không xem được" không tính.
Bot: "Lịch sắp tới" chỉ còn buổi `state` là `scheduled` hoặc `pending`; dòng đếm căn gửi/xem dùng cùng con số đó
(đếm các căn của hàm chung, không đọc thẳng cột).

### 2.4 Trang liên hệ của khách
Mỗi hàng (một môi giới) có `state`, xét theo thứ tự, gặp điều kiện đầu tiên thì dừng:
1. buổi xem của hàng đã xem (2.1) → `viewed` ("Đã xem"), kể cả khi nhu cầu đã đóng/hết hạn sau đó;
2. nhu cầu đã đóng hoặc hết hạn, và hàng không phải "môi giới huỷ" (intent `cancelled` với `cancelled_by` khác `renter`)
   → `closed` ("Nhu cầu đã đóng"). Gồm: đóng trước giờ xem (luồng đóng tự huỷ lịch với `cancelled_by='renter'`), đóng sau
   giờ xem mà chưa trả lời, mọi căn "Không xem được" rồi đóng;
3. intent `cancelled` → `cancelled` ("Lịch đã huỷ");
4. intent `booked` và đã qua giờ hẹn (2.2) → `past` ("Đã qua giờ hẹn");
5. intent `booked` → `active` ("Lịch còn hiệu lực");
6. còn lại → `pending` (như cũ).

`held` (máy chủ tính, trang không tự đoán nữa) = `state` ∈ {active, past, viewed} **và** nhu cầu chưa đóng/hết hạn.
Trang dùng `item.held` cho `data-contact-held` và dòng "Môi giới này không còn số của bạn"; chữ trạng thái là
`texts['contacts_' + state]`.

### 2.5 Không ghi gì khi đọc
Mọi trạng thái trên tính lúc đọc từ `viewings`, `renter_contact_intents`, `renter_requests`, `renter_debrief`. Không đổi
`viewings.status`, không migrate dữ liệu cũ; dữ liệu run10 tự hiện đúng sau khi deploy.

## 3. Vị trí logic (R24)
Một hàm thuần trong `db/` (gợi ý `db/viewings.py`: `viewing_state(viewing, now, conn=None)` → `state`, và
`seen_listing_ids(client, now)` hoặc tương đương), đọc `renter_debrief` nếu bảng có. `contacts_page`,
`get_client_api` và `_client_detail_text` chỉ gọi hàm đó. Trang JS không có luật mới.

## 4. Hợp đồng dữ liệu tests đọc
- `GET /api/renter/contacts/{yêu cầu}`: mỗi `items[]` thêm `"held": bool`; `"state"` ∈
  `active|pending|cancelled|viewed|past|closed`. Các trường cũ giữ nguyên.
- `GET /api/client/{khách}` (môi giới): mỗi `viewings[]` thêm `"state"` ∈ `scheduled|pending|done|cancelled|past`;
  `"status"` vẫn là cột lưu; `"status_label"` là nhãn của `state`. `"viewed_listings"` theo 2.3 (cùng dạng item cũ
  `{id,title,price_vnd,status}`).
- JS `pages-lists.js`: màu nhãn theo `v.state` (past dùng cùng màu trung tính với scheduled hoặc màu trạng thái có sẵn,
  không màu mới); giữ nguyên đoạn `v.status_label || v.status_vi` (test cũ `tests/test_miniapp_u1b2.py` đọc nguồn).
- Chữ mới `renter_text` (thêm vào `SCHEDULE_KINDS`, đủ 5 ngôn ngữ, không có chỗ trống `{...}`):
  - `contacts_viewed`: en "Viewed" · vi "Đã xem"
  - `contacts_past`: en "Viewing time has passed" · vi "Đã qua giờ hẹn"
  - `contacts_closed`: en "Request closed" · vi "Nhu cầu đã đóng"
  - ru/zh/ko dịch từ bản en; mỗi ngôn ngữ năm chữ active/cancelled/viewed/past/closed phải khác nhau.
- Nhãn web/bot mới "Đã qua giờ hẹn" chỉ có tiếng Việt (thẻ khách môi giới chỉ tiếng Việt).

## 5. Tệp được sửa
Phía khách:
- `renter_schedule.py` (`contacts_page`), `renter_text.py` (3 khoá × 5 ngôn ngữ + `SCHEDULE_KINDS`),
  `webapp/static/v2/pages-contacts.js` (dùng `held`, CSS lớp `contact-row--viewed|past|closed` nếu cần trong `me.css`
  hoặc tệp CSS của trang, chỉ token).
Phía môi giới:
- `db/viewings.py` (hàm chung), `webapp/api_clients_deals.py` (`get_client_api`),
  `webapp/static/v2/pages-lists.js` (`vwStatusPill` theo `state`), `feat_clients.py` (`_client_detail_text`).
Không sửa: `renter_debrief.py`, `db/renter_ended.py`, `write_core.py`, `renter_rules.py`, `db/clients.py`.

## 6. Test cũ được phép đổi
Không có test cũ nào phải đổi theo đo hiện tại: các test contactlog đọc `state` đều chạy trước giờ xem; test
`tests/test_viewing_parity.py` đọc `/api/viewings` (ngoài phạm vi). Nếu R26 làm đỏ một test cũ, dừng và báo điều phối,
không tự đổi. Chỉ được sửa docstring hợp đồng ở `tests/acceptance/contactlog/test_contactlog_ui.py` dòng 6
(`data-contact-state=active|pending|cancelled`) nếu điều phối đồng ý.

## 7. Tự áp (quyết theo code hiện có, chủ dự án chưa duyệt từng ý)
1. Buổi đã qua giờ mà khách chưa trả lời: nhãn "Đã qua giờ hẹn" (`past`), không tự cho là đã xem; môi giới vẫn giữ số
   khi nhu cầu còn mở (S5: buổi đã qua giữ liên hệ tới khi đóng/hết hạn).
2. Mọi căn "Không xem được": cũng là `past` ("Đã qua giờ hẹn"), không có nhãn riêng "Không xem được" ở hàng/thẻ.
3. Mốc "đã qua" là giờ hẹn + 1 giờ (mốc S9 hỏi khách), không phải đúng giờ hẹn.
4. Tính lúc đọc, không lưu trạng thái mới, không migrate; `viewings.status` vẫn `scheduled` cho tới khi môi giới bấm.
5. Luồng môi giới bấm "Đã xem" giữ nguyên và vẫn chạy được trên buổi khách đã trả lời (vì cột lưu vẫn `scheduled`).
6. Trang liên hệ: đóng nhu cầu trước giờ xem hiện "Nhu cầu đã đóng", không phải "Lịch đã huỷ" (run9 hiện "Lịch đã huỷ");
   môi giới huỷ trước rồi khách mới đóng thì vẫn "Lịch đã huỷ"; khách tự huỷ một buổi rồi sau đó đóng nhu cầu thì hiện
   "Nhu cầu đã đóng" (cùng `cancelled_by='renter'`, không phân biệt được mà không thêm cột).
7. Căn đã xem = căn có câu trả lời khác "Không xem được"; căn chưa trả lời trong một buổi đã xem không tính.
8. "Đã qua giờ hẹn" áp cho mọi buổi `scheduled` trên thẻ khách, kể cả buổi môi giới tự đặt không qua bot khách.

## 8. Câu hỏi còn mở (không chặn lượt)
- Buổi khách đã trả lời S9 có nên rời danh sách "chờ phản hồi" và thôi nhắc môi giới ghi phản hồi không
  (`viewings_overview.awaiting_feedback`, `unfeedbacked_viewings`)? Hiện vẫn nhắc.
- Có tự chuyển khách sang "Đã xem" (`clients.status = viewed`) như khi môi giới bấm Đã xem không?
- Danh sách `/viewings` và "Hôm nay" có dùng cùng `state` không (hiện vẫn "Đã hẹn" cho buổi đã qua ngoài khối chờ phản hồi)?
- Tên rỗng "Khách — đã đóng nhu cầu." (điểm lệch 3 run10) ngoài lượt này.

## 9. Kiểm khi nộp
- `tests/acceptance/viewdone/` xanh hết, chạy từng tệp, mỗi lệnh `BOT_DB_PATH` mới trong `_e2e_run`.
- R26: `tests/acceptance/contactlog/`, `tests/acceptance/s5s12/`, `tests/acceptance/s9one/`, `tests/acceptance/s9/`,
  `tests/test_viewing_parity.py`, `tests/test_miniapp_u1b2.py`, `tests/test_send_parity.py` và mọi test nhắc tệp đã sửa.
- Tìm `#[0-9a-fA-F]{3,6}` trong tệp giao diện đã sửa: không có ngoài `tokens.css`.
