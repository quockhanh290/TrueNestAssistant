# Landing A7 · B · C (06/12)

Nhánh `claude/bold-cori-ffa0cc`: 59e60037 (A7), ca35290a (B), 43487b5e (C). Chưa gộp main, chưa deploy (staging lẫn prod).
Test landing: `python -m pytest tests/test_landing4.py tests/test_landing_page.py tests/test_landingprice.py -q --timeout 120` → 49 đạt.
Ảnh 390 sáng/tối, Việt/Anh: thư mục `a7/`, `b/`, `c/` cạnh tệp này.

## A7: bước 3 trang khách thuê
- Đã xác minh: bản Việt là câu Khanh duyệt, nguyên văn (test giữ câu này).
- Bản Anh: bản cũ tả màn cũ, dài và không khớp bản Việt, nên dịch lại cả đoạn. **Chờ duyệt:**
  «Choose the times you are free. Ember passes them to the agents and lets you know as soon as a viewing is confirmed.
  With this process, your contact details are shared only with the agent of the home you chose, after they confirm a
  viewing time with you.»

## B: thẻ mẫu trang môi giới cá nhân
Chụp lại từ /m/ thật bằng `ui/mock-landing-2026-11-29/v8/real_mk.py` (dữ liệu mẫu; máy chủ tạm do script tự bật và tự tắt).
| Lỗi | Nhãn | Kết quả |
|---|---|---|
| Chạm dòng 8,5tr lại mở căn 45tr | đã xác minh | Toạ độ chạm đo từ phần tử thật; dòng 28tr mở đúng căn 28tr (test so giá) |
| Thiếu «Căn nổi bật», 19 ≠ 22 | đã xác minh | Khung đầu có «Căn nổi bật 3» và «Các căn còn lại 19», cộng lại đúng 22 |
| Cùng căn, hai địa chỉ | **chưa sửa được ở landing** | Lỗi có thật trong /m/: dòng danh sách in đường + quận («Trần Hưng Đạo, Sơn Trà»), trang chi tiết in phường + thành phố («An Hải, Đà Nẵng») |
| Bản Anh dùng ảnh tiếng Việt | đã xác minh | Kịch bản Anh riêng với 5 ảnh tiếng Anh |
| Khung chat trống khi phát lại | đã xác minh | Đếm số lần đọc rơi vào tab chat: bản cũ 5 lúc phát lần đầu + 9–10 khi phát lại; bản mới 0 + 0, cả 4 bản |
| Nút liên hệ khác /m/ | đã xác minh | Ảnh lấy từ /m/ hiện tại (Gọi · Telegram · Zalo) |
Thêm màn «Căn đã lưu (1)» vào giữa «Danh sách» và bảng căn đã lưu, để chuyển cảnh không bị nhảy.

Lỗi trên /m/ thật, cần phiên app xử lý:
1. Đã xác minh (đọc code + chụp): đường dẫn của dòng (`webapp/broker_page.py`, hàm `_row`) không mang `?lang=en`, nên từ danh sách tiếng Anh chạm vào căn sẽ mở trang chi tiết tiếng Việt. Vì vậy ảnh bản Anh của landing mở trang chi tiết bằng `?lang=en`.
2. Đã xác minh: địa chỉ ở danh sách và trang chi tiết lệch nhau như trong bảng trên. Bản Anh lệch thêm: dòng giữ dấu tiếng Việt, trang chi tiết bỏ dấu. Muốn hai bên giống nhau phải chọn một cách in; việc này cần Khanh quyết.

## C: thẻ «Kết nối mạng lưới môi giới»
| Việc | Nhãn | Kết quả |
|---|---|---|
| Ảnh màn đăng yêu cầu (chụp thật) | đã xác minh | Thẻ khách Lukas với nút «Đăng tìm liên môi giới», chụp trước khi đăng |
| Nút «Mini app» mở thẳng màn đó | đã xác minh | Màn hiện sau khoảng 40–50 ms; chuỗi màn: đăng → Đề xuất nhận được → chọn → đã mở liên hệ → tin bot gửi MG Thu Hà |
| Bản Anh 3 ảnh «Đề xuất nhận được» | **không làm được ở landing** | Đã chụp mini app thật ở tiếng Anh: ba màn vẫn toàn tiếng Việt (`i18n-en.js` có 0 câu của các màn này), thẻ khách in sai «35M – 60M tr». Ảnh bằng chứng: `c/m5x-ban-anh-that-chua-dich.png`. Phải dịch các màn này trong app trước (cần Khanh duyệt câu chữ Anh) |
Độ dài thẻ: khung máy vẫn cao 601 px. Chuỗi mini app thêm 1 màn, thời gian tới màn cuối tăng từ khoảng 13,2 giây lên khoảng 17,4 giây.
Bản Anh của thẻ m5 vẫn như trước: chat tiếng Việt và ảnh mini app tiếng Việt, nay có thêm màn đăng yêu cầu.

## Chưa kiểm
- Chưa deploy staging, chưa đọc lại trên trang thật truenest.vn.
- Chưa mở trên máy thật (iOS/Android).
- Chưa chụp ở khổ 1280.

## Câu mới chờ Khanh duyệt
- Bản Anh bước 3 trang khách thuê (A7, ở trên).
- Nhãn tab bản Anh của thẻ B: «Client view» (bản Việt là «Trang khách mở»).

## Không làm
- E (bảng gói cách A): chờ điều phối báo nhánh đổi gói đã lên staging.
