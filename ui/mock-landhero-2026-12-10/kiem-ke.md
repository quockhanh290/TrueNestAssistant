# Kiểm kê ảnh màn app trên landing (10/12/2026) — BẢN ĐẦU, chưa đủ

Nhãn: **[đã xác minh]** / **[thiếu bằng chứng]** / **[chưa kiểm]**.

## 1. Đã làm xong (hero)
| Vị trí | Tệp (sáng / tối) | Màn app | Trạng thái |
|---|---|---|---|
| Hero, khung trái f1 | 37abc2afc034 / 659ced455414 | Trang chính v3 (phương án A, Khanh chọn) | [đã xác minh] chụp từ code nhánh HUBSLIM fbed3788 (chưa ở main 01ca13f8), dữ liệu demo |
| Hero, khung giữa f2 | 8da51d05fe1a / 73a2d971fb7f | Trang khách /s/ chi tiết căn Sea Breeze Tower, nút «Thêm vào danh sách» | [đã xác minh] chụp lại từ main 01ca13f8; /s/ nay có thanh «Danh sách xem» + nút Thêm vào danh sách, ảnh nhỏ, «Khớp: …» |
| Hero, khung phải f3 | c1c855913e78 / 01f5a774c89e | Căn phù hợp với khách, đã chọn 3, nút «Gửi 3 căn cho Emma Wilson» | [đã xác minh] chụp từ main 01ca13f8 |
Đáy: dải 18px + thanh home indicator, nút không chạm bo góc khung ở 390 và 1440 (xem ảnh 31-48).

## 2. Còn lại trên landing — [chưa kiểm]
- `index.html` còn 1 cặp ảnh khác: `c7466ed7d1f3` / `ee606bdeb941` (Dashboard, lớp `.shot2` trong khối demo). Chưa chụp lại từ main để so; ảnh cũ 480x1009, chưa có dải an toàn đáy.
- 27 khối demo `.dm-phone` (`data-demo`): b4, e12, e12e, inl, k1–k6 (+ bản en), m1a, m1b, m1c, m3, m5, mk, mkho, mkho-en, mq, v1, v2. Dựng bằng HTML + 154 ảnh tham chiếu trong `landing/src/js/home-1.js`, KHÔNG phải ảnh chụp app. Chưa đối chiếu từng khối với app hiện tại. Cần một lượt riêng: dựng từng khối, chụp màn app tương ứng từ main bằng seed_demo, đặt cạnh nhau.
- «Trang Môi giới cá nhân»: chưa tìm thấy trên landing; [chưa kiểm].

## 3. Màn khách trong code (renter) chưa chắc có trên landing — [thiếu bằng chứng, chỉ liệt kê tên tệp]
`webapp/static/v3/`: pages-r3-request (yêu cầu), pages-r3-offers (đề xuất), pages-r3-booked (đã đặt lịch), pages-r3-debrief (sau buổi xem), pages-r3-me, renter3.js, share3.css (trang /s/). Đã chụp 1 màn mới: ảnh 51 (/s/ dạng danh sách, nút «Đặt lịch xem», chuyển Danh sách/Lưới). Chưa chụp: đặt lịch xem, ghim bản đồ, form yêu cầu, ô «Yêu cầu khác», so sánh.

## 4. Đề xuất thêm vào landing (chưa sửa landing; cần Khanh duyệt câu chữ)
1. Trang khách /s/ dạng danh sách + «Danh sách xem»: thêm vào khối khách (k1–k6), cần 1 câu mô tả mới.
2. Trang chính v3 (Hôm nay): khối demo mới ở mục Môi giới, cần câu mô tả mới.
