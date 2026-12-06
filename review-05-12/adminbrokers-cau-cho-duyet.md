# ADMINBROKERS: câu chữ chờ Khanh duyệt (05/12/2026)

Màn chỉ quản trị thấy. Mọi câu dưới đây do code tự đặt hoặc chưa có nguyên văn trong mẫu `ui/mock-admin-brokers-2026-12-05/`.

## 1. Câu ghi chú cuối danh sách (soạn mới, nhắc đủ 8 dấu; dấu thứ 9 «Ngoài nhóm» thêm khi bật)
Mẫu cũ chỉ nhắc 4 dấu. Đề xuất:

> Cột phải: số căn đang đăng. Nhãn «Cần chú ý»: nợ phí quá hạn, im quá số ngày đã đặt, có tin bị báo sai chưa xử lý, bỏ lỡ khách TrueNest, sót deal, lịch xem quá giờ chưa ghi kết quả, điểm khách chấm thấp, hoặc Premium sắp hết hạn.

Khi dấu «Ngoài nhóm» bật (lượt 3) thêm cuối câu: «Nhãn «Ngoài nhóm» cho biết môi giới đã rời nhóm thử nghiệm.»
Trong code hiện tại câu này chưa đổi: vẫn là câu mẫu cũ (4 dấu). Khanh duyệt xong mới thay.

## 2. Câu tự đặt ở lượt 1
- Nhãn 5 khoá cài đặt (lấy từ bảng mục 3 đặc tả, ô trợ giúp để trống):
  - Im bao lâu thì cần chú ý (ngày)
  - Hạn phản hồi khách TrueNest (giờ)
  - Lịch xem quá giờ chưa ghi kết quả (giờ)
  - Số lượt chấm tối thiểu để xét điểm thấp
  - Premium sắp hết khi còn (ngày)
- Danh sách lọc không có kết quả và không gõ tìm: «Không có môi giới nào khớp bộ lọc này.»
- Tiêu đề phần trên hub: «Môi giới»; dòng «Danh sách môi giới» (không phụ đề).
- Lỗi mạng và 401 dùng câu hệ thống chung (có chữ «bạn»), không dùng câu mẫu; mẫu có nút «Đóng» ở 401, không làm.

## 3. Câu tự đặt ở lượt 2 (màn chi tiết)
- Tiêu đề khối biểu đồ: «30 ngày gần nhất (d/m – d/m)», ghi chú «Cột đậm: 7 ngày gần nhất.» (theo mẫu).
- Tên 3 biểu đồ «Căn mới», «Gửi khách», «Lịch xem đặt» và nhãn đọc màn hình «Căn mới 30 ngày», «Gửi khách 30 ngày», «Lịch xem 30 ngày» (theo mẫu).
- Pill gói: «Premium đến dd/mm»; gói dùng thử chỉ ghi «Dùng thử» (không có ngày vì API chưa trả hạn dùng thử, mẫu ghi «Dùng thử đến dd/mm»).
- Nút trong tin bot ops: «Xem môi giới» (đặc tả), gắn vào 3 tin: nợ phí quá hạn (fee_overdue), sót deal (deal_gap), tin bị báo sai chờ (report_wait).
- Khi tải biểu đồ lỗi: khối biểu đồ biến mất, không có câu nào.
- Lỗi tải màn chi tiết: «Không tải được môi giới» (theo mẫu hệ thống «Không tải được {what}»).
- Hai dòng «Căn của môi giới», «Khách của môi giới» vẫn ẩn (Khanh 05/12).
- Dòng «Đánh giá» khi chưa có lượt chấm: «Chưa có lượt chấm nào» (theo mẫu); «{n} lượt khách chấm» (theo mẫu).
