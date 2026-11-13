# Bài giả lập môi giới toàn luồng — cây `D:\TrueNest\TrueNestSIM`

Mọi số dưới đây do máy đo trên DB tạm (C:\tmp\brokersim), bot giả, máy chủ mini app thật và Chromium thật. AI đọc bài TẮT. Không gọi Telegram/API thật.

## Phần C. AI đọc bài
- **production_ai**: BẬT (theo cấu hình: start-all nạp khoá từ tệp, không có công tắc tắt)
- **verified_level**: cấu hình đã xác minh; tiến trình đang chạy thật chưa kiểm (không đọc được biến môi trường của tiến trình khác)
- **code_gate**: không xác định được cổng trong mã
- **sim_ai**: TẮT (LISTING_AI=0 và ANTHROPIC_API_KEY bị xoá khỏi môi trường của sim); không gọi API
- **gap**: Khoảng cách: production dùng AI Haiku đọc giá/quận/phường/đường/cọc/thuê tối thiểu/điện nước trước rồi mới tới bộ luật; sim chỉ đo bộ luật. Số trường giá, quận, cọc, thuê tối thiểu trong bảng A là CẬN DƯỚI của chất lượng production.
- chi tiết kiểm: start-all nạp tệp khoá=True, tệp khoá không rỗng=True, start-all đặt LISTING_AI=False

## Phần A1. Mỗi tin một dòng
Cột: căn = số căn tạo ra; tt = trạng thái ngay sau Lưu; hỏi = bot hỏi tiếp (nút nhanh/form); đăng = số căn `submitted` sau khi trả lời hết câu hỏi (trả lời tổng hợp: 2PN, 1 WC, full, trống ngay, 6 tháng, cọc 1, thú cưng 'allowed'); gold = so với PARSEGOLD (area/nội thất/cọc/thuê tối thiểu; giá, phòng ngủ, quận KHÔNG có đáp án gold).

| bài | cách | căn | tt | giá | PN | quận | m² | thiếu | hỏi | đăng | gold | bot trả lời đầu tiên |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| #1 | dán tay chữ+ảnh | 1 | draft | 6000000 | 0 | Ngũ Hành Sơn | – | 5 | có | 1 | không có đáp án | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #1 | forward chữ rồi ảnh | 1 | draft | 6000000 | 0 | Ngũ Hành Sơn | – | 5 | có | 1 | không có đáp án | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Stud |
| #1 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #1 | ảnh trước chữ sau | 1 | draft | 6000000 | 0 | Ngũ Hành Sơn | – | 5 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #2 | dán tay chữ+ảnh | 1 | draft | – | – | Sơn Trà | – | 7 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #2 | forward chữ rồi ảnh | 1 | draft | – | – | Sơn Trà | – | 7 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của Căn hộ · |
| #2 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #2 | ảnh trước chữ sau | 1 | draft | – | – | Sơn Trà | – | 7 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #3 | dán tay chữ+ảnh | 1 | draft | 7000000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #3 | forward chữ rồi ảnh | 1 | draft | 7000000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Stud |
| #3 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #3 | ảnh trước chữ sau | 1 | draft | 7000000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #4 | dán tay chữ+ảnh | 1 | draft | 9500000 | 1 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #4 | forward chữ rồi ảnh | 1 | draft | 9500000 | 1 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn 1PN  |
| #4 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #4 | ảnh trước chữ sau | 1 | draft | 9500000 | 1 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #5 | dán tay chữ+ảnh | 1 | draft | 15000000 | 1 | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #5 | forward chữ rồi ảnh | 1 | draft | 15000000 | 1 | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn 1PN  |
| #5 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #5 | ảnh trước chữ sau | 1 | draft | 15000000 | 1 | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #6 | dán tay chữ+ảnh | 1 | draft | 9300000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #6 | forward chữ rồi ảnh | 1 | draft | 9300000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Stud |
| #6 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #6 | ảnh trước chữ sau | 1 | draft | 9300000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #7 | dán tay chữ+ảnh | 1 | draft | 10500000 | – | – | – | 4 | có | 1 | cọc:đúng, thuê:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #7 | forward chữ rồi ảnh | 1 | draft | 10500000 | – | – | – | 4 | có | 1 | cọc:đúng, thuê:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của Căn hộ · |
| #7 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #7 | ảnh trước chữ sau | 1 | draft | 10500000 | – | – | – | 4 | có | 1 | cọc:đúng, thuê:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #8 | dán tay chữ+ảnh | 1 | draft | 12000000 | 1 | Hải Châu | – | 6 | có | 1 | không có đáp án | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #8 | forward chữ rồi ảnh | 1 | draft | 12000000 | 1 | Hải Châu | – | 6 | có | 1 | không có đáp án | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn 1PN  |
| #8 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #8 | ảnh trước chữ sau | 1 | draft | 12000000 | 1 | Hải Châu | – | 6 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #9 | dán tay chữ+ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy là nội dung xe máy, nên chưa thể nhận 😅 Anh gửi bài ch |
| #9 | forward chữ rồi ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy là nội dung xe máy, nên chưa thể nhận 😅 Anh gửi bài ch |
| #9 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy là nội dung xe máy, nên chưa thể nhận 😅 Anh gửi bài ch |
| #9 | ảnh trước chữ sau | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy là nội dung xe máy, nên chưa thể nhận 😅 Anh gửi bài ch |
| #10 | dán tay chữ+ảnh | 1 | draft | 21000000 | 2 | Ngũ Hành Sơn | 60 | 5 | có | 1 | m2:đúng, nt:trống | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #10 | forward chữ rồi ảnh | 1 | draft | 21000000 | 2 | Ngũ Hành Sơn | 60 | 5 | có | 1 | m2:đúng, nt:trống | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn 2PN  |
| #10 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #10 | ảnh trước chữ sau | 1 | draft | 21000000 | 2 | Ngũ Hành Sơn | 60 | 5 | có | 1 | m2:đúng, nt:trống | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #11 | dán tay chữ+ảnh | 1 | draft | 95000000 | 6 | Sơn Trà | – | 5 | có | 1 | thuê:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #11 | forward chữ rồi ảnh | 1 | draft | 95000000 | 6 | Sơn Trà | – | 5 | có | 1 | thuê:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Vill |
| #11 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #11 | ảnh trước chữ sau | 1 | draft | 95000000 | 6 | Sơn Trà | – | 5 | có | 1 | thuê:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #12 | dán tay chữ+ảnh | 1 | draft | 37000000 | 2 | – | 92 | 5 | có | 1 | m2:đúng, nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #12 | forward chữ rồi ảnh | 1 | draft | 37000000 | 2 | – | 92 | 5 | có | 1 | m2:đúng, nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn 2PN  |
| #12 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #12 | ảnh trước chữ sau | 1 | draft | 37000000 | 2 | – | 92 | 5 | có | 1 | m2:đúng, nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #13 | dán tay chữ+ảnh | 1 | draft | 22000000 | 2 | Hải Châu | – | 5 | có | 1 | không có đáp án | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #13 | forward chữ rồi ảnh | 1 | draft | 22000000 | 2 | Hải Châu | – | 5 | có | 1 | không có đáp án | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn 2PN  |
| #13 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #13 | ảnh trước chữ sau | 1 | draft | 22000000 | 2 | Hải Châu | – | 5 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #14 | dán tay chữ+ảnh | 1 | draft | – | 3 | – | – | 7 | có | 1 | không có đáp án | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #14 | forward chữ rồi ảnh | 1 | draft | – | 3 | – | – | 7 | có | 1 | không có đáp án | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Nhà  |
| #14 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #14 | ảnh trước chữ sau | 1 | draft | – | 3 | – | – | 7 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #15 | dán tay chữ+ảnh | 1 | draft | – | 1 | – | 80 | 8 | có | 1 | m2:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #15 | forward chữ rồi ảnh | 1 | draft | – | 1 | – | 80 | 8 | có | 1 | m2:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Nhà  |
| #15 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #15 | ảnh trước chữ sau | 1 | draft | – | 1 | – | 80 | 8 | có | 1 | m2:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #16 | dán tay chữ+ảnh | 1 | draft | – | 3 | – | – | 5 | có | 1 | nt:trống, thuê:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #16 | forward chữ rồi ảnh | 1 | draft | – | 3 | – | – | 5 | có | 1 | nt:trống, thuê:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Nhà  |
| #16 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #16 | ảnh trước chữ sau | 1 | draft | – | 3 | – | – | 5 | có | 1 | nt:trống, thuê:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #17 | dán tay chữ+ảnh | 1 | draft | 200000000 | 8 | – | 700 | 7 | có | 1 | m2:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #17 | forward chữ rồi ảnh | 1 | draft | 200000000 | 8 | – | 700 | 7 | có | 1 | m2:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Vill |
| #17 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #17 | ảnh trước chữ sau | 1 | draft | 200000000 | 8 | – | 700 | 7 | có | 1 | m2:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #18 | dán tay chữ+ảnh | 1 | draft | 25000000 | 4 | – | 100 | 6 | có | 1 | m2:đúng, nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #18 | forward chữ rồi ảnh | 1 | draft | 25000000 | 4 | – | 100 | 6 | có | 1 | m2:đúng, nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Nhà  |
| #18 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #18 | ảnh trước chữ sau | 1 | draft | 25000000 | 4 | – | 100 | 6 | có | 1 | m2:đúng, nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #19 | dán tay chữ+ảnh | 1 | draft | 14000000 | – | Cẩm Lệ | 75 | 6 | có | 1 | m2:đúng, nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #19 | forward chữ rồi ảnh | 1 | draft | 14000000 | – | Cẩm Lệ | 75 | 6 | có | 1 | m2:đúng, nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Nhà  |
| #19 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #19 | ảnh trước chữ sau | 1 | draft | 14000000 | – | Cẩm Lệ | 75 | 6 | có | 1 | m2:đúng, nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #20 | dán tay chữ+ảnh | 1 | draft | 11000000 | 2 | Thanh Khê | 110 | 4 | có | 1 | m2:đúng, nt:trống, cọc:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #20 | forward chữ rồi ảnh | 1 | draft | 11000000 | 2 | Thanh Khê | 110 | 4 | có | 1 | m2:đúng, nt:trống, cọc:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Nhà  |
| #20 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #20 | ảnh trước chữ sau | 1 | draft | 11000000 | 2 | Thanh Khê | 110 | 4 | có | 1 | m2:đúng, nt:trống, cọc:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #21 | dán tay chữ+ảnh | 1 | draft | – | – | – | 70 | 8 | có | 1 | m2:thừa(–→70), nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #21 | forward chữ rồi ảnh | 1 | draft | – | – | – | 70 | 8 | có | 1 | m2:thừa(–→70), nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Stud |
| #21 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #21 | ảnh trước chữ sau | 1 | draft | – | – | – | 70 | 8 | có | 1 | m2:thừa(–→70), nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #22 | dán tay chữ+ảnh | 1 | draft | 5900000 | – | – | – | 8 | có | 1 | không có đáp án | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #22 | forward chữ rồi ảnh | 1 | draft | 5900000 | – | – | – | 8 | có | 1 | không có đáp án | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của Căn hộ · |
| #22 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #22 | ảnh trước chữ sau | 1 | draft | 5900000 | – | – | – | 8 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #23 | dán tay chữ+ảnh | 1 | draft | 200000000 | 7 | Hải Châu | 289 | 5 | có | 1 | m2:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #23 | forward chữ rồi ảnh | 1 | draft | 200000000 | 7 | Hải Châu | 289 | 5 | có | 1 | m2:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Nhà  |
| #23 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #23 | ảnh trước chữ sau | 1 | draft | 200000000 | 7 | Hải Châu | 289 | 5 | có | 1 | m2:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #24 | dán tay chữ+ảnh | 1 | draft | 4800000 | 0 | – | – | 5 | có | 1 | nt:đúng, thuê:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #24 | forward chữ rồi ảnh | 1 | draft | 4800000 | 0 | – | – | 5 | có | 1 | nt:đúng, thuê:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Stud |
| #24 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #24 | ảnh trước chữ sau | 1 | draft | 4800000 | 0 | – | – | 5 | có | 1 | nt:đúng, thuê:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #25 | dán tay chữ+ảnh | 1 | draft | 12000000 | 2 | Liên Chiểu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #25 | forward chữ rồi ảnh | 1 | draft | 12000000 | 2 | Liên Chiểu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn 2PN  |
| #25 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #25 | ảnh trước chữ sau | 1 | draft | 12000000 | 2 | Liên Chiểu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #26 | dán tay chữ+ảnh | 1 | draft | 6700000 | 0 | – | – | 6 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #26 | forward chữ rồi ảnh | 1 | draft | 6700000 | 0 | – | – | 6 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Stud |
| #26 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #26 | ảnh trước chữ sau | 1 | draft | 6700000 | 0 | – | – | 6 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #27 | dán tay chữ+ảnh | 1 | draft | 15000000 | 2 | Sơn Trà | 118 | 5 | có | 1 | m2:đúng, nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #27 | forward chữ rồi ảnh | 1 | draft | 15000000 | 2 | Sơn Trà | 118 | 5 | có | 1 | m2:đúng, nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Nhà  |
| #27 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #27 | ảnh trước chữ sau | 1 | draft | 15000000 | 2 | Sơn Trà | 118 | 5 | có | 1 | m2:đúng, nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #28 | dán tay chữ+ảnh | 1 | draft | 28000000 | 3 | Hải Châu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:thừa(–→3) | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #28 | forward chữ rồi ảnh | 1 | draft | 28000000 | 3 | Hải Châu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:thừa(–→3) | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn 3PN  |
| #28 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #28 | ảnh trước chữ sau | 1 | draft | 28000000 | 3 | Hải Châu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:thừa(–→3) | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #29 | dán tay chữ+ảnh | 1 | draft | 20000000 | 3 | Hải Châu | 105 | 3 | có | 1 | m2:thừa(–→105), nt:thừa(–→full) | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #29 | forward chữ rồi ảnh | 1 | draft | 20000000 | 3 | Hải Châu | 105 | 3 | có | 1 | m2:thừa(–→105), nt:thừa(–→full) | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Nhà  |
| #29 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #29 | ảnh trước chữ sau | 1 | draft | 20000000 | 3 | Hải Châu | 105 | 3 | có | 1 | m2:thừa(–→105), nt:thừa(–→full) | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #30 | dán tay chữ+ảnh | 1 | draft | 6500000 | – | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| #30 | forward chữ rồi ảnh | 1 | draft | 6500000 | – | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của Căn hộ · |
| #30 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| #30 | ảnh trước chữ sau | 1 | draft | 6500000 | – | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| bài bán xe | dán tay chữ+ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy là nội dung xe máy, nên chưa thể nhận 😅 Anh gửi bài ch |
| bài bán xe | forward chữ rồi ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy là nội dung xe máy, nên chưa thể nhận 😅 Anh gửi bài ch |
| chữ rác | dán tay chữ+ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy chưa đủ dấu hiệu bất động sản, nên chưa thể nhận 😅 Anh |
| chữ rác | forward chữ rồi ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy chưa đủ dấu hiệu bất động sản, nên chưa thể nhận 😅 Anh |
| hai căn một tin | dán tay chữ+ảnh | 1 | draft | 22000000 | 2 | Hải Châu | – | 5 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| hai căn một tin | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Đã nhận ảnh, em đang đọc tin của anh… |
| tin cầu thuê | dán tay chữ+ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này có vẻ là nhu cầu tìm nhà. Anh muốn thêm khách từ nội dung này  |
| tin cầu thuê | forward chữ rồi ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này có vẻ là nhu cầu tìm nhà. Anh muốn thêm khách từ nội dung này  |
| giá usd | dán tay chữ+ảnh | 1 | draft | 13000000 | 2 | Sơn Trà | – | 5 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| giá 6mlm | dán tay chữ+ảnh | 1 | draft | – | 0 | Hải Châu | – | 6 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| giá 6tr5 | dán tay chữ+ảnh | 1 | draft | 6500000 | 1 | Ngũ Hành Sơn | – | 7 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| giá 6.500k | dán tay chữ+ảnh | 1 | draft | 6500000 | 1 | Sơn Trà | – | 6 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| giá $450 | dán tay chữ+ảnh | 1 | draft | 11700000 | 2 | Ngũ Hành Sơn | – | 5 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh nhé, em cần |
| chỉ ảnh | chỉ ảnh | 0 | – | – | – | – | – | – | không | – | – | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| ảnh có chú thích | ảnh có chú thích | 1 | draft | 9000000 | 2 | Sơn Trà | – | 6 | có | 1 | – | Em tóm tắt lại tin này nhé: 🏠 Loại: Căn 2PN 📍 Địa chỉ: Sơn Trà, căn 2P |
| ảnh có chú thích | forward ảnh có chú thích | 1 | draft | 9000000 | 2 | Sơn Trà | – | 6 | có | 1 | – | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |

### Gold theo cách gửi (30 bài, trường có đáp án)
| cách | trường | có đáp án | đúng | trống | sai | thừa (đáp án trống mà máy đọc ra) |
|---|---|---|---|---|---|---|
| hand | area_m2 | 9 | 9 | 0 | 0 | 2 |
| hand | furnishing | 18 | 15 | 3 | 0 | 1 |
| hand | deposit_months | 4 | 4 | 0 | 0 | 0 |
| hand | min_lease_months | 5 | 5 | 0 | 0 | 1 |
| fwd2 | area_m2 | 9 | 9 | 0 | 0 | 2 |
| fwd2 | furnishing | 18 | 15 | 3 | 0 | 1 |
| fwd2 | deposit_months | 4 | 4 | 0 | 0 | 0 |
| fwd2 | min_lease_months | 5 | 5 | 0 | 0 | 1 |
| album | area_m2 | 0 | 0 | 0 | 0 | 0 |
| album | furnishing | 0 | 0 | 0 | 0 | 0 |
| album | deposit_months | 0 | 0 | 0 | 0 | 0 |
| album | min_lease_months | 0 | 0 | 0 | 0 | 0 |
| photo_first | area_m2 | 9 | 9 | 0 | 0 | 2 |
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
| S3 #3 album 3 ảnh cách 0.1s có media_group_id | 1 | 0 | có | có | [3] | Đã nhận ảnh, em đang đọc tin của anh… |
| S3 #3 album 3 ảnh cách 0.1s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #3 album 3 ảnh cách 0.5s có media_group_id | 1 | 0 | có | có | [3] | Đã nhận ảnh, em đang đọc tin của anh… |
| S3 #3 album 3 ảnh cách 0.5s không media_group_id | 1 | 0 | có | có | [3] | Để em xem nào... 🔍 |
| S3 #3 album 3 ảnh cách 1.9s có media_group_id | 1 | 0 | có | có | [3] | Đã nhận ảnh, em đang đọc tin của anh… |
| S3 #3 album 3 ảnh cách 1.9s không media_group_id | 1 | 0 | có | có | [3] | Sắp xong rồi ạ! ✨ |
| S3 #3 album 3 ảnh cách 2.1s có media_group_id | 1 | 0 | có | có | [3] | Đã nhận ảnh, em đang đọc tin của anh… |
| S3 #3 album 3 ảnh cách 2.1s không media_group_id | 1 | 0 | có | có | [3] | Để em xem nào... 🔍 |
| S3 #3 album 3 ảnh cách 4s có media_group_id | 1 | 0 | có | có | [3] | Đã nhận ảnh, em đang đọc tin của anh… |
| S3 #3 album 3 ảnh cách 4s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S4 #3 chữ tới giữa album | 0 | 2 | KHÔNG | KHÔNG | [] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S3 #13 album 3 ảnh cách 0.1s có media_group_id | 1 | 0 | có | có | [3] | Đã nhận ảnh, em đang đọc tin của anh… |
| S3 #13 album 3 ảnh cách 0.1s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 0.5s có media_group_id | 1 | 0 | có | có | [3] | Đã nhận ảnh, em đang đọc tin của anh… |
| S3 #13 album 3 ảnh cách 0.5s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 1.9s có media_group_id | 1 | 0 | có | có | [3] | Đã nhận ảnh, em đang đọc tin của anh… |
| S3 #13 album 3 ảnh cách 1.9s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 2.1s có media_group_id | 1 | 0 | có | có | [3] | Đã nhận ảnh, em đang đọc tin của anh… |
| S3 #13 album 3 ảnh cách 2.1s không media_group_id | 1 | 0 | có | có | [3] | Để em xem nào... 🔍 |
| S3 #13 album 3 ảnh cách 4s có media_group_id | 1 | 0 | có | có | [3] | Đã nhận ảnh, em đang đọc tin của anh… |
| S3 #13 album 3 ảnh cách 4s không media_group_id | 1 | 0 | có | có | [3] | Anh đợi em 1 xíu nhé, em đang xử lý... ⏳ |
| S4 #13 chữ tới giữa album | 1 | 0 | có | có | [3] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S5 #13 rồi #22 cách 1s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #13 rồi #22 cách 3s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #13 rồi #22 cách 6s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #3 rồi #25 cách 1s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #3 rồi #25 cách 3s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #3 rồi #25 cách 6s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #12 rồi #1 cách 1s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #12 rồi #1 cách 3s | 1 | 0 | KHÔNG | KHÔNG | [1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #12 rồi #1 cách 6s | 2 | 0 | có | có | [1, 1] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |

## Phần B. Phủ tính năng
### Gói Free (thiết lập: tier=free; gói thật lúc chạy web=free, sau khi duyệt nút bot=premium)
| loại | đã đi | chặn theo gói | lỗi | chưa đi | tổng dòng |
|---|---|---|---|---|---|
| lệnh bot | 23 | 0 | 0 | 0 | 23 |
| nút bot | 175 | 0 | 0 | 0 | 175 |
| web API | 30 | 1 | 3 | 1 | 35 |
| trang khách /s/ | 3 | 0 | 1 | 0 | 4 |
| trang mini app | 33 | 0 | 20 | 2 | 55 |
| thao tác Chromium | 3 | 0 | 3 | 0 | 6 |
- Lệnh bot đăng ký: 23; tiền tố nút (callback) trong on_callback: 179, đã bấm ít nhất một nút thuộc 60; tuyến mini app khai báo: 55 (đi 33).

| loại | mục | kết quả | chi tiết / lỗi |
|---|---|---|---|
| bot | Thêm căn (dán chữ+ảnh, trả lời câu hỏi) | đã đi | căn tg:6b4b56205793 status=submitted |
| web API | GET hôm nay | đã đi | 200 {"registered": true, "date": "2026-10-26", "viewings": [], "followups": [], "open_clients": [{"id": "cli:8089a81a459e", "name": "Lan", "summary":  |
| web API | GET danh sách căn | đã đi | 200 {"items": [{"id": "tg:6b4b56205793", "title": "2PN · Hải Châu", "price": "22tr", "price_vnd": 22000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", |
| web API | GET chi tiết căn | đã đi | 200 {"id": "tg:6b4b56205793", "title": "2PN · Hải Châu", "price": "22tr", "price_vnd": 22000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", "area_m2": |
| web API | GET mã trường (listing-codes) | đã đi | 200 {"fields": {"amenities": {"pool": {"vi": "Hồ bơi", "en": "Pool", "ko": "수영장", "zh": "游泳池", "ru": "бассейн"}, "gym": {"vi": "Gym", "en": "Gym", "ko |
| web API | GET tuỳ chọn khu vực | đã đi | 200 {"districts": ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"], "wards": [{"name": "Hải Châu", "districts" |
| web API | THÊM ẢNH qua web (POST /api/photos, PNG 1x1) | đã đi | 201 {"url": "/media/e2da122aae3a4c02a4f8d6c45b8571fb.png", "thumbnail_url": "/media/e2da122aae3a4c02a4f8d6c45b8571fb.png.thumb.jpg", "dhash": "0000000 |
| web API | THÊM căn (POST /api/listings) | lỗi | 409 {"error": "duplicate_listing", "error_vi": "Căn này có vẻ giống một căn đã đăng. Anh xem căn cũ, hoặc bấm Vẫn tạo mới nếu đây là căn khác.", "cand |
| web API | SỬA/trạng thái/xoá căn | chưa đi | không tạo được căn mới ở bước trên |
| web API | THÊM khách | đã đi | 201 {"id": "cli:53d026e5a191", "client": {"id": "cli:53d026e5a191", "name": "Minh", "phone": "0902222222", "phone_text": "0902222222", "status": "new" |
| web API | GET danh sách khách | đã đi | 200 {"clients": [{"id": "cli:8089a81a459e", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "ur |
| web API | GET chi tiết khách | đã đi | 200 {"id": "cli:8089a81a459e", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "urgency": "norm |
| web API | SỬA khách | đã đi | 200 {"updated": ["budget_max"], "ask_commission": false, "client": {"id": "cli:8089a81a459e", "name": "Lan", "phone": "0901111111", "phone_text": "090 |
| web API | ghi chú khách | đã đi | 200 {"ok": true} |
| web API | GET căn hợp với khách | đã đi | 200 {"client": {"id": "cli:8089a81a459e", "name": "Lan", "budget_min": null, "budget_max": 14000000.0, "bedrooms": 2.0, "accepted_bedrooms": [2], "dis |
| web API | ĐẶT lịch xem | đã đi | 201 {"id": "vw:d60c4f594066", "scheduled_at": 1795143600.0, "warnings": []} |
| web API | GET lịch xem | đã đi | 200 {"viewings": [{"id": "vw:d60c4f594066", "client_id": "cli:8089a81a459e", "client_name": "Lan", "listing_ids": ["tg:6b4b56205793"], "scheduled_at": |
| web API | GHI hoa hồng (deal) | đã đi | 201 {"id": "deal:7c0a435ec078", "commission_vnd": 5000000.0, "fee": null, "listing_rented": true, "client_status": "rented"} |
| web API | GET deal | đã đi | 200 {"month_total": 5000000, "fee_paid_vnd": 0, "fee_owed_vnd": 0, "month": "2026-10", "closed": [], "negotiating": [{"id": "deal:7c0a435ec078", "clie |
| web API | SỬA deal | đã đi | 200 {"id": "deal:7c0a435ec078", "commission_vnd": 6000000.0, "platform_fee_vnd": 0, "closed_at": 1792972800.0, "notes": "", "fee_paid": false, "change |
| web API | xem trước gửi khách | đã đi | 200 {"text": "Chào Lan! Em có 2 căn hợp với nhu cầu của anh/chị đây ạ:\n\n1. 🏠 2PN SEED0, Sơn Trà, 9tr/tháng\n 📐 60m², nội thất đầy đủ\n2. 🏠 2PN SEED1 |
| web API | GỬI khách → tạo trang chia sẻ | đã đi | 200 {"token": "AAQGOepXWG0i", "url": "https://share.example.test/s/AAQGOepXWG0i", "listing_count": 2, "message": "Chào Lan! Em có 2 căn hợp với nhu cầ |
| web API | GET trang đã chia sẻ | đã đi | 200 {"shares": [{"token": "AAQGOepXWG0i", "title": "Căn cho Lan", "client_id": "cli:8089a81a459e", "listing_count": 2, "view_count": 0, "booking_count |
| trang khách /s/ | mở trang chia sẻ công khai | đã đi | 200 46176 byte; có giá=True |
| trang khách /s/ | đổi 4 ngôn ngữ | đã đi | en:200 ko:200 zh:200 ru:200 |
| trang khách /s/ | khách đặt lịch xem trên trang | đã đi | 200 {"ok": true, "booking_id": "sb:3489cdf107ee", "viewing_id": "vw:799f97f7ecc0", "message": "Yêu cầu đã được gửi."} |
| trang khách /s/ | khách báo tin sai | lỗi | 400 {"error": "invalid_reason", "error_vi": "Lý do không hợp lệ.", "message": "Lý do không hợp lệ."} |
| web API | GET đặt lịch từ trang chia sẻ | đã đi | 200 {"items": [{"id": "sb:3489cdf107ee", "token": "AAQGOepXWG0i", "link": "https://share.example.test/s/AAQGOepXWG0i", "listing_id": "tg:c06327fafe36" |
| web API | GET hồ sơ | đã đi | 200 {"name": "Sim 551001", "phone": "0905123456", "zalo": "", "facebook": "", "pronoun": "anh", "address": "anh", "tier": "free", "tier_expires_at": n |
| web API | SỬA hồ sơ | đã đi | 200 {"ok": true} |
| web API | GET gói (premium/status) | đã đi | 200 {"tier": "free", "tier_expires_at": null, "trial_available": true, "pending": null, "trials": {"xbroker_match": {"remaining": 3, "limit": 3}}, "pl |
| web API | GET giới thiệu | đã đi | 200 {"link": "", "invited": 0, "qualified": 0, "needed": 3, "reward_months_active": 0, "max_stack": 3} |
| web API | GET tuỳ chọn thông báo | đã đi | 200 {"prefs": [{"key": "notify_match", "label": "🎯 Lead phù hợp", "enabled": true}, {"key": "notify_quality", "label": "📉 Chất lượng tin", "enabled":  |
| web API | GET mẫu tin nhắn | đã đi | 200 {"items": [{"key": "chao", "id": null, "builtin": true, "name": "👋 Chào khách mới", "title": "Chào khách mới", "content": "Chào {client_name}! Em  |
| web API | THÊM mẫu tin | chặn theo gói | 402 tier_required cần premium |
| web API | GET cài đặt bài đăng | đã đi | 200 {"settings": {"location_level": "full", "show_deposit": true, "show_costs": true, "show_terms": true, "show_phone": true}} |
| web API | GET tin lưu (posts) | đã đi | 200 {"items": [{"listing_id": "tg:8328a8a99cdd", "title": "2PN · SEED1", "price": "12tr", "price_vnd": 12000000.0, "district": "Hải Châu", "cover": nu |
| web API | GET liên kết môi giới (xbroker) | đã đi | 200 {"requests": [], "trial": {"allowed": true, "remaining": 3, "required_tier": "premium", "upgrade_text": "Nâng gói Premium"}} |
| trang mini app | /admin | lỗi | →/v2/admin «Quản trị Quản trị Phiên đã hết hạn Phiên đã hết hạn, bạn đóng ứng dụng rồi mở lại từ bot @truenest_bot.» 401 /api/admin/settings |
| trang mini app | /admin/log | lỗi | →/v2/admin/log «Nhật ký thay đổi Nhật ký thay đổi Phiên đã hết hạn Phiên đã hết hạn, anh đóng ứng dụng rồi mở lại từ bot @tru…» 401 /api/admin/setting |
| trang mini app | /admin/:group | lỗi | →/v2/admin/:group «Cấu hình Cấu hình Phiên đã hết hạn Phiên đã hết hạn, anh đóng ứng dụng rồi mở lại từ bot @truenest_bot.» 401 /api/admin/settings |
| trang mini app | /booked/:id | lỗi | →/v2/booked/tg:6b4b56205793 «Could not load. Try again» console: Failed to load resource: the server responded with a status of 503 (Service Unavailab |
| trang mini app | /canxem | đã đi | →/v2/canxem «Cần xem Không có gì cần xem Bot không đang giữ bài, ảnh hay câu hỏi nào của anh.» |
| trang mini app | /canxem/:kind/:id | lỗi | →/v2/canxem/:kind/tg:6b4b56205793 «Chi tiết Không tìm thấy mục này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăng nhập. Về trang …» 404 |
| trang mini app | /contacts/:id | lỗi | →/v2/contacts/tg:6b4b56205793 «◎ Could not load the list Check your connection and try again. Your contact is unaffected. Try again» console: Failed t |
| trang mini app | /debrief/:id | lỗi | →/v2/debrief/tg:6b4b56205793 «Couldn't load this viewing Check your connection and try again. Feedback you've already sent is safe. Reply n…» console: |
| trang mini app | /listings/new | đã đi | →/v2/listings/new «Thêm căn Thêm căn Ảnh (bắt buộc) Ảnh căn 0/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Cần có ít nhất 1 ảnh để lưu tin.…» |
| trang mini app | /listings/:id/edit | lỗi | →/v2/listings/tg:6b4b56205793/edit «Sửa căn Sửa căn 2PN · Hải Châu Ảnh (bắt buộc) Ảnh căn 1/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Ảnh Telegram chưa c…» 40 |
| trang mini app | /clients/new | đã đi | →/v2/clients/new «Thêm khách Thêm khách Dán tin khách Đọc tin Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính…» |
| trang mini app | /clients/:id/edit | đã đi | →/v2/clients/cli:8089a81a459e/edit «Sửa khách Sửa khách Lan Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính không bắt buộc Nam …» |
| trang mini app | /viewings/new | đã đi | →/v2/viewings/new «Đặt lịch xem Đặt lịch xem Khách Chọn khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm khách mới Ho…» |
| trang mini app | /deals/new | đã đi | →/v2/deals/new «Ghi nhận hoa hồng Ghi nhận hoa hồng Khách Chọn khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm kh…» |
| trang mini app | /profile/edit | đã đi | →/v2/profile/edit «Sửa hồ sơ Sửa hồ sơ Tên, số điện thoại và Zalo hiện trên trang chia sẻ cho khách. Tên và cách xưng hô Tên hiể…» |
| trang mini app | / | đã đi | →/v2/ «TrueNest TrueNest Hôm nay · T2, 26/10 2 căn thiếu thông tin Khách cần căn · 1 M Minh 0 ngày 2PN Sơn Trà <12tr…» |
| trang mini app | /welcome | đã đi | →/v2/welcome «Chào mừng Chào mừng Không tìm thấy mục này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăng nhập…» |
| trang mini app | /dashboard | đã đi | →/v2/dashboard «Dashboard Dashboard Hôm nay Hôm nay chưa có buổi xem nào. Lịch xem 2 sắp tới Tin cũ 0 cần làm mới Theo dõi 0 …» |
| trang mini app | /kept/:id | lỗi | →/v2/kept/tg:6b4b56205793 «◎ Could not load. Try again» console: Failed to load resource: the server responded with a status of 503 (Service Unavailab |
| trang mini app | /kho/:id | lỗi | →/v2/kho/tg:6b4b56205793 «Couldn’t load the stock The connection is unstable. Your request is safe. Try again» console: Failed to load resource: the s |
| trang mini app | /listings | lỗi | TimeoutError('Page.goto: Timeout 4000ms exceeded.\nCall log:\n - navigating to "http://127.0.0.1:56599/v2/listings?demo=1&broker_id=551001", waiting u |
| trang mini app | /listings/:id/clients | đã đi | →/v2/listings/tg:6b4b56205793/clients «Khách hợp với căn Chưa có khách phù hợp Căn có giá, diện tích và số phòng ngủ đầy đủ sẽ khớp với nhiều khách …» |
| trang mini app | /listings/:id | lỗi | TimeoutError('Page.goto: Timeout 4000ms exceeded.\nCall log:\n - navigating to "http://127.0.0.1:56599/v2/listings/tg:6b4b56205793?demo=1&broker_id=55 |
| trang mini app | /clients | đã đi | →/v2/clients «Khách Khách Quản lý khách Lịch xem Deal và hoa hồng Khách 2 đang theo dõi Khách gấp 0 không có khách gấp Có l…» |
| trang mini app | /clients/:id | đã đi | →/v2/clients/cli:8089a81a459e «TrueNest Khách L Lan Đã thuê 0901111111 Gọi Ngân sách / tháng ≤ 14 tr Phòng ngủ 2PN Khu vực Hải Châu Ngôn ngữ…» |
| trang mini app | /viewings | đã đi | →/v2/viewings «Lịch xem Lịch xem Chờ xác nhận 1 khách đặt, chờ anh Hôm nay 0 chưa có lịch 7 ngày tới 0 buổi sắp tới 2 lịch s…» |
| trang mini app | /deals | đã đi | →/v2/deals «Hoa hồng Hoa hồng Ghi nhận hoa hồng Tổng hoa hồng mọi deal · tháng 10/2026 6tr Phí sàn đã trả 0tr 0 deal · ho…» |
| trang mini app | /deals/:id | đã đi | →/v2/deals/deal:7c0a435ec078 «Sửa hoa hồng Sửa hoa hồng L Lan 2PN · Hải Châu · 26/10 Thông tin deal Hoa hồng nhận được (đồng) Ngày chốt Ghi…» |
| trang mini app | /shares | đã đi | →/v2/shares «Trang đã chia sẻ Trang đã chia sẻ Trang 1 đang mở Lượt xem 5 tất cả trang Đặt lịch 1 từ khách xem trang 1 tra…» |
| trang mini app | /xbroker | đã đi | →/v2/xbroker «Liên kết broker Liên kết broker Chưa có yêu cầu nào Bot sẽ nhắn khi có yêu cầu khớp với căn đang có, nếu bật …» |
| trang mini app | /profile | đã đi | →/v2/profile «Hồ sơ Hồ sơ S Sim 551001 Gói Miễn phí 0905123456 Điểm uy tín 82 /100 Tin đầy đủ (60%) 70% Độ mới của tin (40%…» |
| trang mini app | /me | lỗi | →/v2/me «Couldn’t load your rental page. Couldn’t load your rental page. Try again» console: Failed to load resource: the server responded with a stat |
| trang mini app | /me/privacy | lỗi | →/v2/me/privacy «Couldn’t load your rental page.» console: Failed to load resource: the server responded with a status of 503 (Service Unavailable); 5 |
| trang mini app | /history/:id | lỗi | →/v2/history/tg:6b4b56205793 «» console: Failed to load resource: the server responded with a status of 503 (Service Unavailable); 503 /api/renter/his |
| trang mini app | /send/clients | đã đi | →/v2/send/clients «Chọn khách Chọn khách Chưa chọn căn nào Chọn căn trước khi gửi cho khách. Mở danh sách căn» |
| trang mini app | /send/review | đã đi | →/v2/send/review «Xem lại Xem lại Chưa chọn căn nào Chọn căn trước khi gửi cho khách. Mở danh sách căn» |
| trang mini app | /clients/:id/matches | đã đi | →/v2/clients/cli:8089a81a459e/matches «Căn hợp với khách Căn hợp với khách L Lan 2PN Chưa có căn khớp Thử nới tiêu chí hoặc xem kho căn còn trống. N…» |
| trang mini app | /listings/:id/post | đã đi | →/v2/listings/tg:6b4b56205793/post «Bài đăng Bài đăng 2PN · Hải Châu 22tr/tháng · Hải Châu Tiếng Việt English chưa có 한국어 chưa có 中文 chưa có Русс…» |
| trang mini app | /settings | đã đi (có chặn gói) | →/v2/settings «Cài đặt Cài đặt Cài đặt Cài đặt thông báo Bài đăng hiện gì Nâng cấp gói» |
| trang mini app | /settings/post | đã đi | →/v2/settings/post «Bài đăng hiện gì Bài đăng hiện gì Địa chỉ Chỉ quận Quận + phường Thêm tên đường Đầy đủ Hiển thị Cọc và thuê t…» |
| trang mini app | /profile/notifications | đã đi | →/v2/profile/notifications «Thông báo Thông báo 7/7 đang bật Đang bật 7 Đã tắt 0 Loại thông báo Khách khớp căn đang có Khi có khách của b…» |
| trang mini app | /profile/upgrade | đã đi (có chặn gói) | →/v2/profile/upgrade «Nâng cấp gói Nâng cấp gói Gói hiện tại Miễn phí Dùng thử Premium 14 ngày Các gói Miễn phí Gói hiện tại Miễn p…» |
| trang mini app | /xbroker/:id | chưa đi | thiếu dữ liệu mẫu để điền tham số (không có yêu cầu liên môi giới / deal / mẫu tuỳ chỉnh) |
| trang mini app | /offers/:id | lỗi | →/v2/offers/tg:6b4b56205793 «The network is unavailable. Please try again. Reopen this page from the renter bot. Try again» console: Failed to load re |
| trang mini app | /offers/:id/home/:key | lỗi | →/v2/offers/tg:6b4b56205793/home/tg:6b4b56205793 «The network is unavailable. Please try again. Reopen this page from the renter bot. Try again» conso |
| trang mini app | /request/:id | lỗi | →/v2/request/tg:6b4b56205793 «The network is unavailable. Please try again. Try again» console: Failed to load resource: the server responded with a s |
| trang mini app | /schedule/:id | lỗi | →/v2/schedule/tg:6b4b56205793 «Could not load. Try again» console: Failed to load resource: the server responded with a status of 503 (Service Unavail |
| trang mini app | /pick/:id | lỗi | →/v2/pick/tg:6b4b56205793 «Không tìm thấy. Từ chối» 404 /api/renter-viewing/tg:6b4b56205793 |
| trang mini app | /help | đã đi | →/v2/help «Hướng dẫn Hướng dẫn Bốn việc thường làm 1 Thêm căn Gửi tin đăng và ảnh cho bot; bot tách thông tin và báo phầ…» |
| trang mini app | /tools | đã đi | →/v2/tools «Công cụ Công cụ Mẫu tin nhắn 8 mẫu có sẵn · 0 mẫu riêng Bài đăng sẵn Bài đăng của các căn đang cho thuê, sao …» |
| trang mini app | /tools/marketing | đã đi | →/v2/tools/marketing «Bài đăng sẵn Bài đăng sẵn 2 căn · 0 đã có bài tiếng Việt 12tr /tháng 2PN · SEED1 Hải Châu Chưa có bài Tạo bài…» |
| trang mini app | /tools/templates | đã đi | →/v2/tools/templates «Mẫu tin nhắn Mẫu tin nhắn Chưa chọn khách Chỗ cần điền sẽ để [ ]. Bấm để chọn khách hoặc căn. Mẫu có sẵn 8 Ch…» |
| trang mini app | /tools/templates/new | đã đi | →/v2/tools/templates/new «Thêm mẫu Thêm mẫu Tên mẫu bắt buộc 0/60 Nội dung bắt buộc 0/2.000 Chèn chỗ cần điền Tên khách Tên bạn Số phòn…» |
| trang mini app | /tools/templates/:id/edit | chưa đi | thiếu dữ liệu mẫu để điền tham số (không có yêu cầu liên môi giới / deal / mẫu tuỳ chỉnh) |
| trang mini app | /tools/templates/:key | đã đi | →/v2/tools/templates/greet «TrueNest Chi tiết mẫu Không tìm thấy mẫu này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăng nh…» |
| thao tác Chromium | danh sách căn → mở chi tiết | lỗi | TimeoutError('Page.goto: Timeout 4000ms exceeded.\nCall log:\n - navigating to "http://127.0.0.1:56599/v2/listings?demo=1&broker_id=551001", waiting u |
| thao tác Chromium | chọn nhiều căn → chọn khách → xem lại → gửi | lỗi | TimeoutError('Page.goto: Timeout 4000ms exceeded.\nCall log:\n - navigating to "http://127.0.0.1:56599/v2/listings?demo=1&broker_id=551001", waiting u |
| thao tác Chromium | form THÊM khách → lưu | đã đi | 5 ô nhập; khách đã vào DB; sau lưu → /v2/clients/new |
| thao tác Chromium | form SỬA căn → lưu | lỗi | 18 ô; giá mới đã vào DB; sau lưu → /v2/listings/tg:c06327fafe36/edit / API: 404 /api/tgphoto/eyJlIjoibGVnYWN5XzAiLCJsIjoidGc6YzA2MzI3ZmFmZTM2IiwidSI6N |
| thao tác Chromium | form THÊM căn (mở, đếm ô) | đã đi | 13 ô nhập; nút đáy={'text': 'Lưu căn', 'disabled': True} |
| thao tác Chromium | mở trang chia sẻ /s/ trong Chromium | đã đi | «TrueNest Thuê nhà Đà Nẵng tin cậy Tiếng Việt English 한국어 中文 Русский Căn cho Lan 2 căn chọn riêng ch…» |
| lệnh bot | /start | đã đi | 1 tin: Chào anh! Hôm nay • 2 căn thiếu thông tin Gửi chữ + ảnh để … |
| lệnh bot | /menu | đã đi | 1 tin: Hôm nay • 2 căn thiếu thông tin |
| lệnh bot | /help | đã đi | 1 tin: 📖 <b>HƯỚNG DẪN</b> 1. Gửi chữ + ảnh để thêm căn mới 2. Xem,… |
| lệnh bot | /contacts | đã đi | 1 tin: 📇 <b>THÔNG TIN CỦA ANH</b> 👤 Tên: — 📱 SĐT: 0905123456 💬 Zal… |
| lệnh bot | /phone | đã đi | 1 tin: SĐT hiện tại của anh là 0905123456. Anh muốn đổi thành số n… |
| lệnh bot | /edit | đã đi | 1 tin: Anh muốn sửa tin nào? |
| lệnh bot | /clients | đã đi | 1 tin: <b>Khách hàng (3):</b> 1. 👤 Lan 🟡 📱 0901111111 💰 2PN Hải Ch… |
| lệnh bot | /viewings | đã đi | 1 tin: <b>Lịch xem (2):</b> 1. Thứ 7, 21/11 lúc 10:00 — Lan — Chờ … |
| lệnh bot | /templates | đã đi | 1 tin: 💬 <b>Mẫu tin nhắn:</b> Chọn mẫu để điền thông tin và copy n… |
| lệnh bot | /commission | đã đi | 1 tin: <b>THÁNG 10/2026 — Hoa hồng (1):</b> Tổng hoa hồng: 6.000.0… |
| lệnh bot | /premium | đã đi | 1 tin: 💎 <b>NÂNG CẤP PREMIUM</b> <b>Free — Miễn phí</b> ✅ <i>(đang… |
| lệnh bot | /approve | đã đi | 1 tin: Lệnh này chỉ dành cho admin ạ 😊 |
| lệnh bot | /testtier | đã đi | 1 tin: Lệnh này chỉ dành cho admin ạ 😊 |
| lệnh bot | /pilotmode | đã đi | 1 tin: Lệnh này chỉ dành cho admin ạ 😊 |
| lệnh bot | /matchstats | đã đi | 1 tin: 📊 <b>Thống kê match của anh</b> 📢 Broadcast đã gửi: 0 ⏳ Đan… |
| lệnh bot | /metrics | đã đi | 1 tin: Chưa cấu hình admin (ADMIN_TELEGRAM_ID). |
| lệnh bot | /deallog | đã đi | 1 tin: Lệnh này chỉ dành cho admin ạ 😊 |
| lệnh bot | /baocao | đã đi | 1 tin: Lệnh này chỉ dành cho admin ạ 😊 |
| lệnh bot | /shares | đã đi | 1 tin: Các link đã chia sẻ: |
| lệnh bot | /skip | đã đi (không phản hồi) | 0 tin: |
| lệnh bot | /huy | đã đi | 1 tin: Hiện không có bước nào đang chờ để hủy ạ. |
| lệnh bot | /thongbao | đã đi | 1 tin: 🔔 <b>Thông báo của anh:</b> • Lead phù hợp: ✅ Bật • Chất lư… |
| lệnh bot | /moi | đã đi | 1 tin: 🎁 <b>Mời bạn dùng TrueNest</b> Mỗi người bạn mời nhập <b>5 … |
| web API | xin nâng gói (premium/request) | lỗi | 409 {"error": "pending_exists", "error_vi": "Yêu cầu nâng cấp đang chờ duyệt."} |
| web API | bắt đầu thử cá nhân (premium/trial) | lỗi | 409 {"error": "trial_used", "error_vi": "Anh đã dùng lượt thử cá nhân rồi."} |

Tiền tố nút CHƯA bấm được (119): amt:, batch:done, batch:more, buf:done, buf:more, cfm:add_hl:, cfm:area:, cfm:edit:, cfm:hl_done:, cfm:save:, client:broadcast:, client:manual:, client:send:, client:setgender:, client:seturg:, clientadd:skipphone, clientadd:urg:, clients:bedpick:, clients:extrareq:skip:, clients:fix:, clients:fixchoice:, clients:fixpage:, clients:fixval:, clients:frompost, clients:reqarea:, clients:reqbed:, del:, delok:, descok:, dlr:, dol:, dov:, drafts:resume, dup:, ed:, editval:, enrich:back, enrich:done, enrich:later, enrich:more, enrich:next, enrich:page:, enrich:skip, enrich:start, enrich:t:, eve:, guided:amen:, guided:badd, guided:bback, guided:bset:, guided:nophoto, guided:sback, guided:skip, guided:sset:, guided:sset:custom, guided:wback, guided:wset:, imgdup:, mc:, menu:deals, menu:match, menu:premium, menu:profile, menu:templates, menu:viewings, menu:write, ml:, mreq:close:, mresp:accept:, mresp:back:, mresp:cancel, mresp:connect:, mresp:decline:, mresp:msg:, mresp:view:, onboard2:pronoun:, onboard2:skip_phone, onboard:dname:, onboard:pronoun:, onboard:skip_phone, paste:, pay:confirm:, pay:receipt_no, pay:receipt_yes, pay:reject:, pick:, postdesc:, postdescok:, postregen:, postregenok:, postset:lvl:, postset:open, postset:sw:, qdetail:, qrented:, referral:, refresh:, rented:, rf:, rpt:dismiss:, rpt:page:, rpt:pen:, rpt:unpen:, st:, stale:, stray:new, stray:new:, stray:yes, stray:yes:, tn:, write:, write:new, writeaddlang:, writecopy:, writeedit:, writegenlang:, writelang:, writelpage:, writeview:

### Gói Premium (thiết lập: tier=premium; gói thật lúc chạy web=premium, sau khi duyệt nút bot=premium)
| loại | đã đi | chặn theo gói | lỗi | chưa đi | tổng dòng |
|---|---|---|---|---|---|
| lệnh bot | 23 | 0 | 0 | 0 | 23 |
| nút bot | 171 | 0 | 0 | 0 | 171 |
| web API | 31 | 0 | 3 | 1 | 35 |
| trang khách /s/ | 3 | 0 | 1 | 0 | 4 |
| trang mini app | 34 | 0 | 20 | 1 | 55 |
| thao tác Chromium | 3 | 0 | 3 | 0 | 6 |
- Lệnh bot đăng ký: 23; tiền tố nút (callback) trong on_callback: 179, đã bấm ít nhất một nút thuộc 55; tuyến mini app khai báo: 55 (đi 34).

| loại | mục | kết quả | chi tiết / lỗi |
|---|---|---|---|
| bot | Thêm căn (dán chữ+ảnh, trả lời câu hỏi) | đã đi | căn tg:817cb03a5f61 status=submitted |
| web API | GET hôm nay | đã đi | 200 {"registered": true, "date": "2026-10-26", "viewings": [], "followups": [], "open_clients": [{"id": "cli:9564dfb737e4", "name": "Lan", "summary":  |
| web API | GET danh sách căn | đã đi | 200 {"items": [{"id": "tg:817cb03a5f61", "title": "2PN · Hải Châu", "price": "22tr", "price_vnd": 22000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", |
| web API | GET chi tiết căn | đã đi | 200 {"id": "tg:817cb03a5f61", "title": "2PN · Hải Châu", "price": "22tr", "price_vnd": 22000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", "area_m2": |
| web API | GET mã trường (listing-codes) | đã đi | 200 {"fields": {"amenities": {"pool": {"vi": "Hồ bơi", "en": "Pool", "ko": "수영장", "zh": "游泳池", "ru": "бассейн"}, "gym": {"vi": "Gym", "en": "Gym", "ko |
| web API | GET tuỳ chọn khu vực | đã đi | 200 {"districts": ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"], "wards": [{"name": "Hải Châu", "districts" |
| web API | THÊM ẢNH qua web (POST /api/photos, PNG 1x1) | đã đi | 201 {"url": "/media/120f470f77c2419cbdb4672ea9b54d18.png", "thumbnail_url": "/media/120f470f77c2419cbdb4672ea9b54d18.png.thumb.jpg", "dhash": "0000000 |
| web API | THÊM căn (POST /api/listings) | lỗi | 409 {"error": "duplicate_listing", "error_vi": "Căn này có vẻ giống một căn đã đăng. Anh xem căn cũ, hoặc bấm Vẫn tạo mới nếu đây là căn khác.", "cand |
| web API | SỬA/trạng thái/xoá căn | chưa đi | không tạo được căn mới ở bước trên |
| web API | THÊM khách | đã đi | 201 {"id": "cli:53f952d7f980", "client": {"id": "cli:53f952d7f980", "name": "Minh", "phone": "0902222222", "phone_text": "0902222222", "status": "new" |
| web API | GET danh sách khách | đã đi | 200 {"clients": [{"id": "cli:9564dfb737e4", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "ur |
| web API | GET chi tiết khách | đã đi | 200 {"id": "cli:9564dfb737e4", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "urgency": "norm |
| web API | SỬA khách | đã đi | 200 {"updated": ["budget_max"], "ask_commission": false, "client": {"id": "cli:9564dfb737e4", "name": "Lan", "phone": "0901111111", "phone_text": "090 |
| web API | ghi chú khách | đã đi | 200 {"ok": true} |
| web API | GET căn hợp với khách | đã đi | 200 {"client": {"id": "cli:9564dfb737e4", "name": "Lan", "budget_min": null, "budget_max": 14000000.0, "bedrooms": 2.0, "accepted_bedrooms": [2], "dis |
| web API | ĐẶT lịch xem | đã đi | 201 {"id": "vw:6dfec121ba61", "scheduled_at": 1795143600.0, "warnings": []} |
| web API | GET lịch xem | đã đi | 200 {"viewings": [{"id": "vw:6dfec121ba61", "client_id": "cli:9564dfb737e4", "client_name": "Lan", "listing_ids": ["tg:817cb03a5f61"], "scheduled_at": |
| web API | GHI hoa hồng (deal) | đã đi | 201 {"id": "deal:4c14bb95e91c", "commission_vnd": 5000000.0, "fee": null, "listing_rented": true, "client_status": "rented"} |
| web API | GET deal | đã đi | 200 {"month_total": 5000000, "fee_paid_vnd": 0, "fee_owed_vnd": 0, "month": "2026-10", "closed": [], "negotiating": [{"id": "deal:4c14bb95e91c", "clie |
| web API | SỬA deal | đã đi | 200 {"id": "deal:4c14bb95e91c", "commission_vnd": 6000000.0, "platform_fee_vnd": 0, "closed_at": 1792972800.0, "notes": "", "fee_paid": false, "change |
| web API | xem trước gửi khách | đã đi | 200 {"text": "Chào Lan! Em có 2 căn hợp với nhu cầu của anh/chị đây ạ:\n\n1. 🏠 2PN SEED0, Sơn Trà, 9tr/tháng\n 📐 60m², nội thất đầy đủ\n2. 🏠 2PN SEED1 |
| web API | GỬI khách → tạo trang chia sẻ | đã đi | 200 {"token": "iFpReoPeskTF", "url": "https://share.example.test/s/iFpReoPeskTF", "listing_count": 2, "message": "Chào Lan! Em có 2 căn hợp với nhu cầ |
| web API | GET trang đã chia sẻ | đã đi | 200 {"shares": [{"token": "iFpReoPeskTF", "title": "Căn cho Lan", "client_id": "cli:9564dfb737e4", "listing_count": 2, "view_count": 0, "booking_count |
| trang khách /s/ | mở trang chia sẻ công khai | đã đi | 200 46176 byte; có giá=True |
| trang khách /s/ | đổi 4 ngôn ngữ | đã đi | en:200 ko:200 zh:200 ru:200 |
| trang khách /s/ | khách đặt lịch xem trên trang | đã đi | 200 {"ok": true, "booking_id": "sb:7fa0a4527622", "viewing_id": "vw:0d97e347734d", "message": "Yêu cầu đã được gửi."} |
| trang khách /s/ | khách báo tin sai | lỗi | 400 {"error": "invalid_reason", "error_vi": "Lý do không hợp lệ.", "message": "Lý do không hợp lệ."} |
| web API | GET đặt lịch từ trang chia sẻ | đã đi | 200 {"items": [{"id": "sb:7fa0a4527622", "token": "iFpReoPeskTF", "link": "https://share.example.test/s/iFpReoPeskTF", "listing_id": "tg:97b1ec37fd20" |
| web API | GET hồ sơ | đã đi | 200 {"name": "Sim 551002", "phone": "0905123456", "zalo": "", "facebook": "", "pronoun": "anh", "address": "anh", "tier": "premium", "tier_expires_at" |
| web API | SỬA hồ sơ | đã đi | 200 {"ok": true} |
| web API | GET gói (premium/status) | đã đi | 200 {"tier": "premium", "tier_expires_at": null, "trial_available": false, "pending": null, "trials": {"xbroker_match": {"remaining": -1, "limit": 3}} |
| web API | GET giới thiệu | đã đi | 200 {"link": "", "invited": 0, "qualified": 0, "needed": 3, "reward_months_active": 0, "max_stack": 3} |
| web API | GET tuỳ chọn thông báo | đã đi | 200 {"prefs": [{"key": "notify_match", "label": "🎯 Lead phù hợp", "enabled": true}, {"key": "notify_quality", "label": "📉 Chất lượng tin", "enabled":  |
| web API | GET mẫu tin nhắn | đã đi | 200 {"items": [{"key": "chao", "id": null, "builtin": true, "name": "👋 Chào khách mới", "title": "Chào khách mới", "content": "Chào {client_name}! Em  |
| web API | THÊM mẫu tin | đã đi | 201 {"item": {"key": "tpl:293b32cd414e", "id": "tpl:293b32cd414e", "builtin": false, "name": "Mẫu thử", "title": "Mẫu thử", "content": "Chào {client_n |
| web API | GET cài đặt bài đăng | đã đi | 200 {"settings": {"location_level": "full", "show_deposit": true, "show_costs": true, "show_terms": true, "show_phone": true}} |
| web API | GET tin lưu (posts) | đã đi | 200 {"items": [{"listing_id": "tg:9019f519a45e", "title": "2PN · SEED1", "price": "12tr", "price_vnd": 12000000.0, "district": "Hải Châu", "cover": nu |
| web API | GET liên kết môi giới (xbroker) | đã đi | 200 {"requests": [], "trial": {"allowed": true, "remaining": -1, "required_tier": "premium", "upgrade_text": "Nâng gói Premium"}} |
| trang mini app | /admin | lỗi | →/v2/admin «Quản trị Quản trị Phiên đã hết hạn Phiên đã hết hạn, bạn đóng ứng dụng rồi mở lại từ bot @truenest_bot.» 401 /api/admin/settings |
| trang mini app | /admin/log | lỗi | →/v2/admin/log «Nhật ký thay đổi Nhật ký thay đổi Phiên đã hết hạn Phiên đã hết hạn, anh đóng ứng dụng rồi mở lại từ bot @tru…» 401 /api/admin/setting |
| trang mini app | /admin/:group | lỗi | →/v2/admin/:group «Cấu hình Cấu hình Phiên đã hết hạn Phiên đã hết hạn, anh đóng ứng dụng rồi mở lại từ bot @truenest_bot.» 401 /api/admin/settings |
| trang mini app | /booked/:id | lỗi | →/v2/booked/tg:817cb03a5f61 «Could not load. Try again» console: Failed to load resource: the server responded with a status of 503 (Service Unavailab |
| trang mini app | /canxem | đã đi | →/v2/canxem «Cần xem Không có gì cần xem Bot không đang giữ bài, ảnh hay câu hỏi nào của anh.» |
| trang mini app | /canxem/:kind/:id | lỗi | →/v2/canxem/:kind/tg:817cb03a5f61 «Chi tiết Không tìm thấy mục này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăng nhập. Về trang …» 404 |
| trang mini app | /contacts/:id | lỗi | →/v2/contacts/tg:817cb03a5f61 «◎ Could not load the list Check your connection and try again. Your contact is unaffected. Try again» console: Failed t |
| trang mini app | /debrief/:id | lỗi | →/v2/debrief/tg:817cb03a5f61 «Couldn't load this viewing Check your connection and try again. Feedback you've already sent is safe. Reply n…» console: |
| trang mini app | /listings/new | đã đi | →/v2/listings/new «Thêm căn Thêm căn Ảnh (bắt buộc) Ảnh căn 0/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Cần có ít nhất 1 ảnh để lưu tin.…» |
| trang mini app | /listings/:id/edit | lỗi | →/v2/listings/tg:817cb03a5f61/edit «Sửa căn Sửa căn 2PN · Hải Châu Ảnh (bắt buộc) Ảnh căn 1/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Ảnh Telegram chưa c…» 40 |
| trang mini app | /clients/new | đã đi | →/v2/clients/new «Thêm khách Thêm khách Dán tin khách Đọc tin Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính…» |
| trang mini app | /clients/:id/edit | đã đi | →/v2/clients/cli:9564dfb737e4/edit «Sửa khách Sửa khách Lan Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính không bắt buộc Nam …» |
| trang mini app | /viewings/new | đã đi | →/v2/viewings/new «Đặt lịch xem Đặt lịch xem Khách Chọn khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm khách mới Ho…» |
| trang mini app | /deals/new | đã đi | →/v2/deals/new «Ghi nhận hoa hồng Ghi nhận hoa hồng Khách Chọn khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm kh…» |
| trang mini app | /profile/edit | đã đi | →/v2/profile/edit «Sửa hồ sơ Sửa hồ sơ Tên, số điện thoại và Zalo hiện trên trang chia sẻ cho khách. Tên và cách xưng hô Tên hiể…» |
| trang mini app | / | đã đi | →/v2/ «TrueNest TrueNest Hôm nay · T2, 26/10 2 căn thiếu thông tin Khách cần căn · 1 M Minh 0 ngày 2PN Sơn Trà <12tr…» |
| trang mini app | /welcome | đã đi | →/v2/welcome «Chào mừng Chào mừng Không tìm thấy mục này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăng nhập…» |
| trang mini app | /dashboard | đã đi | →/v2/dashboard «Dashboard Dashboard Hôm nay Hôm nay chưa có buổi xem nào. Lịch xem 2 sắp tới Tin cũ 0 cần làm mới Theo dõi 0 …» |
| trang mini app | /kept/:id | lỗi | →/v2/kept/tg:817cb03a5f61 «◎ Could not load. Try again» console: Failed to load resource: the server responded with a status of 503 (Service Unavailab |
| trang mini app | /kho/:id | lỗi | →/v2/kho/tg:817cb03a5f61 «Couldn’t load the stock The connection is unstable. Your request is safe. Try again» console: Failed to load resource: the s |
| trang mini app | /listings | lỗi | TimeoutError('Page.goto: Timeout 4000ms exceeded.\nCall log:\n - navigating to "http://127.0.0.1:56604/v2/listings?demo=1&broker_id=551002", waiting u |
| trang mini app | /listings/:id/clients | đã đi | →/v2/listings/tg:817cb03a5f61/clients «Khách hợp với căn Chưa có khách phù hợp Căn có giá, diện tích và số phòng ngủ đầy đủ sẽ khớp với nhiều khách …» |
| trang mini app | /listings/:id | lỗi | TimeoutError('Page.goto: Timeout 4000ms exceeded.\nCall log:\n - navigating to "http://127.0.0.1:56604/v2/listings/tg:817cb03a5f61?demo=1&broker_id=55 |
| trang mini app | /clients | đã đi | →/v2/clients «Khách Khách Quản lý khách Lịch xem Deal và hoa hồng Khách 2 đang theo dõi Khách gấp 0 không có khách gấp Có l…» |
| trang mini app | /clients/:id | đã đi | →/v2/clients/cli:9564dfb737e4 «TrueNest Khách L Lan Đã thuê 0901111111 Gọi Ngân sách / tháng ≤ 14 tr Phòng ngủ 2PN Khu vực Hải Châu Ngôn ngữ…» |
| trang mini app | /viewings | đã đi | →/v2/viewings «Lịch xem Lịch xem Chờ xác nhận 1 khách đặt, chờ anh Hôm nay 0 chưa có lịch 7 ngày tới 0 buổi sắp tới 2 lịch s…» |
| trang mini app | /deals | đã đi | →/v2/deals «Hoa hồng Hoa hồng Ghi nhận hoa hồng Tổng hoa hồng mọi deal · tháng 10/2026 6tr Phí sàn đã trả 0tr 0 deal · ho…» |
| trang mini app | /deals/:id | đã đi | →/v2/deals/deal:4c14bb95e91c «Sửa hoa hồng Sửa hoa hồng L Lan 2PN · Hải Châu · 26/10 Thông tin deal Hoa hồng nhận được (đồng) Ngày chốt Ghi…» |
| trang mini app | /shares | đã đi | →/v2/shares «Trang đã chia sẻ Trang đã chia sẻ Trang 1 đang mở Lượt xem 5 tất cả trang Đặt lịch 1 từ khách xem trang 1 tra…» |
| trang mini app | /xbroker | đã đi | →/v2/xbroker «Liên kết broker Liên kết broker Chưa có yêu cầu nào Bot sẽ nhắn khi có yêu cầu khớp với căn đang có, nếu bật …» |
| trang mini app | /profile | đã đi | →/v2/profile «Hồ sơ Hồ sơ S Sim 551002 Gói Premium 0905123456 Điểm uy tín 82 /100 Tin đầy đủ (60%) 70% Độ mới của tin (40%)…» |
| trang mini app | /me | lỗi | →/v2/me «Couldn’t load your rental page. Couldn’t load your rental page. Try again» console: Failed to load resource: the server responded with a stat |
| trang mini app | /me/privacy | lỗi | →/v2/me/privacy «Couldn’t load your rental page.» console: Failed to load resource: the server responded with a status of 503 (Service Unavailable); 5 |
| trang mini app | /history/:id | lỗi | →/v2/history/tg:817cb03a5f61 «» console: Failed to load resource: the server responded with a status of 503 (Service Unavailable); 503 /api/renter/his |
| trang mini app | /send/clients | đã đi | →/v2/send/clients «Chọn khách Chọn khách Chưa chọn căn nào Chọn căn trước khi gửi cho khách. Mở danh sách căn» |
| trang mini app | /send/review | đã đi | →/v2/send/review «Xem lại Xem lại Chưa chọn căn nào Chọn căn trước khi gửi cho khách. Mở danh sách căn» |
| trang mini app | /clients/:id/matches | đã đi | →/v2/clients/cli:9564dfb737e4/matches «Căn hợp với khách Căn hợp với khách L Lan 2PN Chưa có căn khớp Thử nới tiêu chí hoặc xem kho căn còn trống. N…» |
| trang mini app | /listings/:id/post | đã đi | →/v2/listings/tg:817cb03a5f61/post «Bài đăng Bài đăng 2PN · Hải Châu 22tr/tháng · Hải Châu Tiếng Việt English chưa có 한국어 chưa có 中文 chưa có Русс…» |
| trang mini app | /settings | đã đi (có chặn gói) | →/v2/settings «Cài đặt Cài đặt Cài đặt Cài đặt thông báo Bài đăng hiện gì Nâng cấp gói» |
| trang mini app | /settings/post | đã đi | →/v2/settings/post «Bài đăng hiện gì Bài đăng hiện gì Địa chỉ Chỉ quận Quận + phường Thêm tên đường Đầy đủ Hiển thị Cọc và thuê t…» |
| trang mini app | /profile/notifications | đã đi | →/v2/profile/notifications «Thông báo Thông báo 7/7 đang bật Đang bật 7 Đã tắt 0 Loại thông báo Khách khớp căn đang có Khi có khách của b…» |
| trang mini app | /profile/upgrade | đã đi (có chặn gói) | →/v2/profile/upgrade «Nâng cấp gói Nâng cấp gói Gói hiện tại Premium Các gói Miễn phí Miễn phí Không giới hạn số tin Quản lý tin/kh…» |
| trang mini app | /xbroker/:id | chưa đi | thiếu dữ liệu mẫu để điền tham số (không có yêu cầu liên môi giới / deal / mẫu tuỳ chỉnh) |
| trang mini app | /offers/:id | lỗi | →/v2/offers/tg:817cb03a5f61 «The network is unavailable. Please try again. Reopen this page from the renter bot. Try again» console: Failed to load re |
| trang mini app | /offers/:id/home/:key | lỗi | →/v2/offers/tg:817cb03a5f61/home/tg:817cb03a5f61 «The network is unavailable. Please try again. Reopen this page from the renter bot. Try again» conso |
| trang mini app | /request/:id | lỗi | →/v2/request/tg:817cb03a5f61 «The network is unavailable. Please try again. Try again» console: Failed to load resource: the server responded with a s |
| trang mini app | /schedule/:id | lỗi | →/v2/schedule/tg:817cb03a5f61 «Could not load. Try again» console: Failed to load resource: the server responded with a status of 503 (Service Unavail |
| trang mini app | /pick/:id | lỗi | →/v2/pick/tg:817cb03a5f61 «Không tìm thấy. Từ chối» 404 /api/renter-viewing/tg:817cb03a5f61 |
| trang mini app | /help | đã đi | →/v2/help «Hướng dẫn Hướng dẫn Bốn việc thường làm 1 Thêm căn Gửi tin đăng và ảnh cho bot; bot tách thông tin và báo phầ…» |
| trang mini app | /tools | đã đi | →/v2/tools «Công cụ Công cụ Mẫu tin nhắn 8 mẫu có sẵn · 1 mẫu riêng Bài đăng sẵn Bài đăng của các căn đang cho thuê, sao …» |
| trang mini app | /tools/marketing | đã đi | →/v2/tools/marketing «Bài đăng sẵn Bài đăng sẵn 2 căn · 0 đã có bài tiếng Việt 12tr /tháng 2PN · SEED1 Hải Châu Chưa có bài Tạo bài…» |
| trang mini app | /tools/templates | đã đi | →/v2/tools/templates «Mẫu tin nhắn Mẫu tin nhắn Chưa chọn khách Chỗ cần điền sẽ để [ ]. Bấm để chọn khách hoặc căn. Mẫu có sẵn 8 Ch…» |
| trang mini app | /tools/templates/new | đã đi | →/v2/tools/templates/new «Thêm mẫu Thêm mẫu Tên mẫu bắt buộc 0/60 Nội dung bắt buộc 0/2.000 Chèn chỗ cần điền Tên khách Tên bạn Số phòn…» |
| trang mini app | /tools/templates/:id/edit | đã đi | →/v2/tools/templates/tpl:293b32cd414e/edit «Sửa mẫu Sửa mẫu Mẫu thử Tên mẫu bắt buộc 7/60 Nội dung bắt buộc 55/2.000 Chèn chỗ cần điền Tên khách Tên b |
| trang mini app | /tools/templates/:key | đã đi | →/v2/tools/templates/greet «TrueNest Chi tiết mẫu Không tìm thấy mẫu này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăng nh…» |
| thao tác Chromium | danh sách căn → mở chi tiết | lỗi | TimeoutError('Page.goto: Timeout 4000ms exceeded.\nCall log:\n - navigating to "http://127.0.0.1:56604/v2/listings?demo=1&broker_id=551002", waiting u |
| thao tác Chromium | chọn nhiều căn → chọn khách → xem lại → gửi | lỗi | TimeoutError('Page.goto: Timeout 4000ms exceeded.\nCall log:\n - navigating to "http://127.0.0.1:56604/v2/listings?demo=1&broker_id=551002", waiting u |
| thao tác Chromium | form THÊM khách → lưu | đã đi | 5 ô nhập; khách đã vào DB; sau lưu → /v2/clients/new |
| thao tác Chromium | form SỬA căn → lưu | lỗi | 18 ô; giá mới đã vào DB; sau lưu → /v2/listings/tg:97b1ec37fd20/edit / API: 404 /api/tgphoto/eyJlIjoibGVnYWN5XzAiLCJsIjoidGc6OTdiMWVjMzdmZDIwIiwidSI6N |
| thao tác Chromium | form THÊM căn (mở, đếm ô) | đã đi | 13 ô nhập; nút đáy={'text': 'Lưu căn', 'disabled': True} |
| thao tác Chromium | mở trang chia sẻ /s/ trong Chromium | đã đi | «TrueNest Thuê nhà Đà Nẵng tin cậy Tiếng Việt English 한국어 中文 Русский Căn cho Lan 2 căn chọn riêng ch…» |
| lệnh bot | /start | đã đi | 1 tin: Chào anh! Hôm nay • 2 căn thiếu thông tin Gửi chữ + ảnh để … |
| lệnh bot | /menu | đã đi | 1 tin: Hôm nay • 2 căn thiếu thông tin |
| lệnh bot | /help | đã đi | 1 tin: 📖 <b>HƯỚNG DẪN</b> 1. Gửi chữ + ảnh để thêm căn mới 2. Xem,… |
| lệnh bot | /contacts | đã đi | 1 tin: 📇 <b>THÔNG TIN CỦA ANH</b> 👤 Tên: — 📱 SĐT: 0905123456 💬 Zal… |
| lệnh bot | /phone | đã đi | 1 tin: SĐT hiện tại của anh là 0905123456. Anh muốn đổi thành số n… |
| lệnh bot | /edit | đã đi | 1 tin: Anh muốn sửa tin nào? |
| lệnh bot | /clients | đã đi | 1 tin: <b>Khách hàng (3):</b> 1. 👤 Lan 🟡 📱 0901111111 💰 2PN Hải Ch… |
| lệnh bot | /viewings | đã đi | 1 tin: <b>Lịch xem (2):</b> 1. Thứ 7, 21/11 lúc 10:00 — Lan — Chờ … |
| lệnh bot | /templates | đã đi | 1 tin: 💬 <b>Mẫu tin nhắn:</b> Chọn mẫu để điền thông tin và copy n… |
| lệnh bot | /commission | đã đi | 1 tin: <b>THÁNG 10/2026 — Hoa hồng (1):</b> Tổng hoa hồng: 6.000.0… |
| lệnh bot | /premium | đã đi | 1 tin: 💎 <b>NÂNG CẤP PREMIUM</b> <b>Free — Miễn phí</b> • Không gi… |
| lệnh bot | /approve | đã đi | 1 tin: Lệnh này chỉ dành cho admin ạ 😊 |
| lệnh bot | /testtier | đã đi | 1 tin: Lệnh này chỉ dành cho admin ạ 😊 |
| lệnh bot | /pilotmode | đã đi | 1 tin: Lệnh này chỉ dành cho admin ạ 😊 |
| lệnh bot | /matchstats | đã đi | 1 tin: 📊 <b>Thống kê match của anh</b> 📢 Broadcast đã gửi: 0 ⏳ Đan… |
| lệnh bot | /metrics | đã đi | 1 tin: Chưa cấu hình admin (ADMIN_TELEGRAM_ID). |
| lệnh bot | /deallog | đã đi | 1 tin: Lệnh này chỉ dành cho admin ạ 😊 |
| lệnh bot | /baocao | đã đi | 1 tin: Lệnh này chỉ dành cho admin ạ 😊 |
| lệnh bot | /shares | đã đi | 1 tin: Các link đã chia sẻ: |
| lệnh bot | /skip | đã đi (không phản hồi) | 0 tin: |
| lệnh bot | /huy | đã đi | 1 tin: Hiện không có bước nào đang chờ để hủy ạ. |
| lệnh bot | /thongbao | đã đi | 1 tin: 🔔 <b>Thông báo của anh:</b> • Lead phù hợp: ✅ Bật • Chất lư… |
| lệnh bot | /moi | đã đi | 1 tin: 🎁 <b>Mời bạn dùng TrueNest</b> Mỗi người bạn mời nhập <b>5 … |
| web API | xin nâng gói (premium/request) | lỗi | 409 {"error": "already_premium", "error_vi": "Anh đang dùng Premium rồi."} |
| web API | bắt đầu thử cá nhân (premium/trial) | lỗi | 409 {"error": "already_premium", "error_vi": "Anh đang dùng Premium rồi."} |

Tiền tố nút CHƯA bấm được (124): amt:, batch:done, batch:more, buf:done, buf:more, cfm:add_hl:, cfm:area:, cfm:edit:, cfm:hl_done:, cfm:save:, client:broadcast:, client:manual:, client:send:, client:setgender:, client:seturg:, clientadd:skipphone, clientadd:urg:, clients:bedpick:, clients:extrareq:skip:, clients:fix:, clients:fixchoice:, clients:fixpage:, clients:fixval:, clients:frompost, clients:reqarea:, clients:reqbed:, del:, delok:, descok:, dlr:, dol:, dov:, drafts:resume, dup:, ed:, editval:, enrich:back, enrich:done, enrich:later, enrich:more, enrich:next, enrich:page:, enrich:skip, enrich:start, enrich:t:, eve:, guided:amen:, guided:badd, guided:bback, guided:bset:, guided:nophoto, guided:sback, guided:skip, guided:sset:, guided:sset:custom, guided:wback, guided:wset:, imgdup:, mc:, menu:deals, menu:match, menu:premium, menu:profile, menu:templates, menu:viewings, menu:write, ml:, mreq:close:, mresp:accept:, mresp:back:, mresp:cancel, mresp:connect:, mresp:decline:, mresp:msg:, mresp:view:, onboard2:pronoun:, onboard2:skip_phone, onboard:dname:, onboard:pronoun:, onboard:skip_phone, paste:, pay:confirm:, pay:receipt_no, pay:receipt_yes, pay:reject:, pick:, postdesc:, postdescok:, postregen:, postregenok:, postset:lvl:, postset:open, postset:sw:, premium:paid, premium:paid:, premium:plans, premium:trial, premium:want:, qdetail:, qrented:, referral:, refresh:, rented:, rf:, rpt:dismiss:, rpt:page:, rpt:pen:, rpt:unpen:, st:, stale:, stray:new, stray:new:, stray:yes, stray:yes:, tn:, write:, write:new, writeaddlang:, writecopy:, writeedit:, writegenlang:, writelang:, writelpage:, writeview:

### Gói Đang dùng thử (thiết lập: start_personal_trial -> {'kind': 'started', 'trial_ends_at': 1794182400.0}; gói thật lúc chạy web=premium, sau khi duyệt nút bot=premium)
| loại | đã đi | chặn theo gói | lỗi | chưa đi | tổng dòng |
|---|---|---|---|---|---|
| lệnh bot | 23 | 0 | 0 | 0 | 23 |
| nút bot | 171 | 0 | 0 | 0 | 171 |
| web API | 32 | 0 | 2 | 1 | 35 |
| trang khách /s/ | 3 | 0 | 1 | 0 | 4 |
| trang mini app | 34 | 0 | 20 | 1 | 55 |
| thao tác Chromium | 3 | 0 | 3 | 0 | 6 |
- Lệnh bot đăng ký: 23; tiền tố nút (callback) trong on_callback: 179, đã bấm ít nhất một nút thuộc 55; tuyến mini app khai báo: 55 (đi 34).

| loại | mục | kết quả | chi tiết / lỗi |
|---|---|---|---|
| bot | Thêm căn (dán chữ+ảnh, trả lời câu hỏi) | đã đi | căn tg:e3e4935de187 status=submitted |
| web API | GET hôm nay | đã đi | 200 {"registered": true, "date": "2026-10-26", "viewings": [], "followups": [], "open_clients": [{"id": "cli:3083b85a8908", "name": "Lan", "summary":  |
| web API | GET danh sách căn | đã đi | 200 {"items": [{"id": "tg:e3e4935de187", "title": "2PN · Hải Châu", "price": "22tr", "price_vnd": 22000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", |
| web API | GET chi tiết căn | đã đi | 200 {"id": "tg:e3e4935de187", "title": "2PN · Hải Châu", "price": "22tr", "price_vnd": 22000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", "area_m2": |
| web API | GET mã trường (listing-codes) | đã đi | 200 {"fields": {"amenities": {"pool": {"vi": "Hồ bơi", "en": "Pool", "ko": "수영장", "zh": "游泳池", "ru": "бассейн"}, "gym": {"vi": "Gym", "en": "Gym", "ko |
| web API | GET tuỳ chọn khu vực | đã đi | 200 {"districts": ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"], "wards": [{"name": "Hải Châu", "districts" |
| web API | THÊM ẢNH qua web (POST /api/photos, PNG 1x1) | đã đi | 201 {"url": "/media/38e72e2a62694c3b8dd90cb2c024bc51.png", "thumbnail_url": "/media/38e72e2a62694c3b8dd90cb2c024bc51.png.thumb.jpg", "dhash": "0000000 |
| web API | THÊM căn (POST /api/listings) | lỗi | 409 {"error": "duplicate_listing", "error_vi": "Căn này có vẻ giống một căn đã đăng. Anh xem căn cũ, hoặc bấm Vẫn tạo mới nếu đây là căn khác.", "cand |
| web API | SỬA/trạng thái/xoá căn | chưa đi | không tạo được căn mới ở bước trên |
| web API | THÊM khách | đã đi | 201 {"id": "cli:6423ca2993f9", "client": {"id": "cli:6423ca2993f9", "name": "Minh", "phone": "0902222222", "phone_text": "0902222222", "status": "new" |
| web API | GET danh sách khách | đã đi | 200 {"clients": [{"id": "cli:3083b85a8908", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "ur |
| web API | GET chi tiết khách | đã đi | 200 {"id": "cli:3083b85a8908", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "urgency": "norm |
| web API | SỬA khách | đã đi | 200 {"updated": ["budget_max"], "ask_commission": false, "client": {"id": "cli:3083b85a8908", "name": "Lan", "phone": "0901111111", "phone_text": "090 |
| web API | ghi chú khách | đã đi | 200 {"ok": true} |
| web API | GET căn hợp với khách | đã đi | 200 {"client": {"id": "cli:3083b85a8908", "name": "Lan", "budget_min": null, "budget_max": 14000000.0, "bedrooms": 2.0, "accepted_bedrooms": [2], "dis |
| web API | ĐẶT lịch xem | đã đi | 201 {"id": "vw:ce6d14aa619b", "scheduled_at": 1795143600.0, "warnings": []} |
| web API | GET lịch xem | đã đi | 200 {"viewings": [{"id": "vw:ce6d14aa619b", "client_id": "cli:3083b85a8908", "client_name": "Lan", "listing_ids": ["tg:e3e4935de187"], "scheduled_at": |
| web API | GHI hoa hồng (deal) | đã đi | 201 {"id": "deal:133f3c2ea41e", "commission_vnd": 5000000.0, "fee": null, "listing_rented": true, "client_status": "rented"} |
| web API | GET deal | đã đi | 200 {"month_total": 5000000, "fee_paid_vnd": 0, "fee_owed_vnd": 0, "month": "2026-10", "closed": [], "negotiating": [{"id": "deal:133f3c2ea41e", "clie |
| web API | SỬA deal | đã đi | 200 {"id": "deal:133f3c2ea41e", "commission_vnd": 6000000.0, "platform_fee_vnd": 0, "closed_at": 1792972800.0, "notes": "", "fee_paid": false, "change |
| web API | xem trước gửi khách | đã đi | 200 {"text": "Chào Lan! Em có 2 căn hợp với nhu cầu của anh/chị đây ạ:\n\n1. 🏠 2PN SEED0, Sơn Trà, 9tr/tháng\n 📐 60m², nội thất đầy đủ\n2. 🏠 2PN SEED1 |
| web API | GỬI khách → tạo trang chia sẻ | đã đi | 200 {"token": "dnLe203_yw-R", "url": "https://share.example.test/s/dnLe203_yw-R", "listing_count": 2, "message": "Chào Lan! Em có 2 căn hợp với nhu cầ |
| web API | GET trang đã chia sẻ | đã đi | 200 {"shares": [{"token": "dnLe203_yw-R", "title": "Căn cho Lan", "client_id": "cli:3083b85a8908", "listing_count": 2, "view_count": 0, "booking_count |
| trang khách /s/ | mở trang chia sẻ công khai | đã đi | 200 46176 byte; có giá=True |
| trang khách /s/ | đổi 4 ngôn ngữ | đã đi | en:200 ko:200 zh:200 ru:200 |
| trang khách /s/ | khách đặt lịch xem trên trang | đã đi | 200 {"ok": true, "booking_id": "sb:d6e4b598e1b7", "viewing_id": "vw:64e343aa1ac3", "message": "Yêu cầu đã được gửi."} |
| trang khách /s/ | khách báo tin sai | lỗi | 400 {"error": "invalid_reason", "error_vi": "Lý do không hợp lệ.", "message": "Lý do không hợp lệ."} |
| web API | GET đặt lịch từ trang chia sẻ | đã đi | 200 {"items": [{"id": "sb:d6e4b598e1b7", "token": "dnLe203_yw-R", "link": "https://share.example.test/s/dnLe203_yw-R", "listing_id": "tg:f6f0ea82064c" |
| web API | GET hồ sơ | đã đi | 200 {"name": "Sim 551003", "phone": "0905123456", "zalo": "", "facebook": "", "pronoun": "anh", "address": "anh", "tier": "premium", "tier_expires_at" |
| web API | SỬA hồ sơ | đã đi | 200 {"ok": true} |
| web API | GET gói (premium/status) | đã đi | 200 {"tier": "premium", "tier_expires_at": null, "trial_available": false, "pending": null, "trials": {"xbroker_match": {"remaining": -1, "limit": 3}} |
| web API | GET giới thiệu | đã đi | 200 {"link": "", "invited": 0, "qualified": 0, "needed": 3, "reward_months_active": 0, "max_stack": 3} |
| web API | GET tuỳ chọn thông báo | đã đi | 200 {"prefs": [{"key": "notify_match", "label": "🎯 Lead phù hợp", "enabled": true}, {"key": "notify_quality", "label": "📉 Chất lượng tin", "enabled":  |
| web API | GET mẫu tin nhắn | đã đi | 200 {"items": [{"key": "chao", "id": null, "builtin": true, "name": "👋 Chào khách mới", "title": "Chào khách mới", "content": "Chào {client_name}! Em  |
| web API | THÊM mẫu tin | đã đi | 201 {"item": {"key": "tpl:067eb9454d10", "id": "tpl:067eb9454d10", "builtin": false, "name": "Mẫu thử", "title": "Mẫu thử", "content": "Chào {client_n |
| web API | GET cài đặt bài đăng | đã đi | 200 {"settings": {"location_level": "full", "show_deposit": true, "show_costs": true, "show_terms": true, "show_phone": true}} |
| web API | GET tin lưu (posts) | đã đi | 200 {"items": [{"listing_id": "tg:eb8a75952f33", "title": "2PN · SEED1", "price": "12tr", "price_vnd": 12000000.0, "district": "Hải Châu", "cover": nu |
| web API | GET liên kết môi giới (xbroker) | đã đi | 200 {"requests": [], "trial": {"allowed": true, "remaining": -1, "required_tier": "premium", "upgrade_text": "Nâng gói Premium"}} |
| trang mini app | /admin | lỗi | →/v2/admin «Quản trị Quản trị Phiên đã hết hạn Phiên đã hết hạn, bạn đóng ứng dụng rồi mở lại từ bot @truenest_bot.» 401 /api/admin/settings |
| trang mini app | /admin/log | lỗi | →/v2/admin/log «Nhật ký thay đổi Nhật ký thay đổi Phiên đã hết hạn Phiên đã hết hạn, anh đóng ứng dụng rồi mở lại từ bot @tru…» 401 /api/admin/setting |
| trang mini app | /admin/:group | lỗi | →/v2/admin/:group «Cấu hình Cấu hình Phiên đã hết hạn Phiên đã hết hạn, anh đóng ứng dụng rồi mở lại từ bot @truenest_bot.» 401 /api/admin/settings |
| trang mini app | /booked/:id | lỗi | →/v2/booked/tg:e3e4935de187 «Could not load. Try again» console: Failed to load resource: the server responded with a status of 503 (Service Unavailab |
| trang mini app | /canxem | đã đi | →/v2/canxem «Cần xem Không có gì cần xem Bot không đang giữ bài, ảnh hay câu hỏi nào của anh.» |
| trang mini app | /canxem/:kind/:id | lỗi | →/v2/canxem/:kind/tg:e3e4935de187 «Chi tiết Không tìm thấy mục này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăng nhập. Về trang …» 404 |
| trang mini app | /contacts/:id | lỗi | →/v2/contacts/tg:e3e4935de187 «◎ Could not load the list Check your connection and try again. Your contact is unaffected. Try again» console: Failed t |
| trang mini app | /debrief/:id | lỗi | →/v2/debrief/tg:e3e4935de187 «Couldn't load this viewing Check your connection and try again. Feedback you've already sent is safe. Reply n…» console: |
| trang mini app | /listings/new | đã đi | →/v2/listings/new «Thêm căn Thêm căn Ảnh (bắt buộc) Ảnh căn 0/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Cần có ít nhất 1 ảnh để lưu tin.…» |
| trang mini app | /listings/:id/edit | lỗi | →/v2/listings/tg:e3e4935de187/edit «Sửa căn Sửa căn 2PN · Hải Châu Ảnh (bắt buộc) Ảnh căn 1/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Ảnh Telegram chưa c…» 40 |
| trang mini app | /clients/new | đã đi | →/v2/clients/new «Thêm khách Thêm khách Dán tin khách Đọc tin Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính…» |
| trang mini app | /clients/:id/edit | đã đi | →/v2/clients/cli:3083b85a8908/edit «Sửa khách Sửa khách Lan Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính không bắt buộc Nam …» |
| trang mini app | /viewings/new | đã đi | →/v2/viewings/new «Đặt lịch xem Đặt lịch xem Khách Chọn khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm khách mới Ho…» |
| trang mini app | /deals/new | đã đi | →/v2/deals/new «Ghi nhận hoa hồng Ghi nhận hoa hồng Khách Chọn khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm kh…» |
| trang mini app | /profile/edit | đã đi | →/v2/profile/edit «Sửa hồ sơ Sửa hồ sơ Tên, số điện thoại và Zalo hiện trên trang chia sẻ cho khách. Tên và cách xưng hô Tên hiể…» |
| trang mini app | / | đã đi | →/v2/ «TrueNest TrueNest Hôm nay · T2, 26/10 2 căn thiếu thông tin Khách cần căn · 1 M Minh 0 ngày 2PN Sơn Trà <12tr…» |
| trang mini app | /welcome | đã đi | →/v2/welcome «Chào mừng Chào mừng Không tìm thấy mục này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăng nhập…» |
| trang mini app | /dashboard | đã đi | →/v2/dashboard «Dashboard Dashboard Hôm nay Hôm nay chưa có buổi xem nào. Lịch xem 2 sắp tới Tin cũ 0 cần làm mới Theo dõi 0 …» |
| trang mini app | /kept/:id | lỗi | →/v2/kept/tg:e3e4935de187 «◎ Could not load. Try again» console: Failed to load resource: the server responded with a status of 503 (Service Unavailab |
| trang mini app | /kho/:id | lỗi | →/v2/kho/tg:e3e4935de187 «Couldn’t load the stock The connection is unstable. Your request is safe. Try again» console: Failed to load resource: the s |
| trang mini app | /listings | lỗi | TimeoutError('Page.goto: Timeout 4000ms exceeded.\nCall log:\n - navigating to "http://127.0.0.1:56607/v2/listings?demo=1&broker_id=551003", waiting u |
| trang mini app | /listings/:id/clients | đã đi | →/v2/listings/tg:e3e4935de187/clients «Khách hợp với căn Chưa có khách phù hợp Căn có giá, diện tích và số phòng ngủ đầy đủ sẽ khớp với nhiều khách …» |
| trang mini app | /listings/:id | lỗi | →/v2/listings/tg:e3e4935de187 «TrueNest Điểm AI 46 22tr /tháng Đã thuê Hải Châu 2 Phòng ngủ 2 Phòng tắm Chưa rõ Diện tích Đầy đủ Nội thất Ch…» 404 /ap |
| trang mini app | /clients | đã đi | →/v2/clients «Khách Khách Quản lý khách Lịch xem Deal và hoa hồng Khách 2 đang theo dõi Khách gấp 0 không có khách gấp Có l…» |
| trang mini app | /clients/:id | đã đi | →/v2/clients/cli:3083b85a8908 «TrueNest Khách L Lan Đã thuê 0901111111 Gọi Ngân sách / tháng ≤ 14 tr Phòng ngủ 2PN Khu vực Hải Châu Ngôn ngữ…» |
| trang mini app | /viewings | đã đi | →/v2/viewings «Lịch xem Lịch xem Chờ xác nhận 1 khách đặt, chờ anh Hôm nay 0 chưa có lịch 7 ngày tới 0 buổi sắp tới 2 lịch s…» |
| trang mini app | /deals | đã đi | →/v2/deals «Hoa hồng Hoa hồng Ghi nhận hoa hồng Tổng hoa hồng mọi deal · tháng 10/2026 6tr Phí sàn đã trả 0tr 0 deal · ho…» |
| trang mini app | /deals/:id | đã đi | →/v2/deals/deal:133f3c2ea41e «Sửa hoa hồng Sửa hoa hồng L Lan 2PN · Hải Châu · 26/10 Thông tin deal Hoa hồng nhận được (đồng) Ngày chốt Ghi…» |
| trang mini app | /shares | đã đi | →/v2/shares «Trang đã chia sẻ Trang đã chia sẻ Trang 1 đang mở Lượt xem 5 tất cả trang Đặt lịch 1 từ khách xem trang 1 tra…» |
| trang mini app | /xbroker | đã đi | →/v2/xbroker «Liên kết broker Liên kết broker Chưa có yêu cầu nào Bot sẽ nhắn khi có yêu cầu khớp với căn đang có, nếu bật …» |
| trang mini app | /profile | đã đi | →/v2/profile «Hồ sơ Hồ sơ S Sim 551003 Gói Premium 0905123456 Điểm uy tín 82 /100 Tin đầy đủ (60%) 70% Độ mới của tin (40%)…» |
| trang mini app | /me | lỗi | →/v2/me «Couldn’t load your rental page. Couldn’t load your rental page. Try again» console: Failed to load resource: the server responded with a stat |
| trang mini app | /me/privacy | lỗi | →/v2/me/privacy «Couldn’t load your rental page.» console: Failed to load resource: the server responded with a status of 503 (Service Unavailable); 5 |
| trang mini app | /history/:id | lỗi | →/v2/history/tg:e3e4935de187 «» console: Failed to load resource: the server responded with a status of 503 (Service Unavailable); 503 /api/renter/his |
| trang mini app | /send/clients | đã đi | →/v2/send/clients «Chọn khách Chọn khách Chưa chọn căn nào Chọn căn trước khi gửi cho khách. Mở danh sách căn» |
| trang mini app | /send/review | đã đi | →/v2/send/review «Xem lại Xem lại Chưa chọn căn nào Chọn căn trước khi gửi cho khách. Mở danh sách căn» |
| trang mini app | /clients/:id/matches | đã đi | →/v2/clients/cli:3083b85a8908/matches «Căn hợp với khách Căn hợp với khách L Lan 2PN Chưa có căn khớp Thử nới tiêu chí hoặc xem kho căn còn trống. N…» |
| trang mini app | /listings/:id/post | đã đi | →/v2/listings/tg:e3e4935de187/post «Bài đăng Bài đăng 2PN · Hải Châu 22tr/tháng · Hải Châu Tiếng Việt English chưa có 한국어 chưa có 中文 chưa có Русс…» |
| trang mini app | /settings | đã đi (có chặn gói) | →/v2/settings «Cài đặt Cài đặt Cài đặt Cài đặt thông báo Bài đăng hiện gì Nâng cấp gói» |
| trang mini app | /settings/post | đã đi | →/v2/settings/post «Bài đăng hiện gì Bài đăng hiện gì Địa chỉ Chỉ quận Quận + phường Thêm tên đường Đầy đủ Hiển thị Cọc và thuê t…» |
| trang mini app | /profile/notifications | đã đi | →/v2/profile/notifications «Thông báo Thông báo 7/7 đang bật Đang bật 7 Đã tắt 0 Loại thông báo Khách khớp căn đang có Khi có khách của b…» |
| trang mini app | /profile/upgrade | đã đi (có chặn gói) | →/v2/profile/upgrade «Nâng cấp gói Nâng cấp gói Gói hiện tại Premium Các gói Miễn phí Miễn phí Không giới hạn số tin Quản lý tin/kh…» |
| trang mini app | /xbroker/:id | chưa đi | thiếu dữ liệu mẫu để điền tham số (không có yêu cầu liên môi giới / deal / mẫu tuỳ chỉnh) |
| trang mini app | /offers/:id | lỗi | →/v2/offers/tg:e3e4935de187 «The network is unavailable. Please try again. Reopen this page from the renter bot. Try again» console: Failed to load re |
| trang mini app | /offers/:id/home/:key | lỗi | →/v2/offers/tg:e3e4935de187/home/tg:e3e4935de187 «The network is unavailable. Please try again. Reopen this page from the renter bot. Try again» conso |
| trang mini app | /request/:id | lỗi | →/v2/request/tg:e3e4935de187 «The network is unavailable. Please try again. Try again» console: Failed to load resource: the server responded with a s |
| trang mini app | /schedule/:id | lỗi | →/v2/schedule/tg:e3e4935de187 «Could not load. Try again» console: Failed to load resource: the server responded with a status of 503 (Service Unavail |
| trang mini app | /pick/:id | lỗi | →/v2/pick/tg:e3e4935de187 «Không tìm thấy. Từ chối» 404 /api/renter-viewing/tg:e3e4935de187 |
| trang mini app | /help | đã đi | →/v2/help «Hướng dẫn Hướng dẫn Bốn việc thường làm 1 Thêm căn Gửi tin đăng và ảnh cho bot; bot tách thông tin và báo phầ…» |
| trang mini app | /tools | đã đi | →/v2/tools «Công cụ Công cụ Mẫu tin nhắn 8 mẫu có sẵn · 1 mẫu riêng Bài đăng sẵn Bài đăng của các căn đang cho thuê, sao …» |
| trang mini app | /tools/marketing | đã đi | →/v2/tools/marketing «Bài đăng sẵn Bài đăng sẵn 2 căn · 0 đã có bài tiếng Việt 12tr /tháng 2PN · SEED1 Hải Châu Chưa có bài Tạo bài…» |
| trang mini app | /tools/templates | đã đi | →/v2/tools/templates «Mẫu tin nhắn Mẫu tin nhắn Chưa chọn khách Chỗ cần điền sẽ để [ ]. Bấm để chọn khách hoặc căn. Mẫu có sẵn 8 Ch…» |
| trang mini app | /tools/templates/new | đã đi | →/v2/tools/templates/new «Thêm mẫu Thêm mẫu Tên mẫu bắt buộc 0/60 Nội dung bắt buộc 0/2.000 Chèn chỗ cần điền Tên khách Tên bạn Số phòn…» |
| trang mini app | /tools/templates/:id/edit | đã đi | →/v2/tools/templates/tpl:067eb9454d10/edit «Sửa mẫu Sửa mẫu Mẫu thử Tên mẫu bắt buộc 7/60 Nội dung bắt buộc 55/2.000 Chèn chỗ cần điền Tên khách Tên b |
| trang mini app | /tools/templates/:key | đã đi | →/v2/tools/templates/greet «TrueNest Chi tiết mẫu Không tìm thấy mẫu này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăng nh…» |
| thao tác Chromium | danh sách căn → mở chi tiết | lỗi | TimeoutError('Page.goto: Timeout 4000ms exceeded.\nCall log:\n - navigating to "http://127.0.0.1:56607/v2/listings?demo=1&broker_id=551003", waiting u |
| thao tác Chromium | chọn nhiều căn → chọn khách → xem lại → gửi | lỗi | TimeoutError('Page.goto: Timeout 4000ms exceeded.\nCall log:\n - navigating to "http://127.0.0.1:56607/v2/listings?demo=1&broker_id=551003", waiting u |
| thao tác Chromium | form THÊM khách → lưu | đã đi | 5 ô nhập; khách đã vào DB; sau lưu → /v2/clients/new |
| thao tác Chromium | form SỬA căn → lưu | lỗi | 18 ô; giá mới đã vào DB; sau lưu → /v2/listings/tg:f6f0ea82064c/edit / API: 404 /api/tgphoto/eyJlIjoibGVnYWN5XzAiLCJsIjoidGc6ZjZmMGVhODIwNjRjIiwidSI6N |
| thao tác Chromium | form THÊM căn (mở, đếm ô) | đã đi | 13 ô nhập; nút đáy={'text': 'Lưu căn', 'disabled': True} |
| thao tác Chromium | mở trang chia sẻ /s/ trong Chromium | đã đi | «TrueNest Thuê nhà Đà Nẵng tin cậy Tiếng Việt English 한국어 中文 Русский Căn cho Lan 2 căn chọn riêng ch…» |
| lệnh bot | /start | đã đi | 1 tin: Chào anh! Hôm nay • 2 căn thiếu thông tin Gửi chữ + ảnh để … |
| lệnh bot | /menu | đã đi | 1 tin: Hôm nay • 2 căn thiếu thông tin |
| lệnh bot | /help | đã đi | 1 tin: 📖 <b>HƯỚNG DẪN</b> 1. Gửi chữ + ảnh để thêm căn mới 2. Xem,… |
| lệnh bot | /contacts | đã đi | 1 tin: 📇 <b>THÔNG TIN CỦA ANH</b> 👤 Tên: — 📱 SĐT: 0905123456 💬 Zal… |
| lệnh bot | /phone | đã đi | 1 tin: SĐT hiện tại của anh là 0905123456. Anh muốn đổi thành số n… |
| lệnh bot | /edit | đã đi | 1 tin: Anh muốn sửa tin nào? |
| lệnh bot | /clients | đã đi | 1 tin: <b>Khách hàng (3):</b> 1. 👤 Lan 🟡 📱 0901111111 💰 2PN Hải Ch… |
| lệnh bot | /viewings | đã đi | 1 tin: <b>Lịch xem (2):</b> 1. Thứ 7, 21/11 lúc 10:00 — Lan — Chờ … |
| lệnh bot | /templates | đã đi | 1 tin: 💬 <b>Mẫu tin nhắn:</b> Chọn mẫu để điền thông tin và copy n… |
| lệnh bot | /commission | đã đi | 1 tin: <b>THÁNG 10/2026 — Hoa hồng (1):</b> Tổng hoa hồng: 6.000.0… |
| lệnh bot | /premium | đã đi | 1 tin: 💎 <b>NÂNG CẤP PREMIUM</b> <b>Free — Miễn phí</b> • Không gi… |
| lệnh bot | /approve | đã đi | 1 tin: Lệnh này chỉ dành cho admin ạ 😊 |
| lệnh bot | /testtier | đã đi | 1 tin: Lệnh này chỉ dành cho admin ạ 😊 |
| lệnh bot | /pilotmode | đã đi | 1 tin: Lệnh này chỉ dành cho admin ạ 😊 |
| lệnh bot | /matchstats | đã đi | 1 tin: 📊 <b>Thống kê match của anh</b> 📢 Broadcast đã gửi: 0 ⏳ Đan… |
| lệnh bot | /metrics | đã đi | 1 tin: Chưa cấu hình admin (ADMIN_TELEGRAM_ID). |
| lệnh bot | /deallog | đã đi | 1 tin: Lệnh này chỉ dành cho admin ạ 😊 |
| lệnh bot | /baocao | đã đi | 1 tin: Lệnh này chỉ dành cho admin ạ 😊 |
| lệnh bot | /shares | đã đi | 1 tin: Các link đã chia sẻ: |
| lệnh bot | /skip | đã đi (không phản hồi) | 0 tin: |
| lệnh bot | /huy | đã đi | 1 tin: Hiện không có bước nào đang chờ để hủy ạ. |
| lệnh bot | /thongbao | đã đi | 1 tin: 🔔 <b>Thông báo của anh:</b> • Lead phù hợp: ✅ Bật • Chất lư… |
| lệnh bot | /moi | đã đi | 1 tin: 🎁 <b>Mời bạn dùng TrueNest</b> Mỗi người bạn mời nhập <b>5 … |
| web API | xin nâng gói (premium/request) | đã đi | 200 {"id": "pr:707d69eb4270", "tier": "premium"} |
| web API | bắt đầu thử cá nhân (premium/trial) | lỗi | 409 {"error": "trial_used", "error_vi": "Anh đã dùng lượt thử cá nhân rồi."} |

Tiền tố nút CHƯA bấm được (124): amt:, batch:done, batch:more, buf:done, buf:more, cfm:add_hl:, cfm:area:, cfm:edit:, cfm:hl_done:, cfm:save:, client:broadcast:, client:manual:, client:send:, client:setgender:, client:seturg:, clientadd:skipphone, clientadd:urg:, clients:bedpick:, clients:extrareq:skip:, clients:fix:, clients:fixchoice:, clients:fixpage:, clients:fixval:, clients:frompost, clients:reqarea:, clients:reqbed:, del:, delok:, descok:, dlr:, dol:, dov:, drafts:resume, dup:, ed:, editval:, enrich:back, enrich:done, enrich:later, enrich:more, enrich:next, enrich:page:, enrich:skip, enrich:start, enrich:t:, eve:, guided:amen:, guided:badd, guided:bback, guided:bset:, guided:nophoto, guided:sback, guided:skip, guided:sset:, guided:sset:custom, guided:wback, guided:wset:, imgdup:, mc:, menu:deals, menu:match, menu:premium, menu:profile, menu:templates, menu:viewings, menu:write, ml:, mreq:close:, mresp:accept:, mresp:back:, mresp:cancel, mresp:connect:, mresp:decline:, mresp:msg:, mresp:view:, onboard2:pronoun:, onboard2:skip_phone, onboard:dname:, onboard:pronoun:, onboard:skip_phone, paste:, pay:confirm:, pay:receipt_no, pay:receipt_yes, pay:reject:, pick:, postdesc:, postdescok:, postregen:, postregenok:, postset:lvl:, postset:open, postset:sw:, premium:paid, premium:paid:, premium:plans, premium:trial, premium:want:, qdetail:, qrented:, referral:, refresh:, rented:, rf:, rpt:dismiss:, rpt:page:, rpt:pen:, rpt:unpen:, st:, stale:, stray:new, stray:new:, stray:yes, stray:yes:, tn:, write:, write:new, writeaddlang:, writecopy:, writeedit:, writegenlang:, writelang:, writelpage:, writeview:
