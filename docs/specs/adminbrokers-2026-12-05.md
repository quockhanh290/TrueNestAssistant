# ADMINBROKERS — Quản trị › Danh sách môi giới (đặc tả 05/12/2026)

Mẫu Khanh duyệt 05/12: nhánh `claude/mock-adminbrokers-0512` (commit 1fbf2050),
`ui/mock-admin-brokers-2026-12-05/` (README có bảng đo dữ liệu, `brokers.html`, 29 ảnh trong `shots/`).
Test chấp nhận: `tests/acceptance/adminbrokers/` (người code KHÔNG sửa, đổi tên, skip hay xfail tệp nào ở đó;
làm xanh bằng code sản phẩm). Chạy:
`python -m pytest tests/acceptance/adminbrokers --timeout=120 -q`.

Chỉ đọc: màn này không ghi gì vào nghiệp vụ, không nút đáy, không nút nguy hiểm.

## 0. Sửa bảng đo của mẫu (đo lại trên main 9e32f4f8)

README của mẫu ghi «không có cột last_seen». SAI: `brokers.last_seen_at` đã có
(`db/core.py::_migrate_broker_last_seen_at`), bot ghi trong `bot.py::record_last_seen` (nhóm -1, mọi update có
người gửi, tối đa 1 lần/10 phút/tiến trình, bộ nhớ `_last_seen_writes`). Tin cầu Zalo/WA dạng chữ đi qua
`update_queue` (`intake/feat_bridge.py` dòng ~294) nên cũng được ghi; nhánh ảnh-cầu (`_route_bridge_photos`,
không có Update) KHÔNG ghi; mini app KHÔNG ghi (`webapp/server.py::_auth` chỉ gọi `gate.note_bot_use`).

## 1. Chín dấu «Cần chú ý» (luật Khanh 05/12)

Môi giới «cần chú ý» khi có ÍT NHẤT MỘT dấu. Mọi mốc thời gian tính bằng giây Unix, `now` truyền vào được
(test đóng băng giờ). Thứ tự hiển thị đúng thứ tự bảng. Ở dòng danh sách điện thoại: 2 huy hiệu đầu + «+N».

| # | Mã | Nguồn (bảng.cột) | Dữ liệu | Cách tính chính xác | Huy hiệu (tông) | Lượt |
|---|---|---|---|---|---|---|
| 1 | `debt` | `deals` (paid, commission_vnd, closed_at, fee_vnd…) qua `db.deals.overdue_fees` | CÓ | Ứng viên = MG có ≥1 dòng `deals` `paid=0 AND commission_vnd>0` (một câu SQL). Với mỗi ứng viên gọi ĐÚNG `db.deals.overdue_fees(bid, now=now, path=path)` qua thuộc tính module (`from db import deals; deals.overdue_fees(...)`, không `from db.deals import overdue_fees` ở đầu tệp, để test thay được); bật khi `count > 0`. Không tự viết lại luật phí (hạn = cài đặt `DEBT_GRACE_DAYS`, phí = `deal_source.deal_fee_vnd`, miễn phí = `gate.fee_owed_for_deal`). | `Nợ phí {total_vnd/1e6 một chữ số lẻ, dấu phẩy}tr` (urgent) | 1 |
| 2 | `quiet` | `brokers.last_seen_at`, `bridge_sessions.last_at`, `brokers.created_at` | CÓ (thiếu người ghi ở mini app + ảnh cầu, xem §2) | `last_active_at = max(last_seen_at, max(bridge_sessions.last_at của MG), created_at)` (bỏ NULL). Bật khi `now - last_active_at > N*86400`, N = cài đặt `ADMIN_QUIET_DAYS` (mặc định 7). Đúng N ngày: tắt; N ngày + 1 giây: bật. | `Im {floor(idle/86400)} ngày` (soon) | 1 |
| 3 | `reports` | `listing_reports.broker_id, reviewed` | CÓ | `COUNT(*) WHERE reviewed=0` ≥ 1. | `Báo sai ×{n}` (urgent) | 1 |
| 4 | `outside_group` | KHÔNG có trong DB: GROUPGATE (`core/group_gate.py`, nhánh `claude/groupgate-0512`, chưa commit) chỉ giữ thành viên trong bộ nhớ tiến trình và hỏi Telegram `getChatMember` | **THIẾU** | Lượt 3: bảng mới `broker_group_status(broker_id INTEGER PRIMARY KEY, in_group INTEGER NOT NULL, checked_at REAL NOT NULL, source TEXT NOT NULL)`, hàm `db.group_status.record(broker_id, in_group, now=None, source='getChatMember', path=None)`; `group_gate._post` gọi nó mỗi khi Telegram trả lời có/không (KHÔNG gọi khi lỗi mạng). Bật khi `GROUPGATE_ENABLED` bật, MG không miễn (`group_gate.exempt`), và dòng mới nhất `in_group=0`. Chưa có dòng = «Chưa kiểm», không bật dấu. Không gọi Telegram khi mở danh sách (500 lần gọi sẽ vượt 1 giây). | `Ngoài nhóm` (muted) | 3 |
| 5 | `missed_lead` | Đã báo: `send_queue(kind='renter_lead', status='sent', sent_at, request_id=match_requests.id, broker_id)`. Phản hồi: `match_responses(request_id, responder_broker_id, created_at)` hoặc `match_slot_history(request_id, broker_id, held_at)` (dòng giữ chỗ hết hạn bị xoá khỏi match_responses). Yêu cầu còn sống: `match_requests.status, updated_at` | CÓ (một phần: MG bấm «không có căn hợp» không được ghi ở đâu → bị tính là bỏ lỡ; xem câu hỏi Q2) | Xét các lead `sent_at >= now - 30 ngày`. Lead bị bỏ lỡ khi: `now - sent_at > X*3600` VÀ không có phản hồi với thời điểm `<= sent_at + X*3600` VÀ yêu cầu chưa đóng trước hạn (`match_requests.status='open'` HOẶC `updated_at > sent_at + X*3600`). X = cài đặt `ADMIN_LEAD_REPLY_HOURS` (mặc định 24, chờ Khanh). Phản hồi muộn hơn X giờ vẫn tính bỏ lỡ. | `Bỏ lỡ {n} khách` (urgent) | 1 |
| 6 | `deal_gap` | `ops_alerts(signal='deal_gap', status='open', data.broker_id)` do `account/ops_signals_deal.py` tạo (khách báo cọc/có thể chốt, 3 ngày MG chưa ghi deal) | CÓ | Đếm cảnh báo mở của MG (`json_extract(data,'$.broker_id')`). Không tự tính lại tín hiệu. | `Sót deal ×{n}` (urgent) | 1 |
| 7 | `stale_viewing` | `viewings(broker_id, status, scheduled_at)`; trạng thái mở = `db.viewings.OPEN_VIEWING_STATUSES` (`scheduled` = đã xác nhận, `pending` = chờ xác nhận) | CÓ | `status IN OPEN_VIEWING_STATUSES AND scheduled_at < now - H*3600 AND scheduled_at >= now - 30 ngày`. H = cài đặt `ADMIN_VIEWING_STALE_HOURS` (mặc định 24). Đúng H giờ: tắt; H giờ + 1 giây: bật. `done`/`cancelled` không tính. | `Lịch bỏ dở ×{n}` (soon) | 1 |
| 8 | `low_rating` | `renter_broker_review(broker_id, stars, created_at)` | CÓ | Trong 90 ngày (cùng cửa sổ mặc định của `renter.broker_review.admin_summary`), chỉ dòng `stars IS NOT NULL`; bật khi `n >= M` VÀ trung bình (không làm tròn) `< 3.0`. M = cài đặt `ADMIN_REVIEW_MIN_COUNT` (mặc định 3, bằng ngưỡng «enough» đang dùng). 3,0 đúng: tắt. | `Điểm {avg 1 chữ số lẻ, dấu phẩy} ★` (soon) | 1 |
| 9 | `premium_ending` | `brokers.tier, tier_expires_at` (chuẩn hoá bằng `db.brokers.TIER_ALIASES`) | CÓ | Gói lưu khác `free` VÀ `tier_expires_at` khác NULL VÀ `now < tier_expires_at <= now + D*86400`, D = cài đặt `ADMIN_PREMIUM_SOON_DAYS` (mặc định 3). Đã hết hạn: tắt (đã là Miễn phí). Dùng thử (`trial_ends_at`) không tính. | `Premium còn {ceil(còn/86400)} ngày` (soon) | 1 |

Tóm tắt: 8 dấu CÓ dữ liệu (dấu 5 có một lỗ: «không có căn» không được ghi), 1 dấu THIẾU (dấu 4).

## 2. «Lần cuối hoạt động» (`brokers.last_seen_at`)

- Hàm mới `db.brokers.touch_last_seen(broker_id, now=None, path=None) -> bool`: MỘT câu
  `UPDATE brokers SET last_seen_at=? WHERE user_id=? AND (last_seen_at IS NULL OR last_seen_at <= ?)` với
  `now - 300`; trả True khi ghi. Thêm bộ nhớ trong tiến trình (dict uid → lần ghi cuối) để không mở giao dịch ghi
  khi chưa đủ 5 phút. Lỗi DB chỉ ghi log, không làm hỏng yêu cầu.
- Bot (`bot.py::record_last_seen`): thay câu UPDATE trực tiếp + 600 giây bằng `touch_last_seen` (5 phút). Giữ nguyên
  thứ tự nhóm handler (`tests/acceptance/brokerflood` khoá thứ tự).
- Mini app (`webapp/server.py::_auth`, nhánh vai `broker` có initData hợp lệ, kể cả phiên bot ops): gọi
  `touch_last_seen(user_id)` trong try. Không gọi cho `?demo=1`, không gọi cho vai `renter`.
- Cầu: nhánh ảnh `intake/feat_bridge.py::_route_bridge_photos` (không có Update) gọi `touch_last_seen(broker_id)`;
  tin chữ đã đi qua `record_last_seen`. `bridge_sessions.last_at` vẫn được tính vào `last_active_at` cho dữ liệu cũ.

## 3. Cài đặt quản trị mới (`db/settings.py` REGISTRY, nhóm `broker`, `MENU_OF` = `broker`)

| Khoá | Kiểu | Mặc định | Khoảng | Nhãn |
|---|---|---|---|---|
| `ADMIN_QUIET_DAYS` | int | 7 | 1–90 | Im bao lâu thì cần chú ý (ngày) |
| `ADMIN_LEAD_REPLY_HOURS` | int | 24 | 1–168 | Hạn phản hồi khách TrueNest (giờ) |
| `ADMIN_VIEWING_STALE_HOURS` | int | 24 | 1–168 | Lịch xem quá giờ chưa ghi kết quả (giờ) |
| `ADMIN_REVIEW_MIN_COUNT` | int | 3 | 1–50 | Số lượt chấm tối thiểu để xét điểm thấp |
| `ADMIN_PREMIUM_SOON_DAYS` | int | 3 | 1–14 | Premium sắp hết khi còn (ngày) |

Ngưỡng điểm thấp 3,0 là hằng số `LOW_RATING_AVG = 3.0` trong module (chờ Khanh, câu hỏi Q3).
Đổi qua `PUT /api/admin/settings` như mọi khoá khác (có nhật ký). Lượt 1 phải chạy lại `tests/acceptance/admincfg`
và `tests/test_v3_admin.py` (thêm khoá có thể chạm test đếm khoá).

## 4. Module `db/admin_brokers.py` (lớp dữ liệu, không biết HTTP)

- `FLAG_CODES = ("debt","quiet","reports","outside_group","missed_lead","deal_gap","stale_viewing","low_rating","premium_ending")`.
- `rows(now=None, path=None) -> list[dict]`: một dòng mỗi MG trong `brokers`, sắp `last_active_at` giảm dần rồi
  `broker_id` tăng. Khoá mỗi dòng: `broker_id, name` (display_name → name → username → id), `username, phone,
  tier` (`premium|trial|free`), `tier_expires_at, joined_at, last_active_at, listings_open` (status ∈
  `db.broker_page.OPEN_STATUSES`), `listings_total` (mọi status trừ `draft`, `deleted`), `listings_new_7d`
  (created_at ≥ now−7 ngày, trừ draft), `sends_30d` (`share_pages.sent_confirmed_at` ≥ now−30 ngày,
  `cancelled_at IS NULL`), `clients` (dòng `clients` của MG, trừ id bắt đầu `renter-client:`),
  `viewings_booked_30d` (viewings created_at ≥ now−30 ngày, status ≠ cancelled), `viewings_done_30d` (status=done,
  scheduled_at ≥ now−30 ngày), `deals` (số dòng `deals`; huỷ deal là xoá dòng), `flags` = danh sách
  `{"code","label_vi","tone","n"}` theo thứ tự FLAG_CODES.
- Mọi số đếm làm bằng câu SQL gom theo `broker_id` (GROUP BY), KHÔNG lặp truy vấn theo từng MG, trừ `overdue_fees`
  chỉ cho ứng viên nợ.
- `detail(broker_id, now=None, path=None) -> dict|None` (§5.2), `chart(broker_id, now=None, path=None) -> dict` (§5.3).
- Dấu 4 lượt 1: luôn tắt, `group` của chi tiết = `"unknown"`, `flags_ready.outside_group = false`.

## 5. API (`webapp/api_admin.py` + route trong `webapp/server.py`, trước mọi route `/api/admin/{x}` chung nếu có)

Cùng khuôn các API admin khác: không initData ký → 401 `unauthorized`; không phải `config.is_admin` → 403
`not_admin` (kể cả MG thường có initData hợp lệ). Phiên bot ops dùng được (đường `/api/admin/` đã nằm trong
`ops_allowed`). KHÔNG lộ dữ liệu khách: không tên, số điện thoại, ghi chú, id khách, `client_name` của viewings/deals,
tên khách TrueNest; chỉ số đếm.

### 5.1 `GET /api/admin/brokers?filter=&q=&offset=&limit=`
- `filter` ∈ `all` (mặc định) | `active` (last_active ≤ 7 ngày, hằng số, khớp ô «Hoạt động 7 ngày») | `attention`
  (≥ 1 dấu) | `premium` (tier = premium). Giá trị khác → 400 `bad_field`.
- `q`: bỏ dấu tiếng Việt + không phân biệt hoa thường, khớp chuỗi con của name/display_name/username; nếu `q` có
  ≥ 3 chữ số thì khớp chuỗi con của các chữ số trong `phone` (bỏ khoảng trắng/chấm; `+84` → `0`).
- `limit` mặc định 50, kẹp 1–200; `offset` ≥ 0; không phải số → 400 `bad_field`.
- Trả 200:
  `{"totals": {"all","active_7d","premium","premium_soon","trial","attention"}, "counts_by_flag": {code: n},
  "flags_ready": {code: bool}, "settings": {"quiet_days","lead_reply_hours","viewing_stale_hours","review_min_count",
  "premium_soon_days"}, "filter", "q", "offset", "limit", "total", "items": [dòng §4 bỏ `phone`→ giữ `phone`
  (số MG, không phải khách)]}`.
- `totals` tính trên TOÀN BỘ MG (không theo filter/q); `total` = số dòng khớp filter + q; `items` = lát
  `[offset, offset+limit)` theo thứ tự §4.

### 5.2 `GET /api/admin/brokers/{id}`
- id không phải số hoặc không có → 404 `not_found`.
- 200: `{"broker": {mọi khoá của dòng §4 + "listings_new_30d", "channels": ["telegram", "zalo"?, "whatsapp"?]
  (telegram luôn có; zalo/whatsapp khi có `bridge_sessions` kênh đó), "debt": {"count","total_vnd",
  "oldest_overdue_days"}, "reports_open", "rating": {"avg","n"}, "deal_gaps", "missed_leads", "stale_viewings",
  "group": "in"|"out"|"unknown"}, "flags": [...], "links": {"timeline": "/admin/timeline/broker/<id>",
  "reviews": "/admin/reviews/<id>"}}`.

### 5.3 `GET /api/admin/brokers/{id}/chart`
- 200: `{"days": 30, "dates": [30 ngày "YYYY-MM-DD" theo giờ Việt Nam (db.vntime), cũ → mới, phần tử cuối = hôm nay
  VN], "series": {"new_listings": [30 số], "sends": [30 số], "viewings_booked": [30 số]}}`. Nguồn:
  `tg_listings.created_at` (trừ draft), `share_pages.sent_confirmed_at`, `viewings.created_at` (trừ cancelled).
- 404 như 5.2.

### 5.4 Hiệu năng
500 MG (mỗi MG ~10 căn, 5 lịch, 3 lần gửi, 2 deal, 3 lượt chấm, 1 báo sai, 2 lead) trên SQLite: một lần
`GET /api/admin/brokers` (sau một lần khởi động) < 1 giây; `db.admin_brokers.rows` < 1 giây.
Cần chỉ mục: `listing_reports(broker_id, reviewed)` (đã có), `share_pages(broker_id)` (đã có),
`send_queue(kind, broker_id)` (thêm nếu đo thấy cần), `renter_broker_review(broker_id, created_at)` (đã có).

## 6. Màn v3

- Tệp mới `webapp/static/v3/pages-admin-brokers3.js`, đăng ký ĐÚNG hai route `/admin/brokers`,
  `/admin/brokers/:id`. Nạp trong `v3/index.html` SAU `pages-pick.js`, TRƯỚC `pages-admin3.js` (để `/admin/:group`
  không bắt `/admin/brokers`) và trước mọi `pages-*.js` v2; tên `pages-admin-brokers3` có trong `BROKER_ONLY`.
- `api2.js`: `API.adminBrokers(params)`, `API.adminBroker(id)`, `API.adminBrokerChart(id)`; trang không tự `fetch`.
- Hub `/admin` (`pages-admin3.js`): nhóm «Môi giới» có dòng «Danh sách môi giới» → `/admin/brokers`, phụ đề
  «N môi giới · M hoạt động» lấy từ lần gọi đã có hoặc bỏ phụ đề (không thêm lần gọi bắt buộc cho hub).
- Danh sách 390px: tiêu đề «Môi giới», 4 ô số liệu «Tổng môi giới», «Hoạt động 7 ngày», «Premium» (phụ: «k sắp hết
  hạn · t dùng thử»), «Cần chú ý»; ô tìm `data-brokers-q` (gõ xong 300 ms gọi lại API với `q`); 4 chip
  `data-filter="all|active|attention|premium"` kèm số; dòng kiểu chat (avatar chữ cái, tên, «x giờ trước · Gói»,
  huy hiệu dấu hoặc kênh), cột phải số căn đang đăng; chạm dòng → `/admin/brokers/<id>`; câu ghi chú cuối giải thích
  nhãn. Rỗng: «Chưa có môi giới nào». Tìm không thấy: «Không tìm thấy». Cuộn tới cuối tải thêm trang kế (offset).
- Khổ rộng (≥ 900px, `@media (min-width: 900px)` với lớp bắt đầu `adm-brokers` trong CSS v3): bảng 10 cột như ảnh
  20/21 (Môi giới, Gói, Hoạt động cuối, Đăng/tổng, Mới 7 ngày, Gửi khách, Khách, Lịch đặt/xem, Deal, Cảnh báo); chi
  tiết 2 cột như ảnh 22/23.
- Chi tiết: đầu thẻ (avatar, tên, @username, «Tham gia dd/mm/yyyy · n ngày»), pill gói + pill nhóm thử nghiệm
  (ẩn khi `group = unknown`), thanh «Cần chú ý: …» khi có dấu, khối Điện thoại / Kênh dùng / Hoạt động cuối,
  8 ô số liệu («Căn đang đăng», «Căn mới 7 ngày», «Gửi khách», «Khách», «Lịch xem», «Deal đã chốt», «Nợ phí»,
  «Bị báo tin sai»), 3 biểu đồ cột 30 ngày (mỗi cột một phần tử `data-bar`, `role="img"` + `aria-label`), dòng
  «Dòng thời gian» → `/admin/timeline/broker/<id>`, «Đánh giá» → `/admin/reviews/<id>`. Hai dòng «Căn của môi giới»,
  «Khách của môi giới» CHƯA có màn: không hiện ở lượt 2 (Q5).
- Bốn trạng thái + 403 theo `tests/test_v3_admin.py` H2: khung xương; lỗi mạng «Thử lại» + `role="alert"`; 401
  «hết phiên» không Thử lại; 403 «chỉ dành cho quản trị» không Thử lại. Không nút đáy, không FAB, không tab dưới,
  không mã hex, không `fetch(`, `window.Telegram`, từ `location`, `/v2`.
- Deep link bot ops: nút web_app `<WEBAPP_URL>/v3/admin/brokers/<id>` (cùng kiểu `ops_signals_deal.timeline_url`);
  hàm `db.admin_brokers.detail_url(base, broker_id)`; lượt 2 gắn vào các tin ops đã nói về một MG (fee_overdue,
  deal_gap, report_wait) — mỗi tin thêm đúng 1 nút «Xem môi giới».
- Bản đồ trang (`docs/design/v3-page-map-2026-11-23.md`): thêm 2 dòng, số chạm 3/4 từ hub (qua Cài đặt › Quản trị),
  1 chạm từ bot ops.

## 7. Thứ tự lượt code

1. **Lượt 1** — `db/admin_brokers.py` (`rows`, 8 dấu có dữ liệu), 5 cài đặt, `touch_last_seen` + mini app + bot,
   `GET /api/admin/brokers`, màn danh sách v3 + dòng hub. Test xanh: `test_adminbrokers_api.py` (trừ phần chi
   tiết/biểu đồ), `test_adminbrokers_flags.py` (trừ `outside_group`), `test_adminbrokers_perf.py`,
   `test_adminbrokers_lastseen.py`, phần danh sách của `test_adminbrokers_ui.py`.
2. **Lượt 2** — `detail`, `chart`, hai API, màn chi tiết 2 khổ, nút deep link bot ops. Xanh nốt API + UI.
3. **Lượt 3** — dữ liệu thiếu: bảng `broker_group_status` + ghi từ GROUPGATE (sau khi GROUPGATE lên main), ghi
   `touch_last_seen` ở nhánh ảnh cầu, và (nếu Khanh chọn Q2) ghi «không có căn hợp» của MG cho lead.
   Test `test_adminbrokers_flags.py::test_outside_group_*` đang SKIP «CHỜ GROUPGATE» tới khi `core/group_gate.py`
   có trên main; sau đó phải xanh.

## 7b. Test chấp nhận (123 test; trên main 9e32f4f8: 114 đỏ đúng lý do, 3 skip chờ GROUPGATE, 6 xanh là lưới chặn)
- `adminbrokers_harness.py`: DB tạm mỗi test, gieo dữ liệu bằng SQL trên bảng có sẵn, máy chủ thật trong luồng.
- `test_adminbrokers_flags.py`: 9 dấu, mỗi dấu bật/tắt đúng biên (vd. im đúng 7 ngày tắt, 7 ngày + 1 giây / + 1 phút
  bật), theo cài đặt, thứ tự huy hiệu.
- `test_adminbrokers_api.py`: 401/403/200, khuôn trả, ô tổng khớp danh sách, lọc, tìm (bỏ dấu, số điện thoại),
  phân trang, chi tiết, biểu đồ 30 điểm theo ngày VN, không lộ tên/số khách, 5 cài đặt có mặc định, `detail_url`.
- `test_adminbrokers_perf.py`: 500 MG — `rows()`, danh sách, lọc, tìm, chi tiết, biểu đồ mỗi lần < 1 giây.
- `test_adminbrokers_lastseen.py`: `touch_last_seen` 5 phút, mini app ghi, initData sai không ghi, bot và nhánh ảnh
  cầu dùng chung hàm.
- `test_adminbrokers_ui.py`: tệp/route/thứ tự nạp, cổng tĩnh (hex, fetch, Telegram, location, FAB), API trong
  api2.js, CSS khổ rộng, dòng hub, nội dung danh sách + chi tiết, chip lọc gọi máy chủ, 4 trạng thái + 403, không nút đáy.
- Xanh trên main (lưới chặn, phải giữ xanh): 3 × 401 khi thiếu initData, 2 × 404 id lạ, initData sai không ghi
  last_seen.

## 8a. Khanh đã quyết 05/12 (thay mục 8 bên dưới)
- Q1 «Bỏ lỡ khách» = 24 giờ không phản hồi; Q6 chỉ xét khách trong 30 ngày gần nhất.
- Q2 THÊM nút «Không có căn hợp» cho môi giới (làm ở lượt 3; câu chữ nút chờ Khanh duyệt nguyên văn). Tới lúc đó lead
  mà MG bấm «không có căn» vẫn bị tính bỏ lỡ.
- Q3 «Đánh giá thấp» = trung bình dưới 3,0 sao, tối thiểu 3 lượt trong 90 ngày.
- Q4 «Lịch xem bỏ dở» = quá 24 giờ sau giờ hẹn mà chưa xác nhận hoặc chưa ghi kết quả.
- Q5 Màn chi tiết ẩn phần «Căn/Khách của môi giới».
- Ngưỡng lưu trong cài đặt quản trị, đổi được (mục 3).
- Ghi chú code lượt 1: ô tìm theo số điện thoại khớp ĐẦU hoặc CUỐI số (không khớp giữa số): test chấp nhận
  `"8899"` chỉ ra MG có số kết thúc bằng 8899, không ra số 0905888999 chứa 8899 ở giữa; mục 5.1 ghi «chuỗi con» là chưa đúng.
  Ứng viên «nợ phí» còn lọc thêm `closed_at` quá hạn ân hạn (điều kiện cần của `overdue_fees`) để 500 MG dưới 1 giây.

## 8. Câu hỏi cần Khanh quyết (đã trả lời ở 8a)
- Q1 X giờ cho «bỏ lỡ khách»: đề xuất 24 giờ (cài đặt `ADMIN_LEAD_REPLY_HOURS`).
- Q2 MG xem lead mà không có căn hợp: hiện không ghi gì → bị tính «bỏ lỡ». Thêm nút «Không có căn hợp» (ghi một dòng
  phản hồi rỗng) hay chấp nhận?
- Q3 Điểm thấp: trung bình < 3,0 với tối thiểu 3 lượt trong 90 ngày?
- Q4 Lịch bỏ dở: quá 24 giờ sau giờ hẹn mà còn «chờ xác nhận»/«đã hẹn»?
- Q5 «Căn của MG» / «Khách của MG»: làm màn mới (cần mẫu) hay bỏ khỏi chi tiết?
- Q6 Cửa sổ 30 ngày cho bỏ lỡ khách và lịch bỏ dở (cũ hơn thì thôi báo)?
