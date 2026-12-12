# So ảnh code với mẫu đã duyệt — LISTINGREPORT L4 + L5 (12/12/2026)

Ảnh code: 390x844 (ảnh mẫu 780x1688 = gấp đôi). Mẫu: `ui/mock-listingreport-2026-12-11/`. Đã xem trực tiếp cặp bản tối; bản sáng chỉ xem màn D (l5-07 sáng với m10) và đối chiếu bố cục/mã màu bằng test.
Ảnh code dùng số bịa của bộ test (ít nguồn, ít căn, không có ảnh căn), nên khác mẫu ở số liệu, số dòng và ảnh nhỏ KHÔNG tính là lệch.

| Màn | Ảnh code | Ảnh mẫu | Lệch | Mức |
|---|---|---|---|---|
| Thẻ A trong chi tiết căn (Premium) | l4-a-premium-t | 01 | Bố cục, 6 ô, gợi ý T3 đầu, «Xem chi tiết ›», «30 ngày qua» cam: khớp. Nút đáy khác («Bổ sung thông tin» so với «Gửi khách») do trạng thái căn thử, không thuộc báo cáo | khớp |
| B đầu + vành + gợi ý | l4-b-dau-t | 06 | Thứ tự mục khớp (6 ô, Liên hệ theo kênh, Gợi ý). Màu «Gọi»: code xanh lá `--brand-call` (quyết sau mẫu, README lượt 6), mẫu cam. Câu gợi ý T2 khác câu mẫu vì dữ liệu thử có lý do giá | nhẹ |
| B «Vì sao chưa ai xem?» | l4-b-vi-sao-chua-xem-t | m12 / m14 | Biểu tượng khác mẫu ở 4 loại (giá: biểu đồ cột thay vì đồng tiền; thiếu: bút thay vì bìa kẹp; gửi khách: nhóm người thay vì máy bay giấy; căn ẩn: mắt thay vì khoá). Câu, nút, thứ tự khớp. **Đã sửa:** tên trường thiếu viết thường «Còn thiếu diện tích, nội thất» (code cũ viết hoa) | sửa (câu); nhẹ (biểu tượng, chưa sửa) |
| B không có ảnh căn trong đầu | l4-b-dau-t | 06, m12 | Mẫu có ảnh nhỏ cạnh tiêu đề căn; ảnh thử để trống nên không có ảnh. Mã có hỗ trợ ảnh khi API trả | nhẹ (dữ liệu thử) |
| Lối vào C (Premium) | l5-01-entry-premium-dark | m01 | 3 ô, gợi ý, «Xem báo cáo trang ›»: khớp. «30 ngày qua» ở code màu xám, mẫu màu cam | nhẹ |
| Lối vào C (Miễn phí) | l5-02-entry-free-dark | m03 | Chip Premium, 3 ô hiện + 3 ô che mờ, câu khoá, «Xem gói Premium ›»: khớp | khớp |
| C đầu | l5-03-c-top-dark | m04 | Chọn 7/30/Tất cả, 6 ô, Gợi ý cho bạn, Khách đến từ đâu: khớp thứ tự và câu | khớp |
| C nguồn + căn xem nhiều | l5-04-c-scroll-dark | m05 | Khớp bố cục; mẫu có thêm Google/Telegram và ảnh căn do dữ liệu mẫu | khớp |
| C vành + hành vi + theo ngày | l5-05-c-donut-dark | m06 | Khớp thứ tự. «Gọi» xanh lá (xem trên). Dòng «Chia sẻ trang» ẩn vì dữ liệu thử 0 lượt (đúng luật đã duyệt); biểu đồ 7 cột thay vì 30 do dữ liệu thử | nhẹ |
| C rỗng | l5-06-c-empty-dark | m15 | Khớp câu «Trang chưa có lượt mở nào» và ghi chú dữ liệu từ ngày | khớp |
| D Lượt xem | l5-07-d-views-light | m10 | Khớp: tiêu đề, 3 lọc, dòng ba hàng, chip Đã chốt, chú thích; «2 lịch x…» cắt chữ giống mẫu | khớp |
| D Chưa ai xem + lý do | l5-08-d-cold-dark | m11 | Khớp thứ tự, màu lý do (màu chính + biểu tượng). **Đã sửa:** dòng «Thiếu diện tích, nội thất…» viết thường; **đã nối** dòng «Xác nhận còn trống {N} ngày trước» (trước đó ẩn) | sửa |
| D rỗng | l5-09-d-cold-empty-dark | m16 | Khớp câu «Căn nào cũng có khách xem» | khớp |
| D chạm một căn | (test trình duyệt) | — | Mở màn B thật của L4 (`/listings/:id/report`) | khớp |
| Bốn trạng thái (tải, lỗi, 401, khoá) | l4-b-*, l5-10..12 | (không có mẫu riêng) | Chưa có mẫu để so; chỉ kiểm bằng test | chưa kiểm so mẫu |

Chưa so trực tiếp từng cặp bản sáng của C, B (chỉ so bố cục bản tối + màu qua token); ảnh sáng có trong thư mục.
Chưa đo trên máy Telegram thật (cổng kiểm của CLAUDE.md).
