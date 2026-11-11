# RUIFIX13 — nút của yêu cầu người khác không lộ mã, không lộ ngôn ngữ chủ (K21)

Opus vòng 0, 11/11/2026, nhánh ruifix13 từ main 12ecd0a. Mức thấp (11 đường API đã thử đều 404); chỉ bot.

## Lỗi (đã xác minh bằng đọc code feat_renter.on_callback trên 12ecd0a)
Mọi nhánh callback có mã yêu cầu tính `lang = _lang(update, request=row)` TRƯỚC khi kiểm chủ:
người bấm không phải chủ nhận câu trả lời bằng ngôn ngữ của CHỦ; mã bịa thì `row=None` nên câu
trả lời theo ngôn ngữ người bấm. So hai câu là biết mã có thật và chủ nói tiếng gì.
`rb:closeyes` còn nặng hơn: khi `row` có thật, thân tin nhắn kèm "Mã nhu cầu: <đuôi 12 hex>".

Các nhánh cùng lỗi (grep `_lang(update, request=` trong on_callback — tất cả đều cùng kiểu):
| callback | dữ liệu | câu trả lời người lạ |
|---|---|---|
| rb:close / rb:closeno | `rr:<đuôi>` | stale (ngôn ngữ chủ) |
| rb:closeyes | `rr:<đuôi>` | not_yours (ngôn ngữ chủ) + **mã** trong tin sửa |
| rb:more | `rr:<đuôi>` | request_more_unavailable (ngôn ngữ chủ) |
| rb:kp | `<đuôi>:k|d` | stale (ngôn ngữ chủ) |
| rb:fp / fm / fc / fv | `<đuôi>:...` | stale (ngôn ngữ chủ) |
| rb:dc | `<đuôi>:<mã>:<căn>` | stale (ngôn ngữ chủ) |
| rb:pq | `<đuôi>` | stale (ngôn ngữ chủ) |
| rb:dv / dr / dt / dn / ds / dx / dm | `<đuôi>:...` | stale (ngôn ngữ chủ) |
Ngoài on_callback, `_lang(update, request=...)` ở on_start / on_my / _consume_text chỉ dùng yêu cầu
của chính người dùng — không lỗi, ngoài phạm vi.

## Luật
1. Yêu cầu không thuộc người bấm được đối xử y như yêu cầu không tồn tại: CÙNG câu trả lời (cùng
   chữ ở query.answer và ở tin sửa nếu có), không thêm gì khác.
2. Ngôn ngữ câu đó là của NGƯỜI BẤM: `_lang(update)` không truyền yêu cầu người khác — tức yêu cầu
   mới nhất của chính họ, không có thì mã ngôn ngữ Telegram, không có thì en.
3. Mã yêu cầu (đuôi) chỉ hiện cho chủ (rb:close xác nhận, rb:closeyes closed / already_closed).
4. Không đổi loại câu từng nhánh (closeyes: not_yours; more: request_more_unavailable; còn lại: stale),
   không đổi hành vi của chủ, không ghi gì vào DB khi người lạ bấm.

Gợi ý cài (không bắt buộc): một hàm nhỏ trả `row` chỉ khi `row["renter_telegram_id"] == uid`, rồi
`lang = _lang(update, request=owned)`; các nhánh giữ nguyên phần còn lại.

## Test chấp nhận: tests/acceptance/ruifix13/ (R21: không sửa, không skip)
Gọi `feat_renter.on_callback` thật qua Env của tests/acceptance/clientbot (DB SQLite tạm). Yêu cầu A
tạo bằng luồng thật (gõ tin + bấm ok). Kiểm ý (G10): so nguyên câu thật vs bịa, kiểm chữ viết của ngôn
ngữ, không so câu chữ cụ thể.
- (1)(2) B bấm từng callback trên với đuôi thật của A và đuôi bịa → câu trả lời giống hệt; chữ đúng
  ngôn ngữ B; không có đuôi A trong chữ hay nút. Hai cặp: A vi / B chỉ có Telegram ko; A en / B có
  yêu cầu riêng vi + Telegram ko (yêu cầu riêng thắng).
- (3) canh: A bấm close rồi closeyes vẫn thấy đuôi mã.
- (4) canh: yêu cầu A vẫn open, bảng renter_requests của A không đổi sau mọi lần B bấm.
