# AVAIL L3 — API giả định cho test chấp nhận `tests/acceptance/khoreview/test_avail_l3.py`

Nguồn: `docs/design/availability-spec-2026-12-10.md` mục 2 (E7/E8/E9), 4, 6 (A1c), 9, 10.2 ca 1 (phần L3) + 20–24,
11 (L3), các mục «Quyết định Khanh 10/12». Câu nguyên văn: `docs/design/availability-cau-duyet-2026-12-10.md`.
Không đổi tên dưới đây; nếu thấy cần đổi, báo điều phối trước, không sửa test.

## 1. Câu chữ (test 0, mọi test so chữ)
`db/availability_text.py` `TEXTS` thêm (vi + en, đúng chữ duyệt): A1c, A2, A3, A4, A5, A7, A8, A9, A10, A11, A12, A13,
A16, A19, S1, S2, S3, S4, S5, S6. Giữ dạng `{can}`, `{n}`, `{k}`, `{m}`, `{ban}` trong TEXTS.
- `{can}` = `db.xbroker_confirm.public_title(listing)` (tên ngắn công khai, không số nhà).
- `{ban}` = `db.brokers.broker_pronoun(broker)` ("bạn" khi chưa chọn); đầu câu viết hoa ("Bạn", "Anh"). Giữa câu
  (S6) giữ thường.

## 2. Cột + bảng
- `brokers.share_avail_mode TEXT NOT NULL DEFAULT 'ask'` (giá trị `ask` | `auto`). Lưu máy chủ, không CloudStorage. (test 21, 24)
- `availability_asks(id INTEGER PK, listing_id TEXT, broker_id INTEGER, reason TEXT, source TEXT, created_at REAL,
  answered_at REAL, answer TEXT)`; `reason` = `inline` (A13) | `client_rented` (A1c); `source` = `debrief` | `report`
  | `inline`. Tạo bởi `availability.migrate`. (test 1 A1c, 22f/g)
- `listing_refresh_log.source`: E7 = `send` (như XBROKER2, `check_velocity=False`), E8 = `send_auto`. (test 20b, 21c, 22d, 22g)

## 3. Hàm miền trong `db/availability.py` (một chỗ cho bot, mini app, cầu)
| Hàm | Việc | Test |
|---|---|---|
| `share_mode(broker_id, path=None)` | `"ask"` mặc định, `"auto"` khi MG chọn S3; `"off"` khi `AVAIL_ENABLED` tắt (chia sẻ như origin/main, không hỏi, không ghi gì) | 20a, 21a, 22j |
| `set_share_mode(broker_id, mode, path=None)` | ghi cột; mode khác `ask`/`auto` → `ValueError`, không ghi | 21d |
| `share_question(broker_id, listing_ids, lang="vi", path=None)` | `{"text": A7(n), "all_button": A8(n), "rented_buttons": [{"listing_id", "text": A9(can)}] (theo thứ tự ids), "never_button": S4, "busy_text": A12}` | 20a, 23a |
| `confirm_before_share(broker_id, listing_ids, rented_ids=(), *, source="bot", lang="vi", path=None)` | căn không trong `rented_ids` → E7: `listing_rules.refresh_listing(broker, id, "available", source=..., check_velocity=False)` (log + `on_confirmed` lan thẻ kho); căn trong `rented_ids` → E9: `refresh_listing(..., "rented")` (đặt dấu ẩn qua móc L2). Trả `{"ok", "sendable": [ids theo thứ tự], "rented": [...], "text"}`; `text` = A10(k,m) khi có căn bị bỏ và còn căn gửi, A11(n) khi bỏ hết, `""` khi không bỏ căn nào. Không tạo trang. | 1 (e7, e9), 20b–d, 23a |
| `share_auto(broker_id, listing_ids, path=None)` | E8: căn của chính MG `confirmed_at = now` (qua `db.listings.refresh_listing(..., source="send_auto")`), log `send_auto`, `on_confirmed` lan thẻ kho. Trả list id đã xác nhận. | 1 (e8), 21c |
| `stop_asking(broker_id, lang="vi", path=None)` | nút S4: mode → `auto`, trả S5 đã điền `{ban}` | 21a, 21b |
| `inline_followup(broker_id, listing_id, lang="vi", path=None)` | sau khi gửi inline. Mode `ask`: tạo ask `reason='inline'`, trả `{"ask_id", "text": A13, "buttons": [{"text": A3, "answer": "available"}, {"text": A2, "answer": "rented"}]}`; KHÔNG đổi `confirmed_at` (gửi ≠ xác nhận). Mode `auto`: làm E8, trả `None`, không tạo ask. | 1 (e8_inline), 22f, 22g |
| `client_said_rented(listing_id, source, path=None)` | A1c: tạo ask `reason='client_rented'` cho MG chủ căn (`source` = `debrief`/`report`), xếp tin bot (outbox). KHÔNG đổi căn nào, KHÔNG đặt dấu ẩn. Trả `ask_id`. | 1 (a1c), 1b, 1c |
| `ask_message(ask_id, lang="vi", path=None)` | `{"text": A1c hoặc A13, "buttons": [A3, A2]}` | 1c |
| `answer_ask(broker_id, ask_id, answer, lang="vi", path=None)` | lần đầu: `available` → E3 (`refresh_listing` thường) + A4; `rented` → `rented` + A5. Câu đã đóng → A16, không ghi gì. Chỉ MG chủ căn. | 1c, 22f |

Móc: `renter/renter_debrief.py` (lý do `already_rented`) và `db/share.py create_listing_report` (lý do `rented`)
gọi `availability.client_said_rented(...)` (bọc try/except). `create_share_page` KHÔNG hỏi, KHÔNG gọi availability (22b).

## 4. Lớp vỏ
- **Web /send** `webapp.api.create_share(..., availability=None)` (route POST `/api/share` đọc `body["availability"]`,
  dict id → `"available"|"rented"`), giống XBROKER2 `confirm_available_before_send`:
  - mode `ask`, thiếu câu trả lời → `({"error": "availability_required", "pending_ids": [...]}, 422)`, không tạo trang, không ghi gì (20e);
  - có câu trả lời → `confirm_before_share`; bỏ hết → `({"error": "all_rented", "error_vi": A11}, 422)`, không trang (20g);
    bỏ một phần → 200, trang chỉ chứa căn còn lại, `listing_count` = số còn lại, `"avail_text": A10` (20f);
  - mode `auto` → `share_auto` rồi tạo trang, không cần `availability` (21c); mode `off` → như cũ (22j).
- **Web chép link** `webapp.api.listing_link(broker, id, body)` cùng luật, đọc `body["availability"]` (22c, 22d).
- **Bot /send** `broker_clients/feat_sendclient.py` gọi `share_mode(` và khi MG bấm A8 hiện ngay A12 (`"A12"` hoặc
  `busy_text` trong tệp) (22a, 23b).
- **Thư ký** `broker_clients/feat_secretary.py` hoặc `db/secretary.py` gọi `share_mode(` (22a).
- **Inline** `broker_clients/feat_inline.py`: gọi `share_mode(`; `search_own_listings` xếp căn tuổi riêng >
  `AVAIL_UNCERTAIN_DAYS` (15) sau; `build_cards` mô tả căn đó bắt đầu bằng «⏳» và chứa A19;
  `chosen_inline_result_handler` gọi `inline_followup(` (22e, 22h).
- **Guest** `db/guest_reply.own_matches` bỏ căn tuổi riêng > `AVAIL_UNCERTAIN_DAYS` (15); không đổi căn (22i).
- **Cài đặt** HTTP `GET /api/share-mode` → `{"mode", "title": S1, "options": [{"key": "ask", "label": S2},
  {"key": "auto", "label": S3, "hint": S6}]}`; `PUT /api/share-mode {"mode"}` → 200 `{"mode"}`, sai → 400 không ghi (24a).
  Không khoá CloudStorage/localStorage nào cho cài đặt này (24b).

## 5. Chưa phủ bằng test này (cần cổng khác)
- Ảnh 390px tấm đáy hỏi khi chia sẻ + mục Cài đặt (cổng L3 ghi trong spec 11).
- Cầu Zalo/WA (nút đổi thành số 1/2): chưa có ca.
- /m/: xem báo cáo — `broker_page.stock_share_token` là trang do KHÁCH mở (đặt lịch trên /m/), không có MG để hỏi; test
  không đòi /m/ gọi `share_mode`.
