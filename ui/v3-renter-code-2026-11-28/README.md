# Ảnh 390px từ code thật — mini app khách thuê v3

Mẫu đã duyệt: `ui/mock-v3-renter-2026-11-28/png/`. Code: `webapp/static/v3/renter3.js`, `renter3.css`,
`pages-r3-*.js`. Bật cho khách bằng biến `RENTER_WEBAPP_UI=v3` (mặc định v2).

## Chụp lại

```powershell
python -m pytest ui/v3-renter-code-2026-11-28/test_shoot_r3.py -q -p no:cacheprovider
```

Chụp vài ảnh: đặt `R3_ONLY` là danh sách số ảnh, ví dụ `$env:R3_ONLY="11,11s1"`. Ảnh ra `png/` (không đưa vào git),
`shoot-log.txt` ghi từng ảnh: khoảng cách câu hỏi chính tới đỉnh, số nút đáy, sáng/tối, lỗi nếu có (ảnh vỡ, tràn ngang,
câu hỏi chính bị nút đáy che, thiếu phông).

Số ảnh theo số màn của mẫu; `sN` là bốn trạng thái: `s1` đang tải, `s2` rỗng, `s3` lỗi mạng, `s4` hết phiên.

| Nhóm | Màn |
|---|---|
| (a) | 01 Trang chính, 02 Ngôn ngữ, 03 Riêng tư, 04 Hồ sơ |
| (b) | 06 Đề xuất, 06c So sánh, 07 Chi tiết căn |
| (c) | 05a Nhu cầu (sửa), 05b Nhu cầu (đã khoá), 13 Kho căn khớp |
| (d) | 09 Lịch đã đặt, 10 Ai có số của bạn |
| (e) | 11 Hỏi sau buổi xem, 12 Căn đã ưng, 14 Lịch sử, 15 Căn của bạn |

Dữ liệu chụp: một khách đã đặt lịch xem hai căn của cùng một môi giới. Ảnh 05a/05b mở khoá nhu cầu tạm thời
(đặt lịch xong nhu cầu bị khoá); ảnh 13 nâng các căn mẫu lên đủ chuẩn thẻ kho; ảnh 12 cho yêu cầu hết hạn.

## Còn nợ (khác mẫu, điều phối đã chấp nhận cho lượt này)

- **Trang chính** chưa có dòng ngày + số việc hôm nay như mẫu.
- **Đề xuất:** chạm thẻ căn mở thẳng Chi tiết căn (mẫu có bước giữa).
- **Lịch đã đặt:** chưa có bản đồ và dòng "gặp ở đâu" — máy chủ chưa trả dữ liệu này.
- **Lịch đã đặt:** chữ nút phụ "Mình không đi được" xuống hai dòng ở khổ 390px (chữ lấy từ máy chủ).
- **Lịch sử:** chưa có giá, ảnh, tên môi giới từng căn — máy chủ chưa trả; dòng căn dùng ô ảnh trống. Ô số đầu ghi "Lịch sử căn đã xem" thay cho "Đã xem"
  (bộ chữ máy chủ trả cho màn này chưa có chữ đó); không có tiêu đề nhóm "Theo ngày xem" và dòng gợi ý cuối.
- **Căn của bạn:** câu hỏi lặp chữ "Căn Căn hộ…" vì mẫu câu máy chủ là "Căn {tên}" mà tên căn đã bắt đầu bằng "Căn hộ" (v2 cũng vậy).
- **Hỏi sau buổi xem:** thẻ căn có thêm nhãn "Còn trống" (dữ liệu v2), mẫu không có.
- **Nhu cầu (sửa):** ngân sách là hai ô Tối thiểu / Tối đa của form v2, không phải một nhãn "Ngân sách" với chữ
  "Từ / Đến" trong ô như mẫu; dòng phụ dưới giá là "N lượt đã dùng" thay cho câu "Môi giới đang tìm…".
