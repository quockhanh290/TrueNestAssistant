# Chấm ảnh CB3 vòng 1 (24 ảnh đã xem; không có hai ảnh trùng hash)

Ghi chú công cụ: ảnh "normal" của schedule và pick thiếu cả nút đáy, nên có thể là trạng thái chụp thiếu dữ liệu hoặc nút đáy chưa dựng, cần xác minh trước khi kết luận.

## schedule-normal-light / schedule-normal-dark
- LỖI: không có nút đáy "Gửi lịch rảnh" (mẫu có, ghim đáy). Màn không có hành động chính nào.
- LỖI: nhãn ngày thô "2026-11-03" xuống dòng thành hai dòng. Mẫu là "T3 / 03/11" gọn một khối.
- LỖI: thiếu bộ lọc/tiêu đề lớn "Bạn rảnh lúc nào?", ô tóm tắt dạng nhãn xanh, ngày "Hôm nay", dấu `›` khác cỡ (nút nhỏ ">" thay vì mũi tên). Bố cục lệch mẫu.
- LỖI: ô nhập liên hệ là input mặc định của trình duyệt (viền đen, vuông, không bo, không placeholder mẫu). Kênh hiện chữ thô "phone/zalo/whatsapp/telegram", mẫu là "Số điện thoại/Zalo/WhatsApp/Telegram".
- LỖI: nút "Dùng số Telegram" là chữ trơn, mẫu là nút viền cạnh ô nhập.
- NÊN XEM: ba nút buổi chưa thấy trạng thái đã chọn/một phần/khoá có chú thích; chỉ có "Sáng" ngày 03/11 xám, không có dòng chú thích "Xám: giờ này không chọn được" như mẫu. Trong ảnh không có buổi nào ở trạng thái chọn, nên chưa kiểm được.
- Bản tối: không thấy chữ chìm nền; ô nhập xám nhạt trên nền tối, viền trắng mặc định, lệch palette.

## schedule-keyboard-open-light / dark (390x520, focus=True)
- LỖI: ô liên hệ và nút đáy không có trong khung nhìn; ảnh chỉ thấy danh sách ngày. Không chứng minh được ô nhập đang focus, không chứng minh nút đáy ẩn khi bàn phím mở (luật 30/10), cũng không thấy ô nhập cuộn vào tầm nhìn. NÊN XEM thêm: có thể công cụ chụp không cuộn tới ô nhập. Hai ảnh này gần như bản cắt của schedule-normal.

## pick-normal-light / pick-normal-dark
- LỖI: không có nút đáy "Xác nhận <thứ ngày giờ>" (chỉ còn "Từ chối" chữ trơn). Mẫu có hai nút: chính đặc xanh và phụ viền đỏ. Chưa có ô giờ nào được chọn nên cũng không có nút chính.
- LỖI: bố cục lệch mẫu: thiếu tiêu đề lớn "Khách muốn xem N căn của bạn", thiếu dòng phụ, thiếu nhãn "Căn được chọn", thẻ căn không có ảnh, loại/diện tích, giá; chỉ còn tên căn. Thiếu khối "Thông tin khách mở sau khi chốt giờ" và nhãn "Giờ khách rảnh".
- LỖI: các ô giờ là nút trình duyệt mặc định (viền xám vuông), nhãn tiếng Anh "Wed 04/11, 09:00" ghép xuống hai dòng, không gom theo ngày như mẫu (T4 04/11, "3 giờ chọn được"). Bản tối: ô giờ xám đặc, không theo palette.
- LỖI: khung đầu thấy nhiều khoảng trống; câu trả lời chính (chọn giờ) nằm ở nút kích thước nhỏ, không có chú thích "Đang chọn / Xám".
- Không lộ tên hay liên hệ khách (đạt). NÊN XEM: thứ tự hai căn khác nhau giữa sáng và tối, chỉ cần xác nhận thứ tự cố định.

## compare-ticked-homes-light / dark
- Đạt phần lớn: nút đáy "Đặt lịch xem 2 căn" một hành động chính, không che hàng cuối bảng (bảng cuộn trong khung), màu thuộc palette và bộ trạng thái (ô xanh lá "Khớp 5/5").
- NÊN XEM: thanh nhãn "Đã chọn 0" vẫn là 0 trong khi nút đáy ghi 2 căn; chỉ thấy một dấu tích đầy đủ và một dấu tích bị cắt ở mép phải. Nhãn đếm có thể chưa cập nhật theo ô tích.
- NÊN XEM: tên căn "The Monarc..." bị cắt bằng dấu ba chấm (chấp nhận được), nhãn "Tốt nhất trong so sánh" xanh lá chữ nhỏ.
- Bản tối: không chữ chìm nền.

## Bốn trạng thái schedule (loading/empty/network/401, sáng + tối)
- Đạt: bốn trạng thái có chữ, nút "Về màn so sánh" (rỗng) và "Thử lại" (lỗi mạng) theo palette; tối đọc rõ.
- NÊN XEM: chữ đặt giữa khung trống không có tiêu đề/icon; trạng thái tải chỉ là chữ "Đang tải..." (không khung xương). 401 chỉ báo "Phiên đã hết." không có hành động.

## Bốn trạng thái pick (loading/empty/network/401, sáng + tối)
- LỖI: nút "Thử lại" ở trạng thái lỗi mạng là nút trình duyệt mặc định (viền đen vuông bản sáng; xám đặc bản tối), khác kiểu nút của schedule.
- Đạt: empty có câu "Không còn giờ chọn được." kèm nút "Từ chối" đáy đúng đặc tả mục 7.
- NÊN XEM: loading và 401 chỉ là chữ, 401 không có hành động.

Tổng: 9 mục LỖI, 7 mục NÊN XEM (nhóm theo màn ở trên), 24 ảnh đã xem.
