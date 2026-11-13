# Chấm ảnh CB3 vòng 8 (24 ảnh, đã mở từng ảnh; không ảnh nào lỗi mở)

## Mục cũ (r4: 3 LỖI, 8 NÊN XEM)
- LỖI 1 ô liên hệ input mặc định: HẾT. schedule-keyboard-open-light/dark: ô bo góc, nền xám nhạt/xanh tối, viền focus xanh, đúng palette.
- LỖI 2 pick-network-light nút "Thử lại" góc (0,0): HẾT. pick-network-light/dark: nút giữa khung, bo, giống bản tối.
- LỖI 3 pick-network không có câu báo lỗi: HẾT. pick-network-light/dark có "Không tải được." phía trên nút.
- NÊN XEM "Từ chối" hiện lúc loading/401/network: HẾT. pick-loading, pick-401, pick-network không còn nút đáy; "Từ chối" chỉ ở pick-empty ("Không còn giờ chọn được.") và pick-normal.
- NÊN XEM "Từ chối" không viền đỏ như mẫu: HẾT. pick-normal-light/dark, pick-empty-light/dark: viền đỏ, chữ đỏ, nền đỏ nhạt/tối.
- NÊN XEM schedule-401, pick-401 chỉ chữ "Phiên đã hết.", không hành động: CÒN.
- NÊN XEM chú thích "Không thể chọn" ô mẫu vô hình: CÒN. pick-normal-light/dark: chỉ thấy chữ, không thấy ô.
- NÊN XEM nhãn ngày xuống hai dòng ("Thứ 4, / 04/11"): CÒN. schedule-normal-light/dark.
- NÊN XEM "Gửi lịch rảnh" mờ tương phản thấp: CÒN. schedule-normal-light (trắng trên xanh nhạt), schedule-normal-dark (xám trên xanh tối). Là trạng thái disabled nên chấp nhận được, nhưng chữ vẫn khó đọc.
- NÊN XEM loading/401 chỉ chữ giữa khung trống, không khung xương: CÒN. schedule-loading, schedule-401, pick-loading, pick-401.
- Cũ còn lại: "Dùng số Telegram" vẫn là chữ trơn không viền nút (schedule-keyboard-open-light/dark): CÒN, NÊN XEM. Pick thiếu tiêu đề "Khách muốn xem N căn", thẻ căn ô xám "⌂" thay ảnh, giá "11 triệu" thay "11tr": CÒN (pick-normal-light/dark).

## Lỗi mới
- Màu lệch palette: không thấy (cả sáng và tối; đỏ chỉ ở "Từ chối", xanh/xanh lá theo bộ).
- Chữ chìm bản tối: không thấy ngoài "Gửi lịch rảnh" disabled ở trên.
- Mã thô pending/booked/declined: không thấy ở ảnh nào.
- Nút đáy che nội dung: không. pick-normal có khoảng trống trước nút; compare-ticked-homes hàng cuối bị cắt bởi nút nhưng là danh sách cuộn; schedule-normal nút che đúng hàng "WhatsApp/Telegram" nửa dưới, cuộn được (NÊN XEM, chụp chưa cuộn; chừa chỗ cuối trang chưa kiểm được).
- Nút trùng: không (pick-normal có đúng 2 nút: Từ chối + Xác nhận; nút "Xác nhận 09:00 / Thứ 4, 04/11" hai dòng không tràn, đạt).
- pick-normal-light/dark khối thông tin kín đọc ra "Thông tin hệ của khách..." (thiếu "liên"?): ảnh nhỏ, chưa chắc là chữ thiếu hay do dựng chữ; NÊN XEM kiểm lại nguồn chuỗi.
- compare-ticked-homes: dấu tích thứ hai bị cắt mép phải do cuộn ngang (chấp nhận); "Đã chọn 2" khớp 2 tích và nút "Đặt lịch xem 2 căn".

## Hai câu hỏi riêng
- schedule-network-light/dark: CÓ chữ báo lỗi "Không tải được." và nút "Thử lại". ĐẠT.
- compare-ticked-homes-light/dark: KHÔNG thấy nhãn trạng thái (chữ thường + giờ) nào; chỉ có ba chip đếm "Môi giới 4 / Căn 5 / Đã chọn 2" và cột căn. Trong ảnh này không có chỗ để nhãn trạng thái xuất hiện, nên không kiểm được; cần ảnh trang so sánh ở trạng thái đã đặt lịch/đã xác nhận.

Tổng: 0 LỖI, 8 NÊN XEM.
