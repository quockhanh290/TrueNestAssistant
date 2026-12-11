# Báo cáo hiệu quả từng căn — mẫu chờ Khanh duyệt (11/12/2026)

Ảnh 390×844, chụp từ màn chi tiết căn THẬT (webapp demo cục bộ, DB demo bịa), thẻ báo cáo chèn vào.
Mọi con số trong ảnh là số bịa cho mẫu. Chụp lại: xem đầu `shoot.py`.

Lượt 2 (Khanh 11/12: thẻ bị hẹp, muốn bấm vào xem chi tiết hơn, thay hẳn mục «Hoạt động»): gộp A + B.
Thẻ tóm tắt đứng đúng chỗ mục «Hoạt động» cũ trong chi tiết căn; bấm vào mở màn chi tiết báo cáo.

Lượt 3 (Khanh 11/12: liên hệ gọn lại, bỏ ô vuông; «mở link» đổi thành lượt xem; phân tích nguồn lượt xem và
tư vấn cho môi giới): thêm mục «Gợi ý cho bạn» và «Nguồn lượt xem» trên màn chi tiết; gợi ý đầu tiên hiện luôn ở thẻ.

| Ảnh | Nội dung |
|---|---|
| 01 / 02 | Thẻ trong chi tiết căn, Premium: 5 số (Đã gửi · Lượt xem · Liên hệ · Lịch xem · Chốt) + gợi ý đầu tiên + ô TrueNest + «Xem chi tiết ›» |
| 03 / 04 | Miễn phí: chỉ thấy số Đã gửi, 4 số kia mờ + khoá + «Xem gói Premium» |
| 05 | Căn chưa gửi khách nào |
| 06 / 09 | Màn chi tiết, đầu: phễu Đã gửi → Lượt xem → Liên hệ (một dòng chữ theo kênh, không còn ô vuông) → Lịch xem → Chốt |
| 07 / 10 | Màn chi tiết: Gợi ý cho bạn (tối đa 3) + Nguồn lượt xem (Zalo, Facebook, Telegram, WhatsApp, Trang cá nhân, Không rõ; mỗi nguồn: lượt xem · liên hệ) |
| 08 | Màn chi tiết cuối: lượt xem theo ngày + từng khách |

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

## Nguồn lượt xem: đo được gì (đã đọc code)

Hôm nay trang khách `/s/` KHÔNG ghi nguồn nào. Trang kho `/kho` đã có bộ phân loại nguồn (Facebook / Zalo / Google /
trực tiếp) dựa trên thẻ `utm_source` và trang giới thiệu (Referer), dùng lại được.
Biết sẵn: link được TẠO bằng đường nào (gửi khách qua Telegram, @bot trong Telegram, «Sao chép link», trang cá nhân).
«Sao chép link» thì không biết môi giới dán vào đâu.

Ba tín hiệu phải thêm, xếp theo độ tin:
1. **Bot xem trước link.** Khi link được dán vào Zalo, Facebook, WhatsApp, Telegram, máy chủ của ứng dụng đó tải trang
   để vẽ ảnh xem trước. Hôm nay các lượt này bị loại khỏi lượt xem (đúng) và không ghi lại. Ghi lại thì biết link đã
   được dán vào ứng dụng nào, kể cả link chép tay. Đây là lượt dán, không phải lượt xem.
2. **Trình duyệt trong ứng dụng.** Facebook, Messenger, Instagram, Zalo mở link trong trình duyệt riêng, có dấu trong
   chuỗi nhận diện trình duyệt; Facebook còn gửi trang giới thiệu l.facebook.com. WhatsApp và Telegram thường mở
   trình duyệt của máy, không có dấu → rơi vào «Không rõ», trừ khi link đã mang nguồn từ lúc tạo (ý 3).
3. **Gắn nguồn vào link lúc tạo.** Link gửi qua Telegram, @bot, trang cá nhân, bài đăng Facebook do app tạo đều biết
   đích nên gắn nguồn được, không thêm chạm nào cho môi giới.

Chưa kiểm (mục C, phải thử máy thật): chuỗi nhận diện của trình duyệt Zalo và bot xem trước của Zalo; WhatsApp và
Telegram trên iOS/Android mở link ra sao. Ước lượng phần «Không rõ»: chưa có số, phải đo sau khi bật ghi nguồn.

## Tư vấn cho môi giới: luật cố định, không dùng AI

Tối đa 3 gợi ý, chỉ hiện khi đủ số (đề xuất: căn có ≥ 10 lượt xem trong khoảng đang chọn, nguồn có ≥ 5 lượt xem;
ngưỡng chốt trước khi đo, không chỉnh theo kết quả). Thứ tự:
1. Khách chưa xem link sau 3 ngày → «N khách chưa xem link sau 3 ngày. Nhắc lại họ.» (đo được ngay hôm nay)
2. Nguồn có ≥ 5 lượt xem mà 0 liên hệ → «{Nguồn} mang N lượt xem nhưng chưa ai liên hệ. …» + lý do theo luật «xem
   nhiều, chưa ai đặt lịch» đang có (giá cao hơn thị trường > ít ảnh > ghi rõ giá trong bài).
3. Nguồn có tỉ lệ liên hệ / lượt xem cao nhất → «Khách xem qua {Nguồn} liên hệ nhiều nhất: X trên N lượt xem. Gửi
   căn này cho khách qua {Nguồn} trước.»
Gợi ý 2 và 3 cần tín hiệu nguồn ở trên; chưa có nguồn thì chỉ hiện gợi ý 1 và gợi ý giá/ảnh đã có.

## Câu chữ chờ duyệt nguyên văn

| Chỗ | Câu |
|---|---|
| Tiêu đề mục / màn | Hiệu quả của căn |
| Chọn khoảng | 7 ngày · 30 ngày · Tất cả |
| Dòng 1 | Đã gửi tới — N khách |
| Dòng 2 | Lượt xem — N lượt; dòng phụ: X/N khách đã xem |
| Dòng 3 | Liên hệ bạn — N lượt; dòng phụ: K khách; dòng kênh: Gọi N · Telegram N · Zalo N · WhatsApp N |
| Kênh | Gọi · Telegram · Zalo · WhatsApp |
| Dòng 4 | Lịch xem — N |
| Dòng 5 | Chốt thuê — N deal |
| Ô TrueNest | X/N khách do TrueNest giới thiệu qua bot khách thuê |
| Ghi chú dưới thẻ | Link gửi nhiều căn: lượt xem link được tính cho mọi căn trong link. Nguồn «Không rõ»: khách mở link mà không biết từ ứng dụng nào. |
| Rỗng | Chưa gửi căn này cho khách nào / Gửi căn cho khách hợp để xem ai mở link, ai liên hệ bạn. |
| Miễn phí (khoá) | Xem bao nhiêu khách mở link, bấm gọi, Telegram, Zalo, WhatsApp, đặt lịch xem và chốt thuê từ căn này. |
| Nút | Xem gói Premium (câu đã có sẵn trong app) |
| Thẻ tóm tắt | Đã gửi · Lượt xem · Liên hệ · Lịch xem · Chốt; góc phải «30 ngày qua»; chân thẻ «Xem chi tiết» |
| Màn chi tiết | Lượt xem theo ngày; ô số: lượt xem · khách xem · lượt liên hệ |
| Màn chi tiết: từng khách | Từng khách (N); dòng «Gửi 02/12 · xem 3 lần · Telegram»; nhãn Chưa xem / Đã xem / Đã liên hệ / Xem 14/12 / Đã chốt; huy hiệu «TrueNest» |
| Mục mới | Gợi ý cho bạn · Nguồn lượt xem · Lượt xem theo ngày |
| Nguồn | Zalo · Facebook · Telegram · WhatsApp · Trang cá nhân · Không rõ; dòng: «14 xem · 3 liên hệ», «9 xem · chưa liên hệ» |
| Gợi ý | ba câu ở mục «Tư vấn cho môi giới» trên |

## Câu hỏi cho Khanh

1. Môi giới Miễn phí: giữ số «Đã gửi» (hôm nay họ đang thấy «Đã gửi N lần») + khoá 4 số còn lại, hay khoá cả thẻ?
2. Link không gắn khách (Sao chép link, @bot): đề xuất không tính vào số khách, chỉ cộng lượt mở và lượt bấm.
3. Ô «X/N khách do TrueNest giới thiệu» và huy hiệu TrueNest trong danh sách: luật phễu 08/12 (mục 8.1) chỉ cho hiện
   dòng từng khách với khách của chính môi giới, không hiện khách từ bot khách thuê. Hiện khách TrueNest trong danh
   sách thì phải đổi luật đó; giữ luật thì khách TrueNest chỉ góp vào số đếm.
4. Link nhiều căn: chấp nhận ghi chú «tính cho mọi căn trong link», hay làm thêm sự kiện mở từng căn trên trang khách?
5. Khoảng mặc định 30 ngày?
6. Thẻ đứng đúng chỗ mục «Hoạt động» cũ (dưới nhóm Khách phù hợp / Sửa / Bài đăng / Sao chép link). Đưa lên cao hơn không?
7. Nguồn lượt xem: làm cả ba tín hiệu (bot xem trước, trình duyệt trong ứng dụng, gắn nguồn lúc tạo link)?
8. Ngưỡng gợi ý: ≥ 10 lượt xem mỗi căn, ≥ 5 lượt xem mỗi nguồn, «chưa xem sau 3 ngày»?
