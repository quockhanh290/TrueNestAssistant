# DEALGAP — hai tín hiệu bot ops: `deal_gap` và `deal_trace` (01/12/2026)

Chủ dự án quyết 01/12/2026. Khanh đã duyệt ngày 01/12 câu chữ mục 4 và 7.7 cùng các luật từng đánh dấu ĐỀ XUẤT (nay ghi «Khanh duyệt 01/12»).
Test chấp nhận: `tests/acceptance/dealgap/` (41 test, đỏ trên main 536daeb9 vì chưa có tính năng).

## 0. Luật chung
- Hai tín hiệu **chỉ báo**. Không tự tạo deal, không đổi phí, không đổi trạng thái căn, khách hay yêu cầu
  (giữ quyết định 07/11: câu trả lời của khách không đổi deal/phí).
- Đi qua khung OPSACT có sẵn (`account/ops_act.py` scan/act): một reader trả `{"key","signal","target","data"}`,
  tin gửi bot ops kèm nút, nút nhắc có bước xác nhận 60 giây như `fee_overdue`, tin cho môi giới xếp outbox
  `admin_action_notice`.
- Nhóm: tiền (`money`), vì cả hai bảo vệ phí TrueNest.
- **Khanh duyệt 01/12: chỉ tính từ lúc bật tín hiệu.** Lần quét đầu tiên ghi mốc bật vào bảng `ops_counters`
  có sẵn (dòng `deal_signals_since`, ngày `mark`, qua `db/ops_act.py signal_mark`; không tạo bảng mới), các lần
  sau chỉ đọc lại mốc đó. `deal_gap` bỏ qua lời khách nói trước mốc; `deal_trace` bỏ qua lần đổi trạng thái căn
  trước mốc. Nhờ vậy ngày deploy không bắn một loạt tín hiệu về dữ liệu cũ.

## 1. `deal_gap` — khi nào báo
Khách thuê (bot khách) đã nói một trong hai câu, về một căn:
- **đã cọc**: `renter_deal_checks.answer = 'deposited'` (DEAL30, `renter/renter_deal_check.py record_answer`);
- **có thể chốt**: `renter_debrief.verdict = 'may_close'` (S9).

Lời mới nhất của khách cho cặp (yêu cầu, căn) là lời được tính (so `answered_at` với `updated_at`).
Lời mới nhất là `not_renting` (hoặc `negotiating`, `liked`, `disliked`, `not_viewed`) thì không báo, và tín hiệu
đang mở tự hết.

Báo khi: lời đó đã quá **3 ngày** (`now - lúc khách nói > 3 × 86400 giây`; đúng 3 ngày − 1 giây chưa báo) **và**
chưa có deal (mục 3).

Môi giới chịu trách nhiệm: `renter_shortlist.broker_id` của cặp (yêu cầu, căn) (môi giới thật, id > 0); với S9 là
`renter_debrief.broker_id`. Căn khách trả lời mà không nằm trong danh sách chọn của yêu cầu đó thì không báo ai.

## 2. Không báo lặp
- Key: `deal_gap:{request_id}:{listing_id}` — không chứa số ngày, nên chạy lại reader bao nhiêu lần cũng là một key.
- Hai căn của cùng một yêu cầu = hai key. "Đã cọc" và "có thể chốt" cùng căn = một key.
- Đã nhắc (alert `done`) hay bỏ qua thì không báo lại cho cặp đó.

## 3. "Đã có deal cho căn này" (định nghĩa đã đo trong code)
Có ít nhất một dòng trong `deals` với:
- `listing_id` = căn đó, **và**
- `broker_id` = môi giới chịu trách nhiệm (mục 1), **và**
- `created_at >= renter_requests.created_at` của yêu cầu.

Khách của deal là ai cũng được (`client_id` thẻ khách riêng của môi giới, hoặc chỉ gõ tên).
Lý do đo được:
- Thẻ ảo `renter-client:<request_id>` thuộc chủ ảo `PLATFORM_BROKER_ID = -900000001` (`db/renter.py`);
  `db/deals.py create_deal` kiểm `clients.broker_id = môi giới` nên môi giới **không thể** ghi deal trên thẻ ảo.
  Khi môi giới xác nhận lịch, `renter_schedule.confirm` tạo/tìm thẻ khách **riêng của môi giới** và ghi vào
  `renter_contact_intents.client_id`. Vì vậy không so khách, chỉ so căn + môi giới.
- Deal của môi giới khác trên cùng căn **không** tính (không phải deal của người nhận khách từ TrueNest).
- **Khanh duyệt 01/12:** deal ghi trước khi yêu cầu được tạo (khách thuê trước) không tính.
- Xoá deal (`cancel_deal`) xoá dòng, nên tín hiệu có thể bật lại ở lần quét sau.

## 4. Câu chữ `deal_gap` (Khanh duyệt 01/12)
Tin bot ops (ngày theo giờ Việt Nam, dd/mm/yyyy; `{kind}` = «đã cọc» hoặc «có thể chốt»):

> 🤝 Khách {tên khách} báo {kind} căn {tên căn} của {tên môi giới} từ {ngày}, đã {n} ngày mà chưa có deal.
>
> Nếu bỏ mặc: deal không được ghi, TrueNest mất phí của deal này.
>
> Nên làm: nhắc môi giới ghi deal.

Nút: «Nhắc ghi deal» (`remind`, hỏi Xác nhận / Hủy trong 60 giây) và «Bỏ qua» (`dismiss`).

Tin nhắc môi giới (đại từ theo `broker_pronoun`, viết hoa chữ đầu câu):

> {Anh} ơi, khách {tên khách} báo {kind} căn {tên căn} từ ngày {ngày} ạ.
> {Anh} ghi giao dịch cho căn này trong app giúp em nhé.

Kèm nút mini app «📝 Ghi giao dịch» mở `/v3/deals/new?listing_id=…` (thêm `client_id=…` khi có thẻ khách của môi
giới cho khách này). Trên màn môi giới dùng chữ «giao dịch» (quyết định 27/11); trong bot ops giữ «deal».

`{tên căn}` = `listing_rules.listing_display_name(parsed)` (ví dụ «2PN · Monarchy»).

## 5. Không lộ dữ liệu
- Tin nhắc chỉ tới môi giới chịu trách nhiệm; không chứa tên/căn/khách của môi giới khác, không chứa Telegram id
  hay mã yêu cầu của khách.
- Tin bot ops chỉ nêu môi giới chịu trách nhiệm.

## 6. Nút nhắc
Payload outbox: `{"broker_id", "text", "parse_mode": None, "button": "deal_new", "listing_id", "client_id"?}`.
Bộ gửi bot môi giới đổi `button = "deal_new"` thành nút web_app tới `/deals/new` của căn; thiếu `listing_id` thì
giữ nút menu như cũ (không nhận URL tuỳ ý từ payload). Bấm xác nhận khi deal đã có thì không gửi.

## 7. `deal_trace` — lớp 2 «theo dấu căn» (thêm 01/12)
### 7.1 Khách đến từ TrueNest (định nghĩa đã đo trong code)
Một dòng `renter_contact_intents` (khách bot khách, gồm cả khách đi từ kho qua `renter_kho_ask.send_from_kho` →
`renter_schedule`) có:
- `status = 'booked'` (môi giới đã xác nhận lịch qua `renter_schedule.confirm`),
- `contact_released_at` khác NULL (cùng điều kiện `db/deal_source.py released_intents` dùng để tính phí TrueNest),
- `viewing_id` trỏ tới `viewings` không ở trạng thái `cancelled`.

Không tính: lịch chưa được môi giới xác nhận (`pending`), lịch khách/môi giới đã huỷ (`cancelled`, `declined`), và
buổi xem của khách riêng của môi giới (viewing không có intent nào trỏ tới).

### 7.2 Khi nào báo
- Giờ xem = `viewings.scheduled_at` đã qua.
- Căn có trong `viewings.listing_ids` của buổi xem.
- Trong 30 ngày sau giờ xem (`0 ≤ lúc đổi − giờ xem ≤ 30 ngày`), căn chuyển sang `rented`, `deleted` hoặc `expired`
  (lấy giờ từ `tg_events.created_at`). Đổi trạng thái trước giờ xem hoặc sau 30 ngày: không báo.
- Chưa có deal theo mục 3.

### 7.3 «Ẩn» (Khanh duyệt 01/12: đã bỏ)
Đo trong code: `tg_listings` không có trạng thái «ẩn» (`db/listings.py LISTING_STATUSES`). Đã bỏ «ẩn»: chỉ theo Đã thuê / Đã xoá / Hết hạn.

### 7.4 Chờ 24 giờ (**Khanh duyệt 01/12**)
Báo khi thay đổi trạng thái đã qua 24 giờ, để môi giới bấm «Đã thuê» rồi ghi deal vài phút sau không bị báo oan.

### 7.5 Key
`deal_trace:{request_id}:{listing_id}`; không lặp như mục 2.

### 7.6 Hai tín hiệu cùng một (yêu cầu, căn): chỉ một báo
- Cả hai cùng đủ điều kiện ở một lần quét → **`deal_gap` thắng** (lời chính khách nói là bằng chứng mạnh hơn và có
  ngày khách báo).
- Tín hiệu nào đã báo trước thì giữ; tín hiệu kia không báo thêm cho cặp đó (kể cả khi tín hiệu trước đã `done`).

### 7.7 Câu chữ `deal_trace` (Khanh duyệt 01/12)
Trạng thái: «Đã thuê», «Đã xoá», «Hết hạn».

> 🔎 Căn {tên căn} của {tên môi giới} chuyển «{trạng thái}» ngày {ngày đổi}, {n} ngày sau buổi xem với khách
> {tên khách} (khách TrueNest, xem ngày {ngày xem}), mà chưa có deal.
>
> Nếu bỏ mặc: khách có thể đã thuê căn này mà deal không được ghi, TrueNest mất phí.
>
> Nên làm: nhắc môi giới ghi deal.

Nút như `deal_gap`. Tin nhắc môi giới:

> {Anh} ơi, căn {tên căn} đã chuyển «{trạng thái}» sau buổi xem ngày {ngày xem} với khách {tên khách} ạ.
> Nếu khách đã thuê căn này, {anh} ghi giao dịch trong app giúp em nhé.

Nút mini app như mục 6, kèm `client_id` = thẻ khách của môi giới (`renter_contact_intents.client_id`), không bao
giờ là thẻ `renter-client:…`.

## 8. Chỗ code sản phẩm cần thêm
- Mới `account/ops_signals_deal.py`: reader `deal_gap`, `deal_trace`; `TEXTS`, `LABELS` («Nhắc ghi deal»),
  `ACTIONS[(…, "remind")]` (confirm=True) trả `notice` như `_reminder` của `ops_signals_money.py`.
- `account/ops_act.py MODULES`: thêm module mới.
- `db/ops_act.py SIGNAL_AREA`: `"deal_gap": "money"`, `"deal_trace": "money"` (và `tgkit/ops_topics` nếu cần).
- `broker_clients/feat_match.py _send_admin_action_notice`: `button = "deal_new"` → nút web_app
  `webapp_url("/deals/new", listing_id=…, client_id=…)`.
