# Báo cáo hiệu quả từng căn — mẫu chờ Khanh duyệt (11/12/2026)

Ảnh 390×844, chụp từ màn chi tiết căn THẬT (webapp demo cục bộ, DB demo bịa), thẻ báo cáo chèn vào.
Mọi con số trong ảnh là số bịa cho mẫu. Chụp lại: xem đầu `shoot.py`.

Lượt 2 (Khanh 11/12: thẻ bị hẹp, muốn bấm vào xem chi tiết hơn, thay hẳn mục «Hoạt động»): gộp A + B.
Thẻ tóm tắt đứng đúng chỗ mục «Hoạt động» cũ trong chi tiết căn; bấm vào mở màn chi tiết báo cáo.

| Ảnh | Nội dung |
|---|---|
| 01 / 02 | Thẻ «Hiệu quả của căn» trong chi tiết căn, Premium: 5 số (Đã gửi · Mở link · Liên hệ · Lịch xem · Chốt) + ô TrueNest + «Xem chi tiết ›» (tối / sáng) |
| 03 / 04 | Miễn phí: chỉ thấy số Đã gửi, 4 số kia mờ + khoá + nút «Xem gói Premium» |
| 05 | Căn chưa gửi khách nào |
| 06 / 08 | Màn chi tiết báo cáo (bấm thẻ): chọn 7 ngày / 30 ngày / Tất cả, phễu đủ 5 bước + 4 kênh liên hệ (tối / sáng) |
| 07 | Màn chi tiết cuộn xuống: lượt mở link theo ngày (cột 30 ngày) + từng khách: ngày gửi, số lần mở, kênh đã bấm, trạng thái (Chưa mở / Đã mở / Đã liên hệ / Xem 14/12 / Đã chốt), chạm mở hồ sơ khách |

Bề ngang: lượt 1 thẻ rộng 326 px trong khi các nhóm khác 358 px, vì khung trang đã chừa lề 16 px và thẻ tự thêm lề
16 px nữa. Đã sửa, đo lại: thẻ 16 + 358 px, khớp nhóm dòng. Thẻ «Hoạt động» đang chạy trong app cũng bị đúng lỗi này
(đo: 326 px).

Ảnh 06–08 có thanh «TrueNest / Trang trước» vì chụp ngoài Telegram; trong Telegram không có thanh này.
Màn chi tiết là màn mới: khi code phải có đủ bốn trạng thái (đang tải, rỗng, lỗi mạng, hết phiên).
Số chạm: trang chính → Quản lý căn → căn = 2 chạm thấy thẻ tóm tắt; màn chi tiết là chạm thứ 3 (xem thêm, không phải hành động).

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
| Thẻ tóm tắt | Đã gửi · Mở link · Liên hệ · Lịch xem · Chốt; góc phải «30 ngày qua»; chân thẻ «Xem chi tiết» |
| Màn chi tiết | Lượt mở link theo ngày; ô số: lượt mở link · khách mở · lượt liên hệ |
| Màn chi tiết: từng khách | Từng khách (N); dòng «Gửi 02/12 · mở 3 lần · Telegram»; nhãn Chưa mở / Đã mở / Đã liên hệ / Xem 14/12 / Đã chốt; huy hiệu «TrueNest» |

## Câu hỏi cho Khanh

1. Môi giới Miễn phí: giữ số «Đã gửi» (hôm nay họ đang thấy «Đã gửi N lần») + khoá 4 số còn lại, hay khoá cả thẻ?
2. Link không gắn khách (Sao chép link, @bot): đề xuất không tính vào số khách, chỉ cộng lượt mở và lượt bấm.
3. Ô «X/N khách do TrueNest giới thiệu» và huy hiệu TrueNest trong danh sách: luật phễu 08/12 (mục 8.1) chỉ cho hiện
   dòng từng khách với khách của chính môi giới, không hiện khách từ bot khách thuê. Hiện khách TrueNest trong danh
   sách thì phải đổi luật đó; giữ luật thì khách TrueNest chỉ góp vào số đếm.
4. Link nhiều căn: chấp nhận ghi chú «tính cho mọi căn trong link», hay làm thêm sự kiện mở từng căn trên trang khách?
5. Khoảng mặc định 30 ngày?
6. Thẻ đứng đúng chỗ mục «Hoạt động» cũ (dưới nhóm Khách phù hợp / Sửa / Bài đăng / Sao chép link). Đưa lên cao hơn không?
