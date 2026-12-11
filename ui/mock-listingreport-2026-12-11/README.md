# Báo cáo hiệu quả từng căn — mẫu chờ Khanh duyệt (11/12/2026)

Ảnh 390×844, chụp từ màn chi tiết căn THẬT (webapp demo cục bộ, DB demo bịa), thẻ báo cáo chèn vào.
Mọi con số trong ảnh là số bịa cho mẫu. Chụp lại: xem đầu `shoot.py`.

| Ảnh | Nội dung |
|---|---|
| 01 / 02 | Phương án A: thẻ «Hiệu quả của căn» trong chi tiết căn, môi giới Premium (tối / sáng) |
| 03 / 04 | A, môi giới Miễn phí: chỉ thấy «Đã gửi tới N khách», các số khác mờ + khoá + nút «Xem gói Premium» |
| 05 | A, căn chưa gửi khách nào |
| 06 | Phương án B: một dòng «Hiệu quả của căn» trong nhóm việc của chi tiết căn |
| 07 | B: màn riêng, thêm danh sách khách của môi giới đã nhận căn (ai mở, bấm kênh nào) |

Ảnh 07 có thanh «TrueNest / Trang trước» vì chụp ngoài Telegram; trong Telegram không có thanh này.

## Số nào đã có, số nào phải thêm (đã đọc code)

| Số | Hiện trạng | Phải làm |
|---|---|---|
| Khách đã được gửi căn | Hàm hoạt động của căn đếm số LINK chứa căn, không đếm khách. Link không gắn khách («Sao chép link», @bot) không có khách | Đếm khách khác nhau trên các link đã gửi chứa căn; link không gắn khách tính riêng (cần quyết, câu hỏi 3) |
| Khách mở link | Bộ đếm phễu đã loại môi giới tự mở và bot xem trước link, nhưng chỉ gắn với căn khi link có MỘT căn. Link nhiều căn chỉ biết «link được mở», không biết căn nào được xem | Đếm khách mở link có chứa căn. Muốn đúng từng căn trong link nhiều căn phải thêm sự kiện «mở căn» trên trang khách (việc mới) |
| Bấm liên hệ theo kênh | Mỗi lượt bấm đã lưu kênh + căn đang mở (từ 07/12). Dashboard chỉ cộng theo kênh, chưa cộng theo căn | Chỉ cần thêm phép cộng theo căn. Lượt bấm trước 07/12 không có căn |
| Lịch xem | Có: lịch không huỷ có căn này | Giữ |
| Deal | Bảng deal có cột căn; chưa có số nào hiện theo căn | Thêm phép đếm |
| Khách do TrueNest giới thiệu | Khách đến từ bot khách thuê có đánh dấu nguồn riêng; bot khách thuê còn ghi riêng lượt khách bấm xem từng căn | Chưa có ở đâu; mẫu hiện dòng «3/8 khách do TrueNest giới thiệu» (câu hỏi 4) |

Phát hiện phụ: dòng «N lượt xem trang» đang hiện ở chi tiết căn lấy từ bộ đếm cũ, tăng MỖI lần trang được mở,
kể cả môi giới tự mở và bot Telegram/Zalo tạo ảnh xem trước link, và cộng lượt mở của link nhiều căn cho mọi căn
trong link. Số này đang cao hơn thực tế. Báo cáo mới nên thay hẳn dòng đó.

Chưa kiểm: số liệu thật trên staging (bao nhiêu link nhiều căn so với một căn, bao nhiêu lượt bấm có căn).
DB Windows chỉ có 12 link (10 một căn, 2 nhiều căn), 0 lượt mở, 0 lượt bấm, 0 deal — quá ít để kết luận.

## Câu chữ chờ duyệt nguyên văn

| Chỗ | Câu |
|---|---|
| Tiêu đề mục / màn | Hiệu quả của căn |
| Chọn khoảng | 7 ngày · 30 ngày · Tất cả |
| Dòng 1 | Đã gửi tới — N khách |
| Dòng 2 | Mở link xem căn — N khách; dòng phụ: P% số khách đã gửi |
| Dòng 3 | Bấm liên hệ bạn — N lượt; dòng phụ: K khách, N lượt bấm |
| Kênh | Gọi · Telegram · Zalo · WhatsApp |
| Dòng 4 | Lịch xem — N |
| Dòng 5 | Chốt thuê — N deal |
| Ô TrueNest | X/N khách do TrueNest giới thiệu qua bot khách thuê |
| Ghi chú dưới thẻ | Link gửi nhiều căn: khách mở link được tính cho mọi căn trong link. |
| Rỗng | Chưa gửi căn này cho khách nào / Gửi căn cho khách hợp để xem ai mở link, ai liên hệ bạn. |
| Miễn phí (khoá) | Xem bao nhiêu khách mở link, bấm gọi, Telegram, Zalo, WhatsApp, đặt lịch xem và chốt thuê từ căn này. |
| Nút | Xem gói Premium (câu đã có sẵn trong app) |
| B: dòng trong chi tiết | Hiệu quả của căn — N khách · N mở link · N deal |
| B: nhóm khách | Khách của bạn đã nhận căn; dòng: «Mở 3 lần · Zalo · Lịch xem 14/12», «Chưa mở link» |

## Câu hỏi cho Khanh

1. Đặt ở đâu: A (thẻ trong chi tiết căn, 2 chạm từ trang chính) hay B (màn riêng, 3 chạm, vượt luật ≤ 2 chạm, nhưng có danh sách từng khách)?
2. Môi giới Miễn phí: giữ «Đã gửi tới N khách» (hôm nay họ đang thấy «Đã gửi N lần») + khoá phần còn lại, hay khoá cả thẻ?
3. Link không gắn khách (Sao chép link, @bot): tính vào «khách» không? Đề xuất: không tính vào số khách, chỉ cộng lượt mở và lượt bấm.
4. Có hiện ô «khách do TrueNest giới thiệu» không? Đây là câu trả lời thẳng cho mục đích «TrueNest mang khách tới».
5. Link nhiều căn: chấp nhận ghi chú «tính cho mọi căn trong link», hay làm thêm sự kiện mở từng căn trên trang khách (thêm việc, số đúng hơn)?
6. Khoảng thời gian mặc định: 30 ngày?
