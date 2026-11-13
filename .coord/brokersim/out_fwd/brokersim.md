# Bài giả lập môi giới toàn luồng — cây `D:\TrueNest\TrueNestNAME`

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
| #1 | dán tay chữ+ảnh | 1 | draft | 6000000 | 0 | Ngũ Hành Sơn | – | 6 | có | 1 | không có đáp án | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #1 | forward chữ rồi ảnh | 1 | draft | 6000000 | 0 | Ngũ Hành Sơn | – | 6 | có | 1 | không có đáp án | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #1 | forward album+chú thích | 1 | draft | 6000000 | 0 | Ngũ Hành Sơn | – | 6 | có | 1 | không có đáp án | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #1 | ảnh trước chữ sau | 1 | draft | 6000000 | 0 | Ngũ Hành Sơn | – | 6 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #2 | dán tay chữ+ảnh | 1 | draft | – | – | Sơn Trà | – | 7 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #2 | forward chữ rồi ảnh | 1 | draft | – | – | Sơn Trà | – | 7 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #2 | forward album+chú thích | 1 | draft | – | – | Sơn Trà | – | 7 | có | 1 | nt:đúng | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #2 | ảnh trước chữ sau | 1 | draft | – | – | Sơn Trà | – | 7 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #3 | dán tay chữ+ảnh | 1 | draft | 7000000 | 0 | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #3 | forward chữ rồi ảnh | 1 | draft | 7000000 | 0 | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #3 | forward album+chú thích | 1 | draft | 7000000 | 0 | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #3 | ảnh trước chữ sau | 1 | draft | 7000000 | 0 | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #4 | dán tay chữ+ảnh | 1 | draft | 9500000 | – | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #4 | forward chữ rồi ảnh | 1 | draft | 9500000 | – | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #4 | forward album+chú thích | 1 | draft | 9500000 | – | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #4 | ảnh trước chữ sau | 1 | draft | 9500000 | – | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #5 | dán tay chữ+ảnh | 1 | draft | 5000000 | 1 | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #5 | forward chữ rồi ảnh | 1 | draft | 5000000 | 1 | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #5 | forward album+chú thích | 1 | draft | 5000000 | 1 | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Để em xem nào... 🔍 |
| #5 | ảnh trước chữ sau | 1 | draft | 5000000 | 1 | Ngũ Hành Sơn | – | 5 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #6 | dán tay chữ+ảnh | 1 | draft | 9300000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #6 | forward chữ rồi ảnh | 1 | draft | 9300000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #6 | forward album+chú thích | 1 | draft | 9300000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #6 | ảnh trước chữ sau | 1 | draft | 9300000 | 0 | Ngũ Hành Sơn | – | 4 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #7 | dán tay chữ+ảnh | 1 | draft | 10500000 | – | – | – | 4 | có | 1 | cọc:đúng, thuê:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #7 | forward chữ rồi ảnh | 1 | draft | 10500000 | – | – | – | 4 | có | 1 | cọc:đúng, thuê:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #7 | forward album+chú thích | 1 | draft | 10500000 | – | – | – | 4 | có | 1 | cọc:đúng, thuê:đúng | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #7 | ảnh trước chữ sau | 1 | draft | 10500000 | – | – | – | 4 | có | 1 | cọc:đúng, thuê:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #8 | dán tay chữ+ảnh | 1 | draft | 11778000 | 1 | Hải Châu | – | 6 | có | 1 | không có đáp án | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #8 | forward chữ rồi ảnh | 1 | draft | 11778000 | 1 | Hải Châu | – | 6 | có | 1 | không có đáp án | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #8 | forward album+chú thích | 1 | draft | 11778000 | 1 | Hải Châu | – | 6 | có | 1 | không có đáp án | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #8 | ảnh trước chữ sau | 1 | draft | 11778000 | 1 | Hải Châu | – | 6 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #9 | dán tay chữ+ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy không giống tin cho thuê, không giống tin cho thuê nhà |
| #9 | forward chữ rồi ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy không giống tin cho thuê, không giống tin cho thuê nhà |
| #9 | forward album+chú thích | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy không giống tin cho thuê, không giống tin cho thuê nhà |
| #9 | ảnh trước chữ sau | 1 | draft | 24500000 | – | Cẩm Lệ | – | 7 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #10 | dán tay chữ+ảnh | 1 | draft | 21000000 | 2 | Ngũ Hành Sơn | 60 | 6 | có | 1 | m2:đúng, nt:trống | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #10 | forward chữ rồi ảnh | 1 | draft | 21000000 | 2 | Ngũ Hành Sơn | 60 | 6 | có | 1 | m2:đúng, nt:trống | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #10 | forward album+chú thích | 1 | draft | 21000000 | 2 | Ngũ Hành Sơn | 60 | 6 | có | 1 | m2:đúng, nt:trống | Em đang làm đây, anh đợi xíu nhé 💪 |
| #10 | ảnh trước chữ sau | 1 | draft | 21000000 | 2 | Ngũ Hành Sơn | 60 | 6 | có | 1 | m2:đúng, nt:trống | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #11 | dán tay chữ+ảnh | 1 | draft | 98800000 | – | Sơn Trà | – | 6 | có | 1 | thuê:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #11 | forward chữ rồi ảnh | 1 | draft | 98800000 | – | Sơn Trà | – | 6 | có | 1 | thuê:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #11 | forward album+chú thích | 1 | draft | 98800000 | – | Sơn Trà | – | 6 | có | 1 | thuê:đúng | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #11 | ảnh trước chữ sau | 1 | draft | 98800000 | – | Sơn Trà | – | 6 | có | 1 | thuê:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #12 | dán tay chữ+ảnh | 1 | draft | 37000000 | 2 | – | 92 | 5 | có | 1 | m2:đúng, nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #12 | forward chữ rồi ảnh | 1 | draft | 37000000 | 2 | – | 92 | 5 | có | 1 | m2:đúng, nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #12 | forward album+chú thích | 1 | draft | 37000000 | 2 | – | 92 | 5 | có | 1 | m2:đúng, nt:đúng | Em đang làm đây, anh đợi xíu nhé 💪 |
| #12 | ảnh trước chữ sau | 1 | draft | 37000000 | 2 | – | 92 | 5 | có | 1 | m2:đúng, nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #13 | dán tay chữ+ảnh | 1 | draft | 22000000 | 2 | Hải Châu | – | 5 | có | 1 | không có đáp án | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #13 | forward chữ rồi ảnh | 1 | draft | 22000000 | 2 | Hải Châu | – | 5 | có | 1 | không có đáp án | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #13 | forward album+chú thích | 1 | draft | 22000000 | 2 | Hải Châu | – | 5 | có | 1 | không có đáp án | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #13 | ảnh trước chữ sau | 1 | draft | 22000000 | 2 | Hải Châu | – | 5 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #14 | dán tay chữ+ảnh | 1 | draft | – | 3 | – | – | 7 | có | 1 | không có đáp án | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #14 | forward chữ rồi ảnh | 1 | draft | – | 3 | – | – | 7 | có | 1 | không có đáp án | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #14 | forward album+chú thích | 1 | draft | – | 3 | – | – | 7 | có | 1 | không có đáp án | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #14 | ảnh trước chữ sau | 1 | draft | – | 3 | – | – | 7 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #15 | dán tay chữ+ảnh | 1 | draft | – | 1 | – | 80 | 8 | có | 1 | m2:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #15 | forward chữ rồi ảnh | 1 | draft | – | 1 | – | 80 | 8 | có | 1 | m2:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #15 | forward album+chú thích | 1 | draft | – | 1 | – | 80 | 8 | có | 1 | m2:đúng | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #15 | ảnh trước chữ sau | 1 | draft | – | 1 | – | 80 | 8 | có | 1 | m2:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #16 | dán tay chữ+ảnh | 1 | draft | – | 3 | – | – | 5 | có | 0 | nt:trống, thuê:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #16 | forward chữ rồi ảnh | 1 | draft | – | 3 | – | – | 5 | có | 0 | nt:trống, thuê:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #16 | forward album+chú thích | 1 | draft | – | 3 | – | – | 5 | có | 0 | nt:trống, thuê:đúng | Sắp xong rồi ạ! ✨ |
| #16 | ảnh trước chữ sau | 1 | draft | – | 3 | – | – | 5 | có | 0 | nt:trống, thuê:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #17 | dán tay chữ+ảnh | 1 | draft | 200000000 | 8 | – | 700 | 7 | có | 1 | m2:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #17 | forward chữ rồi ảnh | 1 | draft | 200000000 | 8 | – | 700 | 7 | có | 1 | m2:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #17 | forward album+chú thích | 1 | draft | 200000000 | 8 | – | 700 | 7 | có | 1 | m2:đúng | Phường/xã chưa hợp lệ. Anh kiểm tra và nhập lại giúp em nhé. Em vẫn lư |
| #17 | ảnh trước chữ sau | 1 | draft | 200000000 | 8 | – | 700 | 7 | có | 1 | m2:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #18 | dán tay chữ+ảnh | 1 | draft | 25000000 | 4 | – | 100 | 6 | có | 1 | m2:đúng, nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #18 | forward chữ rồi ảnh | 1 | draft | 25000000 | 4 | – | 100 | 6 | có | 1 | m2:đúng, nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #18 | forward album+chú thích | 1 | draft | 25000000 | 4 | – | 100 | 6 | có | 1 | m2:đúng, nt:đúng | Sắp xong rồi ạ! ✨ |
| #18 | ảnh trước chữ sau | 1 | draft | 25000000 | 4 | – | 100 | 6 | có | 1 | m2:đúng, nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #19 | dán tay chữ+ảnh | 1 | draft | 14000000 | – | Cẩm Lệ | 75 | 6 | có | 1 | m2:đúng, nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #19 | forward chữ rồi ảnh | 1 | draft | 14000000 | – | Cẩm Lệ | 75 | 6 | có | 1 | m2:đúng, nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #19 | forward album+chú thích | 1 | draft | 14000000 | – | Cẩm Lệ | 75 | 6 | có | 1 | m2:đúng, nt:đúng | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #19 | ảnh trước chữ sau | 1 | draft | 14000000 | – | Cẩm Lệ | 75 | 6 | có | 1 | m2:đúng, nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #20 | dán tay chữ+ảnh | 1 | draft | 11000000 | 2 | Thanh Khê | 110 | 4 | có | 1 | m2:đúng, nt:trống, cọc:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #20 | forward chữ rồi ảnh | 1 | draft | 11000000 | 2 | Thanh Khê | 110 | 4 | có | 1 | m2:đúng, nt:trống, cọc:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #20 | forward album+chú thích | 1 | draft | 11000000 | 2 | Thanh Khê | 110 | 4 | có | 1 | m2:đúng, nt:trống, cọc:đúng | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #20 | ảnh trước chữ sau | 1 | draft | 11000000 | 2 | Thanh Khê | 110 | 4 | có | 1 | m2:đúng, nt:trống, cọc:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #21 | dán tay chữ+ảnh | 1 | draft | – | – | – | 70 | 8 | có | 1 | m2:thừa(–→70), nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #21 | forward chữ rồi ảnh | 1 | draft | – | – | – | 70 | 8 | có | 1 | m2:thừa(–→70), nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #21 | forward album+chú thích | 1 | draft | – | – | – | 70 | 8 | có | 1 | m2:thừa(–→70), nt:đúng | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #21 | ảnh trước chữ sau | 1 | draft | – | – | – | 70 | 8 | có | 1 | m2:thừa(–→70), nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #22 | dán tay chữ+ảnh | 1 | draft | 5900000 | – | – | – | 8 | có | 1 | không có đáp án | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #22 | forward chữ rồi ảnh | 1 | draft | 5900000 | – | – | – | 8 | có | 1 | không có đáp án | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #22 | forward album+chú thích | 1 | draft | 5900000 | – | – | – | 8 | có | 1 | không có đáp án | Anh đợi em 1 xíu nhé, em đang xử lý... ⏳ |
| #22 | ảnh trước chữ sau | 1 | draft | 5900000 | – | – | – | 8 | có | 1 | không có đáp án | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #23 | dán tay chữ+ảnh | 1 | draft | 200000000 | 7 | Hải Châu | 289 | 5 | có | 1 | m2:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #23 | forward chữ rồi ảnh | 1 | draft | 200000000 | 7 | Hải Châu | 289 | 5 | có | 1 | m2:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #23 | forward album+chú thích | 1 | draft | 200000000 | 7 | Hải Châu | 289 | 5 | có | 1 | m2:đúng | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #23 | ảnh trước chữ sau | 1 | draft | 200000000 | 7 | Hải Châu | 289 | 5 | có | 1 | m2:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #24 | dán tay chữ+ảnh | 1 | draft | 4800000 | 0 | – | – | 5 | có | 1 | nt:đúng, thuê:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #24 | forward chữ rồi ảnh | 1 | draft | 4800000 | 0 | – | – | 5 | có | 1 | nt:đúng, thuê:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #24 | forward album+chú thích | 1 | draft | 4800000 | 0 | – | – | 5 | có | 1 | nt:đúng, thuê:đúng | Anh đợi em 1 xíu nhé, em đang xử lý... ⏳ |
| #24 | ảnh trước chữ sau | 1 | draft | 4800000 | 0 | – | – | 5 | có | 1 | nt:đúng, thuê:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #25 | dán tay chữ+ảnh | 1 | draft | 12000000 | 2 | Liên Chiểu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #25 | forward chữ rồi ảnh | 1 | draft | 12000000 | 2 | Liên Chiểu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #25 | forward album+chú thích | 1 | draft | 12000000 | 2 | Liên Chiểu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:đúng | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #25 | ảnh trước chữ sau | 1 | draft | 12000000 | 2 | Liên Chiểu | – | 3 | có | 1 | nt:đúng, cọc:đúng, thuê:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #26 | dán tay chữ+ảnh | 1 | draft | 6700000 | 0 | – | – | 6 | có | 1 | nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #26 | forward chữ rồi ảnh | 1 | draft | 6700000 | 0 | – | – | 6 | có | 1 | nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #26 | forward album+chú thích | 1 | draft | 6700000 | 0 | – | – | 6 | có | 1 | nt:đúng | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #26 | ảnh trước chữ sau | 1 | draft | 6700000 | 0 | – | – | 6 | có | 1 | nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #27 | dán tay chữ+ảnh | 1 | draft | 15000000 | 2 | Sơn Trà | 118 | 5 | có | 1 | m2:đúng, nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #27 | forward chữ rồi ảnh | 1 | draft | 15000000 | 2 | Sơn Trà | 118 | 5 | có | 1 | m2:đúng, nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #27 | forward album+chú thích | 1 | draft | 15000000 | 2 | Sơn Trà | 118 | 5 | có | 1 | m2:đúng, nt:đúng | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #27 | ảnh trước chữ sau | 1 | draft | 15000000 | 2 | Sơn Trà | 118 | 5 | có | 1 | m2:đúng, nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #28 | dán tay chữ+ảnh | 1 | draft | 28000000 | 3 | Hải Châu | – | 2 | có | 1 | nt:đúng, cọc:đúng, thuê:thừa(–→3) | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #28 | forward chữ rồi ảnh | 1 | draft | 28000000 | 3 | Hải Châu | – | 2 | có | 1 | nt:đúng, cọc:đúng, thuê:thừa(–→3) | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #28 | forward album+chú thích | 1 | draft | 28000000 | 3 | Hải Châu | – | 2 | có | 1 | nt:đúng, cọc:đúng, thuê:thừa(–→3) | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #28 | ảnh trước chữ sau | 1 | draft | 28000000 | 3 | Hải Châu | – | 2 | có | 1 | nt:đúng, cọc:đúng, thuê:thừa(–→3) | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #29 | dán tay chữ+ảnh | 1 | draft | 20000000 | 3 | Hải Châu | 105 | 3 | có | 1 | m2:thừa(–→105), nt:thừa(–→full) | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #29 | forward chữ rồi ảnh | 1 | draft | 20000000 | 3 | Hải Châu | 105 | 3 | có | 1 | m2:thừa(–→105), nt:thừa(–→full) | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #29 | forward album+chú thích | 1 | draft | 20000000 | 3 | Hải Châu | 105 | 3 | có | 1 | m2:thừa(–→105), nt:thừa(–→full) | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Cho Thuê Đà Nẵng) 🏠 Lo |
| #29 | ảnh trước chữ sau | 1 | draft | 20000000 | 3 | Hải Châu | 105 | 3 | có | 1 | m2:thừa(–→105), nt:thừa(–→full) | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| #30 | dán tay chữ+ảnh | 1 | draft | 6500000 | – | Ngũ Hành Sơn | 38 | 5 | có | 1 | m2:thừa(–→38), nt:đúng | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| #30 | forward chữ rồi ảnh | 1 | draft | 6500000 | – | Ngũ Hành Sơn | 38 | 5 | có | 1 | m2:thừa(–→38), nt:đúng | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| #30 | forward album+chú thích | 1 | draft | 6500000 | – | Ngũ Hành Sơn | 38 | 5 | có | 1 | m2:thừa(–→38), nt:đúng | Để em xem nào... 🔍 |
| #30 | ảnh trước chữ sau | 1 | draft | 6500000 | – | Ngũ Hành Sơn | 38 | 5 | có | 1 | m2:thừa(–→38), nt:đúng | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| bài bán xe | dán tay chữ+ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy không giống tin cho thuê, không giống tin cho thuê nhà |
| bài bán xe | forward chữ rồi ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy không giống tin cho thuê, không giống tin cho thuê nhà |
| chữ rác | dán tay chữ+ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy không giống tin cho thuê, không giống tin cho thuê nhà |
| chữ rác | forward chữ rồi ảnh | 0 | – | – | – | – | – | – | không | – | – | Tin này em thấy không giống tin cho thuê, không giống tin cho thuê nhà |
| hai căn một tin | dán tay chữ+ảnh | 1 | draft | 22000000 | 2 | Hải Châu | – | 5 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| hai căn một tin | forward album+chú thích | 1 | draft | 22000000 | 2 | Hải Châu | – | 5 | có | 1 | – | Sắp xong rồi ạ! ✨ |
| tin cầu thuê | dán tay chữ+ảnh | 1 | draft | 12000000 | 2 | Sơn Trà | – | 5 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| tin cầu thuê | forward chữ rồi ảnh | 1 | draft | 12000000 | 2 | Sơn Trà | – | 5 | có | 1 | – | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này, |
| giá usd | dán tay chữ+ảnh | 1 | draft | 13000000 | 2 | Sơn Trà | – | 5 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| giá 6mlm | dán tay chữ+ảnh | 1 | draft | – | 0 | Hải Châu | – | 6 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| giá 6tr5 | dán tay chữ+ảnh | 1 | draft | 6500000 | 1 | Ngũ Hành Sơn | – | 7 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| giá 6.500k | dán tay chữ+ảnh | 1 | draft | 6500000 | 1 | Sơn Trà | – | 6 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| giá $450 | dán tay chữ+ảnh | 1 | draft | 11700000 | 2 | Ngũ Hành Sơn | – | 5 | có | 1 | – | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nhất 1 ảnh trong 5s nh |
| chỉ ảnh | chỉ ảnh | 0 | – | – | – | – | – | – | không | – | – | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh gửi trong 5s nhé, em  |
| ảnh có chú thích | ảnh có chú thích | 1 | draft | 9000000 | 2 | Sơn Trà | – | 6 | có | 1 | – | Em nhận ảnh + text rồi! Anh gửi thêm ảnh nếu có nhé 📥 (em chờ 5s) |
| ảnh có chú thích | forward ảnh có chú thích | 1 | draft | 9000000 | 2 | Sơn Trà | – | 6 | có | 1 | – | Anh đợi em 1 xíu nhé, em đang xử lý... ⏳ |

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
| album | area_m2 | 9 | 9 | 0 | 0 | 3 |
| album | furnishing | 18 | 15 | 3 | 0 | 1 |
| album | deposit_months | 4 | 4 | 0 | 0 | 0 |
| album | min_lease_months | 5 | 5 | 0 | 0 | 1 |
| photo_first | area_m2 | 9 | 9 | 0 | 0 | 3 |
| photo_first | furnishing | 18 | 15 | 3 | 0 | 1 |
| photo_first | deposit_months | 4 | 4 | 0 | 0 | 0 |
| photo_first | min_lease_months | 5 | 5 | 0 | 0 | 1 |

## Phần A2. Mức trễ giữa các tin (GIẢ ĐỊNH, chưa đo trên Telegram thật)
Đồng hồ giả tăng tốc 25.0 lần; cửa sổ ảo: album 2 giây, gom 5 giây, thêm ảnh 3 giây. 'ghép đúng' = đúng 1 căn mang đúng chữ và đủ ảnh của nó; 'ảnh về đúng' = mọi ảnh đã nằm trong căn nào đó, không ảnh lạ.

| tình huống | căn | nháp chờ ảnh | ghép đúng | ảnh về đúng | số ảnh mỗi căn | bot trả lời đầu |
|---|---|---|---|---|---|---|
| S1 #13 cách 0.2s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 0.2s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #13 cách 1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 1s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #13 cách 3s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 3s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #13 cách 4.9s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 4.9s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #13 cách 5.1s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 5.1s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #13 cách 8s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 8s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #13 cách 30s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 30s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #13 cách 120s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #13 cách 120s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 0.2s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 0.2s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 1s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 3s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 3s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 4.9s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 4.9s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 5.1s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 5.1s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 8s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 8s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 30s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 30s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #22 cách 120s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #22 cách 120s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 0.2s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 0.2s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 1s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 3s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 3s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 4.9s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 4.9s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 5.1s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 5.1s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 8s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 8s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 30s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 30s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #3 cách 120s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #3 cách 120s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 0.2s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 0.2s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 1s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 3s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 3s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 4.9s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 4.9s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 5.1s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 5.1s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 8s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 8s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 30s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 30s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #1 cách 120s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #1 cách 120s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 0.2s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 0.2s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 1s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 3s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 3s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 4.9s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 4.9s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 5.1s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 5.1s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 8s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 8s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 30s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 30s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #25 cách 120s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #25 cách 120s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 0.2s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 0.2s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 1s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 1s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 3s | 1 | 0 | có | có | [1] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 3s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 4.9s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 4.9s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 5.1s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 5.1s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 8s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 8s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 30s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 30s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S1 #12 cách 120s | 0 | 1 | KHÔNG | KHÔNG | [] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S2 #12 cách 120s | 1 | 0 | có | có | [1] | Em nhận 1 ảnh rồi! Đang đợi text mô tả... 📝 (anh g |
| S3 #3 album 3 ảnh cách 0.1s có media_group_id | 1 | 0 | có | có | [3] | (im lặng) |
| S3 #3 album 3 ảnh cách 0.1s không media_group_id | 1 | 0 | có | có | [3] | Để em xem nào... 🔍 |
| S3 #3 album 3 ảnh cách 0.5s có media_group_id | 1 | 0 | có | có | [3] | (im lặng) |
| S3 #3 album 3 ảnh cách 0.5s không media_group_id | 1 | 0 | có | có | [3] | Để em xem nào... 🔍 |
| S3 #3 album 3 ảnh cách 1.9s có media_group_id | 1 | 2 | KHÔNG | KHÔNG | [1] | Để em xem nào... 🔍 |
| S3 #3 album 3 ảnh cách 1.9s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #3 album 3 ảnh cách 2.1s có media_group_id | 1 | 2 | KHÔNG | KHÔNG | [1] | Anh đợi em 1 xíu nhé, em đang xử lý... ⏳ |
| S3 #3 album 3 ảnh cách 2.1s không media_group_id | 1 | 0 | có | có | [3] | Để em xem nào... 🔍 |
| S3 #3 album 3 ảnh cách 4s có media_group_id | 1 | 2 | KHÔNG | KHÔNG | [1] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #3 album 3 ảnh cách 4s không media_group_id | 1 | 0 | có | có | [3] | Em đang làm đây, anh đợi xíu nhé 💪 |
| S4 #3 chữ tới giữa album | 1 | 1 | KHÔNG | KHÔNG | [2] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S3 #13 album 3 ảnh cách 0.1s có media_group_id | 1 | 0 | có | có | [3] | (im lặng) |
| S3 #13 album 3 ảnh cách 0.1s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 0.5s có media_group_id | 1 | 0 | có | có | [3] | (im lặng) |
| S3 #13 album 3 ảnh cách 0.5s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 1.9s có media_group_id | 1 | 2 | KHÔNG | KHÔNG | [1] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 1.9s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 2.1s có media_group_id | 1 | 2 | KHÔNG | KHÔNG | [1] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 2.1s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 4s có media_group_id | 1 | 2 | KHÔNG | KHÔNG | [1] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S3 #13 album 3 ảnh cách 4s không media_group_id | 1 | 0 | có | có | [3] | Em tóm tắt lại tin này nhé: ↗️ (forward từ Kênh Ch |
| S4 #13 chữ tới giữa album | 1 | 1 | KHÔNG | KHÔNG | [2] | Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhấ |
| S5 #13 rồi #22 cách 1s | 1 | 0 | KHÔNG | có | [2] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #13 rồi #22 cách 3s | 1 | 0 | KHÔNG | có | [2] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #13 rồi #22 cách 6s | 1 | 0 | KHÔNG | có | [2] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #3 rồi #25 cách 1s | 1 | 0 | KHÔNG | có | [2] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #3 rồi #25 cách 3s | 1 | 0 | KHÔNG | có | [2] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #3 rồi #25 cách 6s | 1 | 0 | KHÔNG | có | [2] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #12 rồi #1 cách 1s | 1 | 0 | KHÔNG | có | [2] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #12 rồi #1 cách 3s | 1 | 0 | KHÔNG | có | [2] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |
| S5 #12 rồi #1 cách 6s | 1 | 0 | KHÔNG | có | [2] | Em nhận text rồi! Đang đợi ảnh... 📥 (anh gửi ít nh |

## Phần B. Phủ tính năng
### Gói Free (thiết lập: tier=free; gói thật lúc chạy web=free, sau khi duyệt nút bot=premium)
| loại | đã đi | chặn theo gói | lỗi | chưa đi | tổng dòng |
|---|---|---|---|---|---|
| lệnh bot | 23 | 0 | 0 | 0 | 23 |
| nút bot | 177 | 0 | 0 | 0 | 177 |
| web API | 37 | 1 | 2 | 0 | 40 |
| trang khách /s/ | 3 | 0 | 1 | 0 | 4 |
| trang mini app | 35 | 0 | 0 | 2 | 37 |
| thao tác Chromium | 6 | 0 | 0 | 0 | 6 |
- Lệnh bot đăng ký: 23; tiền tố nút (callback) trong on_callback: 170, đã bấm ít nhất một nút thuộc 59; tuyến mini app khai báo: 37 (đi 35).

| loại | mục | kết quả | chi tiết / lỗi |
|---|---|---|---|
| bot | Thêm căn (dán chữ+ảnh, trả lời câu hỏi) | đã đi | căn tg:feebc360b1c4 status=submitted |
| web API | GET hôm nay | đã đi | 200 {"registered": true, "date": "2026-10-26", "viewings": [], "followups": [], "today_items": [{"kind": "missing_info", "label": "2 căn thiếu thông t |
| web API | GET danh sách căn | đã đi | 200 {"items": [{"id": "tg:feebc360b1c4", "title": "2PN · Hải Châu", "price": "22tr", "price_vnd": 22000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", |
| web API | GET chi tiết căn | đã đi | 200 {"id": "tg:feebc360b1c4", "title": "2PN · Hải Châu", "price": "22tr", "price_vnd": 22000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", "area_m2": |
| web API | GET mã trường (listing-codes) | đã đi | 200 {"fields": {"amenities": {"pool": {"vi": "Hồ bơi", "en": "Pool", "ko": "수영장", "zh": "游泳池", "ru": "бассейн"}, "gym": {"vi": "Gym", "en": "Gym", "ko |
| web API | GET tuỳ chọn khu vực | đã đi | 200 {"districts": ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"], "wards": [{"name": "Hải Châu", "districts" |
| web API | THÊM ẢNH qua web (POST /api/photos, PNG 1x1) | đã đi | 201 {"url": "/media/6ffa855898df4dae80ad0e4b31ed9272.png", "thumbnail_url": "/media/6ffa855898df4dae80ad0e4b31ed9272.png.thumb.jpg", "dhash": "0000000 |
| web API | THÊM căn (POST /api/listings) | đã đi | 201 {"id": "tg:2756dd5cdd28", "status": "draft", "quality_score": 63.0, "missing_fields": [], "photos_deep_link": null, "listing": {"id": "tg:2756dd5c |
| web API | SỬA căn (PUT giá) | đã đi | 200 {"updated": ["price_vnd"], "listing": {"id": "tg:2756dd5cdd28", "title": "2PN · ADDED", "price": "10,5tr", "price_vnd": 10500000.0, "bedrooms": 2. |
| web API | đổi trạng thái → đã thuê | đã đi | 200 {"status": "rented", "offer_deal": true} |
| web API | làm mới tin (refresh available) | đã đi | 200 {"ok": true, "status": "available", "age_days": 0.0, "freshness_emoji": "🟢", "freshness_label": "Mới", "velocity_flagged": false, "warning_vi": "C |
| web API | GET bài đăng của căn | đã đi | 200 {"lang": "vi", "text": "🏠 Cho thuê căn hộ 2PN — ADDED, Sơn Trà\n💰 10.500.000đ/tháng · cọc 1 tháng · thuê tối thiểu 6 tháng\n📍 Sơn Trà\n🛏️ 2PN · 🛁  |
| web API | GET khách hợp với căn | đã đi | 200 {"count": 0, "total": 0, "items": [], "include_stale": false, "hidden_draft_count": 0, "hidden_stale_count": 0, "hidden_budget_floor_count": 0} |
| web API | XOÁ căn (status=deleted) | đã đi | 200 {"status": "deleted", "offer_deal": false} |
| web API | THÊM khách | đã đi | 201 {"id": "cli:e14f19588873", "client": {"id": "cli:e14f19588873", "name": "Minh", "phone": "0902222222", "phone_text": "0902222222", "status": "new" |
| web API | GET danh sách khách | đã đi | 200 {"clients": [{"id": "cli:7bf8edb11b82", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "ur |
| web API | GET chi tiết khách | đã đi | 200 {"id": "cli:7bf8edb11b82", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "urgency": "norm |
| web API | SỬA khách | đã đi | 200 {"updated": ["budget_max"], "ask_commission": false, "client": {"id": "cli:7bf8edb11b82", "name": "Lan", "phone": "0901111111", "phone_text": "090 |
| web API | ghi chú khách | đã đi | 200 {"ok": true} |
| web API | GET căn hợp với khách | đã đi | 200 {"client": {"id": "cli:7bf8edb11b82", "name": "Lan", "budget_min": null, "budget_max": 14000000.0, "bedrooms": 2.0, "accepted_bedrooms": [2], "dis |
| web API | ĐẶT lịch xem | đã đi | 201 {"id": "vw:8ae5a5ced60b", "scheduled_at": 1795143600.0, "warnings": []} |
| web API | GET lịch xem | đã đi | 200 {"viewings": [{"id": "vw:8ae5a5ced60b", "client_id": "cli:7bf8edb11b82", "client_name": "Lan", "listing_ids": ["tg:feebc360b1c4"], "scheduled_at": |
| web API | GHI hoa hồng (deal) | đã đi | 201 {"id": "deal:1b5094fc6d15", "commission_vnd": 5000000.0, "fee": {"platform_fee_vnd": 1000000, "paid": false, "bank": "", "momo": "", "transfer_not |
| web API | GET deal | đã đi | 200 {"month_total": 5000000, "fee_paid_vnd": 0, "fee_owed_vnd": 1000000, "month": "2026-10", "closed": [], "negotiating": [{"id": "deal:1b5094fc6d15", |
| web API | SỬA deal | đã đi | 200 {"id": "deal:1b5094fc6d15", "commission_vnd": 6000000.0, "platform_fee_vnd": 1200000, "closed_at": 1792972800.0, "notes": "", "fee_paid": false, " |
| web API | xem trước gửi khách | đã đi | 200 {"text": "Chào Lan! Em có 2 căn hợp với nhu cầu của anh/chị đây ạ:\n\n1. 🏠 2PN SEED0, Sơn Trà, 9tr/tháng\n 📐 60m², nội thất đầy đủ\n2. 🏠 2PN SEED1 |
| web API | GỬI khách → tạo trang chia sẻ | đã đi | 200 {"token": "pNMsDCcx7cnq", "url": "https://share.example.test/s/pNMsDCcx7cnq", "listing_count": 2, "message": "Chào Lan! Em có 2 căn hợp với nhu cầ |
| web API | GET trang đã chia sẻ | đã đi | 200 {"shares": [{"token": "pNMsDCcx7cnq", "title": "Căn cho Lan", "client_id": "cli:7bf8edb11b82", "listing_count": 2, "view_count": 0, "booking_count |
| trang khách /s/ | mở trang chia sẻ công khai | đã đi | 200 42001 byte; có giá=True |
| trang khách /s/ | đổi 4 ngôn ngữ | đã đi | en:200 ko:200 zh:200 ru:200 |
| trang khách /s/ | khách đặt lịch xem trên trang | đã đi | 200 {"ok": true, "booking_id": "sb:954b8c4687f8", "viewing_id": "vw:fdb0c6908f1c", "message": "Yêu cầu đã được gửi."} |
| trang khách /s/ | khách báo tin sai | lỗi | 400 {"error": "invalid_reason", "error_vi": "Lý do không hợp lệ.", "message": "Lý do không hợp lệ."} |
| web API | GET đặt lịch từ trang chia sẻ | đã đi | 200 {"items": [{"id": "sb:954b8c4687f8", "token": "pNMsDCcx7cnq", "link": "https://share.example.test/s/pNMsDCcx7cnq", "listing_id": "tg:a05de19123a4" |
| web API | GET hồ sơ | đã đi | 200 {"name": "Sim 551001", "phone": "0905123456", "zalo": "", "facebook": "", "pronoun": "anh", "address": "anh", "tier": "free", "tier_expires_at": n |
| web API | SỬA hồ sơ | đã đi | 200 {"ok": true} |
| web API | GET gói (premium/status) | đã đi | 200 {"tier": "free", "tier_expires_at": null, "trial_available": true, "pending": null, "trials": {"xbroker_match": {"remaining": 3, "limit": 3}}, "pl |
| web API | GET giới thiệu | đã đi | 200 {"link": "", "invited": 0, "qualified": 0, "needed": 3, "reward_months_active": 0, "max_stack": 3} |
| web API | GET tuỳ chọn thông báo | đã đi | 200 {"prefs": [{"key": "notify_match", "label": "🎯 Lead phù hợp", "enabled": true}, {"key": "notify_quality", "label": "📉 Chất lượng tin", "enabled":  |
| web API | GET mẫu tin nhắn | đã đi | 200 {"items": [{"key": "chao", "id": null, "builtin": true, "name": "👋 Chào khách mới", "title": "Chào khách mới", "content": "Chào {client_name}! Em  |
| web API | THÊM mẫu tin | chặn theo gói | 402 tier_required cần premium |
| web API | GET cài đặt bài đăng | đã đi | 200 {"settings": {"location_level": "full", "show_deposit": true, "show_costs": true, "show_terms": true, "show_phone": true}} |
| web API | GET tin lưu (posts) | đã đi | 200 {"items": [{"listing_id": "tg:0b60799bda67", "title": "2PN · SEED1", "price": "12tr", "price_vnd": 12000000.0, "district": "Hải Châu", "cover": nu |
| web API | GET liên kết môi giới (xbroker) | đã đi | 200 {"requests": [], "trial": {"allowed": true, "remaining": 3, "required_tier": "premium", "upgrade_text": "Nâng gói Premium"}} |
| trang mini app | /listings/new | đã đi | →/v2/listings/new «Thêm căn Thêm căn Ảnh (bắt buộc) Ảnh căn 0/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Cần có ít nhất 1 ảnh để lưu tin.…» |
| trang mini app | /listings/:id/edit | đã đi | →/v2/listings/tg:feebc360b1c4/edit «Sửa căn Sửa căn 2PN · Hải Châu Ảnh (bắt buộc) Ảnh căn 1/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Ảnh Telegram chưa c…» |
| trang mini app | /clients/new | đã đi | →/v2/clients/new «Thêm khách Thêm khách Dán tin khách Đọc tin Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính…» |
| trang mini app | /clients/:id/edit | đã đi | →/v2/clients/cli:7bf8edb11b82/edit «Sửa khách Sửa khách Lan Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính không bắt buộc Nam …» |
| trang mini app | /viewings/new | đã đi | →/v2/viewings/new «Đặt lịch xem Đặt lịch xem Khách Khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm khách mới Hoặc gõ…» |
| trang mini app | /deals/new | đã đi | →/v2/deals/new «Ghi nhận hoa hồng Ghi nhận hoa hồng Khách Khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm khách m…» |
| trang mini app | /profile/edit | đã đi | →/v2/profile/edit «Sửa hồ sơ Sửa hồ sơ Tên, số điện thoại và Zalo hiện trên trang chia sẻ cho khách. Tên và cách xưng hô Tên hiể…» |
| trang mini app | / | đã đi | →/v2/ «TrueNest 5 Chào 551001 Thứ Hai, 26/10 · Gói Miễn phí Hôm nay 2 căn thiếu thông tin Xem tất cả Điều hướng Dash…» |
| trang mini app | /welcome | đã đi | →/v2/welcome «Chào mừng Chào mừng Không tìm thấy mục này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăng nhập…» |
| trang mini app | /dashboard | đã đi | →/v2/dashboard «Dashboard Dashboard Hôm nay Hôm nay chưa có buổi xem nào. Lịch xem 2 sắp tới Tin cũ 0 cần làm mới Theo dõi 0 …» |
| trang mini app | /listings | đã đi | →/v2/listings «Căn hộ Căn hộ Quản lý căn Trang đã chia sẻ Bài đăng sẵn Chọn để gửi Còn trống Nuôi thú cưng Đã thuê 3 căn Thê…» |
| trang mini app | /listings/:id/clients | đã đi | →/v2/listings/tg:feebc360b1c4/clients «Khách hợp với căn Chưa có khách phù hợp Căn có giá, diện tích và số phòng ngủ đầy đủ sẽ khớp với nhiều khách …» |
| trang mini app | /listings/:id | đã đi | →/v2/listings/tg:feebc360b1c4 «2PN · Hải Châu 46 1 Điểm AI 46 22tr/tháng Đã thuê Gọi Sửa Bài đăng Thông số Phòng ngủ 2PN Phòng tắm 2 WC Diện…» |
| trang mini app | /clients | đã đi | →/v2/clients «Khách Khách Quản lý khách Lịch xem Deal và hoa hồng Khách 2 đang theo dõi Khách gấp 0 không có khách gấp Có l…» |
| trang mini app | /clients/:id | đã đi | →/v2/clients/cli:7bf8edb11b82 «Lan Khách L Đã thuê Ngân sách thuê / tháng ≤ 14 tr Hải Châu 0901111111 Gọi Ngôn ngữ: Tiếng Việt Lịch xem 2 đã…» |
| trang mini app | /viewings | đã đi | →/v2/viewings «Lịch xem Lịch xem Chờ xác nhận 1 khách đặt, chờ anh Hôm nay 0 chưa có lịch 7 ngày tới 0 buổi sắp tới 2 lịch s…» |
| trang mini app | /deals | đã đi | →/v2/deals «Hoa hồng Hoa hồng Ghi nhận hoa hồng Tổng hoa hồng mọi deal · tháng 10/2026 6tr Phí sàn đã trả 0tr 0 deal · ho…» |
| trang mini app | /deals/:id | đã đi | →/v2/deals/deal:1b5094fc6d15 «Sửa hoa hồng Sửa hoa hồng L Lan 2PN · Hải Châu · 26/10 Thông tin deal Hoa hồng nhận được (đồng) Ngày chốt Ghi…» |
| trang mini app | /shares | đã đi | →/v2/shares «Trang đã chia sẻ Trang đã chia sẻ Trang 1 đang mở Lượt xem 5 tất cả trang Đặt lịch 1 từ khách xem trang 1 tra…» |
| trang mini app | /xbroker | đã đi | →/v2/xbroker «Liên kết broker Liên kết broker Chưa có yêu cầu nào Bot sẽ nhắn khi có yêu cầu khớp với căn đang có, nếu bật …» |
| trang mini app | /profile | đã đi | →/v2/profile «Hồ sơ Hồ sơ 5 Sim 551001 Gói Miễn phí 0905123456 Điểm uy tín 82 /100 Tin đầy đủ (60%) 70% Độ mới của tin (40%…» |
| trang mini app | /send/clients | đã đi | →/v2/listings «Chọn khách» |
| trang mini app | /send/review | đã đi | →/v2/listings «Xem lại» |
| trang mini app | /clients/:id/matches | đã đi | →/v2/clients/cli:7bf8edb11b82/matches «Căn hợp với khách Căn hợp với khách L Lan 2PN 0 căn khớp 0 đã chọn — khớp cao nhất Chưa có căn khớp Thử nới t…» |
| trang mini app | /listings/:id/post | đã đi | →/v2/listings/tg:feebc360b1c4/post «Bài đăng Bài đăng 2PN · Hải Châu 22tr/tháng · Hải Châu Tiếng Việt English chưa có 한국어 chưa có 中文 chưa có Русс…» |
| trang mini app | /settings | đã đi (có chặn gói) | →/v2/settings «Cài đặt Cài đặt Cài đặt Cài đặt thông báo Bài đăng hiện gì Nâng cấp gói» |
| trang mini app | /settings/post | đã đi | →/v2/settings/post «Bài đăng hiện gì Bài đăng hiện gì Địa chỉ Chỉ quận Quận + phường Thêm tên đường Đầy đủ Hiển thị Cọc và thuê t…» |
| trang mini app | /profile/notifications | đã đi | →/v2/profile/notifications «Thông báo Thông báo 7/7 đang bật Đang bật 7 Đã tắt 0 Loại thông báo Lead phù hợp Khi có khách của broker khác…» |
| trang mini app | /profile/upgrade | đã đi (có chặn gói) | →/v2/profile/upgrade «Nâng cấp gói Nâng cấp gói Gói hiện tại Miễn phí Dùng thử Premium 14 ngày Các gói Miễn phí Gói hiện tại Miễn p…» |
| trang mini app | /xbroker/:id | chưa đi | thiếu dữ liệu mẫu để điền tham số (không có yêu cầu liên môi giới / deal / mẫu tuỳ chỉnh) |
| trang mini app | /help | đã đi | →/v2/help «Hướng dẫn Hướng dẫn Bốn việc thường làm 1 Thêm căn Gửi tin đăng và ảnh cho bot; bot tách thông tin và báo phầ…» |
| trang mini app | /tools | đã đi | →/v2/tools «Công cụ Công cụ Mẫu tin nhắn 4 mẫu có sẵn · 0 mẫu riêng Bài đăng sẵn Bài đăng của các căn đang cho thuê, sao …» |
| trang mini app | /tools/marketing | đã đi | →/v2/tools/marketing «Bài đăng sẵn Bài đăng sẵn 2 căn · 0 đã có bài tiếng Việt 12tr /tháng 2PN · SEED1 Hải Châu Chưa có bài Tạo bài…» |
| trang mini app | /tools/templates | đã đi | →/v2/tools/templates «Mẫu tin nhắn Mẫu tin nhắn Chưa chọn khách Chỗ trống sẽ để [ ]. Bấm để chọn khách hoặc căn. Mẫu có sẵn 4 Chào …» |
| trang mini app | /tools/templates/new | đã đi | →/v2/tools/templates/new «Thêm mẫu Thêm mẫu Tên mẫu bắt buộc 0/60 Nội dung bắt buộc 0/2.000 Chèn chỗ trống Tên khách Tên bạn Số phòng K…» |
| trang mini app | /tools/templates/:id/edit | chưa đi | thiếu dữ liệu mẫu để điền tham số (không có yêu cầu liên môi giới / deal / mẫu tuỳ chỉnh) |
| trang mini app | /tools/templates/:key | đã đi | →/v2/tools/templates/greet «Chi tiết mẫu Chi tiết mẫu Không tìm thấy mẫu này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăn…» |
| thao tác Chromium | danh sách căn → mở chi tiết | đã đi | 3 thẻ; bấm thẻ đầu → /v2/listings/tg%3Afeebc360b1c4 |
| thao tác Chromium | chọn nhiều căn → chọn khách → xem lại → gửi | đã đi | đi hết 3 chạm; trang xem lại /v2/send/review; chữ trao ra=2 đoạn, 2 share API |
| thao tác Chromium | form THÊM khách → lưu | đã đi | 5 ô nhập; khách đã vào DB; sau lưu → /v2/clients/new |
| thao tác Chromium | form SỬA căn → lưu | đã đi | 17 ô; giá mới đã vào DB; sau lưu → /v2/listings/tg:a05de19123a4/edit |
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
| lệnh bot | /huy | đã đi (không phản hồi) | 0 tin: |
| lệnh bot | /thongbao | đã đi | 1 tin: 🔔 <b>Thông báo của anh:</b> • Lead phù hợp: ✅ Bật • Chất lư… |
| lệnh bot | /moi | đã đi | 1 tin: 🎁 <b>Mời bạn dùng TrueNest</b> Mỗi người bạn mời nhập <b>5 … |
| web API | xin nâng gói (premium/request) | lỗi | 409 {"error": "pending_exists", "error_vi": "Yêu cầu nâng cấp đang chờ duyệt."} |
| web API | bắt đầu thử cá nhân (premium/trial) | lỗi | 409 {"error": "trial_used", "error_vi": "Anh đã dùng lượt thử cá nhân rồi."} |

Tiền tố nút CHƯA bấm được (111): amt:, batch:done, batch:more, buf:done, buf:more, cfm:add_hl:, cfm:area:, cfm:edit:, cfm:hl_done:, cfm:save:, client:broadcast:, client:manual:, client:send:, client:setgender:, client:seturg:, clientadd:skipphone, clientadd:urg:, clients:bedpick:, clients:extrareq:skip:, clients:fix:, clients:fixchoice:, clients:fixpage:, clients:fixval:, clients:reqarea:, clients:reqbed:, del:, delok:, drafts:resume, dup:, ed:, editval:, enrich:back, enrich:done, enrich:later, enrich:more, enrich:next, enrich:page:, enrich:skip, enrich:start, enrich:t:, eve:, guided:amen:, guided:badd, guided:bback, guided:bset:, guided:nophoto, guided:sback, guided:skip, guided:sset:, guided:sset:custom, guided:wback, guided:wset:, imgdup:, mc:, menu:deals, menu:match, menu:premium, menu:profile, menu:templates, menu:viewings, menu:write, ml:, mreq:close:, mresp:accept:, mresp:back:, mresp:cancel, mresp:connect:, mresp:decline:, mresp:msg:, mresp:view:, onboard2:pronoun:, onboard2:skip_phone, onboard:dname:, onboard:pronoun:, onboard:skip_phone, paste:, pay:confirm:, pay:receipt_no, pay:receipt_yes, pay:reject:, pick:, postdesc:, postdescok:, postregen:, postregenok:, postset:lvl:, postset:open, postset:sw:, qdetail:, qrented:, referral:, refresh:, rented:, rf:, rpt:dismiss:, rpt:page:, rpt:pen:, rpt:unpen:, st:, stale:, stray:new, stray:yes, write:, write:new, writeaddlang:, writecopy:, writeedit:, writegenlang:, writelang:, writelpage:, writeview:

### Gói Premium (thiết lập: tier=premium; gói thật lúc chạy web=premium, sau khi duyệt nút bot=premium)
| loại | đã đi | chặn theo gói | lỗi | chưa đi | tổng dòng |
|---|---|---|---|---|---|
| lệnh bot | 23 | 0 | 0 | 0 | 23 |
| nút bot | 173 | 0 | 0 | 0 | 173 |
| web API | 38 | 0 | 2 | 0 | 40 |
| trang khách /s/ | 3 | 0 | 1 | 0 | 4 |
| trang mini app | 36 | 0 | 0 | 1 | 37 |
| thao tác Chromium | 6 | 0 | 0 | 0 | 6 |
- Lệnh bot đăng ký: 23; tiền tố nút (callback) trong on_callback: 170, đã bấm ít nhất một nút thuộc 54; tuyến mini app khai báo: 37 (đi 36).

| loại | mục | kết quả | chi tiết / lỗi |
|---|---|---|---|
| bot | Thêm căn (dán chữ+ảnh, trả lời câu hỏi) | đã đi | căn tg:7dd1dee7f57f status=submitted |
| web API | GET hôm nay | đã đi | 200 {"registered": true, "date": "2026-10-26", "viewings": [], "followups": [], "today_items": [{"kind": "missing_info", "label": "2 căn thiếu thông t |
| web API | GET danh sách căn | đã đi | 200 {"items": [{"id": "tg:7dd1dee7f57f", "title": "2PN · Hải Châu", "price": "22tr", "price_vnd": 22000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", |
| web API | GET chi tiết căn | đã đi | 200 {"id": "tg:7dd1dee7f57f", "title": "2PN · Hải Châu", "price": "22tr", "price_vnd": 22000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", "area_m2": |
| web API | GET mã trường (listing-codes) | đã đi | 200 {"fields": {"amenities": {"pool": {"vi": "Hồ bơi", "en": "Pool", "ko": "수영장", "zh": "游泳池", "ru": "бассейн"}, "gym": {"vi": "Gym", "en": "Gym", "ko |
| web API | GET tuỳ chọn khu vực | đã đi | 200 {"districts": ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"], "wards": [{"name": "Hải Châu", "districts" |
| web API | THÊM ẢNH qua web (POST /api/photos, PNG 1x1) | đã đi | 201 {"url": "/media/53d4e0f83ee44987af975c7453539146.png", "thumbnail_url": "/media/53d4e0f83ee44987af975c7453539146.png.thumb.jpg", "dhash": "0000000 |
| web API | THÊM căn (POST /api/listings) | đã đi | 201 {"id": "tg:f83d78321fc4", "status": "draft", "quality_score": 63.0, "missing_fields": [], "photos_deep_link": null, "listing": {"id": "tg:f83d7832 |
| web API | SỬA căn (PUT giá) | đã đi | 200 {"updated": ["price_vnd"], "listing": {"id": "tg:f83d78321fc4", "title": "2PN · ADDED", "price": "10,5tr", "price_vnd": 10500000.0, "bedrooms": 2. |
| web API | đổi trạng thái → đã thuê | đã đi | 200 {"status": "rented", "offer_deal": true} |
| web API | làm mới tin (refresh available) | đã đi | 200 {"ok": true, "status": "available", "age_days": 0.0, "freshness_emoji": "🟢", "freshness_label": "Mới", "velocity_flagged": false, "warning_vi": "C |
| web API | GET bài đăng của căn | đã đi | 200 {"lang": "vi", "text": "🏠 Cho thuê căn hộ 2PN — ADDED, Sơn Trà\n💰 10.500.000đ/tháng · cọc 1 tháng · thuê tối thiểu 6 tháng\n📍 Sơn Trà\n🛏️ 2PN · 🛁  |
| web API | GET khách hợp với căn | đã đi | 200 {"count": 0, "total": 0, "items": [], "include_stale": false, "hidden_draft_count": 0, "hidden_stale_count": 0, "hidden_budget_floor_count": 0} |
| web API | XOÁ căn (status=deleted) | đã đi | 200 {"status": "deleted", "offer_deal": false} |
| web API | THÊM khách | đã đi | 201 {"id": "cli:3fd186b2170a", "client": {"id": "cli:3fd186b2170a", "name": "Minh", "phone": "0902222222", "phone_text": "0902222222", "status": "new" |
| web API | GET danh sách khách | đã đi | 200 {"clients": [{"id": "cli:623cabe71079", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "ur |
| web API | GET chi tiết khách | đã đi | 200 {"id": "cli:623cabe71079", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "urgency": "norm |
| web API | SỬA khách | đã đi | 200 {"updated": ["budget_max"], "ask_commission": false, "client": {"id": "cli:623cabe71079", "name": "Lan", "phone": "0901111111", "phone_text": "090 |
| web API | ghi chú khách | đã đi | 200 {"ok": true} |
| web API | GET căn hợp với khách | đã đi | 200 {"client": {"id": "cli:623cabe71079", "name": "Lan", "budget_min": null, "budget_max": 14000000.0, "bedrooms": 2.0, "accepted_bedrooms": [2], "dis |
| web API | ĐẶT lịch xem | đã đi | 201 {"id": "vw:3ea93a08a32c", "scheduled_at": 1795143600.0, "warnings": []} |
| web API | GET lịch xem | đã đi | 200 {"viewings": [{"id": "vw:3ea93a08a32c", "client_id": "cli:623cabe71079", "client_name": "Lan", "listing_ids": ["tg:7dd1dee7f57f"], "scheduled_at": |
| web API | GHI hoa hồng (deal) | đã đi | 201 {"id": "deal:bf83ba55515d", "commission_vnd": 5000000.0, "fee": {"platform_fee_vnd": 1000000, "paid": false, "bank": "", "momo": "", "transfer_not |
| web API | GET deal | đã đi | 200 {"month_total": 5000000, "fee_paid_vnd": 0, "fee_owed_vnd": 1000000, "month": "2026-10", "closed": [], "negotiating": [{"id": "deal:bf83ba55515d", |
| web API | SỬA deal | đã đi | 200 {"id": "deal:bf83ba55515d", "commission_vnd": 6000000.0, "platform_fee_vnd": 1200000, "closed_at": 1792972800.0, "notes": "", "fee_paid": false, " |
| web API | xem trước gửi khách | đã đi | 200 {"text": "Chào Lan! Em có 2 căn hợp với nhu cầu của anh/chị đây ạ:\n\n1. 🏠 2PN SEED0, Sơn Trà, 9tr/tháng\n 📐 60m², nội thất đầy đủ\n2. 🏠 2PN SEED1 |
| web API | GỬI khách → tạo trang chia sẻ | đã đi | 200 {"token": "TVSm9tHRjomL", "url": "https://share.example.test/s/TVSm9tHRjomL", "listing_count": 2, "message": "Chào Lan! Em có 2 căn hợp với nhu cầ |
| web API | GET trang đã chia sẻ | đã đi | 200 {"shares": [{"token": "TVSm9tHRjomL", "title": "Căn cho Lan", "client_id": "cli:623cabe71079", "listing_count": 2, "view_count": 0, "booking_count |
| trang khách /s/ | mở trang chia sẻ công khai | đã đi | 200 42001 byte; có giá=True |
| trang khách /s/ | đổi 4 ngôn ngữ | đã đi | en:200 ko:200 zh:200 ru:200 |
| trang khách /s/ | khách đặt lịch xem trên trang | đã đi | 200 {"ok": true, "booking_id": "sb:9193ca3cc383", "viewing_id": "vw:ae804287acbc", "message": "Yêu cầu đã được gửi."} |
| trang khách /s/ | khách báo tin sai | lỗi | 400 {"error": "invalid_reason", "error_vi": "Lý do không hợp lệ.", "message": "Lý do không hợp lệ."} |
| web API | GET đặt lịch từ trang chia sẻ | đã đi | 200 {"items": [{"id": "sb:9193ca3cc383", "token": "TVSm9tHRjomL", "link": "https://share.example.test/s/TVSm9tHRjomL", "listing_id": "tg:4d891788f965" |
| web API | GET hồ sơ | đã đi | 200 {"name": "Sim 551002", "phone": "0905123456", "zalo": "", "facebook": "", "pronoun": "anh", "address": "anh", "tier": "premium", "tier_expires_at" |
| web API | SỬA hồ sơ | đã đi | 200 {"ok": true} |
| web API | GET gói (premium/status) | đã đi | 200 {"tier": "premium", "tier_expires_at": null, "trial_available": false, "pending": null, "trials": {"xbroker_match": {"remaining": -1, "limit": 3}} |
| web API | GET giới thiệu | đã đi | 200 {"link": "", "invited": 0, "qualified": 0, "needed": 3, "reward_months_active": 0, "max_stack": 3} |
| web API | GET tuỳ chọn thông báo | đã đi | 200 {"prefs": [{"key": "notify_match", "label": "🎯 Lead phù hợp", "enabled": true}, {"key": "notify_quality", "label": "📉 Chất lượng tin", "enabled":  |
| web API | GET mẫu tin nhắn | đã đi | 200 {"items": [{"key": "chao", "id": null, "builtin": true, "name": "👋 Chào khách mới", "title": "Chào khách mới", "content": "Chào {client_name}! Em  |
| web API | THÊM mẫu tin | đã đi | 201 {"item": {"key": "tpl:cbe335677b9c", "id": "tpl:cbe335677b9c", "builtin": false, "name": "Mẫu thử", "title": "Mẫu thử", "content": "Chào {client_n |
| web API | GET cài đặt bài đăng | đã đi | 200 {"settings": {"location_level": "full", "show_deposit": true, "show_costs": true, "show_terms": true, "show_phone": true}} |
| web API | GET tin lưu (posts) | đã đi | 200 {"items": [{"listing_id": "tg:dff85218b708", "title": "2PN · SEED1", "price": "12tr", "price_vnd": 12000000.0, "district": "Hải Châu", "cover": nu |
| web API | GET liên kết môi giới (xbroker) | đã đi | 200 {"requests": [], "trial": {"allowed": true, "remaining": -1, "required_tier": "premium", "upgrade_text": "Nâng gói Premium"}} |
| trang mini app | /listings/new | đã đi | →/v2/listings/new «Thêm căn Thêm căn Ảnh (bắt buộc) Ảnh căn 0/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Cần có ít nhất 1 ảnh để lưu tin.…» |
| trang mini app | /listings/:id/edit | đã đi | →/v2/listings/tg:7dd1dee7f57f/edit «Sửa căn Sửa căn 2PN · Hải Châu Ảnh (bắt buộc) Ảnh căn 1/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Ảnh Telegram chưa c…» |
| trang mini app | /clients/new | đã đi | →/v2/clients/new «Thêm khách Thêm khách Dán tin khách Đọc tin Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính…» |
| trang mini app | /clients/:id/edit | đã đi | →/v2/clients/cli:623cabe71079/edit «Sửa khách Sửa khách Lan Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính không bắt buộc Nam …» |
| trang mini app | /viewings/new | đã đi | →/v2/viewings/new «Đặt lịch xem Đặt lịch xem Khách Khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm khách mới Hoặc gõ…» |
| trang mini app | /deals/new | đã đi | →/v2/deals/new «Ghi nhận hoa hồng Ghi nhận hoa hồng Khách Khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm khách m…» |
| trang mini app | /profile/edit | đã đi | →/v2/profile/edit «Sửa hồ sơ Sửa hồ sơ Tên, số điện thoại và Zalo hiện trên trang chia sẻ cho khách. Tên và cách xưng hô Tên hiể…» |
| trang mini app | / | đã đi | →/v2/ «TrueNest 5 Chào 551002 Thứ Hai, 26/10 · Gói Premium Hôm nay 2 căn thiếu thông tin Xem tất cả Điều hướng Dashb…» |
| trang mini app | /welcome | đã đi | →/v2/welcome «Chào mừng Chào mừng Không tìm thấy mục này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăng nhập…» |
| trang mini app | /dashboard | đã đi | →/v2/dashboard «Dashboard Dashboard Hôm nay Hôm nay chưa có buổi xem nào. Lịch xem 2 sắp tới Tin cũ 0 cần làm mới Theo dõi 0 …» |
| trang mini app | /listings | đã đi | →/v2/listings «Căn hộ Căn hộ Quản lý căn Trang đã chia sẻ Bài đăng sẵn Chọn để gửi Còn trống Nuôi thú cưng Đã thuê 3 căn Thê…» |
| trang mini app | /listings/:id/clients | đã đi | →/v2/listings/tg:7dd1dee7f57f/clients «Khách hợp với căn Chưa có khách phù hợp Căn có giá, diện tích và số phòng ngủ đầy đủ sẽ khớp với nhiều khách …» |
| trang mini app | /listings/:id | đã đi | →/v2/listings/tg:7dd1dee7f57f «2PN · Hải Châu 46 1 Điểm AI 46 22tr/tháng Đã thuê Gọi Sửa Bài đăng Thông số Phòng ngủ 2PN Phòng tắm 2 WC Diện…» |
| trang mini app | /clients | đã đi | →/v2/clients «Khách Khách Quản lý khách Lịch xem Deal và hoa hồng Khách 2 đang theo dõi Khách gấp 0 không có khách gấp Có l…» |
| trang mini app | /clients/:id | đã đi | →/v2/clients/cli:623cabe71079 «Lan Khách L Đã thuê Ngân sách thuê / tháng ≤ 14 tr Hải Châu 0901111111 Gọi Ngôn ngữ: Tiếng Việt Lịch xem 2 đã…» |
| trang mini app | /viewings | đã đi | →/v2/viewings «Lịch xem Lịch xem Chờ xác nhận 1 khách đặt, chờ anh Hôm nay 0 chưa có lịch 7 ngày tới 0 buổi sắp tới 2 lịch s…» |
| trang mini app | /deals | đã đi | →/v2/deals «Hoa hồng Hoa hồng Ghi nhận hoa hồng Tổng hoa hồng mọi deal · tháng 10/2026 6tr Phí sàn đã trả 0tr 0 deal · ho…» |
| trang mini app | /deals/:id | đã đi | →/v2/deals/deal:bf83ba55515d «Sửa hoa hồng Sửa hoa hồng L Lan 2PN · Hải Châu · 26/10 Thông tin deal Hoa hồng nhận được (đồng) Ngày chốt Ghi…» |
| trang mini app | /shares | đã đi | →/v2/shares «Trang đã chia sẻ Trang đã chia sẻ Trang 1 đang mở Lượt xem 5 tất cả trang Đặt lịch 1 từ khách xem trang 1 tra…» |
| trang mini app | /xbroker | đã đi | →/v2/xbroker «Liên kết broker Liên kết broker Chưa có yêu cầu nào Bot sẽ nhắn khi có yêu cầu khớp với căn đang có, nếu bật …» |
| trang mini app | /profile | đã đi | →/v2/profile «Hồ sơ Hồ sơ 5 Sim 551002 Gói Premium 0905123456 Điểm uy tín 82 /100 Tin đầy đủ (60%) 70% Độ mới của tin (40%)…» |
| trang mini app | /send/clients | đã đi | →/v2/listings «Chọn khách» |
| trang mini app | /send/review | đã đi | →/v2/listings «Xem lại» |
| trang mini app | /clients/:id/matches | đã đi | →/v2/clients/cli:623cabe71079/matches «Căn hợp với khách Căn hợp với khách L Lan 2PN 0 căn khớp 0 đã chọn — khớp cao nhất Chưa có căn khớp Thử nới t…» |
| trang mini app | /listings/:id/post | đã đi | →/v2/listings/tg:7dd1dee7f57f/post «Bài đăng Bài đăng 2PN · Hải Châu 22tr/tháng · Hải Châu Tiếng Việt English chưa có 한국어 chưa có 中文 chưa có Русс…» |
| trang mini app | /settings | đã đi (có chặn gói) | →/v2/settings «Cài đặt Cài đặt Cài đặt Cài đặt thông báo Bài đăng hiện gì Nâng cấp gói» |
| trang mini app | /settings/post | đã đi | →/v2/settings/post «Bài đăng hiện gì Bài đăng hiện gì Địa chỉ Chỉ quận Quận + phường Thêm tên đường Đầy đủ Hiển thị Cọc và thuê t…» |
| trang mini app | /profile/notifications | đã đi | →/v2/profile/notifications «Thông báo Thông báo 7/7 đang bật Đang bật 7 Đã tắt 0 Loại thông báo Lead phù hợp Khi có khách của broker khác…» |
| trang mini app | /profile/upgrade | đã đi (có chặn gói) | →/v2/profile/upgrade «Nâng cấp gói Nâng cấp gói Gói hiện tại Premium Các gói Miễn phí Miễn phí Không giới hạn số tin Quản lý tin/kh…» |
| trang mini app | /xbroker/:id | chưa đi | thiếu dữ liệu mẫu để điền tham số (không có yêu cầu liên môi giới / deal / mẫu tuỳ chỉnh) |
| trang mini app | /help | đã đi | →/v2/help «Hướng dẫn Hướng dẫn Bốn việc thường làm 1 Thêm căn Gửi tin đăng và ảnh cho bot; bot tách thông tin và báo phầ…» |
| trang mini app | /tools | đã đi | →/v2/tools «Công cụ Công cụ Mẫu tin nhắn 4 mẫu có sẵn · 1 mẫu riêng Bài đăng sẵn Bài đăng của các căn đang cho thuê, sao …» |
| trang mini app | /tools/marketing | đã đi | →/v2/tools/marketing «Bài đăng sẵn Bài đăng sẵn 2 căn · 0 đã có bài tiếng Việt 12tr /tháng 2PN · SEED1 Hải Châu Chưa có bài Tạo bài…» |
| trang mini app | /tools/templates | đã đi | →/v2/tools/templates «Mẫu tin nhắn Mẫu tin nhắn Chưa chọn khách Chỗ trống sẽ để [ ]. Bấm để chọn khách hoặc căn. Mẫu có sẵn 4 Chào …» |
| trang mini app | /tools/templates/new | đã đi | →/v2/tools/templates/new «Thêm mẫu Thêm mẫu Tên mẫu bắt buộc 0/60 Nội dung bắt buộc 0/2.000 Chèn chỗ trống Tên khách Tên bạn Số phòng K…» |
| trang mini app | /tools/templates/:id/edit | đã đi | →/v2/tools/templates/tpl:cbe335677b9c/edit «Sửa mẫu Sửa mẫu Mẫu thử Tên mẫu bắt buộc 7/60 Nội dung bắt buộc 55/2.000 Chèn chỗ trống Tên khách Tên bạn  |
| trang mini app | /tools/templates/:key | đã đi | →/v2/tools/templates/greet «Chi tiết mẫu Chi tiết mẫu Không tìm thấy mẫu này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăn…» |
| thao tác Chromium | danh sách căn → mở chi tiết | đã đi | 3 thẻ; bấm thẻ đầu → /v2/listings/tg%3A7dd1dee7f57f |
| thao tác Chromium | chọn nhiều căn → chọn khách → xem lại → gửi | đã đi | đi hết 3 chạm; trang xem lại /v2/send/review; chữ trao ra=2 đoạn, 2 share API |
| thao tác Chromium | form THÊM khách → lưu | đã đi | 5 ô nhập; khách đã vào DB; sau lưu → /v2/clients/new |
| thao tác Chromium | form SỬA căn → lưu | đã đi | 17 ô; giá mới đã vào DB; sau lưu → /v2/listings/tg:4d891788f965/edit |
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
| lệnh bot | /huy | đã đi (không phản hồi) | 0 tin: |
| lệnh bot | /thongbao | đã đi | 1 tin: 🔔 <b>Thông báo của anh:</b> • Lead phù hợp: ✅ Bật • Chất lư… |
| lệnh bot | /moi | đã đi | 1 tin: 🎁 <b>Mời bạn dùng TrueNest</b> Mỗi người bạn mời nhập <b>5 … |
| web API | xin nâng gói (premium/request) | lỗi | 409 {"error": "already_premium", "error_vi": "Anh đang dùng Premium rồi."} |
| web API | bắt đầu thử cá nhân (premium/trial) | lỗi | 409 {"error": "already_premium", "error_vi": "Anh đang dùng Premium rồi."} |

Tiền tố nút CHƯA bấm được (116): amt:, batch:done, batch:more, buf:done, buf:more, cfm:add_hl:, cfm:area:, cfm:edit:, cfm:hl_done:, cfm:save:, client:broadcast:, client:manual:, client:send:, client:setgender:, client:seturg:, clientadd:skipphone, clientadd:urg:, clients:bedpick:, clients:extrareq:skip:, clients:fix:, clients:fixchoice:, clients:fixpage:, clients:fixval:, clients:reqarea:, clients:reqbed:, del:, delok:, drafts:resume, dup:, ed:, editval:, enrich:back, enrich:done, enrich:later, enrich:more, enrich:next, enrich:page:, enrich:skip, enrich:start, enrich:t:, eve:, guided:amen:, guided:badd, guided:bback, guided:bset:, guided:nophoto, guided:sback, guided:skip, guided:sset:, guided:sset:custom, guided:wback, guided:wset:, imgdup:, mc:, menu:deals, menu:match, menu:premium, menu:profile, menu:templates, menu:viewings, menu:write, ml:, mreq:close:, mresp:accept:, mresp:back:, mresp:cancel, mresp:connect:, mresp:decline:, mresp:msg:, mresp:view:, onboard2:pronoun:, onboard2:skip_phone, onboard:dname:, onboard:pronoun:, onboard:skip_phone, paste:, pay:confirm:, pay:receipt_no, pay:receipt_yes, pay:reject:, pick:, postdesc:, postdescok:, postregen:, postregenok:, postset:lvl:, postset:open, postset:sw:, premium:paid, premium:paid:, premium:plans, premium:trial, premium:want:, qdetail:, qrented:, referral:, refresh:, rented:, rf:, rpt:dismiss:, rpt:page:, rpt:pen:, rpt:unpen:, st:, stale:, stray:new, stray:yes, write:, write:new, writeaddlang:, writecopy:, writeedit:, writegenlang:, writelang:, writelpage:, writeview:

### Gói Đang dùng thử (thiết lập: start_personal_trial -> {'kind': 'started', 'trial_ends_at': 1794182400.0}; gói thật lúc chạy web=premium, sau khi duyệt nút bot=premium)
| loại | đã đi | chặn theo gói | lỗi | chưa đi | tổng dòng |
|---|---|---|---|---|---|
| lệnh bot | 23 | 0 | 0 | 0 | 23 |
| nút bot | 173 | 0 | 0 | 0 | 173 |
| web API | 39 | 0 | 1 | 0 | 40 |
| trang khách /s/ | 3 | 0 | 1 | 0 | 4 |
| trang mini app | 36 | 0 | 0 | 1 | 37 |
| thao tác Chromium | 6 | 0 | 0 | 0 | 6 |
- Lệnh bot đăng ký: 23; tiền tố nút (callback) trong on_callback: 170, đã bấm ít nhất một nút thuộc 54; tuyến mini app khai báo: 37 (đi 36).

| loại | mục | kết quả | chi tiết / lỗi |
|---|---|---|---|
| bot | Thêm căn (dán chữ+ảnh, trả lời câu hỏi) | đã đi | căn tg:752852f65dfc status=submitted |
| web API | GET hôm nay | đã đi | 200 {"registered": true, "date": "2026-10-26", "viewings": [], "followups": [], "today_items": [{"kind": "missing_info", "label": "2 căn thiếu thông t |
| web API | GET danh sách căn | đã đi | 200 {"items": [{"id": "tg:752852f65dfc", "title": "2PN · Hải Châu", "price": "22tr", "price_vnd": 22000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", |
| web API | GET chi tiết căn | đã đi | 200 {"id": "tg:752852f65dfc", "title": "2PN · Hải Châu", "price": "22tr", "price_vnd": 22000000.0, "bedrooms": 2.0, "bedroom_label": "2PN", "area_m2": |
| web API | GET mã trường (listing-codes) | đã đi | 200 {"fields": {"amenities": {"pool": {"vi": "Hồ bơi", "en": "Pool", "ko": "수영장", "zh": "游泳池", "ru": "бассейн"}, "gym": {"vi": "Gym", "en": "Gym", "ko |
| web API | GET tuỳ chọn khu vực | đã đi | 200 {"districts": ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"], "wards": [{"name": "Hải Châu", "districts" |
| web API | THÊM ẢNH qua web (POST /api/photos, PNG 1x1) | đã đi | 201 {"url": "/media/82ab4654a73449a4883472df3a73c93c.png", "thumbnail_url": "/media/82ab4654a73449a4883472df3a73c93c.png.thumb.jpg", "dhash": "0000000 |
| web API | THÊM căn (POST /api/listings) | đã đi | 201 {"id": "tg:90ff028aaf54", "status": "draft", "quality_score": 63.0, "missing_fields": [], "photos_deep_link": null, "listing": {"id": "tg:90ff028a |
| web API | SỬA căn (PUT giá) | đã đi | 200 {"updated": ["price_vnd"], "listing": {"id": "tg:90ff028aaf54", "title": "2PN · ADDED", "price": "10,5tr", "price_vnd": 10500000.0, "bedrooms": 2. |
| web API | đổi trạng thái → đã thuê | đã đi | 200 {"status": "rented", "offer_deal": true} |
| web API | làm mới tin (refresh available) | đã đi | 200 {"ok": true, "status": "available", "age_days": 0.0, "freshness_emoji": "🟢", "freshness_label": "Mới", "velocity_flagged": false, "warning_vi": "C |
| web API | GET bài đăng của căn | đã đi | 200 {"lang": "vi", "text": "🏠 Cho thuê căn hộ 2PN — ADDED, Sơn Trà\n💰 10.500.000đ/tháng · cọc 1 tháng · thuê tối thiểu 6 tháng\n📍 Sơn Trà\n🛏️ 2PN · 🛁  |
| web API | GET khách hợp với căn | đã đi | 200 {"count": 0, "total": 0, "items": [], "include_stale": false, "hidden_draft_count": 0, "hidden_stale_count": 0, "hidden_budget_floor_count": 0} |
| web API | XOÁ căn (status=deleted) | đã đi | 200 {"status": "deleted", "offer_deal": false} |
| web API | THÊM khách | đã đi | 201 {"id": "cli:cf6212d6f108", "client": {"id": "cli:cf6212d6f108", "name": "Minh", "phone": "0902222222", "phone_text": "0902222222", "status": "new" |
| web API | GET danh sách khách | đã đi | 200 {"clients": [{"id": "cli:42679e005036", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "ur |
| web API | GET chi tiết khách | đã đi | 200 {"id": "cli:42679e005036", "name": "Lan", "phone": "0901111111", "phone_text": "0901111111", "status": "new", "status_vi": "Mới", "urgency": "norm |
| web API | SỬA khách | đã đi | 200 {"updated": ["budget_max"], "ask_commission": false, "client": {"id": "cli:42679e005036", "name": "Lan", "phone": "0901111111", "phone_text": "090 |
| web API | ghi chú khách | đã đi | 200 {"ok": true} |
| web API | GET căn hợp với khách | đã đi | 200 {"client": {"id": "cli:42679e005036", "name": "Lan", "budget_min": null, "budget_max": 14000000.0, "bedrooms": 2.0, "accepted_bedrooms": [2], "dis |
| web API | ĐẶT lịch xem | đã đi | 201 {"id": "vw:9b9db359a54b", "scheduled_at": 1795143600.0, "warnings": []} |
| web API | GET lịch xem | đã đi | 200 {"viewings": [{"id": "vw:9b9db359a54b", "client_id": "cli:42679e005036", "client_name": "Lan", "listing_ids": ["tg:752852f65dfc"], "scheduled_at": |
| web API | GHI hoa hồng (deal) | đã đi | 201 {"id": "deal:36415e023da4", "commission_vnd": 5000000.0, "fee": {"platform_fee_vnd": 1000000, "paid": false, "bank": "", "momo": "", "transfer_not |
| web API | GET deal | đã đi | 200 {"month_total": 5000000, "fee_paid_vnd": 0, "fee_owed_vnd": 1000000, "month": "2026-10", "closed": [], "negotiating": [{"id": "deal:36415e023da4", |
| web API | SỬA deal | đã đi | 200 {"id": "deal:36415e023da4", "commission_vnd": 6000000.0, "platform_fee_vnd": 1200000, "closed_at": 1792972800.0, "notes": "", "fee_paid": false, " |
| web API | xem trước gửi khách | đã đi | 200 {"text": "Chào Lan! Em có 2 căn hợp với nhu cầu của anh/chị đây ạ:\n\n1. 🏠 2PN SEED0, Sơn Trà, 9tr/tháng\n 📐 60m², nội thất đầy đủ\n2. 🏠 2PN SEED1 |
| web API | GỬI khách → tạo trang chia sẻ | đã đi | 200 {"token": "RTbX1j8lD_cg", "url": "https://share.example.test/s/RTbX1j8lD_cg", "listing_count": 2, "message": "Chào Lan! Em có 2 căn hợp với nhu cầ |
| web API | GET trang đã chia sẻ | đã đi | 200 {"shares": [{"token": "RTbX1j8lD_cg", "title": "Căn cho Lan", "client_id": "cli:42679e005036", "listing_count": 2, "view_count": 0, "booking_count |
| trang khách /s/ | mở trang chia sẻ công khai | đã đi | 200 42001 byte; có giá=True |
| trang khách /s/ | đổi 4 ngôn ngữ | đã đi | en:200 ko:200 zh:200 ru:200 |
| trang khách /s/ | khách đặt lịch xem trên trang | đã đi | 200 {"ok": true, "booking_id": "sb:9583ce19ef37", "viewing_id": "vw:e2e833568f27", "message": "Yêu cầu đã được gửi."} |
| trang khách /s/ | khách báo tin sai | lỗi | 400 {"error": "invalid_reason", "error_vi": "Lý do không hợp lệ.", "message": "Lý do không hợp lệ."} |
| web API | GET đặt lịch từ trang chia sẻ | đã đi | 200 {"items": [{"id": "sb:9583ce19ef37", "token": "RTbX1j8lD_cg", "link": "https://share.example.test/s/RTbX1j8lD_cg", "listing_id": "tg:3be101f8f3e7" |
| web API | GET hồ sơ | đã đi | 200 {"name": "Sim 551003", "phone": "0905123456", "zalo": "", "facebook": "", "pronoun": "anh", "address": "anh", "tier": "premium", "tier_expires_at" |
| web API | SỬA hồ sơ | đã đi | 200 {"ok": true} |
| web API | GET gói (premium/status) | đã đi | 200 {"tier": "premium", "tier_expires_at": null, "trial_available": false, "pending": null, "trials": {"xbroker_match": {"remaining": -1, "limit": 3}} |
| web API | GET giới thiệu | đã đi | 200 {"link": "", "invited": 0, "qualified": 0, "needed": 3, "reward_months_active": 0, "max_stack": 3} |
| web API | GET tuỳ chọn thông báo | đã đi | 200 {"prefs": [{"key": "notify_match", "label": "🎯 Lead phù hợp", "enabled": true}, {"key": "notify_quality", "label": "📉 Chất lượng tin", "enabled":  |
| web API | GET mẫu tin nhắn | đã đi | 200 {"items": [{"key": "chao", "id": null, "builtin": true, "name": "👋 Chào khách mới", "title": "Chào khách mới", "content": "Chào {client_name}! Em  |
| web API | THÊM mẫu tin | đã đi | 201 {"item": {"key": "tpl:93cbec7ac4da", "id": "tpl:93cbec7ac4da", "builtin": false, "name": "Mẫu thử", "title": "Mẫu thử", "content": "Chào {client_n |
| web API | GET cài đặt bài đăng | đã đi | 200 {"settings": {"location_level": "full", "show_deposit": true, "show_costs": true, "show_terms": true, "show_phone": true}} |
| web API | GET tin lưu (posts) | đã đi | 200 {"items": [{"listing_id": "tg:71723a56c63c", "title": "2PN · SEED1", "price": "12tr", "price_vnd": 12000000.0, "district": "Hải Châu", "cover": nu |
| web API | GET liên kết môi giới (xbroker) | đã đi | 200 {"requests": [], "trial": {"allowed": true, "remaining": -1, "required_tier": "premium", "upgrade_text": "Nâng gói Premium"}} |
| trang mini app | /listings/new | đã đi | →/v2/listings/new «Thêm căn Thêm căn Ảnh (bắt buộc) Ảnh căn 0/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Cần có ít nhất 1 ảnh để lưu tin.…» |
| trang mini app | /listings/:id/edit | đã đi | →/v2/listings/tg:752852f65dfc/edit «Sửa căn Sửa căn 2PN · Hải Châu Ảnh (bắt buộc) Ảnh căn 1/20 Mỗi ảnh tối đa 10 MB. Thêm ảnh Ảnh Telegram chưa c…» |
| trang mini app | /clients/new | đã đi | →/v2/clients/new «Thêm khách Thêm khách Dán tin khách Đọc tin Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính…» |
| trang mini app | /clients/:id/edit | đã đi | →/v2/clients/cli:42679e005036/edit «Sửa khách Sửa khách Lan Liên hệ Tên khách bắt buộc Số điện thoại không bắt buộc Giới tính không bắt buộc Nam …» |
| trang mini app | /viewings/new | đã đi | →/v2/viewings/new «Đặt lịch xem Đặt lịch xem Khách Khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm khách mới Hoặc gõ…» |
| trang mini app | /deals/new | đã đi | →/v2/deals/new «Ghi nhận hoa hồng Ghi nhận hoa hồng Khách Khách Chọn khách… Lan · 0901111111 Minh · 0902222222 + Thêm khách m…» |
| trang mini app | /profile/edit | đã đi | →/v2/profile/edit «Sửa hồ sơ Sửa hồ sơ Tên, số điện thoại và Zalo hiện trên trang chia sẻ cho khách. Tên và cách xưng hô Tên hiể…» |
| trang mini app | / | đã đi | →/v2/ «TrueNest 5 Chào 551003 Thứ Hai, 26/10 · Gói Premium Hôm nay 2 căn thiếu thông tin Xem tất cả Điều hướng Dashb…» |
| trang mini app | /welcome | đã đi | →/v2/welcome «Chào mừng Chào mừng Không tìm thấy mục này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăng nhập…» |
| trang mini app | /dashboard | đã đi | →/v2/dashboard «Dashboard Dashboard Hôm nay Hôm nay chưa có buổi xem nào. Lịch xem 2 sắp tới Tin cũ 0 cần làm mới Theo dõi 0 …» |
| trang mini app | /listings | đã đi | →/v2/listings «Căn hộ Căn hộ Quản lý căn Trang đã chia sẻ Bài đăng sẵn Chọn để gửi Còn trống Nuôi thú cưng Đã thuê 3 căn Thê…» |
| trang mini app | /listings/:id/clients | đã đi | →/v2/listings/tg:752852f65dfc/clients «Khách hợp với căn Chưa có khách phù hợp Căn có giá, diện tích và số phòng ngủ đầy đủ sẽ khớp với nhiều khách …» |
| trang mini app | /listings/:id | đã đi | →/v2/listings/tg:752852f65dfc «2PN · Hải Châu 46 1 Điểm AI 46 22tr/tháng Đã thuê Gọi Sửa Bài đăng Thông số Phòng ngủ 2PN Phòng tắm 2 WC Diện…» |
| trang mini app | /clients | đã đi | →/v2/clients «Khách Khách Quản lý khách Lịch xem Deal và hoa hồng Khách 2 đang theo dõi Khách gấp 0 không có khách gấp Có l…» |
| trang mini app | /clients/:id | đã đi | →/v2/clients/cli:42679e005036 «Lan Khách L Đã thuê Ngân sách thuê / tháng ≤ 14 tr Hải Châu 0901111111 Gọi Ngôn ngữ: Tiếng Việt Lịch xem 2 đã…» |
| trang mini app | /viewings | đã đi | →/v2/viewings «Lịch xem Lịch xem Chờ xác nhận 1 khách đặt, chờ anh Hôm nay 0 chưa có lịch 7 ngày tới 0 buổi sắp tới 2 lịch s…» |
| trang mini app | /deals | đã đi | →/v2/deals «Hoa hồng Hoa hồng Ghi nhận hoa hồng Tổng hoa hồng mọi deal · tháng 10/2026 6tr Phí sàn đã trả 0tr 0 deal · ho…» |
| trang mini app | /deals/:id | đã đi | →/v2/deals/deal:36415e023da4 «Sửa hoa hồng Sửa hoa hồng L Lan 2PN · Hải Châu · 26/10 Thông tin deal Hoa hồng nhận được (đồng) Ngày chốt Ghi…» |
| trang mini app | /shares | đã đi | →/v2/shares «Trang đã chia sẻ Trang đã chia sẻ Trang 1 đang mở Lượt xem 5 tất cả trang Đặt lịch 1 từ khách xem trang 1 tra…» |
| trang mini app | /xbroker | đã đi | →/v2/xbroker «Liên kết broker Liên kết broker Chưa có yêu cầu nào Bot sẽ nhắn khi có yêu cầu khớp với căn đang có, nếu bật …» |
| trang mini app | /profile | đã đi | →/v2/profile «Hồ sơ Hồ sơ 5 Sim 551003 Gói Premium 0905123456 Điểm uy tín 82 /100 Tin đầy đủ (60%) 70% Độ mới của tin (40%)…» |
| trang mini app | /send/clients | đã đi | →/v2/listings «Chọn khách» |
| trang mini app | /send/review | đã đi | →/v2/listings «Xem lại» |
| trang mini app | /clients/:id/matches | đã đi | →/v2/clients/cli:42679e005036/matches «Căn hợp với khách Căn hợp với khách L Lan 2PN 0 căn khớp 0 đã chọn — khớp cao nhất Chưa có căn khớp Thử nới t…» |
| trang mini app | /listings/:id/post | đã đi | →/v2/listings/tg:752852f65dfc/post «Bài đăng Bài đăng 2PN · Hải Châu 22tr/tháng · Hải Châu Tiếng Việt English chưa có 한국어 chưa có 中文 chưa có Русс…» |
| trang mini app | /settings | đã đi (có chặn gói) | →/v2/settings «Cài đặt Cài đặt Cài đặt Cài đặt thông báo Bài đăng hiện gì Nâng cấp gói» |
| trang mini app | /settings/post | đã đi | →/v2/settings/post «Bài đăng hiện gì Bài đăng hiện gì Địa chỉ Chỉ quận Quận + phường Thêm tên đường Đầy đủ Hiển thị Cọc và thuê t…» |
| trang mini app | /profile/notifications | đã đi | →/v2/profile/notifications «Thông báo Thông báo 7/7 đang bật Đang bật 7 Đã tắt 0 Loại thông báo Lead phù hợp Khi có khách của broker khác…» |
| trang mini app | /profile/upgrade | đã đi (có chặn gói) | →/v2/profile/upgrade «Nâng cấp gói Nâng cấp gói Gói hiện tại Premium Các gói Miễn phí Miễn phí Không giới hạn số tin Quản lý tin/kh…» |
| trang mini app | /xbroker/:id | chưa đi | thiếu dữ liệu mẫu để điền tham số (không có yêu cầu liên môi giới / deal / mẫu tuỳ chỉnh) |
| trang mini app | /help | đã đi | →/v2/help «Hướng dẫn Hướng dẫn Bốn việc thường làm 1 Thêm căn Gửi tin đăng và ảnh cho bot; bot tách thông tin và báo phầ…» |
| trang mini app | /tools | đã đi | →/v2/tools «Công cụ Công cụ Mẫu tin nhắn 4 mẫu có sẵn · 1 mẫu riêng Bài đăng sẵn Bài đăng của các căn đang cho thuê, sao …» |
| trang mini app | /tools/marketing | đã đi | →/v2/tools/marketing «Bài đăng sẵn Bài đăng sẵn 2 căn · 0 đã có bài tiếng Việt 12tr /tháng 2PN · SEED1 Hải Châu Chưa có bài Tạo bài…» |
| trang mini app | /tools/templates | đã đi | →/v2/tools/templates «Mẫu tin nhắn Mẫu tin nhắn Chưa chọn khách Chỗ trống sẽ để [ ]. Bấm để chọn khách hoặc căn. Mẫu có sẵn 4 Chào …» |
| trang mini app | /tools/templates/new | đã đi | →/v2/tools/templates/new «Thêm mẫu Thêm mẫu Tên mẫu bắt buộc 0/60 Nội dung bắt buộc 0/2.000 Chèn chỗ trống Tên khách Tên bạn Số phòng K…» |
| trang mini app | /tools/templates/:id/edit | đã đi | →/v2/tools/templates/tpl:93cbec7ac4da/edit «Sửa mẫu Sửa mẫu Mẫu thử Tên mẫu bắt buộc 7/60 Nội dung bắt buộc 55/2.000 Chèn chỗ trống Tên khách Tên bạn  |
| trang mini app | /tools/templates/:key | đã đi | →/v2/tools/templates/greet «Chi tiết mẫu Chi tiết mẫu Không tìm thấy mẫu này Mục này có thể đã bị xoá hoặc không thuộc tài khoản đang đăn…» |
| thao tác Chromium | danh sách căn → mở chi tiết | đã đi | 3 thẻ; bấm thẻ đầu → /v2/listings/tg%3A752852f65dfc |
| thao tác Chromium | chọn nhiều căn → chọn khách → xem lại → gửi | đã đi | đi hết 3 chạm; trang xem lại /v2/send/review; chữ trao ra=2 đoạn, 2 share API |
| thao tác Chromium | form THÊM khách → lưu | đã đi | 5 ô nhập; khách đã vào DB; sau lưu → /v2/clients/new |
| thao tác Chromium | form SỬA căn → lưu | đã đi | 17 ô; giá mới đã vào DB; sau lưu → /v2/listings/tg:3be101f8f3e7/edit |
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
| lệnh bot | /huy | đã đi (không phản hồi) | 0 tin: |
| lệnh bot | /thongbao | đã đi | 1 tin: 🔔 <b>Thông báo của anh:</b> • Lead phù hợp: ✅ Bật • Chất lư… |
| lệnh bot | /moi | đã đi | 1 tin: 🎁 <b>Mời bạn dùng TrueNest</b> Mỗi người bạn mời nhập <b>5 … |
| web API | xin nâng gói (premium/request) | đã đi | 200 {"id": "pr:147c92e1067e", "tier": "premium"} |
| web API | bắt đầu thử cá nhân (premium/trial) | lỗi | 409 {"error": "trial_used", "error_vi": "Anh đã dùng lượt thử cá nhân rồi."} |

Tiền tố nút CHƯA bấm được (116): amt:, batch:done, batch:more, buf:done, buf:more, cfm:add_hl:, cfm:area:, cfm:edit:, cfm:hl_done:, cfm:save:, client:broadcast:, client:manual:, client:send:, client:setgender:, client:seturg:, clientadd:skipphone, clientadd:urg:, clients:bedpick:, clients:extrareq:skip:, clients:fix:, clients:fixchoice:, clients:fixpage:, clients:fixval:, clients:reqarea:, clients:reqbed:, del:, delok:, drafts:resume, dup:, ed:, editval:, enrich:back, enrich:done, enrich:later, enrich:more, enrich:next, enrich:page:, enrich:skip, enrich:start, enrich:t:, eve:, guided:amen:, guided:badd, guided:bback, guided:bset:, guided:nophoto, guided:sback, guided:skip, guided:sset:, guided:sset:custom, guided:wback, guided:wset:, imgdup:, mc:, menu:deals, menu:match, menu:premium, menu:profile, menu:templates, menu:viewings, menu:write, ml:, mreq:close:, mresp:accept:, mresp:back:, mresp:cancel, mresp:connect:, mresp:decline:, mresp:msg:, mresp:view:, onboard2:pronoun:, onboard2:skip_phone, onboard:dname:, onboard:pronoun:, onboard:skip_phone, paste:, pay:confirm:, pay:receipt_no, pay:receipt_yes, pay:reject:, pick:, postdesc:, postdescok:, postregen:, postregenok:, postset:lvl:, postset:open, postset:sw:, premium:paid, premium:paid:, premium:plans, premium:trial, premium:want:, qdetail:, qrented:, referral:, refresh:, rented:, rf:, rpt:dismiss:, rpt:page:, rpt:pen:, rpt:unpen:, st:, stale:, stray:new, stray:yes, write:, write:new, writeaddlang:, writecopy:, writeedit:, writegenlang:, writelang:, writelpage:, writeview:
