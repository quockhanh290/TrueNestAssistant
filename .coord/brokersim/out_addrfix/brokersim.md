# Bài giả lập môi giới toàn luồng — cây `D:\TrueNest\TrueNestADR`

Mọi số dưới đây do máy đo trên DB tạm (C:\tmp\brokersim), bot giả, máy chủ mini app thật và Chromium thật. AI đọc bài TẮT. Không gọi Telegram/API thật.

## Phần C. AI đọc bài
- **production_ai**: BẬT (theo cấu hình: start-all nạp khoá từ tệp, không có công tắc tắt)
- **verified_level**: cấu hình đã xác minh; tiến trình đang chạy thật chưa kiểm (không đọc được biến môi trường của tiến trình khác)
- **code_gate**: gọi API khi LISTING_AI != '0' VÀ biến môi trường ANTHROPIC_API_KEY không rỗng; thiếu một trong hai thì trả None và rơi về bộ đọc luật
- **sim_ai**: TẮT (LISTING_AI=0 và ANTHROPIC_API_KEY bị xoá khỏi môi trường của sim); không gọi API
- **gap**: Khoảng cách: production dùng AI Haiku đọc giá/quận/phường/đường/cọc/thuê tối thiểu/điện nước trước rồi mới tới bộ luật; sim chỉ đo bộ luật. Số trường giá, quận, cọc, thuê tối thiểu trong bảng A là CẬN DƯỚI của chất lượng production.
- chi tiết kiểm: start-all nạp tệp khoá=True, tệp khoá không rỗng=True, start-all đặt LISTING_AI=False

## Phần A1. Mỗi tin một dòng
Cột: căn = số căn tạo ra; tt = trạng thái ngay sau Lưu; hỏi = bot hỏi tiếp (nút nhanh/form); đăng = số căn `submitted` sau khi trả lời hết câu hỏi (trả lời tổng hợp: 2PN, 1 WC, full, trống ngay, 6 tháng, cọc 1, thú cưng 'allowed'); gold = so với PARSEGOLD (area/nội thất/cọc/thuê tối thiểu; giá, phòng ngủ, quận KHÔNG có đáp án gold).

| bài | cách | căn | tt | giá | PN | quận | m² | thiếu | hỏi | đăng | gold | bot trả lời đầu tiên |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| #1 | dán tay chữ+ảnh | 1 | draft | 6000000 | 0 | Ngũ Hành Sơn | – | 5 | có | 1 | không có đáp án | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #1 | forward chữ rồi ảnh | 1 | draft | 6000000 | 0 | Ngũ Hành Sơn | – | 5 | có | 1 | không có đáp án | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #1 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #1 | ảnh trước chữ sau | 1 | draft | 6000000 | 0 | Ngũ Hành Sơn | – | 5 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #2 | dán tay chữ+ảnh | 1 | draft | – | – | Sơn Trà | – | 7 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #2 | forward chữ rồi ảnh | 1 | draft | – | – | Sơn Trà | – | 7 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #2 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #2 | ảnh trước chữ sau | 1 | draft | – | – | Sơn Trà | – | 7 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #3 | dán tay chữ+ảnh | 1 | draft | 7000000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #3 | forward chữ rồi ảnh | 1 | draft | 7000000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #3 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #3 | ảnh trước chữ sau | 1 | draft | 7000000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #4 | dán tay chữ+ảnh | 1 | draft | 9500000 | 1 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #4 | forward chữ rồi ảnh | 1 | draft | 9500000 | 1 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #4 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #4 | ảnh trước chữ sau | 1 | draft | 9500000 | 1 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #5 | dán tay chữ+ảnh | 1 | draft | 15000000 | 1 | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #5 | forward chữ rồi ảnh | 1 | draft | 15000000 | 1 | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #5 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #5 | ảnh trước chữ sau | 1 | draft | 15000000 | 1 | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #6 | dán tay chữ+ảnh | 1 | draft | 9300000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #6 | forward chữ rồi ảnh | 1 | draft | 9300000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #6 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #6 | ảnh trước chữ sau | 1 | draft | 9300000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #7 | dán tay chữ+ảnh | 1 | draft | 10500000 | – | – | – | 4 | có | 1 | cọc:đúng, thuê:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #7 | forward chữ rồi ảnh | 1 | draft | 10500000 | – | – | – | 4 | có | 1 | cọc:đúng, thuê:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #7 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #7 | ảnh trước chữ sau | 1 | draft | 10500000 | – | – | – | 4 | có | 1 | cọc:đúng, thuê:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #8 | dán tay chữ+ảnh | 1 | draft | 11778000 | 1 | Hải Châu | – | 6 | có | 1 | không có đáp án | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #8 | forward chữ rồi ảnh | 1 | draft | 11778000 | 1 | Hải Châu | – | 6 | có | 1 | không có đáp án | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #8 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #8 | ảnh trước chữ sau | 1 | draft | 11778000 | 1 | Hải Châu | – | 6 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #9 | dán tay chữ+ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy là nội dung xe máy, nên chưa thể nhận 😅 Anh gửi bài ch |
| #9 | forward chữ rồi ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy là nội dung xe máy, nên chưa thể nhận 😅 Anh gửi bài ch |
| #9 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy là nội dung xe máy, nên chưa thể nhận 😅 Anh gửi bài ch |
| #9 | ảnh trước chữ sau | 0 | – | – | – | – | – | – | không | – | – | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #10 | dán tay chữ+ảnh | 1 | draft | 21000000 | 2 | Ngũ Hành Sơn | 60 | 5 | có | 1 | m2:đúng, nt:trống | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #10 | forward chữ rồi ảnh | 1 | draft | 21000000 | 2 | Ngũ Hành Sơn | 60 | 5 | có | 1 | m2:đúng, nt:trống | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #10 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #10 | ảnh trước chữ sau | 1 | draft | 21000000 | 2 | Ngũ Hành Sơn | 60 | 5 | có | 1 | m2:đúng, nt:trống | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #11 | dán tay chữ+ảnh | 1 | draft | 98800000 | 6 | Sơn Trà | – | 5 | có | 1 | thuê:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #11 | forward chữ rồi ảnh | 1 | draft | 98800000 | 6 | Sơn Trà | – | 5 | có | 1 | thuê:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #11 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #11 | ảnh trước chữ sau | 1 | draft | 98800000 | 6 | Sơn Trà | – | 5 | có | 1 | thuê:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #12 | dán tay chữ+ảnh | 1 | draft | 37000000 | 2 | – | 92 | 5 | có | 1 | m2:đúng, nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #12 | forward chữ rồi ảnh | 1 | draft | 37000000 | 2 | – | 92 | 5 | có | 1 | m2:đúng, nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #12 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #12 | ảnh trước chữ sau | 1 | draft | 37000000 | 2 | – | 92 | 5 | có | 1 | m2:đúng, nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #13 | dán tay chữ+ảnh | 1 | draft | 22000000 | 2 | Hải Châu | – | 5 | có | 1 | không có đáp án | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #13 | forward chữ rồi ảnh | 1 | draft | 22000000 | 2 | Hải Châu | – | 5 | có | 1 | không có đáp án | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #13 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #13 | ảnh trước chữ sau | 1 | draft | 22000000 | 2 | Hải Châu | – | 5 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #14 | dán tay chữ+ảnh | 1 | draft | – | 3 | – | – | 7 | có | 1 | không có đáp án | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #14 | forward chữ rồi ảnh | 1 | draft | – | 3 | – | – | 7 | có | 1 | không có đáp án | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #14 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #14 | ảnh trước chữ sau | 1 | draft | – | 3 | – | – | 7 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #15 | dán tay chữ+ảnh | 1 | draft | – | 1 | – | 80 | 8 | có | 1 | m2:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #15 | forward chữ rồi ảnh | 1 | draft | – | 1 | – | 80 | 8 | có | 1 | m2:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #15 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #15 | ảnh trước chữ sau | 1 | draft | – | 1 | – | 80 | 8 | có | 1 | m2:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #16 | dán tay chữ+ảnh | 1 | draft | – | 3 | – | – | 5 | có | 1 | nt:trống, thuê:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #16 | forward chữ rồi ảnh | 1 | draft | – | 3 | – | – | 5 | có | 1 | nt:trống, thuê:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #16 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #16 | ảnh trước chữ sau | 1 | draft | – | 3 | – | – | 5 | có | 1 | nt:trống, thuê:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #17 | dán tay chữ+ảnh | 1 | draft | 200000000 | 8 | – | 700 | 7 | có | 1 | m2:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #17 | forward chữ rồi ảnh | 1 | draft | 200000000 | 8 | – | 700 | 7 | có | 1 | m2:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #17 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #17 | ảnh trước chữ sau | 1 | draft | 200000000 | 8 | – | 700 | 7 | có | 1 | m2:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #18 | dán tay chữ+ảnh | 1 | draft | 25000000 | 4 | – | 100 | 6 | có | 1 | m2:đúng, nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #18 | forward chữ rồi ảnh | 1 | draft | 25000000 | 4 | – | 100 | 6 | có | 1 | m2:đúng, nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #18 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #18 | ảnh trước chữ sau | 1 | draft | 25000000 | 4 | – | 100 | 6 | có | 1 | m2:đúng, nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #19 | dán tay chữ+ảnh | 1 | draft | 14000000 | – | Cẩm Lệ | 75 | 6 | có | 1 | m2:đúng, nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #19 | forward chữ rồi ảnh | 1 | draft | 14000000 | – | Cẩm Lệ | 75 | 6 | có | 1 | m2:đúng, nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #19 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #19 | ảnh trước chữ sau | 1 | draft | 14000000 | – | Cẩm Lệ | 75 | 6 | có | 1 | m2:đúng, nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #20 | dán tay chữ+ảnh | 1 | draft | 11000000 | 2 | Thanh Khê | 110 | 4 | có | 1 | m2:đúng, nt:trống, cọc:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #20 | forward chữ rồi ảnh | 1 | draft | 11000000 | 2 | Thanh Khê | 110 | 4 | có | 1 | m2:đúng, nt:trống, cọc:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #20 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #20 | ảnh trước chữ sau | 1 | draft | 11000000 | 2 | Thanh Khê | 110 | 4 | có | 1 | m2:đúng, nt:trống, cọc:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #21 | dán tay chữ+ảnh | 1 | draft | – | – | – | 70 | 8 | có | 1 | m2:thừa(–→70), nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #21 | forward chữ rồi ảnh | 1 | draft | – | – | – | 70 | 8 | có | 1 | m2:thừa(–→70), nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #21 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #21 | ảnh trước chữ sau | 1 | draft | – | – | – | 70 | 8 | có | 1 | m2:thừa(–→70), nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #22 | dán tay chữ+ảnh | 1 | draft | 5900000 | – | – | – | 8 | có | 1 | không có đáp án | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #22 | forward chữ rồi ảnh | 1 | draft | 5900000 | – | – | – | 8 | có | 1 | không có đáp án | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #22 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #22 | ảnh trước chữ sau | 1 | draft | 5900000 | – | – | – | 8 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #23 | dán tay chữ+ảnh | 1 | draft | 200000000 | 7 | Hải Châu | 289 | 5 | có | 1 | m2:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #23 | forward chữ rồi ảnh | 1 | draft | 200000000 | 7 | Hải Châu | 289 | 5 | có | 1 | m2:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #23 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #23 | ảnh trước chữ sau | 1 | draft | 200000000 | 7 | Hải Châu | 289 | 5 | có | 1 | m2:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #24 | dán tay chữ+ảnh | 1 | draft | 4800000 | 0 | – | – | 5 | có | 1 | nt:đúng, thuê:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #24 | forward chữ rồi ảnh | 1 | draft | 4800000 | 0 | – | – | 5 | có | 1 | nt:đúng, thuê:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #24 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #24 | ảnh trước chữ sau | 1 | draft | 4800000 | 0 | – | – | 5 | có | 1 | nt:đúng, thuê:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #25 | dán tay chữ+ảnh | 1 | draft | 12000000 | 2 | Liên Chiểu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #25 | forward chữ rồi ảnh | 1 | draft | 12000000 | 2 | Liên Chiểu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #25 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #25 | ảnh trước chữ sau | 1 | draft | 12000000 | 2 | Liên Chiểu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #26 | dán tay chữ+ảnh | 1 | draft | 6700000 | 0 | – | – | 6 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #26 | forward chữ rồi ảnh | 1 | draft | 6700000 | 0 | – | – | 6 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #26 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #26 | ảnh trước chữ sau | 1 | draft | 6700000 | 0 | – | – | 6 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #27 | dán tay chữ+ảnh | 1 | draft | 15000000 | 2 | Sơn Trà | 118 | 5 | có | 1 | m2:đúng, nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #27 | forward chữ rồi ảnh | 1 | draft | 15000000 | 2 | Sơn Trà | 118 | 5 | có | 1 | m2:đúng, nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #27 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #27 | ảnh trước chữ sau | 1 | draft | 15000000 | 2 | Sơn Trà | 118 | 5 | có | 1 | m2:đúng, nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #28 | dán tay chữ+ảnh | 1 | draft | 28000000 | 3 | Hải Châu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:thừa(–→3) | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #28 | forward chữ rồi ảnh | 1 | draft | 28000000 | 3 | Hải Châu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:thừa(–→3) | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #28 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #28 | ảnh trước chữ sau | 1 | draft | 28000000 | 3 | Hải Châu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:thừa(–→3) | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #29 | dán tay chữ+ảnh | 1 | draft | 20000000 | 3 | Hải Châu | 105 | 3 | có | 1 | m2:thừa(–→105), nt:thừa(–→full) | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #29 | forward chữ rồi ảnh | 1 | draft | 20000000 | 3 | Hải Châu | 105 | 3 | có | 1 | m2:thừa(–→105), nt:thừa(–→full) | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #29 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #29 | ảnh trước chữ sau | 1 | draft | 20000000 | 3 | Hải Châu | 105 | 3 | có | 1 | m2:thừa(–→105), nt:thừa(–→full) | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #30 | dán tay chữ+ảnh | 1 | draft | 6500000 | – | Ngũ Hành Sơn | 38 | 5 | có | 1 | m2:thừa(–→38), nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #30 | forward chữ rồi ảnh | 1 | draft | 6500000 | – | Ngũ Hành Sơn | 38 | 5 | có | 1 | m2:thừa(–→38), nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #30 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| #30 | ảnh trước chữ sau | 1 | draft | 6500000 | – | Ngũ Hành Sơn | 38 | 5 | có | 1 | m2:thừa(–→38), nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| bài bán xe | dán tay chữ+ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy là nội dung xe máy, nên chưa thể nhận 😅 Anh gửi bài ch |
| bài bán xe | forward chữ rồi ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy là nội dung xe máy, nên chưa thể nhận 😅 Anh gửi bài ch |
| chữ rác | dán tay chữ+ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy chưa đủ dấu hiệu bất động sản, nên chưa thể nhận 😅 Anh |
| chữ rác | forward chữ rồi ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy chưa đủ dấu hiệu bất động sản, nên chưa thể nhận 😅 Anh |
| hai căn một tin | dán tay chữ+ảnh | 1 | draft | 22000000 | 2 | Hải Châu | – | 5 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| hai căn một tin | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | (im lặng) |
| tin cầu thuê | dán tay chữ+ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này có vẻ là nhu cầu tìm nhà. Anh muốn thêm khách từ nội dung này  |
| tin cầu thuê | forward chữ rồi ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này có vẻ là nhu cầu tìm nhà. Anh muốn thêm khách từ nội dung này  |
| giá usd | dán tay chữ+ảnh | 1 | draft | 13000000 | 2 | Sơn Trà | – | 5 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| giá 6mlm | dán tay chữ+ảnh | 1 | draft | – | 0 | Hải Châu | – | 6 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| giá 6tr5 | dán tay chữ+ảnh | 1 | draft | 6500000 | 1 | Ngũ Hành Sơn | – | 7 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| giá 6.500k | dán tay chữ+ảnh | 1 | draft | 6500000 | 1 | Sơn Trà | – | 6 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| giá $450 | dán tay chữ+ảnh | 1 | draft | 11700000 | 2 | Ngũ Hành Sơn | – | 5 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| chỉ ảnh | chỉ ảnh | 0 | – | – | – | – | – | – | không | – | – | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| ảnh có chú thích | ảnh có chú thích | 1 | draft | 9000000 | 2 | Sơn Trà | – | 6 | có | 1 | – | Anh đợi em 1 xíu nhé, em đang xử lý... ⏳ |
| ảnh có chú thích | forward ảnh có chú thích | 1 | draft | 9000000 | 2 | Sơn Trà | – | 6 | có | 1 | – | Em đang làm đây, anh đợi xíu nhé 💪 |

### Gold theo cách gửi (30 bài, trường có đáp án)
| cách | trường | có đáp án | đúng | trống | sai | thừa (đáp án trống mà máy đọc ra) |
|---|---|---|---|---|---|---|
| hand | area_m2 | 9 | 9 | 0 | 0 | 3 |
| hand | furnishing | 18 | 15 | 3 | 0 | 1 |
| hand | deposit_months | 4 | 4 | 0 | 0 | 0 |
| hand | min_lease_months | 5 | 5 | 0 | 0 | 1 |
| fwd2 | area_m2 | 9 | 9 | 0 | 0 | 3 |
| fwd2 | furnishing | 18 | 15 | 3 | 0 | 1 |
| fwd2 | deposit_months | 4 | 4 | 0 | 0 | 0 |
| fwd2 | min_lease_months | 5 | 5 | 0 | 0 | 1 |
| album | area_m2 | 0 | 0 | 0 | 0 | 0 |
| album | furnishing | 0 | 0 | 0 | 0 | 0 |
| album | deposit_months | 0 | 0 | 0 | 0 | 0 |
| album | min_lease_months | 0 | 0 | 0 | 0 | 0 |
| photo_first | area_m2 | 9 | 9 | 0 | 0 | 3 |
| photo_first | furnishing | 18 | 15 | 3 | 0 | 1 |
| photo_first | deposit_months | 4 | 4 | 0 | 0 | 0 |
| photo_first | min_lease_months | 5 | 5 | 0 | 0 | 1 |

## Phần A2. Mức trễ giữa các tin (GIẢ ĐỊNH, chưa đo trên Telegram thật)
Đồng hồ giả tăng tốc 25.0 lần; cửa sổ ảo: album 2 giây, gom 5 giây, thêm ảnh 3 giây. 'ghép đúng' = đúng 1 căn mang đúng chữ và đủ ảnh của nó; 'ảnh về đúng' = mọi ảnh đã nằm trong căn nào đó, không ảnh lạ.

| tình huống | căn | nháp chờ ảnh | ghép đúng | ảnh về đúng | số ảnh mỗi căn | bot trả lời đầu |
|---|---|---|---|---|---|---|
| S1 #13 cách 0.2s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 0.2s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #13 cách 1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 1s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #13 cách 3s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 3s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #13 cách 4.9s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 4.9s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #13 cách 5.1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 5.1s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #13 cách 8s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 8s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #13 cách 30s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 30s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #13 cách 120s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 120s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 0.2s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 0.2s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 1s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 3s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 3s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 4.9s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 4.9s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 5.1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 5.1s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 8s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 8s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 30s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 30s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 120s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 120s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 0.2s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 0.2s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 1s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 3s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 3s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 4.9s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 4.9s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 5.1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 5.1s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 8s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 8s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 30s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 30s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 120s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 120s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 0.2s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 0.2s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 1s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 3s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 3s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 4.9s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 4.9s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 5.1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 5.1s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 8s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 8s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 30s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 30s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 120s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 120s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 0.2s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 0.2s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 1s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 3s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 3s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 4.9s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 4.9s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 5.1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 5.1s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 8s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 8s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 30s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 30s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 120s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 120s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 0.2s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 0.2s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 1s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 3s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 3s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 4.9s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 4.9s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 5.1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 5.1s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 8s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 8s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 30s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 30s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 120s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 120s | 0 | 0 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S3 #3 album 3 ảnh cách 0.1s có media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #3 album 3 ảnh cách 0.1s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #3 album 3 ảnh cách 0.5s có media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #3 album 3 ảnh cách 0.5s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #3 album 3 ảnh cách 1.9s có media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #3 album 3 ảnh cách 1.9s không media_group_id | 1 | 0 | có | có | [3] | Em đang làm đây, anh đợi xíu nhé 💪 |
| S3 #3 album 3 ảnh cách 2.1s có media_group_id | 1 | 0 | có | có | [3] | Để em xem nào... 🔍 |
| S3 #3 album 3 ảnh cách 2.1s không media_group_id | 1 | 0 | có | có | [3] | Sắp xong rồi ạ! ✨ |
| S3 #3 album 3 ảnh cách 4s có media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #3 album 3 ảnh cách 4s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S4 #3 chữ tới giữa album | 1 | 0 | có | có | [3] | Em đã nhận ảnh rồi 📝 Anh gửi giúp em text mô tả că |
| S3 #13 album 3 ảnh cách 0.1s có media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 0.1s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 0.5s có media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 0.5s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 1.9s có media_group_id | 1 | 0 | có | có | [3] | Để em xem nào... 🔍 |
| S3 #13 album 3 ảnh cách 1.9s không media_group_id | 1 | 0 | có | có | [3] | Để em xem nào... 🔍 |
| S3 #13 album 3 ảnh cách 2.1s có media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 2.1s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 4s có media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 4s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S4 #13 chữ tới giữa album | 1 | 0 | có | có | [3] | Em đã nhận ảnh rồi 📝 Anh gửi giúp em text mô tả că |
| S5 #13 rồi #22 cách 1s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #13 rồi #22 cách 3s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #13 rồi #22 cách 6s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #3 rồi #25 cách 1s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #3 rồi #25 cách 3s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #3 rồi #25 cách 6s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #12 rồi #1 cách 1s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #12 rồi #1 cách 3s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #12 rồi #1 cách 6s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |

## Phần B. Phủ tính năng
### Gói Free (thiết lập: tier=free; gói thật lúc chạy web=free, sau khi duyệt nút bot=None)
| loại | đã đi | chặn theo gói | lỗi | chưa đi | tổng dòng |
|---|---|---|---|---|---|
| lệnh bot | 0 | 0 | 0 | 0 | 0 |
| nút bot | 0 | 0 | 0 | 0 | 0 |
| web API | 28 | 1 | 4 | 1 | 34 |
| trang khách /s/ | 0 | 0 | 0 | 0 | 0 |
| trang mini app | 34 | 0 | 8 | 2 | 44 |
| thao tác Chromium | 4 | 0 | 1 | 0 | 5 |
- Lệnh bot đăng ký: 23; tiền tố nút (callback) trong on_callback: 173, đã bấm ít nhất một nút thuộc 0; tuyến mini app khai báo: 44 (đi 34).

| loại | mục | kết quả | chi tiết / lỗi |
|---|---|---|---|
| bot | (cả phần bot) | lỗi | FileNotFoundError(2, 'No such file or directory') return io.open(self, mode, buffering, encoding, errors, newline) |
| web API | GET hôm nay | đã đi | 200 {"registered": false, "bot_link": ""} |
| web API | GET danh sách căn | đã đi | 200 {"items": [{"id": "tg:f4819a50772c", "title": "2PN · SEED0", "price": "9tr", "price_vnd": 9000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", "are |
| web API | GET chi tiết căn | đã đi | 200 {"id": "tg:f4819a50772c", "title": "2PN · SEED0", "price": "9tr", "price_vnd": 9000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", "area_m2": 60.0 |
| web API | GET mã trường (listing-codes) | đã đi | 200 {"fields": {"amenities": {"pool": {"vi": "Hồ bơi", "en": "Pool", "ko": "수영장", "zh": "游泳池", "ru": "бассейн"}, "gym": {"vi": "Gym", "en": "Gym", "ko |
| web API | GET tuỳ chọn khu vực | đã đi | 200 {"districts": ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"], "wards": [{"name": "Hải Châu", "districts" |
| web API | THÊM ẢNH qua web (POST /api/photos, PNG 1x1) | đã đi | 201 {"url": "/media/5694c04339b440d281ab3ee482abcefa.png", "thumbnail_url": "/media/5694c04339b440d281ab3ee482abcefa.png.thumb.jpg", "dhash": "0000000 |
| web API | THÊM căn (POST /api/listings) | lỗi | 409 {"error": "duplicate_listing", "error_vi": "Căn này có vẻ giống một căn đã đăng. Bạn xem căn cũ, hoặc bấm Vẫn tạo mới nếu đây là căn khác.", "cand |
| web API | SỬA/trạng thái/xoá căn | chưa đi | không tạo được căn mới ở bước trên |
| web API | THÊM khách | đã đi | 201 {"id": "cli:e9589375f6cd", "client": {"id": "cli:e9589375f6cd", "name": "Minh", "phone": "0902222222", "phone_text": "0902222222", "status": "new" |
| web API | GET danh sách khách | đã đi | 200 {"clients": [{"id": "cli:2357aef54c02", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "ur |
| web API | GET chi tiết khách | đã đi | 200 {"id": "cli:2357aef54c02", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "urgency": "norm |
| web API | SỬA khách | đã đi | 200 {"updated": ["budget_max"], "ask_commission": false, "client": {"id": "cli:2357aef54c02", "name": "Lan", "phone": "0901111111", "phone_text": "090 |
| web API | ghi chú khách | đã đi | 200 {"ok": true} |
| web API | GET căn hợp với khách | đã đi | 200 {"client": {"id": "cli:2357aef54c02", "name": "Lan", "budget_min": null, "budget_max": 14000000.0, "bedrooms": 2.0, "accepted_bedrooms": [2], "dis |
| web API | ĐẶT lịch xem | đã đi | 201 {"id": "vw:86f366b97eb5", "scheduled_at": 1795143600.0, "warnings": []} |
| web API | GET lịch xem | đã đi | 200 {"viewings": [{"id": "vw:86f366b97eb5", "client_id": "cli:2357aef54c02", "client_name": "Lan", "listing_ids": ["tg:f4819a50772c"], "scheduled_at": |
| web API | GHI hoa hồng (deal) | đã đi | 201 {"id": "deal:ba6f0fb6410a", "commission_vnd": 5000000.0, "fee": {"platform_fee_vnd": 1000000, "paid": false, "bank": "", "momo": "", "transfer_not |
| web API | GET deal | đã đi | 200 {"month_total": 5000000, "fee_paid_vnd": 0, "fee_owed_vnd": 1000000, "month": "2026-10", "closed": [], "negotiating": [{"id": "deal:ba6f0fb6410a", |
| web API | SỬA deal | đã đi | 200 {"id": "deal:ba6f0fb6410a", "commission_vnd": 6000000.0, "platform_fee_vnd": 1200000, "closed_at": 1792972800.0, "notes": "", "fee_paid": false, " |
| web API | xem trước gửi khách | lỗi | 400 {"error": "not_found", "error_vi": "Khách hoặc tin không còn nữa."} |
| web API | GỬI khách → tạo trang chia sẻ | lỗi | 400 {"error": "not_found", "error_vi": "Khách hoặc tin không còn nữa.", "listing_ids": ["tg:f4819a50772c"]} |
| web API | GET trang đã chia sẻ | đã đi | 200 {"shares": []} |
| web API | GET hồ sơ | đã đi | 200 {"name": "", "phone": "", "zalo": "", "facebook": "", "pronoun": "", "address": "bạn", "tier": "free", "tier_expires_at": null, "score": 82, "comp |
| web API | SỬA hồ sơ | đã đi | 200 {"ok": true} |
| web API | GET gói (premium/status) | đã đi | 200 {"tier": "free", "tier_expires_at": null, "trial_available": true, "pending": null, "trials": {"xbroker_match": {"remaining": 3, "limit": 3}}, "pl |
| web API | GET giới thiệu | đã đi | 200 {"link": "", "invited": 0, "qualified": 0, "needed": 3, "reward_months_active": 0, "max_stack": 3} |
| web API | GET tuỳ chọn thông báo | đã đi | 200 {"prefs": [{"key": "notify_match", "label": "🎯 Lead phù hợp", "enabled": true}, {"key": "notify_quality", "label": "📉 Chất lượng tin", "enabled":  |
| web API | GET mẫu tin nhắn | đã đi | 200 {"items": [{"key": "chao", "id": null, "builtin": true, "name": "👋 Chào khách mới", "title": "Chào khách mới", "content": "Chào {client_name}! Em  |
| web API | THÊM mẫu tin | chặn theo gói | 402 tier_required cần premium |
| web API | GET cài đặt bài đăng | đã đi | 200 {"settings": {"location_level": "full", "show_deposit": true, "show_costs": true, "show_terms": true, "show_phone": true}} |
| web API | GET tin lưu (posts) | đã đi | 200 {"items": [{"listing_id": "tg:19f003f22182", "title": "2PN · SEED1", "price": "12tr", "price_vnd": 12000000.0, "district": "Hải Châu", "cover": nu |
| web API | GET liên kết môi giới (xbroker) | đã đi | 200 {"requests": [], "trial": {"allowed": true, "remaining": 3, "required_tier": "premium", "upgrade_text": "Nâng gói Premium"}} |
| trang mini app | /contacts/:id | lỗi | →/v2/contacts/tg:f4819a50772c «◎ Could not load the list Check your connection and try again. Your contact is unaffected. Try again» console: Failed t |
| trang mini app | /debrief/:id | lỗi | →/v2/debrief/tg:f4819a50772c «Không tải được buổi xem Kiểm tra mạng rồi thử lại. Phản hồi của bạn không bị mất. Thử lại» console: Failed to load resou |
| trang mini app | /listings/new | đã đi | →/v2/listings/new «Thêm căn Thêm căn Ảnh (bắt buộc) Ảnh căn 0/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Cần có ít nhất 1 ảnh để lưu tin.…» |
| trang mini app | /listings/:id/edit | đã đi | →/v2/listings/tg:f4819a50772c/edit «Sửa căn Sửa căn 2PN · SEED0 Ảnh (bắt buộc) Ảnh căn 1/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Ảnh Telegram chưa có U…» |
| trang mini app | /clients/new | đã đi | →/v2/clients/new «Thêm khách Thêm khách Dán tin khách Đọc tin Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính…» |
| trang mini app | /clients/:id/edit | đã đi | →/v2/clients/cli:2357aef54c02/edit «Sửa khách Sửa khách Lan Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính không bắt buộc Nam …» |
| trang mini app | /viewings/new | đã đi | →/v2/viewings/new «Đặt lịch xem Đặt lịch xem Khách Chọn khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm khách mới Ho…» |
| trang mini app | /deals/new | đã đi | →/v2/deals/new «Ghi nhận hoa hồng Ghi nhận hoa hồng Khách Chọn khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm kh…» |
| trang mini app | /profile/edit | đã đi | →/v2/profile/edit «Sửa hồ sơ Sửa hồ sơ Tên, số điện thoại và Zalo hiện trên trang chia sẻ cho khách. Tên và cách xưng hô Tên hiể…» |
| trang mini app | / | đã đi | →/v2/ «TrueNest Chào mừng đến TrueNest Mở chat bot để bắt đầu tài khoản môi giới. Mở chat bot» |
| trang mini app | /welcome | lỗi | →/v2/welcome «Chào mừng Chào mừng Chào mừng đến TrueNest Mở chat bot để đăng ký tài khoản môi giới. Mở chat bot» console: Failed to load resource: net |
| trang mini app | /dashboard | đã đi | →/v2/dashboard «Dashboard Dashboard Hôm nay Hôm nay chưa có buổi xem nào. Lịch xem 0 sắp tới Tin cũ 0 cần làm mới Theo dõi 0 …» |
| trang mini app | /listings | đã đi | →/v2/listings «Căn hộ Căn hộ Quản lý căn Trang đã chia sẻ Bài đăng sẵn Chọn để gửi Còn trống Nuôi thú cưng Đã thuê 2 căn Thê…» |
| trang mini app | /listings/:id/clients | đã đi | →/v2/listings/tg:f4819a50772c/clients «Khách hợp với căn Chưa có khách phù hợp Căn có giá, diện tích và số phòng ngủ đầy đủ sẽ khớp với nhiều khách …» |
| trang mini app | /listings/:id | đã đi | →/v2/listings/tg:f4819a50772c «2PN · SEED0 37 1 Điểm AI 37 Thiếu thông tin: Số phòng tắm, Loại hình, Ngày trống, Thời hạn thuê tối thiểu, Ti…» |
| trang mini app | /clients | đã đi | →/v2/clients «Khách Khách Quản lý khách Lịch xem Deal và hoa hồng Khách 2 đang theo dõi Khách gấp 0 không có khách gấp Có l…» |
| trang mini app | /clients/:id | đã đi | →/v2/clients/cli:2357aef54c02 «Lan Khách L Đã thuê Ngân sách thuê / tháng ≤ 14 tr Hải Châu 0901111111 Gọi Lịch xem 1 đã đặt cho khách Căn đã…» |
| trang mini app | /viewings | đã đi | →/v2/viewings «Lịch xem Lịch xem Chờ xác nhận 0 không có lịch chờ Hôm nay 0 chưa có lịch 7 ngày tới 0 buổi sắp tới 1 lịch sắ…» |
| trang mini app | /deals | đã đi | →/v2/deals «Hoa hồng Hoa hồng Ghi nhận hoa hồng Tổng hoa hồng mọi deal · tháng 10/2026 6tr Phí sàn đã trả 0tr 0 deal · ho…» |
| trang mini app | /deals/:id | đã đi | →/v2/deals/deal:ba6f0fb6410a «Sửa hoa hồng Sửa hoa hồng L Lan 2PN · SEED0 · 26/10 Thông tin deal Hoa hồng nhận được (đồng) Ngày chốt Ghi ch…» |
| trang mini app | /shares | đã đi | →/v2/shares «Trang đã chia sẻ Trang đã chia sẻ Chưa chia sẻ trang nào Bấm Chia sẻ trên thẻ căn để tạo trang gửi cho khách.…» |
| trang mini app | /xbroker | đã đi | →/v2/xbroker «Liên kết broker Liên kết broker Chưa có yêu cầu nào Bot sẽ nhắn khi có yêu cầu khớp với căn đang có, nếu bật …» |
| trang mini app | /profile | đã đi | →/v2/profile «Hồ sơ Hồ sơ G Môi giới Gói Miễn phí Chưa có số điện thoại Điểm uy tín 82 /100 Tin đầy đủ (60%) 70% Độ mới của…» |
| trang mini app | /send/clients | đã đi | →/v2/send/clients «Chọn khách Chọn khách Chưa chọn căn nào Chọn căn trước khi gửi cho khách. Mở danh sách căn» |
| trang mini app | /send/review | đã đi | →/v2/send/review «Xem lại Xem lại Chưa chọn căn nào Chọn căn trước khi gửi cho khách. Mở danh sách căn» |
| trang mini app | /clients/:id/matches | đã đi | →/v2/clients/cli:2357aef54c02/matches «Căn hợp với khách Căn hợp với khách L Lan 2PN 0 căn khớp 0 đã chọn — khớp cao nhất Chưa có căn khớp Thử nới t…» |
| trang mini app | /listings/:id/post | đã đi | →/v2/listings/tg:f4819a50772c/post «Bài đăng Bài đăng 2PN · SEED0 9tr/tháng · Sơn Trà Tiếng Việt chưa có English chưa có 한국어 chưa có 中文 chưa có Р…» |
| trang mini app | /settings | đã đi (có chặn gói) | →/v2/settings «Cài đặt Cài đặt Cài đặt Cài đặt thông báo Bài đăng hiện gì Nâng cấp gói» |
| trang mini app | /settings/post | đã đi | →/v2/settings/post «Bài đăng hiện gì Bài đăng hiện gì Địa chỉ Chỉ quận Quận + phường Thêm tên đường Đầy đủ Hiển thị Cọc và thuê t…» |
| trang mini app | /profile/notifications | đã đi | →/v2/profile/notifications «Thông báo Thông báo 7/7 đang bật Đang bật 7 Đã tắt 0 Loại thông báo Khách khớp căn đang có Khi có khách của b…» |
| trang mini app | /profile/upgrade | đã đi (có chặn gói) | →/v2/profile/upgrade «Nâng cấp gói Nâng cấp gói Gói hiện tại Miễn phí Dùng thử Premium 14 ngày Các gói Miễn phí Gói hiện tại Miễn p…» |
| trang mini app | /xbroker/:id | chưa đi | thiếu dữ liệu mẫu để điền tham số (không có yêu cầu liên môi giới / deal / mẫu tuỳ chỉnh) |
| trang mini app | /offers/:id | lỗi | →/v2/offers/tg:f4819a50772c «The network is unavailable. Please try again. Try again» console: Failed to load resource: the server responded with a st |
| trang mini app | /offers/:id/home/:key | lỗi | →/v2/offers/tg:f4819a50772c/home/tg:f4819a50772c «The network is unavailable. Please try again. Try again» console: Failed to load resource: the serve |
| trang mini app | /request/:id | lỗi | →/v2/request/tg:f4819a50772c «The network is unavailable. Please try again. Try again» console: Failed to load resource: the server responded with a s |
| trang mini app | /schedule/:id | lỗi | →/v2/schedule/tg:f4819a50772c «Could not load. Try again» console: Failed to load resource: the server responded with a status of 503 (Service Unavail |
| trang mini app | /pick/:id | lỗi | →/v2/pick/tg:f4819a50772c «Not found. Decline» 404 /api/renter-viewing/tg:f4819a50772c |
| trang mini app | /help | đã đi | →/v2/help «Hướng dẫn Hướng dẫn Bốn việc thường làm 1 Thêm căn Gửi tin đăng và ảnh cho bot; bot tách thông tin và báo phầ…» |
| trang mini app | /tools | đã đi | →/v2/tools «Công cụ Công cụ Mẫu tin nhắn 4 mẫu có sẵn · 0 mẫu riêng Bài đăng sẵn Bài đăng của các căn đang cho thuê, sao …» |
| trang mini app | /tools/marketing | đã đi | →/v2/tools/marketing «Bài đăng sẵn Bài đăng sẵn 1 căn · 0 đã có bài tiếng Việt 12tr /tháng 2PN · SEED1 Hải Châu Chưa có bài Tạo bài…» |
| trang mini app | /tools/templates | đã đi | →/v2/tools/templates «Mẫu tin nhắn Mẫu tin nhắn Chưa chọn khách Chỗ cần điền sẽ để [ ]. Bấm để chọn khách hoặc căn. Mẫu có sẵn 4 Ch…» |
| trang mini app | /tools/templates/new | đã đi | →/v2/tools/templates/new «Thêm mẫu Thêm mẫu Tên mẫu bắt buộc 0/60 Nội dung bắt buộc 0/2.000 Chèn chỗ trống Tên khách Tên bạn Số phòng K…» |
| trang mini app | /tools/templates/:id/edit | chưa đi | thiếu dữ liệu mẫu để điền tham số (không có yêu cầu liên môi giới / deal / mẫu tuỳ chỉnh) |
| trang mini app | /tools/templates/:key | đã đi | →/v2/tools/templates/greet «Chi tiết mẫu Chi tiết mẫu Không tìm thấy mẫu này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăn…» |
| thao tác Chromium | danh sách căn → mở chi tiết | đã đi | 2 thẻ; bấm thẻ đầu → /v2/listings/tg%3Af4819a50772c |
| thao tác Chromium | chọn nhiều căn → chọn khách → xem lại → gửi | lỗi | AssertionError('board: pick tg:f4819a50772c: could not tap \'[data-pick="tg:f4819a50772c"]\' on /v2/listings') @ File "D:\TrueNest\TrueNestADR\tests\a |
| thao tác Chromium | form THÊM khách → lưu | đã đi | 5 ô nhập; khách đã vào DB; sau lưu → /v2/clients/new |
| thao tác Chromium | form SỬA căn → lưu | đã đi | 17 ô; giá mới đã vào DB; sau lưu → /v2/listings/tg:f4819a50772c/edit |
| thao tác Chromium | form THÊM căn (mở, đếm ô) | đã đi | 13 ô nhập; nút đáy={'text': 'Lưu căn', 'disabled': True} |
| web API | xin nâng gói (premium/request) | đã đi | 200 {"id": "pr:ff440f2afefb", "tier": "premium"} |
| web API | bắt đầu thử cá nhân (premium/trial) | lỗi | 409 {"error": "trial_used", "error_vi": "Bạn đã dùng lượt thử cá nhân rồi."} |

Tiền tố nút CHƯA bấm được (173): addphoto:, amt:, batch:done, batch:more, buf:done, buf:more, cfm:add_hl:, cfm:area:, cfm:edit:, cfm:hl_done:, cfm:save:, client:, client:broadcast:, client:delconfirm:, client:delete:, client:edit:, client:editfield:, client:manual:, client:match:, client:more:, client:note:, client:reqs:, client:send:, client:setgender:, client:setstatus:, client:seturg:, client:status:, clientadd:skipphone, clientadd:urg:, clients:addmode:, clients:bedpick:, clients:cancel, clients:extrareq:skip:, clients:filter:, clients:fix:, clients:fixchoice:, clients:fixpage:, clients:fixval:, clients:frompost, clients:list:, clients:more:, clients:new, clients:reqarea:, clients:reqbed:, cms:, contact:edit:, deal:, del:, delcancel:, delconfirm:, delete:, delok:, detail:, drafts:resume, dup:, ed:, edit:, editcancel:, editfield:, editpick:, editval:, enrich:back, enrich:done, enrich:later, enrich:more, enrich:next, enrich:page:, enrich:skip, enrich:start, enrich:t:, eve:, flt:, guided:amen:, guided:back, guided:badd, guided:bback, guided:bset:, guided:mode:free, guided:mode:guided, guided:nophoto, guided:sback, guided:set:, guided:skip, guided:sset:, guided:sset:custom, guided:wback, guided:wset:, help:topic:, hint:go:, hint:skip, imgdup:, lclients:, mc:, menu:back, menu:clients, menu:clients:menu, menu:deals, menu:help, menu:home, menu:list:, menu:listings, menu:match, menu:new, menu:premium, menu:profile, menu:templates, menu:viewings, menu:write, ml:, mreq:close:, mresp:accept:, mresp:back:, mresp:cancel, mresp:connect:, mresp:decline:, mresp:msg:, mresp:view:, notify:, onboard2:pronoun:, onboard2:skip_phone, onboard:dname:, onboard:pronoun:, onboard:skip_phone, paste:, pay:confirm:, pay:receipt_no, pay:receipt_yes, pay:reject:, photos:, pick:, postdesc:, postdescok:, postregen:, postregenok:, postset:lvl:, postset:open, postset:sw:, premium:paid, premium:paid:, premium:plans, premium:trial, premium:want:, qdetail:, qrented:, referral:, refresh:, rented:, rf:, rpt:dismiss:, rpt:page:, rpt:pen:, rpt:unpen:, send2client:, setstatus:, share:cancel:, share:confirm:, st:, stale:, stray:new, stray:new:, stray:yes, stray:yes:, tpl:, vw:, write:, write:new, writeaddlang:, writecopy:, writeedit:, writegenlang:, writelang:, writelpage:, writeview:

### Gói Premium (thiết lập: tier=premium; gói thật lúc chạy web=free, sau khi duyệt nút bot=None)
| loại | đã đi | chặn theo gói | lỗi | chưa đi | tổng dòng |
|---|---|---|---|---|---|
| lệnh bot | 0 | 0 | 0 | 0 | 0 |
| nút bot | 0 | 0 | 0 | 0 | 0 |
| web API | 28 | 1 | 4 | 1 | 34 |
| trang khách /s/ | 0 | 0 | 0 | 0 | 0 |
| trang mini app | 35 | 0 | 7 | 2 | 44 |
| thao tác Chromium | 4 | 0 | 1 | 0 | 5 |
- Lệnh bot đăng ký: 23; tiền tố nút (callback) trong on_callback: 173, đã bấm ít nhất một nút thuộc 0; tuyến mini app khai báo: 44 (đi 35).

| loại | mục | kết quả | chi tiết / lỗi |
|---|---|---|---|
| bot | (cả phần bot) | lỗi | FileNotFoundError(2, 'No such file or directory') return io.open(self, mode, buffering, encoding, errors, newline) |
| web API | GET hôm nay | đã đi | 200 {"registered": false, "bot_link": ""} |
| web API | GET danh sách căn | đã đi | 200 {"items": [{"id": "tg:9b8e03c75463", "title": "2PN · SEED0", "price": "9tr", "price_vnd": 9000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", "are |
| web API | GET chi tiết căn | đã đi | 200 {"id": "tg:9b8e03c75463", "title": "2PN · SEED0", "price": "9tr", "price_vnd": 9000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", "area_m2": 60.0 |
| web API | GET mã trường (listing-codes) | đã đi | 200 {"fields": {"amenities": {"pool": {"vi": "Hồ bơi", "en": "Pool", "ko": "수영장", "zh": "游泳池", "ru": "бассейн"}, "gym": {"vi": "Gym", "en": "Gym", "ko |
| web API | GET tuỳ chọn khu vực | đã đi | 200 {"districts": ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"], "wards": [{"name": "Hải Châu", "districts" |
| web API | THÊM ẢNH qua web (POST /api/photos, PNG 1x1) | đã đi | 201 {"url": "/media/706118b436d64ef2a9aa63a1f4c581c2.png", "thumbnail_url": "/media/706118b436d64ef2a9aa63a1f4c581c2.png.thumb.jpg", "dhash": "0000000 |
| web API | THÊM căn (POST /api/listings) | lỗi | 409 {"error": "duplicate_listing", "error_vi": "Căn này có vẻ giống một căn đã đăng. Bạn xem căn cũ, hoặc bấm Vẫn tạo mới nếu đây là căn khác.", "cand |
| web API | SỬA/trạng thái/xoá căn | chưa đi | không tạo được căn mới ở bước trên |
| web API | THÊM khách | đã đi | 201 {"id": "cli:ff99f245ae6b", "client": {"id": "cli:ff99f245ae6b", "name": "Minh", "phone": "0902222222", "phone_text": "0902222222", "status": "new" |
| web API | GET danh sách khách | đã đi | 200 {"clients": [{"id": "cli:7409dc0209c3", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "ur |
| web API | GET chi tiết khách | đã đi | 200 {"id": "cli:7409dc0209c3", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "urgency": "norm |
| web API | SỬA khách | đã đi | 200 {"updated": ["budget_max"], "ask_commission": false, "client": {"id": "cli:7409dc0209c3", "name": "Lan", "phone": "0901111111", "phone_text": "090 |
| web API | ghi chú khách | đã đi | 200 {"ok": true} |
| web API | GET căn hợp với khách | đã đi | 200 {"client": {"id": "cli:7409dc0209c3", "name": "Lan", "budget_min": null, "budget_max": 14000000.0, "bedrooms": 2.0, "accepted_bedrooms": [2], "dis |
| web API | ĐẶT lịch xem | đã đi | 201 {"id": "vw:b6108b7cdcdb", "scheduled_at": 1795143600.0, "warnings": []} |
| web API | GET lịch xem | đã đi | 200 {"viewings": [{"id": "vw:b6108b7cdcdb", "client_id": "cli:7409dc0209c3", "client_name": "Lan", "listing_ids": ["tg:9b8e03c75463"], "scheduled_at": |
| web API | GHI hoa hồng (deal) | đã đi | 201 {"id": "deal:547fab6b42cb", "commission_vnd": 5000000.0, "fee": {"platform_fee_vnd": 1000000, "paid": false, "bank": "", "momo": "", "transfer_not |
| web API | GET deal | đã đi | 200 {"month_total": 5000000, "fee_paid_vnd": 0, "fee_owed_vnd": 1000000, "month": "2026-10", "closed": [], "negotiating": [{"id": "deal:547fab6b42cb", |
| web API | SỬA deal | đã đi | 200 {"id": "deal:547fab6b42cb", "commission_vnd": 6000000.0, "platform_fee_vnd": 1200000, "closed_at": 1792972800.0, "notes": "", "fee_paid": false, " |
| web API | xem trước gửi khách | lỗi | 400 {"error": "not_found", "error_vi": "Khách hoặc tin không còn nữa."} |
| web API | GỬI khách → tạo trang chia sẻ | lỗi | 400 {"error": "not_found", "error_vi": "Khách hoặc tin không còn nữa.", "listing_ids": ["tg:9b8e03c75463"]} |
| web API | GET trang đã chia sẻ | đã đi | 200 {"shares": []} |
| web API | GET hồ sơ | đã đi | 200 {"name": "", "phone": "", "zalo": "", "facebook": "", "pronoun": "", "address": "bạn", "tier": "free", "tier_expires_at": null, "score": 82, "comp |
| web API | SỬA hồ sơ | đã đi | 200 {"ok": true} |
| web API | GET gói (premium/status) | đã đi | 200 {"tier": "free", "tier_expires_at": null, "trial_available": true, "pending": null, "trials": {"xbroker_match": {"remaining": 3, "limit": 3}}, "pl |
| web API | GET giới thiệu | đã đi | 200 {"link": "", "invited": 0, "qualified": 0, "needed": 3, "reward_months_active": 0, "max_stack": 3} |
| web API | GET tuỳ chọn thông báo | đã đi | 200 {"prefs": [{"key": "notify_match", "label": "🎯 Lead phù hợp", "enabled": true}, {"key": "notify_quality", "label": "📉 Chất lượng tin", "enabled":  |
| web API | GET mẫu tin nhắn | đã đi | 200 {"items": [{"key": "chao", "id": null, "builtin": true, "name": "👋 Chào khách mới", "title": "Chào khách mới", "content": "Chào {client_name}! Em  |
| web API | THÊM mẫu tin | chặn theo gói | 402 tier_required cần premium |
| web API | GET cài đặt bài đăng | đã đi | 200 {"settings": {"location_level": "full", "show_deposit": true, "show_costs": true, "show_terms": true, "show_phone": true}} |
| web API | GET tin lưu (posts) | đã đi | 200 {"items": [{"listing_id": "tg:8f7559d432b4", "title": "2PN · SEED1", "price": "12tr", "price_vnd": 12000000.0, "district": "Hải Châu", "cover": nu |
| web API | GET liên kết môi giới (xbroker) | đã đi | 200 {"requests": [], "trial": {"allowed": true, "remaining": 3, "required_tier": "premium", "upgrade_text": "Nâng gói Premium"}} |
| trang mini app | /contacts/:id | lỗi | →/v2/contacts/tg:9b8e03c75463 «◎ Could not load the list Check your connection and try again. Your contact is unaffected. Try again» console: Failed t |
| trang mini app | /debrief/:id | lỗi | →/v2/debrief/tg:9b8e03c75463 «Không tải được buổi xem Kiểm tra mạng rồi thử lại. Phản hồi của bạn không bị mất. Thử lại» console: Failed to load resou |
| trang mini app | /listings/new | đã đi | →/v2/listings/new «Thêm căn Thêm căn Ảnh (bắt buộc) Ảnh căn 0/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Cần có ít nhất 1 ảnh để lưu tin.…» |
| trang mini app | /listings/:id/edit | đã đi | →/v2/listings/tg:9b8e03c75463/edit «Sửa căn Sửa căn 2PN · SEED0 Ảnh (bắt buộc) Ảnh căn 1/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Ảnh Telegram chưa có U…» |
| trang mini app | /clients/new | đã đi | →/v2/clients/new «Thêm khách Thêm khách Dán tin khách Đọc tin Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính…» |
| trang mini app | /clients/:id/edit | đã đi | →/v2/clients/cli:7409dc0209c3/edit «Sửa khách Sửa khách Lan Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính không bắt buộc Nam …» |
| trang mini app | /viewings/new | đã đi | →/v2/viewings/new «Đặt lịch xem Đặt lịch xem Khách Chọn khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm khách mới Ho…» |
| trang mini app | /deals/new | đã đi | →/v2/deals/new «Ghi nhận hoa hồng Ghi nhận hoa hồng Khách Chọn khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm kh…» |
| trang mini app | /profile/edit | đã đi | →/v2/profile/edit «Sửa hồ sơ Sửa hồ sơ Tên, số điện thoại và Zalo hiện trên trang chia sẻ cho khách. Tên và cách xưng hô Tên hiể…» |
| trang mini app | / | đã đi | →/v2/ «TrueNest Chào mừng đến TrueNest Mở chat bot để bắt đầu tài khoản môi giới. Mở chat bot» |
| trang mini app | /welcome | đã đi | →/v2/welcome «Chào mừng Chào mừng Chào mừng đến TrueNest Mở chat bot để đăng ký tài khoản môi giới. Mở chat bot» |
| trang mini app | /dashboard | đã đi | →/v2/dashboard «Dashboard Dashboard Hôm nay Hôm nay chưa có buổi xem nào. Lịch xem 0 sắp tới Tin cũ 0 cần làm mới Theo dõi 0 …» |
| trang mini app | /listings | đã đi | →/v2/listings «Căn hộ Căn hộ Quản lý căn Trang đã chia sẻ Bài đăng sẵn Chọn để gửi Còn trống Nuôi thú cưng Đã thuê 2 căn Thê…» |
| trang mini app | /listings/:id/clients | đã đi | →/v2/listings/tg:9b8e03c75463/clients «Khách hợp với căn Chưa có khách phù hợp Căn có giá, diện tích và số phòng ngủ đầy đủ sẽ khớp với nhiều khách …» |
| trang mini app | /listings/:id | đã đi | →/v2/listings/tg:9b8e03c75463 «2PN · SEED0 37 1 Điểm AI 37 Thiếu thông tin: Số phòng tắm, Loại hình, Ngày trống, Thời hạn thuê tối thiểu, Ti…» |
| trang mini app | /clients | đã đi | →/v2/clients «Khách Khách Quản lý khách Lịch xem Deal và hoa hồng Khách 2 đang theo dõi Khách gấp 0 không có khách gấp Có l…» |
| trang mini app | /clients/:id | đã đi | →/v2/clients/cli:7409dc0209c3 «Lan Khách L Đã thuê Ngân sách thuê / tháng ≤ 14 tr Hải Châu 0901111111 Gọi Lịch xem 1 đã đặt cho khách Căn đã…» |
| trang mini app | /viewings | đã đi | →/v2/viewings «Lịch xem Lịch xem Chờ xác nhận 0 không có lịch chờ Hôm nay 0 chưa có lịch 7 ngày tới 0 buổi sắp tới 1 lịch sắ…» |
| trang mini app | /deals | đã đi | →/v2/deals «Hoa hồng Hoa hồng Ghi nhận hoa hồng Tổng hoa hồng mọi deal · tháng 10/2026 6tr Phí sàn đã trả 0tr 0 deal · ho…» |
| trang mini app | /deals/:id | đã đi | →/v2/deals/deal:547fab6b42cb «Sửa hoa hồng Sửa hoa hồng L Lan 2PN · SEED0 · 26/10 Thông tin deal Hoa hồng nhận được (đồng) Ngày chốt Ghi ch…» |
| trang mini app | /shares | đã đi | →/v2/shares «Trang đã chia sẻ Trang đã chia sẻ Chưa chia sẻ trang nào Bấm Chia sẻ trên thẻ căn để tạo trang gửi cho khách.…» |
| trang mini app | /xbroker | đã đi | →/v2/xbroker «Liên kết broker Liên kết broker Chưa có yêu cầu nào Bot sẽ nhắn khi có yêu cầu khớp với căn đang có, nếu bật …» |
| trang mini app | /profile | đã đi | →/v2/profile «Hồ sơ Hồ sơ G Môi giới Gói Miễn phí Chưa có số điện thoại Điểm uy tín 82 /100 Tin đầy đủ (60%) 70% Độ mới của…» |
| trang mini app | /send/clients | đã đi | →/v2/send/clients «Chọn khách Chọn khách Chưa chọn căn nào Chọn căn trước khi gửi cho khách. Mở danh sách căn» |
| trang mini app | /send/review | đã đi | →/v2/send/review «Xem lại Xem lại Chưa chọn căn nào Chọn căn trước khi gửi cho khách. Mở danh sách căn» |
| trang mini app | /clients/:id/matches | đã đi | →/v2/clients/cli:7409dc0209c3/matches «Căn hợp với khách Căn hợp với khách L Lan 2PN 0 căn khớp 0 đã chọn — khớp cao nhất Chưa có căn khớp Thử nới t…» |
| trang mini app | /listings/:id/post | đã đi | →/v2/listings/tg:9b8e03c75463/post «Bài đăng Bài đăng 2PN · SEED0 9tr/tháng · Sơn Trà Tiếng Việt chưa có English chưa có 한국어 chưa có 中文 chưa có Р…» |
| trang mini app | /settings | đã đi (có chặn gói) | →/v2/settings «Cài đặt Cài đặt Cài đặt Cài đặt thông báo Bài đăng hiện gì Nâng cấp gói» |
| trang mini app | /settings/post | đã đi | →/v2/settings/post «Bài đăng hiện gì Bài đăng hiện gì Địa chỉ Chỉ quận Quận + phường Thêm tên đường Đầy đủ Hiển thị Cọc và thuê t…» |
| trang mini app | /profile/notifications | đã đi | →/v2/profile/notifications «Thông báo Thông báo 7/7 đang bật Đang bật 7 Đã tắt 0 Loại thông báo Khách khớp căn đang có Khi có khách của b…» |
| trang mini app | /profile/upgrade | đã đi (có chặn gói) | →/v2/profile/upgrade «Nâng cấp gói Nâng cấp gói Gói hiện tại Miễn phí Dùng thử Premium 14 ngày Các gói Miễn phí Gói hiện tại Miễn p…» |
| trang mini app | /xbroker/:id | chưa đi | thiếu dữ liệu mẫu để điền tham số (không có yêu cầu liên môi giới / deal / mẫu tuỳ chỉnh) |
| trang mini app | /offers/:id | lỗi | →/v2/offers/tg:9b8e03c75463 «The network is unavailable. Please try again. Try again» console: Failed to load resource: the server responded with a st |
| trang mini app | /offers/:id/home/:key | lỗi | →/v2/offers/tg:9b8e03c75463/home/tg:9b8e03c75463 «The network is unavailable. Please try again. Try again» console: Failed to load resource: the serve |
| trang mini app | /request/:id | lỗi | →/v2/request/tg:9b8e03c75463 «The network is unavailable. Please try again. Try again» console: Failed to load resource: the server responded with a s |
| trang mini app | /schedule/:id | lỗi | →/v2/schedule/tg:9b8e03c75463 «Could not load. Try again» console: Failed to load resource: the server responded with a status of 503 (Service Unavail |
| trang mini app | /pick/:id | lỗi | →/v2/pick/tg:9b8e03c75463 «Not found. Decline» 404 /api/renter-viewing/tg:9b8e03c75463 |
| trang mini app | /help | đã đi | →/v2/help «Hướng dẫn Hướng dẫn Bốn việc thường làm 1 Thêm căn Gửi tin đăng và ảnh cho bot; bot tách thông tin và báo phầ…» |
| trang mini app | /tools | đã đi | →/v2/tools «Công cụ Công cụ Mẫu tin nhắn 4 mẫu có sẵn · 0 mẫu riêng Bài đăng sẵn Bài đăng của các căn đang cho thuê, sao …» |
| trang mini app | /tools/marketing | đã đi | →/v2/tools/marketing «Bài đăng sẵn Bài đăng sẵn 1 căn · 0 đã có bài tiếng Việt 12tr /tháng 2PN · SEED1 Hải Châu Chưa có bài Tạo bài…» |
| trang mini app | /tools/templates | đã đi | →/v2/tools/templates «Mẫu tin nhắn Mẫu tin nhắn Chưa chọn khách Chỗ cần điền sẽ để [ ]. Bấm để chọn khách hoặc căn. Mẫu có sẵn 4 Ch…» |
| trang mini app | /tools/templates/new | đã đi | →/v2/tools/templates/new «Thêm mẫu Thêm mẫu Tên mẫu bắt buộc 0/60 Nội dung bắt buộc 0/2.000 Chèn chỗ trống Tên khách Tên bạn Số phòng K…» |
| trang mini app | /tools/templates/:id/edit | chưa đi | thiếu dữ liệu mẫu để điền tham số (không có yêu cầu liên môi giới / deal / mẫu tuỳ chỉnh) |
| trang mini app | /tools/templates/:key | đã đi | →/v2/tools/templates/greet «Chi tiết mẫu Chi tiết mẫu Không tìm thấy mẫu này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăn…» |
| thao tác Chromium | danh sách căn → mở chi tiết | đã đi | 2 thẻ; bấm thẻ đầu → /v2/listings/tg%3A9b8e03c75463 |
| thao tác Chromium | chọn nhiều căn → chọn khách → xem lại → gửi | lỗi | AssertionError('board: pick tg:9b8e03c75463: could not tap \'[data-pick="tg:9b8e03c75463"]\' on /v2/listings') @ File "D:\TrueNest\TrueNestADR\tests\a |
| thao tác Chromium | form THÊM khách → lưu | đã đi | 5 ô nhập; khách đã vào DB; sau lưu → /v2/clients/new |
| thao tác Chromium | form SỬA căn → lưu | đã đi | 17 ô; giá mới đã vào DB; sau lưu → /v2/listings/tg:9b8e03c75463/edit |
| thao tác Chromium | form THÊM căn (mở, đếm ô) | đã đi | 13 ô nhập; nút đáy={'text': 'Lưu căn', 'disabled': True} |
| web API | xin nâng gói (premium/request) | đã đi | 200 {"id": "pr:5a9d3714f247", "tier": "premium"} |
| web API | bắt đầu thử cá nhân (premium/trial) | lỗi | 409 {"error": "trial_used", "error_vi": "Bạn đã dùng lượt thử cá nhân rồi."} |

Tiền tố nút CHƯA bấm được (173): addphoto:, amt:, batch:done, batch:more, buf:done, buf:more, cfm:add_hl:, cfm:area:, cfm:edit:, cfm:hl_done:, cfm:save:, client:, client:broadcast:, client:delconfirm:, client:delete:, client:edit:, client:editfield:, client:manual:, client:match:, client:more:, client:note:, client:reqs:, client:send:, client:setgender:, client:setstatus:, client:seturg:, client:status:, clientadd:skipphone, clientadd:urg:, clients:addmode:, clients:bedpick:, clients:cancel, clients:extrareq:skip:, clients:filter:, clients:fix:, clients:fixchoice:, clients:fixpage:, clients:fixval:, clients:frompost, clients:list:, clients:more:, clients:new, clients:reqarea:, clients:reqbed:, cms:, contact:edit:, deal:, del:, delcancel:, delconfirm:, delete:, delok:, detail:, drafts:resume, dup:, ed:, edit:, editcancel:, editfield:, editpick:, editval:, enrich:back, enrich:done, enrich:later, enrich:more, enrich:next, enrich:page:, enrich:skip, enrich:start, enrich:t:, eve:, flt:, guided:amen:, guided:back, guided:badd, guided:bback, guided:bset:, guided:mode:free, guided:mode:guided, guided:nophoto, guided:sback, guided:set:, guided:skip, guided:sset:, guided:sset:custom, guided:wback, guided:wset:, help:topic:, hint:go:, hint:skip, imgdup:, lclients:, mc:, menu:back, menu:clients, menu:clients:menu, menu:deals, menu:help, menu:home, menu:list:, menu:listings, menu:match, menu:new, menu:premium, menu:profile, menu:templates, menu:viewings, menu:write, ml:, mreq:close:, mresp:accept:, mresp:back:, mresp:cancel, mresp:connect:, mresp:decline:, mresp:msg:, mresp:view:, notify:, onboard2:pronoun:, onboard2:skip_phone, onboard:dname:, onboard:pronoun:, onboard:skip_phone, paste:, pay:confirm:, pay:receipt_no, pay:receipt_yes, pay:reject:, photos:, pick:, postdesc:, postdescok:, postregen:, postregenok:, postset:lvl:, postset:open, postset:sw:, premium:paid, premium:paid:, premium:plans, premium:trial, premium:want:, qdetail:, qrented:, referral:, refresh:, rented:, rf:, rpt:dismiss:, rpt:page:, rpt:pen:, rpt:unpen:, send2client:, setstatus:, share:cancel:, share:confirm:, st:, stale:, stray:new, stray:new:, stray:yes, stray:yes:, tpl:, vw:, write:, write:new, writeaddlang:, writecopy:, writeedit:, writegenlang:, writelang:, writelpage:, writeview:

### Gói Đang dùng thử (thiết lập: tier=trial; gói thật lúc chạy web=free, sau khi duyệt nút bot=None)
| loại | đã đi | chặn theo gói | lỗi | chưa đi | tổng dòng |
|---|---|---|---|---|---|
| lệnh bot | 0 | 0 | 0 | 0 | 0 |
| nút bot | 0 | 0 | 0 | 0 | 0 |
| web API | 28 | 1 | 4 | 1 | 34 |
| trang khách /s/ | 0 | 0 | 0 | 0 | 0 |
| trang mini app | 35 | 0 | 7 | 2 | 44 |
| thao tác Chromium | 4 | 0 | 1 | 0 | 5 |
- Lệnh bot đăng ký: 23; tiền tố nút (callback) trong on_callback: 173, đã bấm ít nhất một nút thuộc 0; tuyến mini app khai báo: 44 (đi 35).

| loại | mục | kết quả | chi tiết / lỗi |
|---|---|---|---|
| bot | (cả phần bot) | lỗi | FileNotFoundError(2, 'No such file or directory') return io.open(self, mode, buffering, encoding, errors, newline) |
| web API | GET hôm nay | đã đi | 200 {"registered": false, "bot_link": ""} |
| web API | GET danh sách căn | đã đi | 200 {"items": [{"id": "tg:3b1ddf000a01", "title": "2PN · SEED0", "price": "9tr", "price_vnd": 9000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", "are |
| web API | GET chi tiết căn | đã đi | 200 {"id": "tg:3b1ddf000a01", "title": "2PN · SEED0", "price": "9tr", "price_vnd": 9000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", "area_m2": 60.0 |
| web API | GET mã trường (listing-codes) | đã đi | 200 {"fields": {"amenities": {"pool": {"vi": "Hồ bơi", "en": "Pool", "ko": "수영장", "zh": "游泳池", "ru": "бассейн"}, "gym": {"vi": "Gym", "en": "Gym", "ko |
| web API | GET tuỳ chọn khu vực | đã đi | 200 {"districts": ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"], "wards": [{"name": "Hải Châu", "districts" |
| web API | THÊM ẢNH qua web (POST /api/photos, PNG 1x1) | đã đi | 201 {"url": "/media/498f4c22c3b04ce4a540a542050792e9.png", "thumbnail_url": "/media/498f4c22c3b04ce4a540a542050792e9.png.thumb.jpg", "dhash": "0000000 |
| web API | THÊM căn (POST /api/listings) | lỗi | 409 {"error": "duplicate_listing", "error_vi": "Căn này có vẻ giống một căn đã đăng. Bạn xem căn cũ, hoặc bấm Vẫn tạo mới nếu đây là căn khác.", "cand |
| web API | SỬA/trạng thái/xoá căn | chưa đi | không tạo được căn mới ở bước trên |
| web API | THÊM khách | đã đi | 201 {"id": "cli:583fbe7a3554", "client": {"id": "cli:583fbe7a3554", "name": "Minh", "phone": "0902222222", "phone_text": "0902222222", "status": "new" |
| web API | GET danh sách khách | đã đi | 200 {"clients": [{"id": "cli:552f98cb14b0", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "ur |
| web API | GET chi tiết khách | đã đi | 200 {"id": "cli:552f98cb14b0", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "urgency": "norm |
| web API | SỬA khách | đã đi | 200 {"updated": ["budget_max"], "ask_commission": false, "client": {"id": "cli:552f98cb14b0", "name": "Lan", "phone": "0901111111", "phone_text": "090 |
| web API | ghi chú khách | đã đi | 200 {"ok": true} |
| web API | GET căn hợp với khách | đã đi | 200 {"client": {"id": "cli:552f98cb14b0", "name": "Lan", "budget_min": null, "budget_max": 14000000.0, "bedrooms": 2.0, "accepted_bedrooms": [2], "dis |
| web API | ĐẶT lịch xem | đã đi | 201 {"id": "vw:f2d47e70d627", "scheduled_at": 1795143600.0, "warnings": []} |
| web API | GET lịch xem | đã đi | 200 {"viewings": [{"id": "vw:f2d47e70d627", "client_id": "cli:552f98cb14b0", "client_name": "Lan", "listing_ids": ["tg:3b1ddf000a01"], "scheduled_at": |
| web API | GHI hoa hồng (deal) | đã đi | 201 {"id": "deal:20d10d637b22", "commission_vnd": 5000000.0, "fee": {"platform_fee_vnd": 1000000, "paid": false, "bank": "", "momo": "", "transfer_not |
| web API | GET deal | đã đi | 200 {"month_total": 5000000, "fee_paid_vnd": 0, "fee_owed_vnd": 1000000, "month": "2026-10", "closed": [], "negotiating": [{"id": "deal:20d10d637b22", |
| web API | SỬA deal | đã đi | 200 {"id": "deal:20d10d637b22", "commission_vnd": 6000000.0, "platform_fee_vnd": 1200000, "closed_at": 1792972800.0, "notes": "", "fee_paid": false, " |
| web API | xem trước gửi khách | lỗi | 400 {"error": "not_found", "error_vi": "Khách hoặc tin không còn nữa."} |
| web API | GỬI khách → tạo trang chia sẻ | lỗi | 400 {"error": "not_found", "error_vi": "Khách hoặc tin không còn nữa.", "listing_ids": ["tg:3b1ddf000a01"]} |
| web API | GET trang đã chia sẻ | đã đi | 200 {"shares": []} |
| web API | GET hồ sơ | đã đi | 200 {"name": "", "phone": "", "zalo": "", "facebook": "", "pronoun": "", "address": "bạn", "tier": "free", "tier_expires_at": null, "score": 82, "comp |
| web API | SỬA hồ sơ | đã đi | 200 {"ok": true} |
| web API | GET gói (premium/status) | đã đi | 200 {"tier": "free", "tier_expires_at": null, "trial_available": true, "pending": null, "trials": {"xbroker_match": {"remaining": 3, "limit": 3}}, "pl |
| web API | GET giới thiệu | đã đi | 200 {"link": "", "invited": 0, "qualified": 0, "needed": 3, "reward_months_active": 0, "max_stack": 3} |
| web API | GET tuỳ chọn thông báo | đã đi | 200 {"prefs": [{"key": "notify_match", "label": "🎯 Lead phù hợp", "enabled": true}, {"key": "notify_quality", "label": "📉 Chất lượng tin", "enabled":  |
| web API | GET mẫu tin nhắn | đã đi | 200 {"items": [{"key": "chao", "id": null, "builtin": true, "name": "👋 Chào khách mới", "title": "Chào khách mới", "content": "Chào {client_name}! Em  |
| web API | THÊM mẫu tin | chặn theo gói | 402 tier_required cần premium |
| web API | GET cài đặt bài đăng | đã đi | 200 {"settings": {"location_level": "full", "show_deposit": true, "show_costs": true, "show_terms": true, "show_phone": true}} |
| web API | GET tin lưu (posts) | đã đi | 200 {"items": [{"listing_id": "tg:4fa69b0245ff", "title": "2PN · SEED1", "price": "12tr", "price_vnd": 12000000.0, "district": "Hải Châu", "cover": nu |
| web API | GET liên kết môi giới (xbroker) | đã đi | 200 {"requests": [], "trial": {"allowed": true, "remaining": 3, "required_tier": "premium", "upgrade_text": "Nâng gói Premium"}} |
| trang mini app | /contacts/:id | lỗi | →/v2/contacts/tg:3b1ddf000a01 «◎ Could not load the list Check your connection and try again. Your contact is unaffected. Try again» console: Failed t |
| trang mini app | /debrief/:id | lỗi | →/v2/debrief/tg:3b1ddf000a01 «Không tải được buổi xem Kiểm tra mạng rồi thử lại. Phản hồi của bạn không bị mất. Thử lại» console: Failed to load resou |
| trang mini app | /listings/new | đã đi | →/v2/listings/new «Thêm căn Thêm căn Ảnh (bắt buộc) Ảnh căn 0/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Cần có ít nhất 1 ảnh để lưu tin.…» |
| trang mini app | /listings/:id/edit | đã đi | →/v2/listings/tg:3b1ddf000a01/edit «Sửa căn Sửa căn 2PN · SEED0 Ảnh (bắt buộc) Ảnh căn 1/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Ảnh Telegram chưa có U…» |
| trang mini app | /clients/new | đã đi | →/v2/clients/new «Thêm khách Thêm khách Dán tin khách Đọc tin Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính…» |
| trang mini app | /clients/:id/edit | đã đi | →/v2/clients/cli:552f98cb14b0/edit «Sửa khách Sửa khách Lan Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính không bắt buộc Nam …» |
| trang mini app | /viewings/new | đã đi | →/v2/viewings/new «Đặt lịch xem Đặt lịch xem Khách Chọn khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm khách mới Ho…» |
| trang mini app | /deals/new | đã đi | →/v2/deals/new «Ghi nhận hoa hồng Ghi nhận hoa hồng Khách Chọn khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm kh…» |
| trang mini app | /profile/edit | đã đi | →/v2/profile/edit «Sửa hồ sơ Sửa hồ sơ Tên, số điện thoại và Zalo hiện trên trang chia sẻ cho khách. Tên và cách xưng hô Tên hiể…» |
| trang mini app | / | đã đi | →/v2/ «TrueNest Chào mừng đến TrueNest Mở chat bot để bắt đầu tài khoản môi giới. Mở chat bot» |
| trang mini app | /welcome | đã đi | →/v2/welcome «Chào mừng Chào mừng Chào mừng đến TrueNest Mở chat bot để đăng ký tài khoản môi giới. Mở chat bot» |
| trang mini app | /dashboard | đã đi | →/v2/dashboard «Dashboard Dashboard Hôm nay Hôm nay chưa có buổi xem nào. Lịch xem 0 sắp tới Tin cũ 0 cần làm mới Theo dõi 0 …» |
| trang mini app | /listings | đã đi | →/v2/listings «Căn hộ Căn hộ Quản lý căn Trang đã chia sẻ Bài đăng sẵn Chọn để gửi Còn trống Nuôi thú cưng Đã thuê 2 căn Thê…» |
| trang mini app | /listings/:id/clients | đã đi | →/v2/listings/tg:3b1ddf000a01/clients «Khách hợp với căn Chưa có khách phù hợp Căn có giá, diện tích và số phòng ngủ đầy đủ sẽ khớp với nhiều khách …» |
| trang mini app | /listings/:id | đã đi | →/v2/listings/tg:3b1ddf000a01 «2PN · SEED0 37 1 Điểm AI 37 Thiếu thông tin: Số phòng tắm, Loại hình, Ngày trống, Thời hạn thuê tối thiểu, Ti…» |
| trang mini app | /clients | đã đi | →/v2/clients «Khách Khách Quản lý khách Lịch xem Deal và hoa hồng Khách 2 đang theo dõi Khách gấp 0 không có khách gấp Có l…» |
| trang mini app | /clients/:id | đã đi | →/v2/clients/cli:552f98cb14b0 «Lan Khách L Đã thuê Ngân sách thuê / tháng ≤ 14 tr Hải Châu 0901111111 Gọi Lịch xem 1 đã đặt cho khách Căn đã…» |
| trang mini app | /viewings | đã đi | →/v2/viewings «Lịch xem Lịch xem Chờ xác nhận 0 không có lịch chờ Hôm nay 0 chưa có lịch 7 ngày tới 0 buổi sắp tới 1 lịch sắ…» |
| trang mini app | /deals | đã đi | →/v2/deals «Hoa hồng Hoa hồng Ghi nhận hoa hồng Tổng hoa hồng mọi deal · tháng 10/2026 6tr Phí sàn đã trả 0tr 0 deal · ho…» |
| trang mini app | /deals/:id | đã đi | →/v2/deals/deal:20d10d637b22 «Sửa hoa hồng Sửa hoa hồng L Lan 2PN · SEED0 · 26/10 Thông tin deal Hoa hồng nhận được (đồng) Ngày chốt Ghi ch…» |
| trang mini app | /shares | đã đi | →/v2/shares «Trang đã chia sẻ Trang đã chia sẻ Chưa chia sẻ trang nào Bấm Chia sẻ trên thẻ căn để tạo trang gửi cho khách.…» |
| trang mini app | /xbroker | đã đi | →/v2/xbroker «Liên kết broker Liên kết broker Chưa có yêu cầu nào Bot sẽ nhắn khi có yêu cầu khớp với căn đang có, nếu bật …» |
| trang mini app | /profile | đã đi | →/v2/profile «Hồ sơ Hồ sơ G Môi giới Gói Miễn phí Chưa có số điện thoại Điểm uy tín 82 /100 Tin đầy đủ (60%) 70% Độ mới của…» |
| trang mini app | /send/clients | đã đi | →/v2/send/clients «Chọn khách Chọn khách Chưa chọn căn nào Chọn căn trước khi gửi cho khách. Mở danh sách căn» |
| trang mini app | /send/review | đã đi | →/v2/send/review «Xem lại Xem lại Chưa chọn căn nào Chọn căn trước khi gửi cho khách. Mở danh sách căn» |
| trang mini app | /clients/:id/matches | đã đi | →/v2/clients/cli:552f98cb14b0/matches «Căn hợp với khách Căn hợp với khách L Lan 2PN 0 căn khớp 0 đã chọn — khớp cao nhất Chưa có căn khớp Thử nới t…» |
| trang mini app | /listings/:id/post | đã đi | →/v2/listings/tg:3b1ddf000a01/post «Bài đăng Bài đăng 2PN · SEED0 9tr/tháng · Sơn Trà Tiếng Việt chưa có English chưa có 한국어 chưa có 中文 chưa có Р…» |
| trang mini app | /settings | đã đi (có chặn gói) | →/v2/settings «Cài đặt Cài đặt Cài đặt Cài đặt thông báo Bài đăng hiện gì Nâng cấp gói» |
| trang mini app | /settings/post | đã đi | →/v2/settings/post «Bài đăng hiện gì Bài đăng hiện gì Địa chỉ Chỉ quận Quận + phường Thêm tên đường Đầy đủ Hiển thị Cọc và thuê t…» |
| trang mini app | /profile/notifications | đã đi | →/v2/profile/notifications «Thông báo Thông báo 7/7 đang bật Đang bật 7 Đã tắt 0 Loại thông báo Khách khớp căn đang có Khi có khách của b…» |
| trang mini app | /profile/upgrade | đã đi (có chặn gói) | →/v2/profile/upgrade «Nâng cấp gói Nâng cấp gói Gói hiện tại Miễn phí Dùng thử Premium 14 ngày Các gói Miễn phí Gói hiện tại Miễn p…» |
| trang mini app | /xbroker/:id | chưa đi | thiếu dữ liệu mẫu để điền tham số (không có yêu cầu liên môi giới / deal / mẫu tuỳ chỉnh) |
| trang mini app | /offers/:id | lỗi | →/v2/offers/tg:3b1ddf000a01 «The network is unavailable. Please try again. Try again» console: Failed to load resource: the server responded with a st |
| trang mini app | /offers/:id/home/:key | lỗi | →/v2/offers/tg:3b1ddf000a01/home/tg:3b1ddf000a01 «The network is unavailable. Please try again. Try again» console: Failed to load resource: the serve |
| trang mini app | /request/:id | lỗi | →/v2/request/tg:3b1ddf000a01 «The network is unavailable. Please try again. Try again» console: Failed to load resource: the server responded with a s |
| trang mini app | /schedule/:id | lỗi | →/v2/schedule/tg:3b1ddf000a01 «Could not load. Try again» console: Failed to load resource: the server responded with a status of 503 (Service Unavail |
| trang mini app | /pick/:id | lỗi | →/v2/pick/tg:3b1ddf000a01 «Not found. Decline» 404 /api/renter-viewing/tg:3b1ddf000a01 |
| trang mini app | /help | đã đi | →/v2/help «Hướng dẫn Hướng dẫn Bốn việc thường làm 1 Thêm căn Gửi tin đăng và ảnh cho bot; bot tách thông tin và báo phầ…» |
| trang mini app | /tools | đã đi | →/v2/tools «Công cụ Công cụ Mẫu tin nhắn 4 mẫu có sẵn · 0 mẫu riêng Bài đăng sẵn Bài đăng của các căn đang cho thuê, sao …» |
| trang mini app | /tools/marketing | đã đi | →/v2/tools/marketing «Bài đăng sẵn Bài đăng sẵn 1 căn · 0 đã có bài tiếng Việt 12tr /tháng 2PN · SEED1 Hải Châu Chưa có bài Tạo bài…» |
| trang mini app | /tools/templates | đã đi | →/v2/tools/templates «Mẫu tin nhắn Mẫu tin nhắn Chưa chọn khách Chỗ cần điền sẽ để [ ]. Bấm để chọn khách hoặc căn. Mẫu có sẵn 4 Ch…» |
| trang mini app | /tools/templates/new | đã đi | →/v2/tools/templates/new «Thêm mẫu Thêm mẫu Tên mẫu bắt buộc 0/60 Nội dung bắt buộc 0/2.000 Chèn chỗ trống Tên khách Tên bạn Số phòng K…» |
| trang mini app | /tools/templates/:id/edit | chưa đi | thiếu dữ liệu mẫu để điền tham số (không có yêu cầu liên môi giới / deal / mẫu tuỳ chỉnh) |
| trang mini app | /tools/templates/:key | đã đi | →/v2/tools/templates/greet «Chi tiết mẫu Chi tiết mẫu Không tìm thấy mẫu này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăn…» |
| thao tác Chromium | danh sách căn → mở chi tiết | đã đi | 2 thẻ; bấm thẻ đầu → /v2/listings/tg%3A3b1ddf000a01 |
| thao tác Chromium | chọn nhiều căn → chọn khách → xem lại → gửi | lỗi | AssertionError('board: pick tg:3b1ddf000a01: could not tap \'[data-pick="tg:3b1ddf000a01"]\' on /v2/listings') @ File "D:\TrueNest\TrueNestADR\tests\a |
| thao tác Chromium | form THÊM khách → lưu | đã đi | 5 ô nhập; khách đã vào DB; sau lưu → /v2/clients/new |
| thao tác Chromium | form SỬA căn → lưu | đã đi | 17 ô; giá mới đã vào DB; sau lưu → /v2/listings/tg:3b1ddf000a01/edit |
| thao tác Chromium | form THÊM căn (mở, đếm ô) | đã đi | 13 ô nhập; nút đáy={'text': 'Lưu căn', 'disabled': True} |
| web API | xin nâng gói (premium/request) | đã đi | 200 {"id": "pr:05d09d00057d", "tier": "premium"} |
| web API | bắt đầu thử cá nhân (premium/trial) | lỗi | 409 {"error": "trial_used", "error_vi": "Bạn đã dùng lượt thử cá nhân rồi."} |

Tiền tố nút CHƯA bấm được (173): addphoto:, amt:, batch:done, batch:more, buf:done, buf:more, cfm:add_hl:, cfm:area:, cfm:edit:, cfm:hl_done:, cfm:save:, client:, client:broadcast:, client:delconfirm:, client:delete:, client:edit:, client:editfield:, client:manual:, client:match:, client:more:, client:note:, client:reqs:, client:send:, client:setgender:, client:setstatus:, client:seturg:, client:status:, clientadd:skipphone, clientadd:urg:, clients:addmode:, clients:bedpick:, clients:cancel, clients:extrareq:skip:, clients:filter:, clients:fix:, clients:fixchoice:, clients:fixpage:, clients:fixval:, clients:frompost, clients:list:, clients:more:, clients:new, clients:reqarea:, clients:reqbed:, cms:, contact:edit:, deal:, del:, delcancel:, delconfirm:, delete:, delok:, detail:, drafts:resume, dup:, ed:, edit:, editcancel:, editfield:, editpick:, editval:, enrich:back, enrich:done, enrich:later, enrich:more, enrich:next, enrich:page:, enrich:skip, enrich:start, enrich:t:, eve:, flt:, guided:amen:, guided:back, guided:badd, guided:bback, guided:bset:, guided:mode:free, guided:mode:guided, guided:nophoto, guided:sback, guided:set:, guided:skip, guided:sset:, guided:sset:custom, guided:wback, guided:wset:, help:topic:, hint:go:, hint:skip, imgdup:, lclients:, mc:, menu:back, menu:clients, menu:clients:menu, menu:deals, menu:help, menu:home, menu:list:, menu:listings, menu:match, menu:new, menu:premium, menu:profile, menu:templates, menu:viewings, menu:write, ml:, mreq:close:, mresp:accept:, mresp:back:, mresp:cancel, mresp:connect:, mresp:decline:, mresp:msg:, mresp:view:, notify:, onboard2:pronoun:, onboard2:skip_phone, onboard:dname:, onboard:pronoun:, onboard:skip_phone, paste:, pay:confirm:, pay:receipt_no, pay:receipt_yes, pay:reject:, photos:, pick:, postdesc:, postdescok:, postregen:, postregenok:, postset:lvl:, postset:open, postset:sw:, premium:paid, premium:paid:, premium:plans, premium:trial, premium:want:, qdetail:, qrented:, referral:, refresh:, rented:, rf:, rpt:dismiss:, rpt:page:, rpt:pen:, rpt:unpen:, send2client:, setstatus:, share:cancel:, share:confirm:, st:, stale:, stray:new, stray:new:, stray:yes, stray:yes:, tpl:, vw:, write:, write:new, writeaddlang:, writecopy:, writeedit:, writegenlang:, writelang:, writelpage:, writeview:
