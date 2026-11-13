# Tự thử bot môi giới — 10 phút (6/11/2026)

Thử trên điện thoại, với tài khoản môi giới của bạn, sau khi mình báo đã deploy bản cuối.
Bài mẫu là chữ bịa, số điện thoại giả. Mỗi mục ghi: làm gì → phải thấy gì. Thấy khác thì chụp màn hình, ghi số mục.

## 1. Dán bài + ảnh (2 phút)
Dán bài dưới, rồi gửi 2–3 ảnh bất kỳ (gửi chung một lần).

> Cho thuê căn hộ 2PN đường Võ Nguyên Giáp, Sơn Trà, giá 12tr/tháng, full nội thất, trống từ 15/11, liên hệ 0900000000

- Trong ~2 giây sau ảnh: thấy "Đã nhận ảnh, em đang đọc tin…".
- Trong ~10 giây: thẻ tóm tắt, đúng 2PN, 12tr, Võ Nguyên Giáp, 15/11, đủ số ảnh.
- Bấm "Đúng rồi, lưu tin" → lưu được.

## 2. Album trước, chữ sau (2 phút) — lỗi vừa sửa hôm nay
Gửi 3 ảnh trước (một lần), rồi NGAY sau đó dán:

> Cho thuê studio đường Hồ Nghinh, Sơn Trà, giá 5,9tr, trống ngay, liên hệ 0900000000

- Thấy "Đã nhận ảnh…" ngay khi gửi chữ (không có câu "Đang đợi ảnh").
- Thẻ tóm tắt tới trong ~10 giây, một căn duy nhất, đủ 3 ảnh.

## 3. Bổ sung bằng cách trả lời thẻ (1 phút)
Vuốt trả lời thẻ ở mục 2, gõ: `có máy giặt, cọc 1 tháng`
- Bot cập nhật đúng căn đó, không coi là bài mới.

## 4. Forward từ nhóm/kênh (2 phút) — lỗi vừa sửa hôm nay
Chọn một nhóm hoặc kênh Telegram có bài cho thuê mà ảnh và chữ là hai tin riêng.
Forward album ảnh vào bot, rồi forward phần chữ của cùng bài.
- Một căn duy nhất có đủ ảnh + chữ. Không có câu "Ảnh này cho tin…".
- Nếu bài giống căn bạn đã lưu: bot hỏi trùng SAU khi đã ghép (thẻ có ảnh), có nút "Cập nhật căn cũ".

## 5. Gửi lại bài đã có (1 phút)
Dán lại nguyên bài ở mục 1 (kèm 1 ảnh).
- Bot báo "có vẻ giống tin 2PN · Võ Nguyên Giáp…", có 3 nút: Xem tin cũ / Vẫn tạo tin mới / Cập nhật căn cũ.
- Không bấm gì: sau 10 phút bot nhắc một lần, có nêu tên bài.

## 6. Tin không phải cho thuê (1 phút)
Gõ: `Mình cần tìm thuê căn 2PN Sơn Trà khoảng 10tr`
- Bot nhận ra là nhu cầu tìm nhà, mời "Thêm khách". Không tạo căn.

## 7. Mở mini app (1 phút)
Mở mini app → Quản lý căn.
- Thấy các căn vừa lưu, ảnh hiện đúng, giá đúng.

## Sau khi thử
Gõ /huy nếu còn thẻ đang chờ. Báo mình các mục sai (số mục + ảnh chụp). Mình sẽ dọn dữ liệu thử.
