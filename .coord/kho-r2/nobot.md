# KHO sửa nhỏ: lý do khoá nút Xin xem + RENTER_BOT_USERNAME (23/11/2026)

Điều phối OK 23/11. Test chấp nhận: `tests/acceptance/kho_public/test_kho_nobot.py` (3 test).

- Trang chi tiết `/kho/<id>`: khi máy chủ chưa đặt `RENTER_BOT_USERNAME` (nút Xin xem bị khoá), câu `ask.nobot`
  ("Chưa có bot khách để mở") nằm trong thanh đáy `.bar`, ngay cạnh (trên hoặc dưới) nút bị khoá, chữ nhỏ màu phụ qua
  token; bỏ khỏi câu riêng tư `.priv`. Có bot thì không có câu này. Câu chỉ xuất hiện một lần.
- `deploy/vps/env.example`: thêm dòng `RENTER_BOT_USERNAME=` không comment, ngay trên là dòng `#` ghi tên bot khách
  (không @), bắt buộc cho nút Xin xem của /kho. Đặt cạnh `RENTER_BOT_TOKEN`.
- Không mã hex; màu chỉ qua token. Thanh đáy vẫn chừa safe-area như hiện tại.

Tệp được sửa: `webapp/static/kho/kho-ui.js`, `webapp/static/kho/kho.css`, `deploy/vps/env.example`.
Cổng: test_kho_nobot xanh; `tests/acceptance/kho_public` + `kho` không thêm đỏ; tầng nhanh xanh.
