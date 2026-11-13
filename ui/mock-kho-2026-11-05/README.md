# Mẫu trang kho + dòng vị thế giá S6 (05/11/2026, chờ duyệt)

Mở bằng trình duyệt trực tiếp từ tệp. Thanh chuyển trạng thái nằm ngoài khung điện thoại (không có trong ảnh). Ảnh 390px trong `shots/`, sáng và tối.

## Màn nào trả lời câu hỏi gì
- `kho.html` (trang kho): "Trong kho TrueNest có căn nào khớp yêu cầu của tôi, rẻ nhất là bao nhiêu?" Khung đầu thấy tiêu đề, yêu cầu của khách, 4 căn giá thấp trước và nút đáy. Một hành động chính: nút đáy "Xin xem N căn" (xám khi chưa tích căn nào). Bốn trạng thái: `state=loading|empty|error|expired`; có dữ liệu: `state=data`, `sel=2` là đã tích 2 căn.
- `offers-s6.html` (thẻ căn trang đề xuất): "Căn này đắt hay rẻ so với khu?" Dòng cuối thẻ căn: mũi tên xuống xanh (thấp hơn), dấu bằng xám (gần bằng), mũi tên lên cam (cao hơn); `v=a` có số, `v=b` là "Chưa đủ dữ liệu giá khu này". Không dùng đỏ cho giá cao: khách thuê chỉ cần biết, không cần bị cảnh báo.

## Đếm chạm từ tin bot tới "Xin xem"
Một căn: nút "Xem kho" trong tin 2 giờ (1) → tích căn (2) → "Xin xem 1 căn" (3) = 3 chạm. N căn: N + 2 chạm (tích một lần rồi một nút đáy; không thêm bước xác nhận, giả định luồng đề xuất/đặt lịch có sẵn nhận tiếp).

## Quy ước
Màu chỉ qua `webapp/static/v2/tokens.css` (không mã hex trong tệp mẫu). Phông khai báo lại trong `common.css` với đường dẫn tương đối vì `tokens.css` dùng đường dẫn tuyệt đối `/static/v2/fonts/`. Trang kho không hiện tên hay số môi giới. Tin dưới 50 điểm chất lượng xuống cuối, dưới một đầu mục riêng và mờ nhẹ.

## Bản sửa 05/11 (chủ dự án duyệt mẫu kèm 3 sửa)
Kho có nút đổi danh sách/lưới (`view=list|grid`, nhớ bằng localStorage, có try/catch); lưới 2 cột, ô tích ở góc ảnh. Dòng S6 dùng "giá phổ biến của khu", ±5% là gần bằng. S3b gộp vào tin 2 giờ.
