# PILOTBUG 06/12 — đặc tả code (Khanh duyệt mẫu + câu chữ 06/12)

Nguồn câu chữ DUY NHẤT: `ui/mock-pilotbug-2026-12-06/cau-chu.md` (bản commit 8d2ec966, Khanh duyệt NGUYÊN VĂN, kể cả 12 quyết
định Q1–Q12 đều chọn cột «Đề xuất»). Mẫu ảnh: `ui/mock-pilotbug-2026-12-06/png/` + tuyến mẫu `mock.js` (bố cục, lớp CSS).
KHÔNG dùng `cho-duyet-huong-dan.md` (chưa duyệt). Không tự đặt câu mới cho môi giới; thiếu câu nào thì dừng và hỏi.

Luật chung: CLAUDE.md của repo (token màu, 4 trạng thái, nút đáy tự vẽ, BackButton, ≤ 2 chạm, kiến trúc 4 tầng: giao diện
không `fetch` trực tiếp, mọi gọi qua `webapp/static/v2/api2.js`). Mọi thời gian theo giờ Việt Nam (UTC+7); mọi hàm có luật thời
gian nhận `now_ts` để test giả đồng hồ. Chỉ Telegram (tin hệ thống không qua cầu Zalo/WA).

## Dữ liệu (lượt A)

- `pilot_bug_reports`: id, broker_id, category (9 khoá: bot_read, photo, match, viewing, app, silent, bridge, pay, other),
  text (5–2000 ký tự sau strip), photos (JSON, tối đa 3), source ('webapp' | 'bot'), screen (đường dẫn màn, chỉ webapp),
  last_bot_msg (JSON {at, text} — tin bot gửi gần nhất cho môi giới, lấy từ nhật ký PILOTLOG `db/pilot_log.py`),
  recent_actions (JSON tối đa 5 dòng {at, what} trong 30 phút trước, từ `intake_events` + màn đã mở nếu có),
  version (chuỗi phiên bản app đang có sẵn ở máy chủ; không có thì git hash ngắn đọc lúc khởi động), status ('new' | 'doing' |
  'fixed' | 'notbug'), admin_note, created_at, updated_at, notified_at, notify_error. Trần: 20 báo lỗi/môi giới/ngày VN.
- `pilot_feedback`: broker_id, day (1|3|7), question ('F1'..'F6'), choice (khoá nút hoặc NULL), text (tự do, ≤ 1000),
  asked_at, answered_at; UNIQUE(broker_id, day, question). «Chưa trả lời» = asked_at có, answered_at NULL.
- `pilot_group_drafts`: id, source ('bug' | 'thongbao'), bug_id, text, status ('draft' | 'sent' | 'dropped'), created_at, sent_at, error.
- Cờ thông báo mới `notify_pilot` (mặc định bật) trong `NOTIFY_PREFS` + nhãn N4 «Nhắc việc dùng thử».
- Tin nhắc ngày 1/3/7 dùng `reminder_log` (claim kind 'pilot_nudge', ref_id = broker_id, window_key = 'd1'|'d3'|'d7';
  `mark_sent` khi Telegram nhận, `mark_failed`/`skipped_blocked` khi lỗi) — mỗi ngày tối đa 1 tin dùng thử.

## core/pilot_progress.py (lượt A)

- T8 đo được (Q2): query `SELECT COUNT(*), MIN(answered_at) FROM pilot_feedback WHERE broker_id = ? AND answered_at IS NOT NULL`,
  đơn vị «câu». Tổng đo được = 15. Tên/how của T8 ở màn Quản trị giữ kiểu quản trị (ngắn, tự viết), tên cho môi giới theo cau-chu mục 1.
- Thêm trường cho môi giới vào mỗi Task: broker_label, broker_how, action_label, action ('/đường-dẫn' | 'bot' | 'startgroup')
  — đúng bảng cau-chu mục 1. Không tạo bộ đếm thứ hai: route môi giới gọi `detail(broker_id)`.
- Hàm `nudge_pick(marks)`: tối đa 3 việc chưa làm theo thứ tự cố định Q8: T1, T2, T3, T4, T5, T7, T11, T6, T10, T15, T9, T12
  (không bao giờ T8, T13, T14).

## API (lượt A, `webapp/api_*.py` + `webapp/server.py`)

- `GET /api/pilot/me` — chỉ của chính người đăng nhập (initData). Chế độ dùng thử tắt → `{on: false}` (màn vẽ ảnh 08).
  Bật → `{on, checked_at, done, total: 15, tasks: [{code, label, how, action_label, action, status, count, unit, first_at}]}`
  (không có errors/replies/funnel/username của ai). Trang chính lấy `pilot: {on, done, total}` qua API sẵn có của hub
  (thêm khoá vào `/api/today` hoặc `/api/profile`, chọn chỗ ít tốn nhất) để vẽ dòng «Việc cần thử · x/15 việc» (Q1).
- `GET /api/bugs/meta` → 9 danh mục (khoá, tên, dòng phụ) + 4 trạng thái — một nguồn cho bot và web.
- `POST /api/bugs` {category, text, screen, photos} → `{id}`; 400 có error_vi khi sai; 429 khi quá trần ngày. Ảnh: dùng lại đường
  tải ảnh sẵn có của mini app (đường tải bill ở `pages-pay.js`/API pay), tối đa 3.
- `GET /api/bugs/mine`, `GET /api/bugs/mine/{id}` (của người khác → 404).
- Quản trị (kiểm admin như `/api/admin/pilot`): `GET /api/admin/bugs?status=`, `GET /api/admin/bugs/{id}`,
  `PUT /api/admin/bugs/{id}` {status, note}. Đổi sang 'fixed' → xếp tin B7 cho môi giới + nháp G1 cho Khanh qua bot ops;
  'notbug' → tin B8 (Q4). Gửi lỗi tới môi giới → O4 về ops. `GET /api/admin/pilot/{id}` thêm `bug_reports` + `feedback`.
- Báo lỗi mới (cả bot và web) → O1 về bot ops (`tgkit/admin_notify.py send_ops_sync`), nút «Mở báo lỗi» mở `/v3/admin/bugs/{id}`,
  «Đang xử lý» đổi trạng thái → O2. Dòng O3 thêm vào bản tin sáng ops (`tgkit/ops_report.py`).
- OPSLOG (đã trên main từ c28944b7): mọi tin gửi bot ops bọc trong `tgkit.admin_notify.event_scope(kind=..., ref=..., level=...)`
  để `ops_events` ghi đúng loại: O1 kind 'bug_report' ref 'bug:{id}' kèm broker_id; O2/đổi trạng thái kind 'bug_status';
  G1/G2 kind 'group_draft'; G4/G5 kind 'group_post'. Dùng helper sẵn có, không ghi bảng trực tiếp.

## Bot (lượt B)

- `/baoloi` trong menu lệnh + `account/help_commands.py` (B1). Luồng B2→B3→B4, huỷ B5, chờ mô tả 10 phút (Q7); hết hạn thì bỏ, không
  nhắn, tin sau đọc bình thường. Đang chờ mà gửi ẢNH → B6, ảnh KHÔNG đi vào luồng đọc căn (Q3). Đang chờ mà gõ lệnh khác → huỷ chờ,
  lệnh chạy bình thường. Báo lỗi từ bot: source 'bot', không có screen.
- Gửi B7/B8 khi máy chủ xếp (đường tin web→bot sẵn có, OUTBOXFAST).
- Nhắc ngày 1/3/7 (mục 3 cau-chu): ngày N = ngày lịch VN thứ N sau ngày môi giới mở Daisy lần đầu (cùng mốc `opened_at` của
  pilot_progress). Gửi lúc ≥ 10:00 VN ngày đó (Q9); bot chết qua 10:00 thì gửi khi chạy lại CÙNG ngày, sang ngày khác thì bỏ (không
  gửi bù). Điều kiện: chế độ dùng thử bật, môi giới thuộc danh sách thành viên của pilot_progress, `notify_pilot` bật, giờ yên lặng của
  môi giới không phủ lúc gửi (phủ thì gửi khi hết giờ yên lặng nếu còn trong ngày). N1 khi còn việc (3 việc từ `nudge_pick`), N2 khi
  đủ 15. Câu hỏi đầu của ngày đi CHUNG tin (ngày 1/3: F1; ngày 7: F3); nút = nút trả lời + «📱 Mở Việc cần thử» (startapp `viecthu`)
  + «🔕 Tắt thông báo này» (N3, tắt `notify_pilot`). Trả lời một câu → gửi câu kế ngay (1/3: F1→F2; 7: F3→F4→F5→F6) rồi F8.
  «✍️ Gõ câu trả lời» → F7, chờ chữ 10 phút. Lưu `pilot_feedback`.
- Tin nhóm (mục 5): G1 sau 'fixed', G2 sau lệnh ops `/thongbao <nội dung>`; nút «Gửi vào nhóm» / «Sửa chữ» (G3, câu kế tiếp của
  Khanh thay bản nháp) / «Bỏ» (G6). Gửi bằng bot môi giới Daisy vào nhóm cổng (GROUPGATE) → G4 / G5. Không nêu tên người báo (Q11).
  `core/group_intake.py` `_is_gate_group` GIỮ NGUYÊN (bot không đọc/không trả lời trong nhóm).

## Giao diện v3 (lượt C)

- Tách dựng dòng việc + ô số liệu + khung xương của `pages-admin-pilot3.js` thành một tệp dùng chung (ví dụ `pilot-rows3.js`),
  cả `/admin/pilot/:id` và `/trial` gọi; một kiểu dòng (ảnh 02–08, 21b).
- Route: `/trial`, `/report`, `/report/new?cat=`, trạng thái đã gửi (ảnh 15, thay trang bằng `App.replace`), `/report/mine`,
  `/report/mine/:id`, `/admin/bugs`, `/admin/bugs/:id`; mục «Môi giới báo lỗi» + «Phản hồi» trong `/admin/pilot/:id` (ảnh 21b);
  dòng ở trang chính (chỉ khi `pilot.on`), Cài đặt, Trợ giúp, Quản trị. startapp `viecthu` → `/trial`, `baoloi` → `/report`.
- Đủ 4 trạng thái mỗi màn tải dữ liệu (đang tải, rỗng, lỗi mạng, 401); nút đáy theo ảnh (mờ khi ô mô tả trống; «Gửi lại» khi lỗi gửi,
  nội dung giữ nguyên); `showConfirm` không cần (không có thao tác không hoàn tác được phía môi giới). Màu chỉ token.
- Cập nhật `docs/design/v3-page-map-2026-11-23.md` (route mới + số chạm).

## Chốt thêm sau khi viết test (06/12)

- Khoá JSON: `/api/bugs/meta` → `{categories: [{key, name, sub}], statuses: [{key, name}]}`; `/api/bugs/mine` → `{items: [...]}`;
  `/api/admin/bugs` → `{items: [...], counts: {new, doing, fixed, notbug, all}}`; mỗi item có id, broker_id, broker_name (chỉ quản trị),
  category, category_name, text, status, status_name, source, created_at, photos (số ảnh hoặc danh sách URL đã ký).
- `/api/pilot/me`: `on` = chế độ dùng thử đang bật; không xét thành viên nhóm (cổng nhóm đã chặn người ngoài). Tin nhắc 1/3/7 vẫn chỉ
  gửi thành viên trong danh sách của pilot_progress.
- Q4 dùng câu B8 (cau-chu ghi nhầm «B9», đã sửa — không đổi câu nào).
- G1 «{một dòng tóm tắt}»: dòng đầu của ghi chú quản trị (≤ 120 ký tự); ghi chú trống thì bỏ cả đoạn « — {tóm tắt}». Khanh sửa bằng «Sửa chữ».
- «Sửa chữ» (G3): bot ops chờ tin chữ kế tiếp của Khanh trong chat ops 10 phút, thay bản nháp, gửi lại bản nháp kèm 3 nút.
- `/thongbao <nội dung>` (G2) là lệnh của BOT OPS (khác bot môi giới, nơi `/thongbao` là cài đặt thông báo — không đụng lệnh đó).
  Không có nội dung → bot ops trả «Gõ /thongbao kèm nội dung tin.» (câu kỹ thuật cho Khanh, không tới môi giới).
- O2 (nút «Đang xử lý» trong O1) đi qua đường nút ops sẵn có (OPSACT); đổi trạng thái như PUT 'doing', không nhắn môi giới.
- O3: một dòng trong bản tin sáng ops (`tgkit/ops_report.py`), chỉ khi có báo lỗi 'new' hoặc 'doing'.
- `tests/test_pilottrack_06_12.py` đang khẳng định «T8 không đo, tổng 14»: lượt A được phép sửa đúng các assert đó theo Q2 (15).

## Lượt D (sau A/B/C, không chặn giờ mời) — T13 báo căn sẵn có khi nhập khách

Theo cau-chu mục 8 (M1 + câu T13 mới). Tạo/sửa khách đủ khu vực + giá + số phòng ngủ → tính danh sách căn phù hợp bằng hàm của
`/clients/:id/matches`, claim `reminder_log` kind 'listing_match' (ref_id = listing_id, window_key = client_id — CÙNG khoá với tin căn
mới để một cặp chỉ báo một lần), gửi M1, mark_sent/mark_failed như T13FIX (c314f54d). Đường tạo/sửa khách cả bot lẫn web.

## Test

Test chấp nhận ở `tests/acceptance/pilotbug/` viết TRƯỚC code (người viết test không viết code). Mỗi tệp chạy < 30 giây.
Giả đồng hồ cho ngày 1/3/7: ngày 0/1/2/3/7/8, 09:59/10:00 VN, đã gửi hôm nay thì không gửi lần hai, bỏ lỡ hôm qua thì không gửi bù.
