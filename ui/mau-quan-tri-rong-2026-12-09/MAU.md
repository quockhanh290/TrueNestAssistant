# Mẫu sửa Quản trị khổ rộng, 09/12/2026 (CHƯA code, chờ Khanh duyệt)
Cách vẽ: chạy trang thật, chèn CSS đề xuất `mau-sua.css` + viết lại điểm ngắt lúc tải (không sửa tệp nào trong repo). Dựng lại: `PYTHONPATH=ui/admin-audit-wide-2026-12-09 python ui/mau-quan-tri-rong-2026-12-09/mau.py ui/mau-quan-tri-rong-2026-12-09`. Ảnh `NN-...-sau.png`; trước = `NN-...-truoc.png` (hoặc ảnh trong `ui/admin-audit-wide-2026-12-09/`). Số đo: `mau-metrics.json`.

| # | Việc | Ảnh sau | Tệp sẽ sửa | Câu chữ mới |
|---|---|---|---|---|
| 1 | Điểm ngắt 1200→1100: iPad ngang 1180 dùng bố cục máy tính (menu 240, cột nhóm Chấm cặp) | 01, 02, 03 | `shell3.css` (dòng 80, 83), `wide3.css` (dòng 33, 136, 167): đổi `1200px`→`1100px`, `1199px`→`1099px` | không |
| 2 | Thanh 3 nút Chấm cặp vừa nội dung | 01, 02, 04 | không cần sửa riêng: hết lệch sau mục 1 (đo: 1180 thanh rộng 540 = cột chi tiết 540; 1100: 460 = 460; 820: 748 = 748). Cuộn tới cuối, dòng cuối nằm trên thanh | không |
| 3 | Tổng quan vừa một khung | 05, 06 | `wide3.css`: 1 luật cho khung 1100–1279, giá trị «5 nhóm chờ chấm» tối đa 70px, xuống 2 dòng | không |
| 4 | 15 màn cấu hình + Đánh giá + Nhật ký thay đổi: cột 640px căn trái, tiêu đề thẳng lề 256 như mọi màn Quản trị | 08, (12), (10), 11 | `wide3.css`: 2 luật `:has(>:is(.v3-adm-group,.v3-adm-revone,.v3-adm-rev,.v3-adm-log))` | không |
| 5 | Chữ cụt: nhãn dòng thời gian, tên MG, dải lọc, «Còn: …», sự kiện liên quan cho xuống dòng | 13, 14, 15, 16 | `v3.css` (.tl-pill), `adminbrokers3.css`, `adminops3.css` (hoặc luật trong `wide3.css` như mẫu), `pages-admin-timeline3.js` dòng 114 (placeholder) | Ô tìm Dòng thời gian: «Tìm khách hoặc môi giới» (hiện «Tìm khách, môi giới hoặc mã yêu cầu» cụt ở 820) |
| 6 | Cầu Zalo: nút «Tạo mã QR» xuống dưới chữ, khối trạng thái giữa màn | 17, 18 | `wide3.css` (khối `.msg` ở giữa), `pages-admin3.js` (Zalo: nút vào thân trang ở khổ rộng; hiện nút nằm trong actionbar của đầu trang) | không |

## Đã thử, không đề xuất
- Cấu hình 2 cột (ảnh 09): cột 2 gần trống, dòng thành 2 dòng chữ, xấu hơn. Chọn cột hẹp 640 (ảnh 08).

## Chú ý khi code
- Khung 1100–1179: chi tiết Chấm cặp chỉ 460px, bảng so sánh chật (ảnh 03: «19 ngày chưa xác»); 1180 là 540px, ổn. Có thể thu cột danh sách xuống 340 cho khung <1280 (chưa vẽ).
- Tìm thấy khi dựng: màn «Bảng tính năng theo gói» (ảnh 11) có dòng hiện tên thô «followup: chỉ Premium» (chưa Việt hoá), ngoài phạm vi, báo để xử lý.
- Ba nhãn: đã xác minh (ảnh + số đo trên dữ liệu giả, Chromium, tối); thiếu bằng chứng (chế độ sáng chưa chụp mẫu, chưa thử iPad/Telegram thật); chưa kiểm (khổ 1024 iPad cũ ngang vẫn bố cục iPad dọc; bốn trạng thái ở khổ rộng).
