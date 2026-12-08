# Mẫu Quản trị màn lớn (07/12/2026) — chờ Khanh duyệt, CHƯA phải code

Khung là khung màn lớn đã duyệt (`ui/wide-2026-12-07/mock-that`): menu trái, cột danh sách, cột chi tiết.
Khổ 1280×800 (máy tính / iPad ngang): menu 240 + danh sách 400 + chi tiết. Khổ 820×1180 (iPad dọc): menu 72 (chỉ icon) + danh sách 340 + chi tiết.
Bộ màu `cl`, tối; một ảnh sáng. Màu chỉ qua `webapp/static/v3/tokens.css`. Dữ liệu là dữ liệu giả. Chỉ xếp lại nội dung đang có, không thêm tính năng.
Dựng lại: `python build.py && python shoot.py`. Mỗi màn bên dưới chỉ ghi chỗ KHÁC bản hẹp (một cột 390px).

| Ảnh | Màn | Câu hỏi chính trả lời ở đâu | Khác bản hẹp |
|---|---|---|---|
| 01 `tong-quan-1280-toi` | Quản trị, tổng quan | "Có gì cần xử lý?": hàng «Việc cần làm» (3 sự kiện) và «3 nhóm chờ chấm» ở khung đầu, không cuộn | Cả 10 nhóm trên một khung, chia 3 cột; bản hẹp là một cột dài phải cuộn |
| 02 `tong-quan-820-toi` | như 01, iPad dọc | như 01 | 2 cột; nhóm cuối trải 2 cột; menu thu còn icon |
| 03 `tong-quan-1280-sang` | như 01, chế độ sáng | như 01 | chỉ để xem bộ cl sáng |
| 04 `danh-sach-mg-chi-tiet-1280-toi` | Danh sách MG + chi tiết MG cạnh nhau | Danh sách: ai hoạt động, ai có cờ (cột phải); chi tiết: "Cần chú ý" + 8 ô số liệu ngay khung đầu | Bản hẹp phải vào rồi quay ra từng MG; ở đây chạm dòng là chi tiết đổi bên phải; 8 ô số liệu 2 cột, liên hệ cạnh số liệu, 3 biểu đồ nằm hàng ngang dưới |
| 05 `danh-sach-mg-chi-tiet-820-toi` | như 04, iPad dọc | như 04 | 4 ô tổng 2×2; tên gói chuyển xuống dòng phụ vì cột 340 hẹp; biểu đồ xếp dọc |
| 06 `kho-cham-cap-1280-toi` | Chấm cặp kho | Hai tin cạnh nhau (ảnh chung, giá, "Máy nghi vì") + 3 nút đáy ở khung đầu | Cột trái là hàng chờ 5 nhóm (bản hẹp phải thoát ra danh sách nhóm); ảnh mỗi tin lớn, bảng so sánh 4 cột rộng; 3 nút đáy ghim đáy cột chi tiết: Bỏ qua hẹp, Khác căn = Cùng căn |
| 07 `kho-cham-cap-820-toi` | như 06, iPad dọc | như 06 | Cột danh sách nhóm ẨN, thay bằng dải «Nhóm 1/5 ‹ ›» để hai tin có đủ chỗ cạnh nhau (xem câu hỏi 1) |
| 08 `ops-nhat-ky-1280-toi` | Nhật ký vận hành | Danh sách sự kiện đang mở bên trái; sự kiện đầu tiên mở sẵn: tin đã gửi Khanh + diễn biến | Xem chi tiết không rời danh sách; chi tiết chia 2 cột (tin + diễn biến / kỹ thuật + liên quan + mở thêm) |
| 09 `ops-nhat-ky-820-toi` | như 08, iPad dọc | như 08 | chi tiết 1 cột, thứ tự như bản hẹp |
| 10 `pilot-1280-toi` | Nhóm thử nghiệm | Ai làm đủ/chưa (x/6) bên trái; từng việc của người chọn bên phải | 4 ô tổng 2×2 trên danh sách; chi tiết 2 cột: 6 việc / «Lỗi gần đây» + «Bot đã trả lời» |
| 11 `pilot-820-toi` | như 10, iPad dọc | như 10 | chi tiết 1 cột |
| 12 `dong-thoi-gian-1280-toi` | Dòng thời gian cặp khách ↔ MG | Cặp có tín hiệu lên đầu; dòng thời gian một cặp + nút «Nhắc MG ghi giao dịch» ở đầu cột chi tiết | Nút lên đầu cột (đúng khung đã duyệt), tóm tắt cặp + lọc theo căn thành cột phải |
| 13 `dong-thoi-gian-820-toi` | như 12, iPad dọc | như 12 | tóm tắt + lọc lên trên, dòng thời gian dưới |

## Cần Khanh chọn / phân vân
1. **Kho ở iPad dọc (ảnh 07):** tôi ẩn cột nhóm chờ chấm để so sánh hai tin cho rộng. Hoặc giữ cột 340 như mọi màn khác (chi tiết còn ~408px, hai tin xếp dọc, bảng so sánh phải gập 3 cột).
2. **Nhãn tab Ops:** «Tin đã gửi cho Khanh» không vừa 400px cùng 3 tab kia; mẫu tạm ghi «Tin gửi Khanh». Hoặc cho tab cuộn ngang, giữ nhãn cũ.
3. **Nút «Lọc» của Ops** vẫn mở bảng dưới như cũ; chưa vẽ bảng lọc ở khổ rộng (có thể thành hộp nổi cạnh nút).
4. **Menu trái ở màn Quản trị** dùng đúng menu của app (Dashboard...Cài đặt + Quản trị), không có «Hôm nay»; các trang con của Quản trị vào qua tổng quan, không thêm menu cấp hai. Muốn menu cấp hai thì đó là thiết kế thêm, hỏi lại.
5. Chưa vẽ: màn nhóm cấu hình (Tiền & gói, Giới hạn...), bảng lọc Ops, bốn trạng thái (tải / rỗng / lỗi / 401) ở khổ rộng.

## Thêm 17/12: menu cấp hai cho Quản trị (Khanh yêu cầu), ảnh 14-17
Vào Quản trị thì menu trái đổi thành danh sách các trang Quản trị, đầu menu có «‹ Về app» trở lại menu chính; mục đang mở được tô. Tên mục lấy từ `pages-admin3.js`: Tổng quan; Nhật ký vận hành; Danh sách môi giới; Nhóm thử nghiệm; Yêu cầu hỗ trợ môi giới; Dòng thời gian; Công tắc khẩn cấp; Tiền & gói; Thanh toán & khuyến mãi; Môi giới; Khách thuê; Ghép khách với môi giới; Giờ yên lặng; Chấm cặp danh mục; Cầu Zalo và WhatsApp; Chống spam & giới hạn; AI: ngân sách; AI: lượt dùng; Nhật ký thay đổi (19 mục, vừa 800px cao, cuộn nếu thiếu).
| Ảnh | Màn | Ghi chú |
|---|---|---|
| 14 `menu2-tong-quan-1280-toi` | Tổng quan + menu cấp hai | mục «Tổng quan» được tô; nội dung giữa nguyên như 01 |
| 15 `menu2-tong-quan-820-toi` | như 14, iPad dọc | menu 72px: icon + nhãn ngắn |
| 16 `menu2-kho-1280-toi` | Chấm cặp kho + menu cấp hai | mục «Chấm cặp danh mục» được tô |
| 17 `menu2-kho-820-toi` | như 16, iPad dọc | dải «Nhóm 1/5 ‹ ›» giữ như đã duyệt |
Chọn cho iPad dọc: **icon + nhãn ngắn luôn hiện** (không dùng menu mở rộng khi chạm). Lý do: 19 mục × ~46px = ~870px, vừa cột 1180px không cuộn; thấy mục đang mở và đổi trang 1 chạm, không cần trạng thái ẩn/hiện thêm. Nhãn ngắn là tôi rút (Nhật ký, DS môi giới, Thử nghiệm, Hỗ trợ, Thời gian, Khẩn cấp, Thanh toán, Cài MG, Ghép khách, Yên lặng, Kho, Cầu, Giới hạn, AI ngân sách, AI lượt, Thay đổi): cần Khanh duyệt chữ.
Phân vân: (a) «Môi giới» (nhóm cấu hình) rút thành «Cài MG» để khỏi trùng «DS môi giới»; (b) mục kho ghi «Chấm cặp danh mục» (tên dòng trong code) thay vì «Danh mục cho thuê công khai»; (c) các mục Tình hình/Tin cũ/Số liệu của kho chưa có trong menu (là trang con của kho); (d) ở 1280 mục cuối sát đáy, màn thấp hơn sẽ cuộn menu.
