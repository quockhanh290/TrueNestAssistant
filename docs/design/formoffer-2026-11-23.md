# FORMOFFER — mời "làm mặc định" khi form mini app lưu một trong 4 trường (23/11/2026)

Khanh chọn B (23/11, qua điều phối): môi giới dùng Telegram điền cọc / thuê tối thiểu / thú cưng / ngày trống
trong form mini app (thiếu ≥ 2 trường → link form, M8), nên trước đây không bao giờ thấy lời mời M5.
Nay: lần đầu form lưu một trong 4 trường, bot mời "Dùng … làm mặc định cho các tin sau?" qua Telegram,
**mỗi lần một câu**, giống đường `_handle_answer`. Không mời lại trường đã có mặc định hoặc đã mời
(kể cả đã bấm "Không").

## Đo từ code (main 86f56eae)
- Form lưu qua `PUT /api/listing/{id}` → `webapp/api.update_listing` (api.py:674); trường đổi thật mới ghi
  (`old == value` thì bỏ qua, ~dòng 767), ghi qua `listing_rules.edit_listing_field(..., source="webapp")`.
- Web → bot: `db.queue_notification(ntype, payload=...)` → job 2 s `feat_match.process_outbox_notifications`
  → `send_outbox_notifications`, mỗi `ntype` một nhánh.
- Lời mời: `listing_defaults.offer_after_answer(broker, field, value)` ghi cờ "đã mời" NGAY khi gọi;
  `_send_next_default_offer(ctx, uid, reply)` lấy lần lượt từ `ctx.user_data["pending_default_offers"]`;
  `ldef_cb` (ldef:set / ldef:no) gửi câu kế khi không còn câu hỏi trường thiếu đang mở. Nút chỉ cần
  `callback_data`, không cần trạng thái bộ nhớ.

## F1 Phía web (`webapp/api.update_listing`)
Sau khi lưu xong, gom các trường trong `listing_defaults.FIELDS` **đã đổi thật** trong lần lưu này, giá trị
mới là một lựa chọn hợp lệ (`choices`), môi giới **chưa có mặc định** trường đó và **chưa từng được mời**.
Có ít nhất một → xếp đúng **một** tin outbox `ntype="listing_default_offer"`,
`payload={"broker_id": <uid>, "offers": [[field, value_norm], ...]}` theo thứ tự `FIELDS`.
Phía web **không** ghi cờ "đã mời" (chỉ đọc); cờ ghi lúc bot thật sự gửi. Không có trường nào → không xếp tin.
Hàm kiểm chỉ-đọc đặt ở `db/listing_defaults.py` (ví dụ `offer_candidates(broker_id, pairs)`), dùng chung luật
với `offer_after_answer` (một chỗ, bot = web).

## F2 Phía bot (nhánh mới trong `send_outbox_notifications`)
`ud = ctx.application.user_data[broker_id]`; nối `offers` vào `ud["pending_default_offers"]` (bỏ trùng field).
Nếu không có câu hỏi trường thiếu đang mở (cùng luật `_no_question_open`) → gửi câu kế bằng
`_send_next_default_offer` tới chat môi giới (`ctx.bot.send_message(broker_id, ...)`); đang có câu hỏi mở →
chỉ giữ, chuỗi hỏi xong sẽ tự gửi (đường M5 sẵn có). Câu sau chỉ đi sau khi môi giới bấm ldef:set / ldef:no
(handler `ldef_cb` sẵn có). Bot khởi động lại thì câu chưa gửi mất (không mời lại) — chấp nhận.

## Ngoài phạm vi
Sửa trường qua menu sửa của bot (editval), trang Cài đặt mặc định trong mini app (lượt 3, cần mẫu duyệt).

Test chấp nhận: `tests/test_formoffer_23_11.py` (viết trước, Codex không sửa).
