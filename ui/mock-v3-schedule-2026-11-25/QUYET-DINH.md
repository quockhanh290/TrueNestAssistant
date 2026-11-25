# Màn "Lịch rảnh" v3: quyết định mẫu

- **Khanh duyệt mẫu ngày 25/11/2026.**
- Màn của **khách thuê** (khách chọn mọi giờ rảnh để môi giới chốt một giờ xem). Màn này **nằm ngoài 40 route môi giới** của phạm vi launch v3.
- Code ở đường dẫn **`/v3/...`**, chạy song song với màn v2 (`webapp/static/v2/pages-schedule.js`) tới khi chuyển hẳn.
- Mẫu: `schedule.html` (`?theme=light|dark&screen=...`), `schedule.css`, `tokens.css` (bộ màu cl chép từ `webapp/static/v3/tokens.css`). Chụp lại bằng `python shoot.py`.

## Giờ đã chọn: chốt phương án B + ô tóm tắt mở danh sách

Cách cũ là dòng chip "Thứ 4 25/11 · 2 giờ / Thứ 5 26/11 · 1 giờ" dưới ô ngày, kèm huy hiệu số trong sheet. Khanh chê cách này và đã bỏ. Thay bằng:
- **Bỏ dòng chip dưới ô ngày.** Sheet chọn ngày **bỏ huy hiệu số**, chỉ còn **chấm nhỏ màu chính dưới số ngày** có giờ đã chọn (ngày đang xem thì chấm màu chữ nút). Chú thích ghi "Có giờ đã chọn".
- **Ô tóm tắt đầu trang** ("3 giờ rảnh đã chọn · 2 ngày / 3 căn của 2 môi giới") là nơi duy nhất báo tổng. Khi đã chọn ít nhất 1 giờ, ô này **chạm được**, có `›` bên phải. Chạm vào thì mở **sheet "Giờ đã chọn"** (giống A2): các giờ chia theo ngày, mỗi giờ là một dòng có ô tích, chạm để bỏ chọn từng giờ, dưới cùng có nút "Xong".
- Ảnh `03-da-chon-3-gio-*` (bản có chip) và các ảnh `03-pa-*` (phương án A, B, C) **chỉ để tham khảo**, không làm theo.

## Các điểm khác v2, đã duyệt cùng mẫu
- Khi 0 giờ: nút đáy vẫn hiện nhưng **khóa**, chữ "Chọn ít nhất 1 giờ để gửi". Có giờ thì nút ghi "Gửi N khung rảnh".
- Nút **"Cả buổi n/m"** đặt ở đầu mỗi buổi (Sáng / Chiều / Tối). Buổi không còn giờ chọn được thì ghi **"Hết giờ"** kèm ổ khóa.
- Sheet chọn ngày: **chạm một ngày là chọn và đóng luôn**. Chỉ mở những ngày còn giờ xem.
- Kênh liên hệ: **một hàng 4 lựa chọn**, chữ "**Điện thoại**" (thay "Số điện thoại"), Zalo, WhatsApp, Telegram.
- **Ghi chú quyền riêng tư số điện thoại ở cuối trang**, chỉ thấy khi cuộn. Khung đầu dành cho tóm tắt, ngày và lưới giờ.

## Việc còn mở khi code
- Câu chữ màn 05 (hết giờ), 05b (chưa có căn), 06 (lỗi mạng), 07 (hết phiên) **chưa duyệt riêng**.
- **Đo độ tương phản** của ngày mờ trong sheet bản tối bằng `ui/mock-v3-hybrid-2026-11-16/contrast.py`.
- **Cập nhật** `docs/design/v3-page-map-2026-11-23.md`.
- "Hôm nay" **lấy từ trường `today` của máy chủ** (API v2 đã có từ commit 32028915), không tự tính ở máy khách.
- Sheet chọn ngày dùng `webapp/static/shared/day-picker.js` hoặc bộ chọn v3 trong `webapp/static/v3/ui3.js`, không viết bộ thứ ba.

## Ảnh hợp lệ (390×844, sáng `-sang` / tối `-toi`)
| Ảnh | Nội dung |
|---|---|
| 01-chinh | chưa chọn giờ, nút đáy khóa |
| 01b-chinh-cuon-xuong | phần cuối trang: căn sẽ xem, kênh liên hệ, ghi chú quyền riêng tư |
| 02-chot-sheet-chon-ngay | sheet chọn ngày theo bản chốt (chấm, không huy hiệu số) |
| 03-chot-tom-tat | đã chọn 3 giờ ở 2 ngày, ô tóm tắt chạm được, không có dòng chip |
| 03-chot-danh-sach | sheet "Giờ đã chọn" đang mở, bỏ chọn được từng giờ |
| 04-dang-tai | đang tải (khung xương) |
| 05-rong-het-gio | không còn giờ nào chọn được |
| 05b-rong-chua-co-can | chưa có căn nào để đặt lịch |
| 06-loi-mang | lỗi mạng, nút Thử lại |
| 07-het-phien | hết phiên (401) |

Chỉ để tham khảo, không làm theo: `02-sheet-chon-ngay-*` (sheet có huy hiệu số), `03-da-chon-3-gio-*` (bản có chip), `03-pa-A1`, `03-pa-A2`, `03-pa-B`, `03-pa-C`.
