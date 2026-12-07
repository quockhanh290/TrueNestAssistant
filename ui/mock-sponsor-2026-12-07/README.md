# Mẫu giao diện «căn tài trợ» (07/12/2026) — chờ Khanh duyệt

Đặc tả: `docs/research/sponsored-credit-2026-12-07.md` (mục 8, 10, 11, 12, 13). Một tệp `mock.html?theme=&screen=&y=`, chụp bằng `python shoot.py` (30 ảnh 390×844). Màu chỉ qua `tokens.css` (bộ `cl`), 3 phông tự lưu, dữ liệu và tài khoản ngân hàng đều GIẢ. Số dư mẫu 7 credit; nạp 50.000 ₫ = 10 credit; 5.000 ₫/credit.

| Ảnh | Màn | Câu dùng |
|---|---|---|
| 01 | Tin bot Daisy «đã đủ» + nút | «Yêu cầu này đã có đủ môi giới trả lời rồi ạ.» (câu có sẵn) · SC1 «Gửi căn tài trợ (5.000 ₫)» |
| 02 | Mini app chọn căn tài trợ (chọn 1, nút đáy) | SC5 (diện tích / ảnh) · dòng «Số dư khả dụng: 7 credit» (theo đề bài, không có mã) |
| 02b | Như 02, chưa chọn: không có nút đáy | — |
| 03 | showConfirm | SC2 bản mục 10 (số dư khả dụng còn 6 = 7 − 1) |
| 04 | Bot báo đã gửi, đang giữ credit | ý SC2 — CÂU MỚI CHỜ DUYỆT, xem dưới |
| 05 | Hết credit trong bot | SC7 (đại từ «Anh/chị») + nút «Nạp credit» (nhãn mới) |
| 06 | Hồ sơ MG | SC8 «Credit tài trợ: 7» + `›` |
| 07 | Màn nạp credit (kiểu /v3/pay) | SC9 · 3 mốc 50.000/100.000/200.000 = 10/20/40 căn · nút đáy «Gửi ảnh chuyển khoản» |
| 08 | Đã gửi, chờ duyệt | CÂU MỚI CHỜ DUYỆT (dựa khung câu DEBTGATE) |
| 09 | Bot: đã cộng credit | SC11 (7 + 10 = 17) |
| 10 | Bot: khách đã mở, đã trừ | SC6 bản mục 10 (7 → 6) |
| 11 | Bot: 7 ngày không mở | SC12 (số dư 7, không đổi) |
| 12 | Bot ops, 2 nút | SC10 + «Duyệt» / «Từ chối» (ảnh bill giả) |
| 13a–d | Màn chọn: đang tải / rỗng / lỗi mạng / hết phiên 401 | rỗng: SC5 tổng quát + nút «Sửa căn»; lỗi/401: câu có sẵn của DEBTGATE |
| 14a–d | Màn nạp: đang tải / rỗng / lỗi mạng / 401 | rỗng = công tắc Quản trị tắt: SC13 «Hiện TrueNest chưa mở gửi căn tài trợ ạ.» |
| 15 | Màn nạp, bản TỐI | như 07 |
| 16 / 17 | Bot Ember: thẻ nháp, ☐ / ☑ | SR2 (nút), SR3 (dòng trên thẻ) |
| 18 | Trang đề xuất, ĐÃ CUỘN tới mục «Căn tài trợ» (3 dòng, nhãn «Tài trợ») | SR4, SR1 |
| 19 | Chi tiết căn tài trợ, nhãn cạnh «Còn trống» trên ảnh | SR1 |
| 20 | Form `/request/:id`, ô tích cuối form | SR2 + SR3 + link «Căn tài trợ là gì?» (từ mục 11.1) |
| 21 | Riêng tư & hồ sơ, công tắc | SR5 «Nhận căn tài trợ» + SR3 |
| 22 | Trang đề xuất bản TỐI (đã cuộn) | như 18 |
| 23 | Quản trị › Tiền & gói | SA1 bản mục 10 · «Giá căn tài trợ 5.000 ₫» · «Nạp tối thiểu 50.000 ₫» · cạnh «Chế độ an toàn thanh toán» |

## CÂU MỚI CHỜ DUYỆT (không có trong đặc tả)
- Ảnh 04: «Em đã gửi căn tài trợ cho khách. … Em đang giữ 1 credit, chỉ trừ khi khách mở xem căn. Số dư khả dụng còn 6.»
- Ảnh 05 nút «Nạp credit»; ảnh 13b nút «Sửa căn»; ảnh 02 dòng «Số dư khả dụng»; tiêu đề màn «Gửi căn tài trợ», «Nạp credit tài trợ», «Căn hợp với bạn».
- Ảnh 08: tiêu đề «Đã gửi ảnh chuyển khoản, chờ duyệt» + 3 bước (copy khung DEBTGATE đổi chữ), dòng «Trong lúc chờ duyệt, anh/chị vẫn gửi căn tài trợ bằng số dư hiện có.»
- Ảnh 13b: «Các căn của anh/chị còn thiếu thông tin nên chưa gửi tài trợ được. Bổ sung xong là gửi được ngay.» (SC5 tổng quát) + tiêu đề «Chưa có căn nào gửi được».
- Ảnh 14b: tiêu đề «Chưa mở nạp credit» (thân câu là SC13).
- Ảnh 03: nhãn nút «Gửi» / «Hủy» (Telegram vẽ thật nút OK/Cancel theo ngôn ngữ máy).
- Ảnh 16–17: «Xác nhận» / «Sửa» và câu «Em ghi nhu cầu của bạn như sau…» chỉ là chỗ giữ, thẻ nháp thật giữ nguyên chữ hiện có; chỉ nút ☐/☑ và dòng SR3 là mới.
- Ảnh 20: «Lưu thay đổi», các dòng Khu vực/Ngân sách… là chỗ giữ cho form hiện có. Ảnh 21: «Tải dữ liệu của tôi», «Xoá yêu cầu và hồ sơ» là chỗ giữ.

## Chỗ lệch khuôn mẫu và lý do
- Nút ☐/☑ (16–17) là nút inline của Telegram, hiện màu nút tối do mô phỏng chat dùng token scrim như DEBTGATE; màu thật do Telegram vẽ.
- Ảnh 18/22: dùng dòng danh sách chung có thêm nhãn «Tài trợ» ở cột phải (dưới giá) và mục riêng tách khỏi 10 căn; mô phỏng cuộn bằng tham số `y`. Ảnh 02: ô chọn tròn bên trái thay cho `›` vì đây là màn chọn (theo ngoại lệ «màn chọn để gửi» của CLAUDE.md).
- Nhãn «Tài trợ» dùng màu nhấn tím (bộ 6 màu nhấn) để khác nhãn trạng thái; chưa đo tương phản riêng cặp tím-trên-tím nhạt, phải chạy `contrast.py` trước khi code.
- Ảnh 12: tin ops không có tiêu đề màn; ảnh bill là khung giả.
- Ảnh 04–05 không có nút đáy vì là tin bot.

## Chưa chắc
- Chưa mở trên Telegram thật; chưa chụp có bàn phím mở. Màn 07 vừa khít 844px (ô tải ảnh sát nút đáy ~100px trống), khi chọn ảnh xong (bản xem trước) sẽ cần cuộn, chưa chụp.
- Ảnh 18: mục tài trợ nằm CUỐI trang sau 10 căn (theo SR4 «mục riêng»); chưa quyết có link neo ở đầu trang hay không.
- Ký hiệu «₫» trong số Space Grotesk rơi về phông dự phòng (nhìn hơi khác phông số); các mock cũ có cùng hiện tượng.

## Đổi 07/12 (Khanh duyệt)
Phía môi giới (ảnh 01–15) đổi chữ «tài trợ» thành «quảng cáo» theo đặc tả mục 14; phía khách (16–22) giữ «Tài trợ»; Quản trị (23) giữ «Căn tài trợ».
