# SPONSOR1 — đặc tả kỹ thuật đợt 1: credit quảng cáo phía môi giới (07/12/2026)

Nguồn: `docs/research/sponsored-credit-2026-12-07.md` (mục 3.3, 4.2, 9, 10, 12, 14, 15 — mục số lớn thắng),
đề bài `docs/research/sponsor-credit-1-de-bai-07-12.md`, mẫu duyệt `ui/mock-sponsor-2026-12-07/` ảnh 06, 07, 08, 09,
12, 14a–d, 15, 23. Test chấp nhận (Opus viết, Codex KHÔNG sửa/skip/xfail): `tests/acceptance/sponsor_credit_1/`.

**Không làm đợt này:** ô tích khách, mục riêng trang khách, nút SC1, màn chọn căn, giữ/trừ khi gửi, job nhả, SC7/SC12/SC13
trong bot. Không sửa `deploy/vps/ops_bot/*`, `renter/*`, router v3 ngoài một dòng đăng ký trang.

## 0. Số đo nền (đọc code 07/12, nhánh này sau merge origin/main 72a63b2d)
- Bill phí: `webapp/server.py` `Handler._pay_bill` (POST /api/pay/bill, ảnh thô, kiểm Content-Type/độ dài/PIL verify,
  `fee_bill_lock`, KHÔNG AI). Gửi ops: `account/fee_bill.send_overdue_bill` → `admin_notify._post_photo(OPS_BOT_TOKEN, …)`,
  nút `bill:<env>:confirm|reject:<id>.<token>`; hỏng thì bot môi giới, nút `pay:confirm|reject:<id>.<token>`.
- Bot ops (`deploy/vps/ops_bot/ops_bot.py:623` BILL_RE, id `[A-Za-z0-9:_-]{1,48}`) gọi `tgkit/ops_report.py bill-confirm
  ID TOKEN` → `account/admin_billing.decide_bill(action, id, token)`; `notice` trả về được xếp vào outbox
  (`admin_action_notice`), bot MG gửi. Nút dự phòng của bot MG (`account/feat_payment._bill_decision_cb`) gọi cùng hàm.
  ⇒ **Nạp credit dùng mã bill `credit:<topup_id>`**: `decide_bill` rẽ nhánh theo tiền tố như `many:` đang làm; bot ops và
  ops_report không phải sửa.
- Thông tin chuyển khoản: `webapp/api.py _pay_transfer_info(broker_id)` (dùng lại nguyên).
- Cài đặt: `db/settings.py` SPECS nhóm `money`, `MENU_OF`; PAYSAFE đọc duy nhất ở `db/gate.payment_safe_mode()`.

## 1. Câu chữ (một chỗ: `account/sponsor_text.py`; trang JS chép nguyên văn, test so hai bên)
Tên hằng/chỗ trống dùng trong test: `TOPUP_INTRO` ({gia}), `SC10` ({mg},{so_tien},{n}), `SC11` ({n},{tong}), `CLOSED_TITLE`, `CLOSED_BODY`, `WAIT_TITLE`, `SEND_BTN`, `PICK_TITLE`, `PICK_SUB`, `ADMIN_CONFIRM_ON`, `ADMIN_CONFIRM_OFF`, `TOPUP_REJECTED`. API JS: `API.credit()`, `API.creditTopup(amount, file)` trong `webapp/static/v2/api2.js`.
Đã duyệt (nguyên văn, mục 14/15 + ảnh mẫu):
- `TOPUP_INTRO` SC9: «Nạp credit quảng cáo: 1 credit = quảng cáo 1 căn tới 1 khách đang chờ = {giá} ₫. Credit không hết hạn.»
- `TOPUP_TITLE` «Nạp credit quảng cáo» · `TRANSFER_HEAD` «Chuyển khoản tới» · `PICK_TITLE` «Chọn ảnh chuyển khoản» ·
  `PICK_SUB` «Chỉ 1 ảnh chụp màn hình giao dịch.» · nút đáy `SEND_BTN` «Gửi ảnh chuyển khoản» · dòng mốc «{n} căn».
- Màn chờ (ảnh 08): `WAIT_TITLE` «Đã gửi ảnh chuyển khoản, chờ duyệt», nhãn «Chờ duyệt», bước 1 «Đã gửi ảnh chuyển khoản» /
  «{số tiền} ₫ = {n} credit», bước 2 «Chờ bên em duyệt» / «Duyệt xong em nhắn {pn} ngay trong bot.», bước 3
  «Credit được cộng» / «Số dư hiện ở Hồ sơ, dòng Credit quảng cáo.», gợi ý «Trong lúc chờ duyệt, {pn} vẫn quảng cáo căn
  bằng số dư hiện có.», nút đáy «Về trang chính». ({pn} = đại từ MG; mẫu ghi «anh/chị» là giá trị dự phòng.)
- Màn đóng (ảnh 14b): `CLOSED_TITLE` «Chưa mở nạp credit», `CLOSED_BODY` SC13 «Hiện TrueNest chưa mở quảng cáo căn ạ.»,
  nút trong nội dung «Về trang chính».
- Bot ops SC10: «💳 Yêu cầu nạp credit: {MG} · {số tiền} ₫ = {n} credit.» nút «Duyệt» / «Từ chối» (ảnh 12).
- Tin MG sau duyệt SC11: «Đã cộng {n} credit quảng cáo. Số dư: {tổng}.» (tổng = số dư khả dụng sau khi cộng).
- Hồ sơ SC8: tiêu đề nhóm «Quảng cáo căn», dòng «Credit quảng cáo: {n}» (ảnh 06).
- Quản trị SA1: nhãn «Căn tài trợ», giúp «Bật thì môi giới gửi được căn tài trợ cho khách đã đồng ý nhận; tắt thì ẩn mục
  tài trợ và không trừ credit của căn chưa được mở.»; «Giá căn tài trợ»; «Nạp tối thiểu»; tiêu đề nhóm con «Căn tài trợ».
- SC5 ngắn: «Thiếu {trường}» (UI/bot thêm «⚠ » phía trước); nhiều trường nối «, »; ảnh ghi «ảnh (cần 3)».

**Khanh DUYỆT 07/12 (popup, cả ba câu đề xuất dưới đây, nguyên văn; trước đó đánh dấu `# CHO DUYET` trong `sponsor_text.py`):**
- `TOPUP_REJECTED` (tin MG khi Từ chối): «{Pn} kiểm tra lại giúp em nhé, em chưa thấy tiền nạp credit về 😅 {Pn} gửi lại
  ảnh chuyển khoản giúp em 📸» + nút «Nạp credit» mở `/v3/credit`.
- `ADMIN_CONFIRM_ON` «Bật căn tài trợ? Môi giới sẽ nạp được credit quảng cáo.» · `ADMIN_CONFIRM_OFF` «Tắt căn tài trợ?
  Màn nạp credit sẽ ẩn; số dư của môi giới giữ nguyên.»
- `PAYSAFE_BODY` (màn nạp khi PAYSAFE bật): chỉ tiêu đề «Chưa mở nạp credit», thân rỗng.

## 2. Dữ liệu — `db/sponsor_credit.py` (tạo bảng trong `db.init_db()`, idempotent)
```
sponsor_credit_ledger(id INTEGER PRIMARY KEY AUTOINCREMENT, broker_id INTEGER NOT NULL,
  delta INTEGER NOT NULL CHECK(delta <> 0),
  kind TEXT NOT NULL CHECK(kind IN ('grant','topup','spend','adjust')),
  ref TEXT, actor TEXT, note TEXT, created_at REAL NOT NULL)
UNIQUE INDEX (kind, ref) WHERE ref IS NOT NULL
TRIGGER BEFORE UPDATE / BEFORE DELETE ON sponsor_credit_ledger → RAISE(ABORT, 'sponsor_credit_ledger is append-only')
sponsor_holds(id INTEGER PRIMARY KEY AUTOINCREMENT, request_id INTEGER NOT NULL, broker_id INTEGER NOT NULL,
  listing_id INTEGER NOT NULL, offer_key TEXT, held_at REAL NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('held','spent','released')), settled_at REAL, reason TEXT,
  UNIQUE(request_id, broker_id))
sponsor_topups(id INTEGER PRIMARY KEY AUTOINCREMENT, broker_id INTEGER NOT NULL, amount_vnd INTEGER NOT NULL,
  credits INTEGER NOT NULL CHECK(credits > 0), price_vnd INTEGER NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('pending','approved','rejected')),
  sent_at REAL NOT NULL, decided_at REAL, decided_by TEXT)
UNIQUE INDEX (broker_id) WHERE status = 'pending'
```
Hàm (mọi ghi trong `BEGIN IMMEDIATE`, trả dict, không gửi tin):
- `total(broker_id)` = SUM(delta) (0 khi chưa có dòng); `held_count(broker_id)`; `available(broker_id)` = total − held.
- `has_history(broker_id)` → có dòng sổ cái hoặc topup nào.
- `grant(broker_id, n, actor, note=None, ref=None)` n>0; `adjust(broker_id, delta, actor, note)` delta≠0, từ chối nếu làm
  `total` < `held_count` (`ValueError("below_held")`).
- `hold(request_id, broker_id, listing_id, offer_key=None)` → `{"ok":True,"hold_id"}` hoặc `{"ok":False,"reason":
  "no_credit"|"already_held"}`; kiểm `available ≥ 1` trong khoá; UNIQUE(request_id, broker_id) chống đôi.
- `spend(hold_id)` → held→spent + đúng 1 dòng `spend` (delta −1, ref `hold:<id>`) trong cùng giao dịch; gọi lại → `{"ok":
  False,"reason":"not_held"}`, không thêm dòng. `release(hold_id, reason)` → held→released, sổ cái không đổi; gọi lại → không đổi.
  (Đợt 1 chỉ có hàm + test; chưa nối luồng.)
- Nạp: `create_topup(broker_id, amount_vnd, credits, price_vnd, sent_at)` → id hoặc `None` khi đã có pending;
  `get_topup(id)`; `pending_topup(broker_id)`; `decide_topup(id, action, expected_sent_at, actor)` → atomic
  `UPDATE … WHERE id=? AND status='pending' AND sent_at=?`; thắng + confirm → thêm dòng `topup` (delta = credits, ref
  `topup:<id>`) cùng giao dịch. Trả `{"state": "approved"|"rejected"|"already"|"changed"|"not_found", "decided_now": bool,
  "broker_id", "credits"}`.
- `delete_topup` / sửa sổ cái: không có.

## 3. Điều kiện căn — `db/sponsor_rules.py` (thuần, bot = web, không gọi AI/mạng)
`listing_gaps(listing, now=None) -> {"ok": bool, "missing": [field…], "stale": bool, "price_warning": bool,
"inactive": bool}`:
- `missing`: theo thứ tự `REQUIRED_LISTING_FIELDS` qua `critical_missing_fields`, nhưng `photos` thêm khi
  `listing_photo_count < 3`; thêm `area_m2` (sau cùng) khi `parsed.area_m2` không phải số > 0. Không bắt điện/nước/phí QL.
- `stale`: `now − COALESCE(confirmed_at, updated_at) > SPONSOR_CONFIRM_DAYS*86400` (hằng số 14).
- `price_warning`: `db.descsrc.description_price_warning(listing) is not None`.
- `inactive`: `status not in AVAILABLE_LISTING_STATUSES`.
- `ok` = không cái nào ở trên.
`missing_text_vi(missing) -> str`: «Thiếu » + nối «, » các nhãn `listing_field_label(f)` viết thường chữ đầu, riêng
`photos` → «ảnh (cần 3)»; danh sách rỗng → «». Ví dụ `["photos","area_m2"]` → «Thiếu ảnh (cần 3), diện tích».
(Câu cho `stale`/`price_warning` chưa có — đợt 2 phải xin duyệt trước khi hiện.)

## 4. Cài đặt + cổng
- `db/settings.py` nhóm `money`, `MENU_OF` = `money`: `SPONSOR_ENABLED` bool False (nhãn/giúp SA1);
  `SPONSOR_PRICE_VND` int 5000, «₫», 1000–1 000 000; `SPONSOR_MIN_TOPUP_VND` int 50000, «₫», 10 000–10 000 000.
  Trang Quản trị › Tiền & gói theo ảnh 23: nhóm con «Thanh toán» (PAYSAFE) và «Căn tài trợ» (3 dòng), `showConfirm` khi
  đổi công tắc (câu mục 1).
- `db/gate.py`: `sponsor_enabled(path=None)` (chỗ DUY NHẤT đọc khoá), `sponsor_price_vnd()`, `sponsor_min_topup_vnd()`,
  `sponsor_topup_open()` = enabled và không PAYSAFE, `sponsor_topup_options()` → `[{"amount_vnd": m, "credits":
  m // price}, … ]` với m ∈ (min, 2·min, 4·min) (ảnh 07: 50k/100k/200k = 10/20/40).
- Grep chấp nhận: ngoài `db/settings.py`, `db/gate.py` và tests, không tệp `.py` nào chứa chuỗi `"SPONSOR_ENABLED"`.

## 5. API mini app (qua `api.js` → `TrueNestAPI`, không fetch trong trang)
- `GET /api/credit` (MG đã xác thực; 401 như mọi route): `{"available", "total", "held", "enabled", "topup_open",
  "closed_reason": null|"off"|"paysafe", "pending": null|{"amount_vnd","credits","sent_at"}, "pn"}` và CHỈ khi
  `topup_open`: `"price_vnd", "options", "transfer"` (= `_pay_transfer_info`). PAYSAFE bật → không có khoá giá/chuyển khoản.
- `POST /api/credit/topup?amount=<vnd>` thân = 1 ảnh thô (JPEG/PNG/WEBP), kiểm như `_pay_bill` (415/400/413, PIL verify,
  `consent_refusal`, `broker_write_refusal`), KHÔNG AI. Thứ tự từ chối: 401 → 403 `{"error":"sponsor_closed"}` khi
  `not topup_open` → 400 `bad_amount` khi amount không thuộc options → 409 `topup_pending` khi đã có pending → ảnh.
  Trong `fee_bill_lock("credit:<broker>")`: tạo topup (credits/price chụp lúc gửi), gửi ops qua hàm mới
  `account/sponsor_topup.send_topup_bill(broker_id, topup, raw)` (cùng cách `send_overdue_bill`: ops trước, bot MG dự
  phòng; caption SC10; nút «Duyệt» `bill:<env>:confirm:credit:<id>.<token>`, «Từ chối» `bill:<env>:reject:credit:<id>.<token>`,
  dự phòng `pay:confirm|reject:credit:<id>.<token>`; token = `admin_billing.bill_token(sent_at)`). Gửi hỏng → topup bị
  xoá khỏi trạng thái pending (đặt `rejected`, `decided_by='send_failed'`) và trả 503/502 như `_pay_bill`.
  Thành công 200 `{"ok":true,"state":"pending","amount_vnd","credits"}`.
- Hồ sơ: dữ liệu trang `/profile` thêm `"sponsor_credit": {"available": n, "show": bool}`; `show` = `enabled` hoặc
  `has_history`. Dòng có `›` mở `/credit` khi `topup_open` hoặc có pending; ngược lại dòng không mũi tên, không chạm.

## 6. Duyệt — `account/admin_billing.decide_bill`
Tiền tố `credit:` → `account/sponsor_topup.decide(action, topup_id, token)`: token sai/thời gian lệch → kind `changed`;
không thấy → `not_found`; đã xử lý → `already_rejected`/`already_paid` (chữ «Yêu cầu nạp này đã xử lý rồi.»). Thắng:
confirm → `{"ok":True,"kind":"confirmed","text":"Đã cộng credit.","notice": SC11}`; reject → notice `TOPUP_REJECTED`
kèm `reply_markup` nút «Nạp credit» (web_app `/v3/credit`). Hai lần bấm / hai tiến trình → chỉ một notice, một dòng sổ cái.
Duyệt vẫn chạy khi công tắc đã tắt hoặc PAYSAFE bật (tiền đã chuyển).
`tgkit/ops_report.py`: thêm `credit-grant BROKER N [NOTE]` và `credit-adjust BROKER DELTA NOTE` (in JSON, grant xếp
notice SC11 vào outbox, adjust không báo MG). Không sửa `ops_bot.py` (lệnh bot ops = việc sau).

## 7. Mini app `/v3/credit` (`webapp/static/v3/pages-credit.js` + `credit3.css` hoặc dùng `pay3.css`)
Tiêu đề «Nạp credit quảng cáo»; startapp `credit`. Bốn trạng thái: đang tải (14a), đóng (14b: `closed_reason` khác null
và không pending), lỗi mạng (14c), 401 (14d) — chữ lỗi/401 dùng chung của `/pay`. Đầy đủ (07/15): SC9, 3 mốc (mốc đầu
chọn sẵn, chọn bằng chạm cả dòng, `selectionChanged`), khối chuyển khoản (nút Chép), ô chọn ảnh, nút đáy «Gửi ảnh chuyển
khoản» (tắt tới khi có ảnh; đang gửi «Đang gửi ảnh…»). Có pending hoặc vừa gửi → màn chờ (08) với số tiền/credit của
pending, nút đáy «Về trang chính». Màu chỉ token; không fetch; không `window.Telegram`/`location`.
Hồ sơ (`pages-settings.js` route `/profile`): nhóm «Quảng cáo căn» với dòng icon + «Credit quảng cáo: N» (ảnh 06),
ẩn khi `show` false. Đếm chạm: Trang chính → Hồ sơ → Credit = 2. Cập nhật `docs/design/v3-page-map-2026-11-23.md`.

## 8. Test chấp nhận (tests/acceptance/sponsor_credit_1/) và lệnh
`python -m pytest tests/acceptance/sponsor_credit_1 --timeout=120 -q`; rồi tầng nhanh; rồi
`python -m pytest tests --ignore=tests/acceptance -n 4 --timeout=120` (sửa db.py/server.py/settings).
Không chạy trong `D:\TrueNest\TrueNestAssistant`.
