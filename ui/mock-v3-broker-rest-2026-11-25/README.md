# Ảnh 7 route môi giới v3 chưa có mẫu — chụp từ code thật (25/11/2026)

Đây là ảnh chụp từ code v3 hiện có trên main, chưa phải mẫu vẽ tay: đây chính là giao diện sẽ lên máy. Khung 390×844, bộ màu `cl`, có cả sáng lẫn tối.

- Chụp bằng `test_shoot.py` (chạy: `python -m pytest ui/mock-v3-broker-rest-2026-11-25/test_shoot.py -q -p no:cacheprovider`, khoảng 2,5 phút).
- Máy chủ chạy trong pytest, dùng DB tạm. Khách và căn là dữ liệu bịa nhưng được gieo vào DB, nên JSON do API thật trả về. Riêng ảnh căn là ảnh mẫu, gắn vào lúc trả về.
- Màn Cần xem dùng dữ liệu giả theo đúng khuôn máy chủ (giống `tests/test_v3_n2.py`), vì hàng đợi của bot khó gieo.
- Bốn trạng thái (đang tải, rỗng, lỗi mạng, hết phiên 401) chụp ở chế độ sáng. Màn chi tiết không có trạng thái rỗng.
- Kind "ghép ảnh" của Cần xem không nằm ở đây; nó thuộc mẫu cầu Zalo `ui/mock-bridge-canxem-2026-11-25/`.

## Mỗi màn: câu hỏi chính có thấy ở khung đầu không

| Ảnh | Màn | Câu hỏi chính | Thấy ở khung đầu? |
|---|---|---|---|
| 01 | `/clients` Quản lý khách | Khách nào đang cần căn, ai gấp | CÓ, nhưng chỉ từ nửa dưới: 3 dòng điều hướng và 2 ô số chiếm nửa trên, nên khung đầu chỉ thấy 4 khách |
| 02 | `/clients/:id` Chi tiết khách | Khách cần gì (ngân sách, phòng, khu, ngày vào) và số để gọi | CÓ: số + nút Gọi + ngân sách + lưới 5 mục |
| 03 | `/clients/:id/matches` Căn hợp với khách | Căn nào hợp, giá bao nhiêu, hợp mấy điểm | CÓ: 4 căn hợp + 2 dòng "Tất cả căn còn trống" |
| 03b | Như trên, đã chọn 2 căn | Gửi được chưa | CÓ: nút đáy "Gửi 2 căn cho Nguyễn Thị Lan" |
| 04 | `/listings/:id/clients` Khách hợp với căn | Khách nào hợp căn này | CÓ, nhưng không biết là căn nào (xem lỗi 4) |
| 05 | `/send/clients` Chọn khách để gửi | Gửi những căn đã chọn cho ai | MỘT PHẦN: thấy khách, nhưng không thấy đang gửi căn nào, và dòng khách không có nhu cầu (xem lỗi 5) |
| 06 | `/canxem` Cần xem | Bot đang giữ gì, cái gì sắp hết hạn | CÓ: 5 nhóm, mỗi dòng có tuổi + hạn còn lại |
| 07a | Cần xem / căn nháp | Nháp thiếu gì | CÓ: "Còn thiếu 1 mục" + dòng Giá thuê |
| 07b | Cần xem / tin trùng | Trùng với tin nào, khác ở đâu | CÓ: tin mới / tin cũ + bảng khác nhau |
| 07c | Cần xem / bài chờ ảnh | Bài gì, đang giữ ảnh nào | CÓ |
| 07d | Cần xem / ảnh chờ chữ | Ảnh nào đang chờ mô tả | CÓ: ảnh + ô dán chữ |
| 07e | Cần xem / ảnh chờ chọn bài | Ảnh của căn nào | CÓ: ảnh + câu "chưa có bài để ghép" |

## Những chỗ lệch thấy trên ảnh (chờ Khanh quyết có sửa không)

1. **02 chi tiết khách — khối "Đăng tìm liên môi giới" lệch khung.** Câu ghi chú nằm sát mép trái thẻ, và viền nút tràn ra ngoài thẻ.
2. **03 căn hợp — tên căn bị cắt mất phần đầu có nghĩa.** Hàng đầu là "Phạm Văn Đồng, …" (tên đường + quận) chứ không phải "2PN …". Số phòng chỉ còn ở hàng icon.
3. **03 căn hợp — nhóm "Tất cả căn còn trống" vẫn gắn nhãn "Hợp 0"** màu cam đặc, trông như một điểm đánh giá. Ngoài ra, căn hợp đủ tiêu chí đều ra "Hợp 100", nên nhãn không phân biệt được các căn với nhau.
4. **04 khách hợp với căn — không có dòng nào cho biết đang xem căn nào**, và dòng khách thiếu nhu cầu. Hàng 2 trống, khác với dòng khách ở 01.
5. **05 chọn khách — không thấy căn sẽ gửi.** Dòng khách chỉ có tên, không có nhu cầu, nên khó chọn đúng khách khi có nhiều khách.
6. **01 quản lý khách — có hai tiêu đề "Khách"** (thanh đầu và chữ to). Ba dòng điều hướng cộng hai ô số đẩy danh sách xuống nửa dưới.
7. **06 Cần xem — số đếm của nhóm** ("1") nằm lơ lửng giữa tiêu đề nhóm và chữ "Hủy cả nhóm".
8. **07 Cần xem — nhãn loại** (Căn nháp, Tin trùng…) dùng màu xanh lá, mà màu này trong bộ trạng thái nghĩa là "còn trống".

Ảnh: thư mục `png/`, mỗi màn một tệp. Đuôi `-sang` / `-toi` là chế độ sáng / tối; `-dang-tai`, `-rong`, `-loi-mang`, `-het-phien` là bốn trạng thái.
