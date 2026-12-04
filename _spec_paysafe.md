# PAYSAFE: chế độ an toàn thanh toán + trang trả tiền Premium trên web (04/12/2026, main b2e40765)

Báo cáo bằng tiếng Việt. Đọc D:\TrueNest\codex_rules.md trước khi code.
Nguồn quyết định: Khanh 04/12 (qua điều phối) — trang web trả tiền LUÔN MỞ; công tắc + trang web làm ngay.
Lý do và sổ tay gốc: `docs/research/telegram-payments-stars-deep-2026-12-04.md` mục 9, 10, 11 (nhánh
`claude/suspicious-cohen-1340dd`). Phạm vi = **đợt 1** của sổ tay (bước 1–5). Đợt 2 (P4, P6, P8–P10, P12) và
BRIDGETIER (bước 6, nhánh chưa gộp) KHÔNG làm ở lượt này.

Test chấp nhận (không sửa, không xoá, không đánh xfail): `tests/test_paysafe.py` (bot, API, admin, mini app) và `tests/test_paysafe_web.py` (trang web).
Mọi câu mới nằm ở **hai chỗ duy nhất**: `db/paysafe_text.py` (bot, mini app, admin — đã có sẵn, KHÔNG sửa chữ)
và `TEXTS` trong `webapp/premium_page.py` (trang web — chép nguyên văn từ mục 5 dưới đây). Câu ở hai chỗ đó là
NHÁP chờ Khanh duyệt; test không ghim chữ, chỉ so với hằng số của hai chỗ đó. Không viết câu mới ở nơi khác.

## 1. Công tắc

- `db/settings.py` REGISTRY, ngay sau `PILOT_MODE`:
  `"PAYMENT_SAFE_MODE": _s("bool", False, "money", paysafe_text.ADMIN_LABEL_VI, paysafe_text.ADMIN_HELP_VI, money=True)`.
  Mặc định TẮT. Đọc như mọi cài đặt (DB > env > mặc định, cache 2 s), nên bật trong màn quản trị là bot +
  mini app đổi trong ~2 s, không restart. Đường lùi: env `PAYMENT_SAFE_MODE=1` trên VPS + restart.
- Một hàm duy nhất cho mọi chỗ hỏi: `db/gate.py`: `def payment_safe_mode(path=None) -> bool` =
  `bool(settings.get("PAYMENT_SAFE_MODE", path))`. Không chỗ nào khác đọc khoá này trực tiếp.
- Màn quản trị v3 `webapp/static/v3/pages-admin3.js`: icon (`shield` nếu có trong bộ icon v3, không thì icon gần
  nhất có sẵn) và câu xác nhận riêng trong `confirmText` giống nhánh `PILOT_MODE`. Hai câu xác nhận viết trong JS
  PHẢI giống hệt `paysafe_text.ADMIN_CONFIRM_ON_VI` / `ADMIN_CONFIRM_OFF_VI` (test so). v2 `pages-admin.js`: chỉ icon.

## 2. Khi công tắc BẬT (khi TẮT: mọi thứ y như main hiện nay — test có ca hồi quy)

| Bước sổ tay | Chỗ | Hành vi khi bật |
|---|---|---|
| 1 (P2) | `account/feat_premium.py` `premium_want_cb`, `premium_paid_cb` | Sửa tin thành `paysafe_text.R0_VI` + `menu_button_keyboard()`. Không tạo `premium_requests`, không báo admin, không hiện chuyển khoản. Tin cũ còn nút vẫn trả lời êm. |
| 2 (P1) | `_plans_text`, `_plans_kb` (dùng cho `/premium` và `premium:plans`) | Văn bản HTML: dòng trạng thái (`R1_FREE_VI` / `R1_PREMIUM_VI` với `{date}` = `tier_expires_at` dd/mm/yyyy giờ VN / `R1_PREMIUM_NODATE_VI` khi không có ngày; `{pn}` viết hoa chữ đầu như code cũ), dòng trống, `R1_BENEFITS_HEAD_VI`, rồi mỗi `benefits_vi` của thẻ premium một dòng "• ..." (escape HTML), dòng trống, `R1_CODE_VI.format(code=uid)`. Không giá, không "k/tháng", không "Chuyển khoản", không tiêu đề "NÂNG CẤP", không note phí. Bàn phím: nút dùng thử nếu `personal_trial_available` (chữ cũ) + "☰ Trang chính". Không có `premium:want:*`. |
| 3 (P3) | `POST /api/premium/request` (`webapp/api_clients_deals.py:request_premium_api`) | `({"error": "gone", "error_vi": paysafe_text.R0_VI}, 410)`, không tạo yêu cầu. |
| 3 (P3) | `GET /api/premium/status` (`premium_status_api`) | Thêm khoá `safe_mode` (bool) ở cả hai chế độ. Khi bật: mỗi phần tử `plans` bỏ hẳn `transfer_info`, `price_vnd`, `note_vi`; thêm `account_code` = str(broker_id) ở mức gốc. |
| 3 (P3) | mini app v3 `pages-settings.js` route `/profile/upgrade`; v2 `pages-more.js` cùng route | Khi `st.safe_mode`: tiêu đề hiển thị = `R5_TITLE_VI` (đổi chữ tiêu đề sau khi tải xong nếu route không cho tiêu đề động); thẻ gói không có ô giá / "mỗi tháng" / "mãi mãi" / khối "Chuyển khoản"; bỏ câu "Yêu cầu nâng cấp được admin duyệt thủ công sau khi nhận chuyển khoản"; không nút "Nâng cấp …"; nút dùng thử giữ khi còn; thêm một dòng mã tài khoản theo mẫu `R1_CODE_VI` (bỏ thẻ HTML; mã = `st.account_code`). Chữ viết trong JS phải giống hằng số Python (test so `R5_TITLE_VI` và phần chữ cố định của `R1_CODE_VI`). Khi `safe_mode` false: y như hiện nay. Bốn trạng thái giữ như cũ. |
| 4 (P5) | `db/gate.py:premium_gate_text`, `account/feat_premium.py:premium_gate_kb` | Văn bản = `paysafe_text.R2_VI.format(name=<FEATURE_NAME_VI>)`. Bàn phím bỏ hàng "💎 Xem các gói" (`premium:plans`); giữ "Sao chép tay" và "Menu". |
| 5 | `db/brokers.py:plan_cards` | Không đổi. Bỏ `transfer_info`/giá chỉ làm ở lớp gửi cho môi giới (bot + API trên). Trang web vẫn đọc `plan_cards()` đầy đủ. |

Không đụng: dùng thử, `/approve`, kích hoạt (P11), huy hiệu, toàn bộ phí 30% (F1–F9), PILOT_MODE.

## 3. Trang web `GET /premium` (luôn mở, không phụ thuộc công tắc)

- Tệp mới `webapp/premium_page.py` (mẫu theo `webapp/landing_public.py` + `webapp/kho_public.py`), route trong
  `webapp/server.py` cạnh `/gioi-thieu`: `Route("GET", "/premium", ..., public=True, html=True)` và
  `Route("POST", "/premium/paid", ..., public=True)`.
- Ngôn ngữ: `?lang=vi|en`, không có thì theo `Accept-Language`, mặc định vi. `<html lang="..">`.
- Bố cục (chữ từ `TEXTS[lang]`, số và tài khoản từ cài đặt):
  1. `title` (h1), `lead`.
  2. Giá: `PREMIUM_PRICE_VND` định dạng `149.000 ₫` (dấu chấm nghìn cả vi lẫn en) + `per_month`.
  3. `benefits_head`; quyền lợi: vi = `benefits_vi` thẻ premium của `plan_cards()`; en = `TEXTS["en"]["benefits"]`
     (cùng số mục; test so). Note: vi = `plan_note_vi()`, en = `TEXTS["en"]["note"]`.
  4. `how_head` + 3 bước `steps` (thay `{price}` bằng giá đã định dạng).
  5. `bank_head`; `PAYMENT_BANK`, `PAYMENT_MOMO` (bỏ dòng rỗng; cả hai rỗng → `no_bank`).
  6. Form: nhãn `code_label`, ô chỉ chữ số (`inputmode="numeric"`, `placeholder` = `code_placeholder`), nút `submit`,
     vùng kết quả `role="status"`. JS của trang gọi `POST /premium/paid` (trang công khai, không qua `api.js` mini app —
     giống `/kho`), hiện `ok` / `bad_code` / `rate_limited` / `network`. Truyền `TEXTS[lang]` cho JS qua một
     `<script type="application/json">`.
  7. Liên kết `back` về `/gioi-thieu?lang=<lang>`.
- Giao diện: `webapp/static/premium/premium.css`, `premium.js`; phông tự lưu `/static/v2/fonts/`, biến màu theo kiểu
  `landing.css` (bộ `cl` kem ấm + cam đất sét, sáng/tối theo `prefers-color-scheme`). Mã hex chỉ trong khối biến màu
  đầu `premium.css`; không host ngoài (không ảnh QR từ dịch vụ ngoài); không `<iframe>`. Khổ 390px trước, rộng tối
  đa ~560px. Có `<meta name="robots" content="noindex">`.
- `POST /premium/paid` body `{"code": "<chữ số>"}`:
  - `PersistentWindow("premiumweb", 5, 60)` theo IP, kiểm TRƯỚC mọi thứ → quá thì `({"error": "rate_limited"}, 429)`.
  - `code` (sau strip) không phải 5–15 chữ số → `({"error": "bad_code"}, 400)`.
  - Còn lại luôn `({"ok": True}, 200)` (không lộ mã có tồn tại hay không). Chỉ khi broker tồn tại và
    `premium_request_refusal(uid, "premium")` là None thì `create_premium_request(uid, "premium")` +
    `queue_notification("premium_request", None, {broker_id, request_id, tier, broker_name, "via": "web"})` — cùng
    bảng, cùng thông báo với đường mini app; admin vẫn `/approve`. Khoá `"via"` không được làm hỏng bộ đọc outbox.
  - Hàm `reset()` cho test (xoá bộ đếm).

## 4. Kiểm trước khi nộp
- `python -m pytest tests/test_paysafe.py tests/test_paysafe_web.py --timeout=120 -q` xanh.
- Tầng nhanh (CLAUDE.md mục "Chạy test", thêm `--timeout=120`) + `tests/test_high_fixes.py tests/test_money_premium.py
  tests/test_menugate.py tests/test_menu_button.py tests/test_landing_page.py tests/acceptance/planrules`
  (`--timeout=120`). Test cũ ghim hành vi khi TẮT phải vẫn xanh; nếu đỏ thì báo, không sửa test cũ để cho xanh.
- Không chạy tầng 2 / cả bộ. Không commit. Báo danh sách tệp đã sửa + số test.

## 5. Chữ trang web (NHÁP chờ duyệt — chép nguyên văn vào `TEXTS`)

```python
TEXTS = {
  "vi": {
    "title": "Gói Premium TrueNest",
    "lead": "Thêm công cụ để môi giới ghép khách và đăng tin nhanh hơn.",
    "per_month": "/ tháng",
    "benefits_head": "Gói Premium có",
    "how_head": "Cách thanh toán",
    "steps": ["Chuyển khoản {price} tới tài khoản bên dưới.",
              "Nội dung chuyển khoản: mã tài khoản TrueNest của bạn (xem trong bot TrueNest, mục Gói).",
              "Chuyển xong, nhập mã tài khoản rồi bấm «Tôi đã chuyển khoản». TrueNest đối chiếu, kích hoạt gói và bot sẽ báo cho bạn."],
    "bank_head": "Tài khoản nhận",
    "no_bank": "Thông tin chuyển khoản đang được cập nhật.",
    "code_label": "Mã tài khoản",
    "code_placeholder": "Ví dụ: 123456789",
    "submit": "Tôi đã chuyển khoản",
    "ok": "Đã ghi nhận. TrueNest sẽ kích hoạt gói sau khi đối chiếu chuyển khoản.",
    "bad_code": "Mã tài khoản chỉ gồm chữ số.",
    "rate_limited": "Bạn thử lại sau ít phút nhé.",
    "network": "Chưa gửi được, bạn thử lại nhé.",
    "back": "Về trang giới thiệu TrueNest",
  },
  "en": {
    "title": "TrueNest Premium",
    "lead": "More tools for agents to match clients and post listings faster.",
    "per_month": "/ month",
    "benefits_head": "Premium includes",
    "benefits": ["Alerts when a new listing matches a client", "Search in plain language",
                 "Posts written in 5 languages", "Post requests to other agents", "Your own message templates"],
    "note": "Premium does not include client referrals from TrueNest. The TrueNest client fee ({rate} of commission) applies on every plan.",
    "how_head": "How to pay",
    "steps": ["Transfer {price} to the account below.",
              "Transfer note: your TrueNest account code (shown in the TrueNest bot, Plan section).",
              "After transferring, enter your account code and tap “I have transferred”. TrueNest checks the transfer, activates the plan and the bot lets you know."],
    "bank_head": "Receiving account",
    "no_bank": "Transfer details are being updated.",
    "code_label": "Account code",
    "code_placeholder": "e.g. 123456789",
    "submit": "I have transferred",
    "ok": "Received. TrueNest will activate your plan once the transfer is checked.",
    "bad_code": "The account code is digits only.",
    "rate_limited": "Please try again in a few minutes.",
    "network": "Could not send, please try again.",
    "back": "About TrueNest",
  },
}
```
`{rate}` trong note en = `broker_terms.numbers()["rate_text"]`.
