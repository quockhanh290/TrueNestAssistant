# FIXPACK — đặc tả (09/11/2026, Opus, vòng 0)

Gốc: main 355b811, nhánh fix-0911. Test chấp nhận: `tests/test_fixpack.py` (không sửa, không skip).
Dữ liệu: `tests/data/fixpack_rid50.json` (50 tin RID50, street/building đo trên 355b811, LISTING_AI=0).

## (a) Xưng hô viết cứng

- `db/today.py` dòng "canxem" của Hôm nay (nhãn "{n} tin chờ … xem", dòng phụ "Bot đang giữ, … chọn cách
  xử lý") lấy xưng hô qua `db.brokers.broker_pronoun` / `with_pronoun`; chưa chọn thì "bạn".
  Bot (/menu, `feat_menu.today_lines`) và web (`GET /api/today`) vẫn dùng chung `today_items` → bot = web.
- `webapp/static/v2/pages-canxem.js`: bỏ mọi "anh/chị" cố định (dòng 18 `rate_limited`, 118 màn rỗng,
  247 toast xung đột). Câu dựng sẵn dùng `__ADDRESS__` + `UI.addressText`, câu ghép dùng `UI.address()`
  (như `ui2.js` ERROR_TEXT, `pages-forms.js`).
- Cổng: `tests/test_pron_check.py` và `tests/acceptance/pronoun_web` phải xanh (hiện đỏ đúng 2 chỗ này).

## (c1) Nút "Vẫn tạo tin mới" mang token

- `feat_intake._duplicate_keyboard` gửi `dup:save:<token>` (như nút Cập nhật và `send_duplicate_notice`).
- `dup_action_cb` khi có token thì chỉ làm trên đúng câu hỏi đó; không bao giờ lấy "câu hỏi mở mới nhất"
  cho một nút có token. (Nút `dup:save` trần trên tin cũ đã gửi trước bản sửa: giữ đường cũ, không mở rộng.)

## (c2) Tin hỏi trùng cũ: gỡ nút + ghi 1 dòng (chủ dự án quyết 09/11)

Khi một câu hỏi trùng (`listing_duplicate_holds`) đóng mà không do bấm nút trên chính tin đó, bot sửa tin hỏi:
bỏ hết nút, giữ nội dung cũ, thêm một dòng:
- hết hạn 3 ngày (`bot._expire_duplicate_holds_job` → `review_queue.expire_due`): "Câu hỏi đã hết hạn";
- xử lý ở màn Cần xem của mini app (`review_queue.dup_update` / `dup_new`, source `webapp`):
  "Đã xử lý trên app: Cập nhật căn cũ" hoặc "Đã xử lý trên app: Tạo tin mới".

Lưu tin hỏi:
- Thêm cột `message_id` vào `listing_duplicate_holds` (migrate trong `_migrate_duplicate_holds`, ALTER an toàn
  với DB cũ). `_ask_duplicate_confirm` ghi `message_id` của tin vừa gửi; `chat_id` như hiện tại.
- Câu báo sau khi lưu (`send_duplicate_notice`, bản kế nhiệm imgdup, cùng bảng) cũng ghi `message_id`;
  `chat_id` GIỮ NULL vì `is_notice_hold` dựa vào đó — tin này luôn gửi vào chat riêng = `broker_id`.
- Để thêm dòng cần nội dung cũ: lưu chữ tin hỏi (cột mới) hoặc dựng lại từ hold — coder chọn, ghi commit.

Đường đi:
- Hết hạn: tiến trình bot tự sửa ngay trong `_expire_duplicate_holds_job` (hàng trả về đã có `message_id`).
  Tin tổng "N tin chờ đã quá 3 ngày" giữ nguyên như hiện tại.
- Mini app: tiến trình webapp không gọi Telegram. Dùng outbox sẵn có: `db.queue_notification(ntype, payload)`
  (bảng `outbox_notifications`), bot đọc trong `feat_match.process_outbox_notifications` (poller 30 s,
  `bot._outbox_poller`), thêm một nhánh `ntype` mới (ví dụ `dup_question_closed`, payload: chat, message_id,
  kết quả). Chỉ xếp hàng khi source là web; bấm trên bot thì callback đã tự sửa tin, outbox không sửa lần hai.
- Sửa tin lỗi (tin đã xoá, quá 48 giờ, BadRequest bất kỳ): bỏ qua êm, ghi log debug; câu hỏi vẫn đóng,
  tin tổng vẫn gửi, hàng outbox vẫn đánh dấu xong. Hàng cũ không có `message_id`: không sửa gì.

Ngoài phạm vi (để sau, không tự mở rộng):
- Câu hỏi ảnh lạc "Ảnh này cho tin X phải không?" (photo holds trong `paste_drafts` + `user_data`) và
  `_ask_image_dup_confirm` cũ (chỉ còn đường tương thích `imgdup:back`, không có hàng bền): cơ chế khác.

## (c3) Parser ra tên rác (`parser.py`)

- "Nhà N" theo sau là "tầng" là số tầng, không phải toà nhà (`parse_building`).
- Chữ tiếng Anh về phòng (bedroom(s), bathroom(s), BR, WC, King/Queen bed…) không phải tên đường.
- Bốn tin RID50: RID-622e2e1461, RID-1608b219da, RID-11f024a4a4 (building 'Nhà 2'/'Nhà 3'), RID-cbecea0cd5
  (street 'King Bedrooms'). 46 tin còn lại không đổi street/building. Bot = web tự có vì cả hai gọi
  `parser.parse_listing`.

## Tệp code sẽ sửa

db/today.py · webapp/static/v2/pages-canxem.js · feat_intake.py · db/listing_dupupdate.py · review_queue.py
(hoặc webapp/api_canxem.py, chỗ xếp outbox) · feat_match.py · bot.py · parser.py.

## Cần chủ dự án quyết

1. Tin nhắc sau 10 phút (`_dup_check_timeout`) gửi một tin MỚI mang cùng bộ nút. Có gỡ nút cả tin nhắc
   không? (Cần lưu nhiều id cho một câu hỏi.) Test hiện chỉ đòi tin hỏi đầu.
2. Bấm nút trên tin đã quá 3 ngày (bot đóng câu hỏi ngay trong callback, chỉ hiện cảnh báo): có gỡ nút +
   ghi "Câu hỏi đã hết hạn" lên tin đó luôn không?
3. Câu báo sau lưu với căn cũ là nháp có nút "Gộp vào nháp kia" / "Giữ riêng": dòng ghi dùng chữ của nút đó
   hay hai chữ cố định "Cập nhật căn cũ" / "Tạo tin mới"? Test chưa kiểm chữ cho loại này.
4. Ảnh lạc (mục ngoài phạm vi) có xếp lượt riêng không.
5. Parser còn ghi tên phường làm đường: RID-622e2e1461 street 'An Hải Bắc', RID-1608b219da 'Đường Hòa Quý'.
   Ngoài phạm vi FIXPACK (test giữ nguyên giá trị cũ không kiểm hai trường này ở 4 tin đích); có mở lượt không.
