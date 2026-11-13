# Chấm ảnh CB3 vòng 4 (24 ảnh + 2 mẫu đã xem; md5 không có hai ảnh trùng)

## Mục cũ (r1: 9 LỖI, 7 NÊN XEM)
- HẾT: schedule thiếu nút đáy (nay có "Gửi lịch rảnh", đang mờ vì chưa chọn buổi).
- HẾT: tiêu đề "Bạn rảnh lúc nào?", nhãn xanh "2 căn của 1 môi giới", "Hôm nay", mũi tên mở giờ lẻ, kênh "Điện thoại/Zalo/WhatsApp/Telegram".
- HẾT: ngày thô "2026-11-03" (nay "Thứ 4, 04/11"; còn xuống hai dòng, xem NÊN XEM).
- HẾT: ảnh bàn phím mở: thấy ô liên hệ có viền focus, nút đáy ẩn, ô nằm trong tầm nhìn.
- HẾT: pick có hai nút đáy; ô giờ bo tròn, gom theo ngày ("Thứ 4, 04/11 · Còn 3 giờ"); khối "Thông tin liên hệ của khách được giữ kín"; không lộ tên khách.
- HẾT: pick-network nút "Thử lại" kiểu trình duyệt thô (nay đã bo, màu theo palette); nhưng xem LỖI mới bên dưới.
- CÒN: ô nhập liên hệ vẫn là input mặc định (viền đen mỏng, vuông, không bo), cả sáng lẫn tối (LỖI 1).
- CÒN: "Dùng số Telegram" là chữ trơn, không viền nút như mẫu (NÊN XEM; đặc tả cho phép nút ẩn).
- CÒN: pick thiếu tiêu đề "Khách muốn xem N căn của bạn", thẻ căn chưa có ảnh thật (ô xám có chữ "Ảnh"), giá "11 triệu" thay "11tr" (NÊN XEM, cấu trúc đã đúng).
- Compare: nhãn "Đã chọn 2" nay khớp nút đáy "Đặt lịch xem 2 căn" và hai dấu tích (một đủ, một bị cắt mép phải): HẾT. Đạt, không che hàng cuối.
- Không kiểm được: chú thích "Xám: giờ này không chọn được" ở pick và legend khoá ở schedule; không ảnh nào có ô xám thật ở pick, schedule chỉ có "Sáng hôm nay" xám.

## LỖI mới (thấy trong ảnh)
1. Ô liên hệ (schedule-keyboard-open-light/dark): input mặc định, tối là nền xám nhạt viền trắng mỏng, lệch palette và mẫu.
2. pick-network-light: nút "Thử lại" nằm góc trên-trái (0,0) sát mép, khác bản tối (giữa khung).
3. pick-network-light/dark: không có câu báo lỗi ("Không tải được." như schedule), chỉ còn nút trơ.

## Câu hỏi riêng
- Nút "Xác nhận 09:00 / Thứ 4, 04/11" hai dòng: giữ đủ chữ, không tràn, không bị cắt, cả sáng và tối. ĐẠT.
- "Từ chối": vai trò phụ (chữ trơn xanh, nằm trái, nhỏ hơn nút chính). Nhưng không viền, không màu destructive như mẫu (viền đỏ). NÊN XEM.
- Compare: "Đã chọn 2" = 2 căn tích = "2 căn" trên nút đáy. Khớp.

## NÊN XEM
- pick-loading, pick-401, pick-network: nút "Từ chối" đáy vẫn hiện lúc chưa tải/hết phiên (đặc tả chỉ cho ở trạng thái rỗng).
- schedule-401, pick-401: chỉ chữ "Phiên đã hết.", không có hành động.
- pick-normal: chú thích "Không thể chọn" có ô mẫu gần như vô hình (sáng gần trắng, tối không thấy).
- schedule-normal: nhãn ngày xuống hai dòng, chưa gọn như mẫu "T4 / 04/11"; chữ "Gửi lịch rảnh" ở trạng thái mờ tương phản thấp (sáng: trắng trên xanh nhạt; tối: xám trên xanh tối).
- Loading/401 chỉ chữ giữa khung trống, không khung xương. Bốn trạng thái schedule còn lại (empty/network) đạt.
- Màu ngoài bộ: không thấy; chữ chìm bản tối: không thấy ngoài mục trên.

Tổng: 3 LỖI, 8 NÊN XEM, 24 ảnh (cộng 2 ảnh mẫu).
