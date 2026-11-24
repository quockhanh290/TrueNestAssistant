# Mẫu /kho kiểu v3 (23/11/2026) — chờ Khanh duyệt

Mẫu tĩnh, không phải code sản phẩm, không gọi mạng. Giữ nguyên bố cục thông tin của K3c (`ui/mock-kho-2026-11-18/`) và cách hiện nhiều giá đã duyệt 23/11 (`ui/mock-kho-gia-2026-11-22/`); chỉ đổi diện mạo sang v3: nền kem, nút cam đất sét (bộ `cl`), dòng danh sách kiểu chat, giá bằng Space Grotesk.

Mở: `index.html?scheme=light|dark&lang=vi|en|ko&screen=home|list|filter|detail|sheet|compare&state=data|loading|empty|error` (thêm `bare=1` để bỏ thanh điều khiển mẫu). Chạy từ gốc repo: `python -m http.server`, rồi `/ui/mock-kho-v3-2026-11-23/index.html`. Chụp ảnh: `python shoot.py` (ra thư mục `png/`, 390x844, scale 2). Màu chỉ đi qua `webapp/static/v3/tokens.css`; quét `#hex` trong html/css/js/py của thư mục này: 0 kết quả.

## Các màn (ảnh trong `png/`, tên `NN-tên-light|dark.png`)

| Ảnh | Câu hỏi chính | Hành động chính | Chạm từ trang chủ |
|---|---|---|---|
| 01-home (sáng/tối) | Kho có bao nhiêu căn, giá khu thế nào | Xem tất cả 23 căn | 0 |
| 02-list (sáng/tối) | Có căn nào hợp | Chạm một dòng | 1 |
| 03/04/05 loading, empty, error (sáng) | Trạng thái | Thử lại / Xóa bộ lọc | 1 |
| 06-filter-sheet (sáng/tối) | Lọc thế nào | Xem kết quả (6) | 2 |
| 07-detail (sáng/tối) | Giá + liên hệ ngay khung đầu, không cuộn | Xin xem (nút đáy) | 2 |
| 08-detail-price-sheet (sáng/tối) | Căn này rao ở những giá nào | Đóng | 3 |
| 09a-specs, 09b-market-map (sáng/tối) | Thông số, tiện ích, giá so với khu, khu vực | Xin xem | 2 (cuộn) |
| 10-compare (sáng/tối) | So 3 căn | (không có nút đáy) | 3 |
| 11a-list-en, 11b-detail-en (sáng) | Bản tiếng Anh | như trên | |
| 12-list-ko (sáng) | Bản tiếng Hàn | | |

09 tách làm hai ảnh (a, b) vì trang dài hơn một khung nhìn.

## Dữ liệu thật và giả định

- **Thật:** 6 tin RID từ `ui/mock-renter-2026-11-08/_base/data.js` (L1, L2, L7, L3, L8, L4): loại, PN, diện tích, giá, quận/phường, số ảnh, tiện ích, ảnh thật trong `_base/img/`. Ảnh chỉ từ các tin này; tin L5 và L6 bị loại vì ảnh của chúng là ảnh mẫu vẽ sẵn (nền xanh chữ "Phòng khách"), không phải ảnh thật.
- **Giả định:** (1) nhiều giá: L1 thêm giá 13,5tr (3 tin), L2 thêm 18,5tr (2 tin) và 175tr (1 tin, nhãn "có thể sai"); (2) thông số L2 còn thiếu trong data: hợp đồng tối thiểu 6 tháng, cọc 2 tháng, phí quản lý 450k, ban công Đông Nam; (3) so giá với khu: P25 15,5tr, trung vị 18,5tr, P75 21tr, n=14 (17,5 thấp hơn 5,4% so với 18,5, ghi 5%); (4) bảng giá theo quận ở trang chủ và con số "23 căn" ("9 of 23" lấy từ chú thích data.js); (5) tên môi giới là tên bịa (Lan, Khôi, Thảo, Nam...), không in số điện thoại; (6) ô bản đồ chỉ là hộp màu token ghi "bản đồ phường".
- Địa chỉ chỉ ghi phường, quận, không bao giờ ghi đường.
- Bản dịch en và ko do tôi tự dịch: **bản dịch chưa soát**. Tên quận tiếng Hàn tự phiên âm.

## Khác gì /kho hiện tại

- Nền kem + cam đất sét thay bộ màu cũ; chữ Be Vietnam Pro, giá và số Space Grotesk (tabular-nums).
- Danh sách thành một khối bo góc, dòng kiểu chat: ảnh vuông bên trái, ba dòng chữ, cột phải giá + nhãn + ngày; không còn huy hiệu ảnh chồng góc nhiều tầng.
- Chi tiết: ảnh 4:3 bo góc nằm trong lề trang (trước là ảnh tràn), giá + dòng "Rao ở N mức giá" ngay dưới ảnh, nút Xin xem là nút đáy tự vẽ rộng hết khung.
- Thông số thành lưới 2 cột có icon nền màu nhấn; điểm nổi bật thành chip cam nhạt; thanh vị trí giá trong khoảng P25–P75.
- Không có thanh tab đáy, không có nút nổi.

## Câu hỏi cho Khanh (tối đa 4)

1. Trang chủ có hero cam đặc to (số 23 cỡ 52px) như ảnh 01, hay thu nhỏ thành một dòng "23 căn · cập nhật hôm nay" để 3 căn mới nhất lên cao hơn? Ví dụ: hiện ảnh 01, căn đầu tiên bắt đầu ở khoảng 480px tính từ trên; bản thu nhỏ đưa nó lên ~200px.
2. Dòng "Rao ở 3 mức giá · Xem tất cả" ở chi tiết (ảnh 07) có đủ nổi, hay muốn đặt ngay trong dòng giá lớn (chạm vào giá mở sheet)?
3. Nhãn "Giá tốt nhất" xanh lá cạnh giá ở cả danh sách lẫn chi tiết: giữ ở cả hai, hay chỉ ở chi tiết? Ví dụ ảnh 02: hai dòng đầu đều có nhãn, các dòng khác không.
4. Ảnh 4:3 ở chi tiết chiếm ~270px. Có muốn cho vuốt xem nhiều ảnh bằng chấm tròn (bản này chỉ ghi "1/8" ở góc) hay giữ một ảnh đại diện và bấm vào để mở ảnh phóng to?
