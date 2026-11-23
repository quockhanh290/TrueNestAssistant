# Rà soát luồng trải nghiệm toàn mini app (23/11/2026)

Người rà: phiên rà soát chỉ đọc code, không sửa sản phẩm. Cây ở HEAD `0cb6623c`. Câu hỏi gốc của Khanh: *"khi khách gởi yêu cầu xem căn không biết vào đâu để xem; cần review và sắp xếp lại mini app; cần một trang thông báo trong mini app thay vì chỉ dựa vào bot báo."*

Ba nhãn dùng xuyên suốt: **[đã xác minh]** = đọc đúng đường code chạy và/hoặc đo trên DB; **[thiếu bằng chứng]** = có dấu hiệu nhưng chưa dựng lại được; **[chưa ai kiểm]** = chưa đọc/đo.

Ghi chú về số đo: DB đo là `broker_bot.db` trên máy Windows, đọc chỉ-đọc (chỉ đếm theo loại, không đọc số điện thoại hay tên). Đó là **dữ liệu thử** (26 ngày, 43 tin khách, 629 tin môi giới), dùng để biết cấu trúc và tỉ lệ, không phải số liệu thật của khách.

---

## 0. Việc đau nhất (Khanh nói rõ 23/11): môi giới không biết vào đâu để tìm tin khách đặt lịch xem

Khanh: *"Ý mình là môi giới không biết vào đâu tìm tin khách đặt lịch coi căn."* Có **hai đường khách đặt lịch**, mỗi đường rơi vào một chỗ khác nhau trong app, và đường thứ nhất không có chỗ nào cả.

### 0.1 Đường 1: khách thuê đặt trong mini app khách (chọn khung giờ ở `/schedule`)

Môi giới nhận gì: một tin bot có nút **"Chốt giờ"** mở thẳng `/pick/rr:...` (`renter/feat_renter_dispatch.py` dòng 58–75; nút ép khung v2 `ui="v2"`, không phải v3). **[đã xác minh]**

Ví dụ: khách chọn 6 khung giờ cho 3 căn của môi giới Hùng lúc 21:00 tối thứ Năm. Hùng thấy tin bot, đang lái xe nên chưa bấm. Sáng thứ Sáu, tin đã trôi xuống dưới 40 tin khác trong chat. Hùng mở mini app:
- Trang chính: "Hôm nay chưa có việc cần xử lý" (không có dòng nào về khách này).
- Quản lý khách: không có khách mới (khách chưa được tạo, xem dưới).
- Lịch xem › "Chờ chốt": **trống**.
- Căn đã gửi: trống (khách không đi từ trang chia sẻ).
→ Hùng **không còn đường nào để quay lại yêu cầu**, trừ việc lục lại tin bot cũ. Đếm chạm từ trang chính: **không tới được** (vô hạn).

Vì sao trống, đọc theo code, không đoán:
- Yêu cầu chờ nằm ở bảng `renter_contact_intents` với `status='pending'` (`renter_schedule.py` dòng 438–452). **Chỉ khi môi giới chốt một khung giờ**, hệ thống mới tạo khách và buổi xem (`create_client` dòng 694, `schedule_viewing` dòng 731, rồi ghi `viewing_id` dòng 737). Trước đó không có hàng nào ở `viewings` hay `clients`. **[đã xác minh]**
- `db/today.py` (Hôm nay) chỉ đọc bảng `viewings`; trang `/viewings` đọc `/api/viewings`; không đường API nào của môi giới đọc `renter_contact_intents` (đã tìm trong `webapp/api*.py` và `server.py`: chỉ có `GET /api/renter-viewing/{request}` cho **một** yêu cầu khi biết sẵn mã). **[đã xác minh]**
- Cả tập "yêu cầu của khách thuê chờ chốt" **không có trang danh sách** ở v3 (`/pick/:id` là màn chi tiết cần mã, không có `/pick`). **[đã xác minh]**

### 0.2 Đường 2: khách đặt từ trang chia sẻ công khai `/s/<token>`

Môi giới nhận gì: tin bot ba nút **Xác nhận / Đổi giờ / Từ chối** làm ngay trong chat, cộng nút "Xem chi tiết" mở **`/shares`** (không phải `/viewings`) (`reminders/feat_notify.py` dòng 195–236). **[đã xác minh]**

Đường này **có chỗ trong app**: buổi xem lưu ở `viewings` với trạng thái chờ, nên hiện ở:
- Lịch xem › tab "Chờ chốt": hub › Quản lý khách › Lịch xem = **2 chạm** (tới danh sách), **3 chạm** tới chi tiết để bấm Xác nhận.
- Căn đã gửi (`/shares`): có khối "khách đặt xem" (`pages-shares.js` dòng 38–40) = 2 chạm.
- Hôm nay: **chỉ khi giờ hẹn rơi vào hôm nay**.
Điểm gãy: nút "Xem chi tiết" trong bot dẫn tới `/shares` (danh sách các trang đã gửi), trong khi việc cần làm (xác nhận) nằm ở `/viewings`. Môi giới tới nơi vẫn phải tự đi tiếp. **[đã xác minh]**

### 0.3 Bảng tóm tắt: tin khách đặt lịch nằm ở đâu

| Đường khách đặt | Bot nói | Nút trong bot dẫn tới | Trong app nằm ở | Chạm từ trang chính |
|---|---|---|---|---|
| Mini app khách (`/schedule`) | "Khách xin xem N căn" | `/pick/rr:...` (khung v2) | **Không nằm ở đâu cả** | Không tới được |
| Trang chia sẻ `/s/` | "Khách đặt lịch" + 3 nút | `/shares` | `/viewings` › Chờ chốt; `/shares` › khách đặt xem | 2 (danh sách), 3 (chi tiết) |
| Cả hai, buổi xem hôm nay | – | – | Hôm nay (dòng "viewing") | 1 |

### 0.4 Trang thông báo giải quyết được đến đâu

- **Đường 1 cần thêm một thứ trước khi thông báo giúp được:** phải có chỗ chứa. Thông báo "Khách Lan xin xem 3 căn" chạm vào đâu cũng được, nhưng nếu chạm vào `/pick/rr:...` thì thông báo **chính là đường vào duy nhất** (khác với bot, thông báo không trôi). Vì vậy: trang thông báo giữ dòng đó cho tới khi môi giới chốt hoặc từ chối, và dòng Hôm nay "N yêu cầu chờ chốt" phải đọc **cả hai nguồn** (`viewings` chờ + `renter_contact_intents` chờ), nên cần một API mới "yêu cầu chờ chốt của tôi" (`WHERE broker_id=? AND status='pending'`, bảng đã có, không cần bảng mới cho phần này). **[phán đoán thiết kế, chưa dựng]**
- **Đường 2:** thông báo chạm thẳng `/viewings/:id` (không qua `/shares`).
- Khuyến nghị gom một chỗ duy nhất: trang `/viewings` tab "Chờ chốt" liệt kê **cả hai nguồn** (nhãn "từ trang chia sẻ" / "từ khách thuê"), để môi giới chỉ cần nhớ một nơi. Việc này làm được **không cần trang thông báo**, nên nên làm trước.
- Trạng thái đo: DB thử có 7 yêu cầu (booked 3, cancelled 3, declined 1, pending 0), nên chưa dựng lại được ca "pending" bằng dữ liệu thật: **[thiếu bằng chứng cho cảnh Hùng ở trên: đọc từ code, chưa bấm trên bản thử]**.

---

## 1. Kết luận ngắn

0. **Điểm đau số một (mục 0):** yêu cầu xem của khách thuê gửi từ mini app khách **không có chỗ nào trong app môi giới**; chỉ có nút trong tin bot. Yêu cầu từ trang chia sẻ thì có (2–3 chạm), nhưng nút bot dẫn nhầm sang `/shares`.
1. **Phía khách:** sau khi khách gửi yêu cầu xem căn, nơi duy nhất trong app cho thấy "yêu cầu đang chờ môi giới" là màn `/booked`. Màn đó chỉ mở được bằng một đường liên kết nhỏ nằm **bên trong** màn chọn giờ, và liên kết chỉ hiện sau khi đã có yêu cầu. Trang chính của khách không nói gì về yêu cầu đang chờ. **[đã xác minh]**
2. **App không có chỗ nào để biết "có chuyện gì mới".** Không có trang thông báo, không có số chưa đọc, không có đường API nào cho việc này (đã dò toàn bộ danh sách đường API: chỉ có `/api/notify/prefs`, là công tắc bật/tắt loại tin, không phải hộp thư). **[đã xác minh]**
3. **Khách thuê có 22 loại tin bot gửi; chỉ 6 loại có dòng tương ứng ở trang chính.** 16 loại còn lại (kể cả "môi giới từ chối", "môi giới im lặng", "lịch xem bị đổi/huỷ") chỉ nằm trong khung chat Telegram. **[đã xác minh]**
4. **Môi giới có 23 loại tin qua hộp gửi + 8 loại nhắc định kỳ; trang chính của môi giới chỉ thấy buổi xem trong ngày hôm nay**, còn yêu cầu xem của ngày mai trở đi phải đi hai chạm vào "Lịch xem › Chờ chốt", và dòng điều hướng không có số báo. **[đã xác minh]**
5. **Phần lớn tin trong hộp gửi môi giới là nhiễu:** 616/629 dòng (98%) là hai loại `referral_check` và `listing_match`. Trang thông báo phải gom và lọc, không thể đổ nguyên. (Số của DB thử; tỉ lệ thật cần đo lại trên bản thử VPS.) **[đã xác minh trên DB thử]**

---

## 2. Khách thuê (mini app `/v2/me...`, trang chia sẻ `/s/`)

Trang chính của khách `/me` gồm: lời chào, thẻ giá "căn đề xuất", nhóm **Hôm nay** (tối đa 3 dòng), năm dòng điều hướng (Căn đề xuất, Lịch xem, Yêu cầu của tôi, Kho căn, Riêng tư). Đọc từ `renter/renter_hub.py` (`_hub_state`) và `webapp/static/v2/pages-me.js`.

### 2.1 Từng việc chính: đi bằng đường nào, mấy chạm, biết kết quả ở đâu

| Việc | Đường đi trong app | Chạm từ trang chính | Khách biết kết quả ở đâu |
|---|---|---|---|
| **Gửi yêu cầu tìm nhà** | Chỉ làm trong bot (app chỉ có xem và sửa yêu cầu: `GET/PUT /api/renter/request/{id}`) | – | Tin bot `renter_request_created`; trong app: dòng "Yêu cầu của tôi" |
| **Xem căn được đề xuất** | Thẻ giá hoặc dòng "Căn đề xuất" → `/offers/:id` | 1 | Chấm "mới" trên dòng + dòng Hôm nay "N căn mới" |
| **Lưu danh sách chọn (shortlist)** | Trong `/offers/:id` chọn căn → nút đáy → tự sang `/schedule/:id` | 1 chạm vào danh sách, rồi chọn và bấm nút | Chuyển thẳng sang chọn giờ, không có xác nhận riêng |
| **Đặt lịch xem** | `/schedule/:id`: chọn khung giờ, chọn kênh liên lạc, nút đáy "Gửi (N giờ)" | 2 (Lịch xem, hoặc qua danh sách căn) | **Xem mục 2.2: đây là chỗ gãy** |
| **Xem tình trạng lịch** | `/booked/:id` (có cả "đã chốt" và "đang chờ") | 2, và chỉ khi liên kết hiện | Dòng Hôm nay "Lịch xem" chỉ khi **đã chốt** và còn trong tương lai |
| **Sau buổi xem** | Dòng Hôm nay "Đánh giá buổi xem" → `/debrief/:id`; dòng "Giữ căn?" → `/kept/:id` | 1 | Dòng Hôm nay + tin bot nhắc |
| **Xem lại căn đã xem / liên hệ đã mở** | Riêng tư → `/history`, `/contacts` | 2 | – |

### 2.2 Vấn đề lớn nhất: yêu cầu xem đã gửi mà không thấy đâu

Ví dụ thật theo code. Khách chọn 3 căn, chọn khung giờ chiều thứ Bảy, bấm "Gửi (3 giờ)" ở `/schedule/:id`:
- Sau khi gửi, màn **tải lại chính nó** (`send()` gọi `load()`), không chuyển sang `/booked`, không có dòng báo "đã gửi, chờ môi giới". **[đã xác minh]** (`pages-schedule.js` hàm `send`).
- Khách bấm Back về trang chính: nhóm Hôm nay **không có dòng nào** về yêu cầu vừa gửi. Dòng "Lịch xem" hiện số đếm bằng **số buổi đã chốt trong tương lai** (`schedule_count` chỉ đếm `status='booked'`), nên vẫn trống hoặc 0. **[đã xác minh]** (`renter_hub.py` dòng 141–153, 224).
- Muốn thấy yêu cầu đang chờ, khách phải vào lại `/schedule`, rồi tìm liên kết nhỏ "Lịch xem đã đặt ›" (chỉ hiện nếu đã có buổi chốt hoặc đang chờ: `has_waiting`), bấm sang `/booked`. Danh sách "đang chờ" nằm ở đó (`waiting` lấy từ yêu cầu `status='pending'`). **[đã xác minh]**
- Kết quả: khách nghĩ "chưa gửi được" và gửi lại, hoặc quay sang bot hỏi. Khi môi giới trả lời, khách nhận tin bot `notice:booked` (hoặc `viewing_changed`, `declined`, `slots_gone`, `broker_silent`), nhưng trong app không có dòng nào mới.

### 2.3 Tin bot gửi khách và dòng tương ứng trong app

Nguồn danh sách: `renter/feat_renter_outbox.py` (`_content`) và `renter/renter_notify.py` (`plan`). Bảng lưu: `renter_message_queue` (id, renter_telegram_id, request_id, kind, payload, created_at, sent_at). DB thử có 43 dòng, 12 loại đã phát sinh (`renter_request_created` 12, `notice:debrief_ask` 6, `notice:booked` 6, `notice:keep_ask` 5, `notice:prep_evening` 4, `notice:prep_soon` 3, `notice:debrief_done` 3, mỗi loại còn lại 1).

| Loại tin | Ý nghĩa với khách | Có dòng trong app? |
|---|---|---|
| `notice:booked` | Môi giới đã chốt giờ | Có, dòng Hôm nay "Lịch xem" (khi còn trong tương lai) |
| `notice:viewing_changed` | Giờ/buổi bị đổi hoặc huỷ | **Không** (dòng Hôm nay chỉ đọc bảng "đã chốt") |
| `notice:declined` | Môi giới từ chối | **Không** |
| `notice:broker_silent` | Môi giới chưa trả lời | **Không** |
| `notice:slots_gone` | Khung giờ đã hết | **Không** |
| `notice:proposals` / `notice:round_full` | Có căn mới / đã đủ vòng | Một phần: chấm "mới" và dòng "N căn mới" |
| `notice:no_offer` | Chưa có căn hợp | **Không** (chỉ trạng thái trong "Yêu cầu của tôi") |
| `notice:price_changed` | Giá đổi | **Không** |
| `notice:nudge`, `notice:expired` | Nhắc / yêu cầu hết hạn | Một phần: `expired` hiện ở dòng trạng thái yêu cầu |
| `notice:prep_evening`, `notice:prep_soon` | Gói chuẩn bị trước buổi xem | **Không** (nội dung nằm trong bot) |
| `notice:debrief_ask`, `notice:debrief_remind`, `review_ask` | Hỏi sau buổi xem | Có, dòng Hôm nay |
| `notice:debrief_done` | Đã ghi nhận | **Không** |
| `notice:keep_ask` | Hỏi giữ căn | Có, dòng Hôm nay |
| `notice:deal_check`, `followup_remind`, `followup_movein` | Hỏi chốt thuê / đã dọn vào chưa | **Không** có dòng ở trang chính (màn `/deal/:id/:home` có, nhưng chỉ mở từ nút bot) |
| `renter_request_created` | Xác nhận đã nhận yêu cầu | Một phần (dòng "Yêu cầu của tôi") |

Đếm: 22 loại; **6 loại** có dòng/chấm tương ứng (booked, proposals, debrief_ask/remind/review, keep_ask; tính debrief là một nhóm thì 5 nhóm), **16 loại không có**. **[đã xác minh bằng đọc hai hàm trên; "có/không" ở các ô "Một phần" là phán đoán, nên lượt dựng cần kiểm lại]**

### 2.4 Trang chia sẻ công khai `/s/<token>` (khách không có tài khoản)

- Các đường: `GET /s/{token}`, `POST /s/{token}/book`, `POST /s/{token}/report`. Không có đường xem tình trạng đặt lịch. **[đã xác minh]** (`server.py`)
- Sau khi đặt, khách thấy "Yêu cầu đã được gửi." (khoá `booking_ok`), rồi không còn gì để xem lại; khách không nhận tin bot vì không phải người dùng Telegram của bot. Môi giới mới là người liên hệ. **[đã xác minh phần chữ; việc trang có nhớ trạng thái "đã đặt" khi tải lại: thiếu bằng chứng]**
- Ngoài phạm vi trang thông báo của app (khách chưa đăng nhập). Chỉ cần đảm bảo câu "đã gửi" nói rõ **ai sẽ liên hệ, qua kênh nào, trong bao lâu**.

---

## 3. Môi giới (mini app v3 `/v3/...`)

Trang chính `/` (`webapp/static/v3/pages-hub.js`): lời chào, **Hôm nay** (tối đa 3 việc: buổi xem **hôm nay**, tin cần làm mới, thiếu thông tin, khách cần theo dõi, tin chờ ở Cần xem, yêu cầu liên môi giới), nhóm **Khách cần căn** (tối đa 3 khách), rồi 5 dòng điều hướng: Dashboard, Quản lý căn, Quản lý khách, Hồ sơ, Cài đặt.

### 3.1 Từng việc chính

| Việc | Đường trong app | Chạm tới màn bắt đầu | Môi giới biết có việc ở đâu |
|---|---|---|---|
| **Nhận khách quan tâm (lead)** | Tin bot (`booking_created`, `listing_match`, `xbroker_lead`, `propose_submitted`...) | – | Chủ yếu bot. Trong app: chỉ khi buổi xem rơi vào **hôm nay** thì lên Hôm nay |
| **Xem yêu cầu xem của khách chờ chốt** | Hub › Quản lý khách › Lịch xem › tab "Chờ chốt" | 2 (tới danh sách) | Không có số báo trên hub. Tab "Chờ chốt" có đếm nhưng nằm sâu |
| **Xác nhận / đổi giờ / từ chối** | Chi tiết buổi xem `/viewings/:id` | **3** (hub › Quản lý khách › Lịch xem › buổi) | Từ dòng Hôm nay thì 1 chạm, nhưng chỉ cho buổi hôm nay |
| **Ghép căn cho khách** | Dòng khách ở hub → `/clients/:id/matches` | 1 | Dòng khách có huy hiệu "N căn hợp" |
| **Gửi căn cho khách** | Chọn trong màn ghép → `/send/review` | 1 + chọn | Trang `/shares` (Căn đã gửi) |
| **Chốt deal** | `/deals/new` ("Ghi nhận hoa hồng") | Danh sách Deal ở 2; nút ghi nhận thêm ≥1 = **≥3** | Dashboard tile "Phí đã chốt" |
| **Trả phí / nâng gói** | Tin bot `deal_fee_instructions`, `premium_request`; app: `/profile/upgrade` | 2 | Chủ yếu bot |

Các con số ở cột 3 lấy từ `docs/design/v3-page-map-2026-11-23.md` (dòng 30, 30b, 31, 37) và `pages-clients.js` (nhóm "Quản lý khách" chứa Lịch xem, Deal, Căn đã gửi, Mẫu tin, Bài đăng sẵn). Số chạm tới nút **hành động** là suy từ đó; chưa đếm bằng cách bấm thật trên máy: **[thiếu bằng chứng]**.

### 3.2 Những chỗ gãy đã xác minh

1. **Yêu cầu xem ngày mai trở đi không lên trang chính.** `db/today.py` (`_today_slots`) chỉ lấy buổi xem trong cửa sổ "ngày hôm nay". Ví dụ: khách đặt thứ Bảy lúc thứ Năm; môi giới mở app thứ Sáu thấy "Hôm nay chưa có việc cần xử lý", trong khi có một yêu cầu chờ chốt. Họ chỉ biết nhờ tin bot, hoặc tình cờ mở tab "Chờ chốt".
2. **Dòng "Lịch xem" nằm trong "Quản lý khách"**, không phải ở hub, và không có số "chờ chốt" ngoài hub. Việc có thời hạn nhất của môi giới (trả lời khách) lại nằm sâu nhất.
3. **Xác nhận một yêu cầu = 3 chạm**, vượt luật ≤ 2 chạm của `CLAUDE.md` (hành động thường dùng).
4. **"Thông báo" hiện có là trang cài đặt** (`/profile/notifications`: công tắc 7 loại + giờ yên tĩnh), không phải hộp thư. Một môi giới mới vào "Thông báo" sẽ không tìm thấy thông báo nào. Cần đổi tên trang này thành "Cài đặt thông báo" khi có hộp thư thật.
5. **Cài đặt thông báo nói "gửi qua tin nhắn của bot"** (đúng, nhưng là lý do thiếu hộp thư trong app).

### 3.3 Tin bot gửi môi giới

Hai nguồn:

- **Hộp gửi `outbox_notifications`** (id, ntype, request_id, payload JSON, created_at, sent_at). `broker_clients/feat_match.py` xử lý 23 loại: `slot_reopened`, `xbroker_lead`, `propose_submitted`, `xbroker_notice`, `match_close`, `booking_created`, `sendlink_missing_address`, `listing_report`, `listing_match`, `dup_question_closed`, `cap_question_closed`, `web_draft_saved`, `trial_expiring`, `velocity_warning`, `false_refresh_suspect`, `false_amenity_suspect`, `premium_request`, `admin_action_notice`, `referral_check`, `deal_fee_instructions`, `pilot_ended`, `deal_changed`, `kho_stale_remind`. DB thử: 629 dòng, 26 ngày; `referral_check` 308, `listing_match` 308, `propose_submitted` 7, `web_draft_saved` 5, `premium_request` 1.
- **Nhắc định kỳ `reminder_log`** (kind, ref_id, window_key, broker_id, status): `morning_brief`, `digest_morning_cleanup`, `digest_midday`, `digest_evening`, `digest_item`, `client_backlog`, `viewing_pre`, `viewing_feedback` (DB thử có 8 loại, mỗi dòng không giữ nội dung).
- Còn lại là hàng trăm câu trả lời hội thoại của bot (101 lời gọi gửi trong nhóm khách, 135 trong nhóm đăng tin), không phải thông báo, không đưa vào hộp thư.

---

## 4. Cái đã có và cái còn thiếu cho trang thông báo (đã đo)

| Câu hỏi | Khách thuê | Môi giới |
|---|---|---|
| Đã có bảng ghi sự kiện chưa? | Có: `renter_message_queue`, giữ vĩnh viễn (sent_at đặt khi gửi, không xoá), có `renter_telegram_id`, `request_id`, `kind`, `payload`, `created_at` | Một phần: `outbox_notifications` **không có cột người nhận** (broker_id nằm trong payload JSON) và chỉ chứa 23 loại đi qua web→bot; `reminder_log` có `broker_id` nhưng không có nội dung |
| Có trạng thái đã đọc? | **Không** | **Không** |
| Có API đọc danh sách? | **Không** | **Không** |
| Nội dung hiển thị lấy ở đâu? | Dựng từ `kind + payload` tại lúc gửi (`_content`); có thể tái dùng | Một số loại có `text_vi` trong payload, số còn lại dựng ở `feat_match.py` |
| Sự kiện không qua bảng nào? | Một số tin gửi thẳng (`feat_renter.py`: 4 điểm gửi trực tiếp) | Các tin gửi thẳng bằng `send_message` trong xử lý khách/đăng tin |

Hướng đề xuất (hai giai đoạn, để đo trước khi xây to):

- **Giai đoạn A (khách thuê, không cần bảng mới ngoài một cột):** trang thông báo đọc thẳng `renter_message_queue` của người đó (mới nhất trước, 30 dòng), thêm **một mốc "đã đọc đến" cho mỗi người** (một cột hoặc một bảng nhỏ giống `renter_page_seen`) để tính số chưa đọc. Chỉ 1 API mới (`GET /api/renter/notifications`, `POST .../seen`). Việc nặng nhất: viết lại tiêu đề + dòng phụ + đích chạm cho 22 loại (bảng dưới).
- **Giai đoạn B (môi giới):** cần một bảng mới `app_notifications(id, user_id, role, kind, ref_id, title_key, payload, path, created_at, read_at)` và **một hàm duy nhất** `notify(user, kind, ...)` vừa ghi dòng vừa gửi tin bot, thay các điểm gửi rải rác (23 + 8 loại). Lý do không dùng lại `outbox_notifications`: thiếu cột người nhận, 98% là nhiễu, không có trạng thái đọc. Khách thuê cũng nên chuyển sang bảng này ở giai đoạn sau để một chỗ duy nhất.
- Trần dữ liệu: giữ 90 ngày, tối đa 200 dòng/người (con số đề xuất, chưa đo trên tải thật).

### 4.1 Các sự kiện trang thông báo liệt kê và chạm vào đâu

**Khách thuê** (mỗi dòng: tiêu đề ngắn + giờ + chấm chưa đọc; chạm cả dòng):

| Sự kiện | Đích chạm |
|---|---|
| Có căn mới được đề xuất | `/offers/:id` |
| Môi giới đã chốt giờ xem | `/booked/:id` |
| Giờ xem bị đổi / huỷ | `/booked/:id` |
| Môi giới từ chối / chưa trả lời / khung giờ hết | `/schedule/:id` (chọn lại) |
| Nhắc chuẩn bị trước buổi xem (tối trước, 30 phút trước) | `/booked/:id` |
| Hỏi sau buổi xem, hỏi giữ căn | `/debrief/:id`, `/kept/:id` |
| Hỏi chốt thuê, đã dọn vào chưa | `/deal/:id/:home` |
| Giá một căn đổi | `/offers/:id/home/:key` |
| Chưa có căn hợp / yêu cầu sắp hết hạn / đã hết hạn | `/request/:id` |

**Môi giới** (loại nhiễu như `referral_check`, `listing_match` gom thành một dòng "N khách hợp căn" mỗi ngày):

| Sự kiện | Đích chạm |
|---|---|
| Khách đặt lịch xem (yêu cầu chờ chốt) | `/viewings/:id` |
| Khách chọn giờ qua trang chia sẻ | `/viewings/:id` |
| Khách hợp căn đang có (gộp theo ngày) | `/clients/:id/matches` |
| Yêu cầu liên môi giới đang tìm căn / có căn xác nhận | `/xbroker/:id` |
| Tin chờ ở Cần xem (trùng, thiếu thông tin) | `/canxem/:kind/:id` |
| Phí deal, hướng dẫn trả phí, deal đổi | `/deals/:id` |
| Hạn gói, hết lượt thử, yêu cầu Premium | `/profile/upgrade` |
| Cảnh báo chất lượng tin (làm mới, tiện ích sai) | `/listings/:id` |
| Nhắc buổi xem, hỏi sau buổi xem | `/viewings/:id` |
| Bản tin sáng/trưa/tối, nhắc việc tồn | Không thành dòng riêng (là digest): chỉ hiện trong Hôm nay |

---

## 5. Sơ đồ trang đề xuất (để hai phiên dựng UI v3 khách + quản trị làm theo)

### 5.1 Khách thuê

Trang chính `/me`:
1. **Hôm nay** (tối đa 3): thêm loại mới **"Đã gửi N yêu cầu xem, đang chờ môi giới"** → `/booked/:id` (có ngay sau khi gửi, tắt khi môi giới trả lời).
2. Dòng điều hướng (thứ tự): **Thông báo** (chấm + số chưa đọc), Căn đề xuất, **Lịch xem** (số = đã chốt + đang chờ, dòng phụ "2 đã chốt · 1 đang chờ"), Yêu cầu của tôi, Kho căn, Riêng tư.
3. Sau nút "Gửi" ở `/schedule/:id`: **chuyển sang `/booked/:id`** kèm thanh báo "Đã gửi yêu cầu cho N môi giới. Có kết quả bạn sẽ nhận tin ở đây và trong Telegram." (thay vì tải lại màn chọn giờ).
4. `/notifications` (mới): danh sách theo ngày, chạm = mở đích ở bảng 4.1, mở trang là đánh dấu đã đọc.
5. Đếm chạm ≤ 2: xem trạng thái yêu cầu đã gửi = 1 (dòng Hôm nay) hoặc 1 (dòng Lịch xem); thông báo = 1.

### 5.2 Môi giới

Trang chính `/`:
1. **Hôm nay**: thêm loại **"N yêu cầu xem chờ bạn chốt"** (mọi ngày, không chỉ hôm nay) → danh sách "Chờ chốt"; buổi xem hôm nay giữ nguyên. **Số N phải gồm cả yêu cầu của khách thuê (`renter_contact_intents` chờ) lẫn buổi xem chờ từ trang chia sẻ** (mục 0); `/viewings` tab "Chờ chốt" cũng liệt kê cả hai nguồn; nút bot "Chốt giờ" và "Xem chi tiết" đổi đích về trang đó.
2. Dòng điều hướng: **Thông báo** (số chưa đọc), **Lịch xem** (số "chờ chốt", đưa ra khỏi "Quản lý khách"), Quản lý căn, Quản lý khách, Dashboard, Hồ sơ, Cài đặt. (Hub tăng từ 5 lên 7 dòng; xem quyết định 3 bên dưới.)
3. `/notifications` (mới) và đổi tên `/profile/notifications` thành "Cài đặt thông báo", đặt dưới Cài đặt.
4. Xác nhận yêu cầu xem: hub › Lịch xem › buổi = 2 chạm (đạt luật), hoặc 1 chạm từ dòng Hôm nay / thông báo.
5. Admin (phiên khác dựng): thông báo quản trị đã có sẵn kênh bot ops; ngoài phạm vi báo cáo này.

---

## 6. Phân loại mức tin cậy tổng hợp

| Nội dung | Nhãn |
|---|---|
| Không có API/trang hộp thư; công tắc thông báo chỉ là cài đặt | đã xác minh |
| Sau gửi lịch xem, màn tự tải lại, hub không có dòng "đang chờ" | đã xác minh (đọc `send()`, `_viewing_items`) |
| Hub môi giới chỉ lấy buổi xem trong ngày hôm nay | đã xác minh (`today.py`) |
| 98% hộp gửi môi giới là hai loại nhiễu | đã xác minh trên DB thử, tỉ lệ thật chưa đo |
| Số chạm tới nút hành động của môi giới (3 chạm xác nhận) | thiếu bằng chứng: suy từ bản đồ trang, chưa bấm thật |
| Trang `/s/` có nhớ trạng thái "đã đặt" khi tải lại | thiếu bằng chứng |
| Mỗi loại tin khách có/không có dòng trong app: ô "Một phần" | thiếu bằng chứng (phán đoán) |
| Cách trả phí 30% (`deal_fee_instructions`) hiện trong app thế nào | chưa ai kiểm |
| Tin bot gửi thẳng không qua bảng nào (số lượng chính xác) | chưa ai kiểm |
| Tải/độ trễ khi thêm ghi dòng vào mỗi lần gửi tin | chưa ai kiểm |

---

## 7. Quyết định của Khanh

Khanh trả lời bốn popup ngày 23/11/2026, cả bốn chọn phương án đề xuất:

1. **Sau khi khách gửi lịch xem:** chuyển sang `/booked/:id` có thanh "Đã gửi cho N môi giới..." và thêm dòng Hôm nay "N yêu cầu xem đang chờ" ở trang chính khách (mục 5.1 điểm 1 và 3).
2. **Chỗ đặt Thông báo:** dòng đầu danh sách điều hướng, kèm số chưa đọc, cho cả khách và môi giới (mục 5.1, 5.2). Hub môi giới tăng lên 7 dòng.
3. **Lọc tin cho môi giới:** chỉ việc cần hành động, gom nhiễu thành một dòng mỗi ngày; bản tin sáng/trưa/tối không vào hộp thư (mục 4.1). Cần bảng `app_notifications` mới và hàm gửi chung.
4. **Yêu cầu xem chờ chốt của môi giới:** thêm dòng Hôm nay "N yêu cầu chờ chốt" (mọi ngày) và đưa dòng Lịch xem ra hub, rời khỏi "Quản lý khách" (mục 5.2). Xác nhận còn 2 chạm.

**Việc dựng theo thứ tự đề xuất (chưa ai giao), sau chỉnh ngày 23/11 theo lời Khanh "môi giới không biết vào đâu tìm":** (0) **trước hết**: API "yêu cầu chờ chốt" đọc `renter_contact_intents` + gộp vào `/viewings` tab Chờ chốt + dòng Hôm nay + dòng Lịch xem trên hub; đổi đích nút bot sang đó; (a) khách thuê: API `notifications` + mốc đã đọc + dòng Hôm nay "đang chờ" + chuyển sang `/booked` sau khi gửi; (b) môi giới: dòng Lịch xem trên hub + dòng Hôm nay "chờ chốt" (không cần bảng mới); (c) môi giới: bảng `app_notifications` + hàm `notify()` + trang `/notifications`; (d) đổi tên `/profile/notifications` thành "Cài đặt thông báo". Mọi màn mới phải có đủ bốn trạng thái và đường URL, cập nhật `docs/design/v3-page-map-2026-11-23.md`.
