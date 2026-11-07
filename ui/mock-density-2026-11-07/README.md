# Mật độ dòng căn, 3 mẫu (07/11/2026) - chỉ mẫu tĩnh, chưa sửa app

Dựng lại: `python build.py` rồi `PYTHONIOENCODING=utf-8 python shoot.py` (Playwright, 390x844, file://).
Tệp: `list-a.html`, `list-b.html`, `list-c.html`, `list-cur.html` (hiện trạng, dựng cùng cấu trúc dòng của mẫu 05/11 với 8 căn dữ liệu mới, vì list.html cũ có dữ liệu khác). Ảnh trong `shots/`: `{cur,a,b,c}-{light,dark}.png`, `compare-light.png` (4 cột), `metrics.json`.
Địa chỉ hàng 3 và ảnh căn là dữ liệu mình bịa cho đủ dòng (đề bài chỉ cho tên, giá, thông số, trạng thái, Thiếu N).

| Mẫu | Căn trọn trong khung 844px | Cao một dòng | Mất thông tin |
|---|---|---|---|
| Hiện tại | 7 | 84 px | không |
| A bỏ "Thiếu N" | 7 | 84 px | số mục thiếu (chỉ còn ở chi tiết căn) |
| B thoáng hơn | 6 | 96 px | không (chữ hàng 2-3 nhỏ 12,5px, nhạt hơn) |
| C dòng 2 hàng | 8 | 70 px | địa chỉ; "Thiếu N" thành huy hiệu chỉ có số |

Luật đã kiểm: không mã hex ngoài token, giá Space Grotesk, chữ Be Vietnam Pro, không chữ thông số/giá/trạng thái bị cắt, thiếu thông số = icon mờ + "?", sáng + tối.

## Điểm chưa ổn
- A chỉ bớt một nhãn, chiều cao dòng giữ 84px nên số căn/khung không tăng (7 như hiện tại); hàng 3 còn mỗi địa chỉ. Bớt "dày" ở mắt, không ở số dòng.
- B làm dòng cao hơn (96px) nên thấy ít căn hơn; đổi lấy sự thoáng. Ngược chiều với việc "dày".
- C là mẫu duy nhất tăng số căn (8) nhưng bỏ địa chỉ; huy hiệu chỉ có số ("3") không có chữ, người mới có thể không hiểu là "thiếu 3 mục" (hiện bằng màu cam + tooltip chỉ có trong mẫu).
- Cả 4 bản: tên dòng 1 vẫn bị "..." với tên dài ("2PN · Trương Quang Được, Ngũ Hành Sơn" cắt ở "Ngũ"), do tên đã chứa cả quận. Chưa xử lý (ngoài phạm vi 3 mẫu).
- Chưa thử trên máy thật; font hiển thị trong Chromium, iPhone có thể lệch vài px.

## Biến thể ảnh to của B (07/11, sau khi chọn B)
`list-b80.html`, `list-b88.html`; ảnh `shots/b80-light.png`, `shots/b88-light.png`, `shots/compare-b.png` (B 64 | B80 | B88); số đo trong `shots/metrics.json`.

| Bản | Ảnh | Căn trọn trong khung 844px | Cao một dòng |
|---|---|---|---|
| B | 64 | 6 | 96 px |
| B80 | 80 | 5 | 108 px |
| B88 | 88 | 5 | 116 px |

Bố cục dòng phải đổi để không cắt thông số (cột chữ hẹp đi 16 / 24 px, "Cần kiểm tra lại" + 3 ô thông số không còn vừa một hàng):
- B80: hàng 2 = thông số + "Thiếu N"; hàng 3 = địa chỉ + trạng thái.
- B88: như B80 nhưng "Thiếu N" rút còn icon + số (vẫn vừa "3PN 2WC 110 m²").
Tên hàng 1 bị "..." nhiều hơn (cột chữ hẹp). Không chữ thông số/giá/trạng thái bị cắt.

## B4: B80 + hàng 4 tiện ích (07/11)
`list-b4.html` (căn không có tiện ích hiện "Chưa có tiện ích" nhạt), `list-b4h.html` (ẩn hàng đó). Ảnh: `shots/b4-light.png`, `b4-dark.png`, `b4h-light.png`, `compare-b4.png` (B80 | B4 | B4h). Số đo: `shots/metrics.json` (khoá b4, b4h).
Tên + icon tiện ích lấy từ `amenityIcon` và bảng icon trong `webapp/static/v2/ui2.js` (Wifi, Hồ bơi, Gym, Thang máy, An ninh 24/7, Chỗ đậu xe, Máy giặt riêng, Điều hoà). Danh sách tiện ích của 8 căn là DỮ LIỆU BỊA; căn 2 không có tiện ích. Hàng 4 xếp bằng script nhỏ trong mẫu: chọn số mục vừa một dòng rồi "+N", không bao giờ cắt "…" giữa chữ.

| Bản | Ảnh | Cao dòng | Căn trọn trong khung 844px |
|---|---|---|---|
| B80 | 80 | 108 px | 5 |
| B4 / B4h | 92 vuông (= cao khối 4 hàng chữ 92) | 120 px | 4 |

B4h: dòng vẫn cao 120px khi ẩn hàng 4 vì ảnh 92 quyết định chiều cao (ảnh căn giữa theo chiều dọc), nên ẩn hàng không thêm được căn vào khung.
Để chữ vừa cột hẹp (252px), "Thiếu N" ở hàng 2 rút còn icon + số. Tên hàng 1 và địa chỉ hàng 3 bị "…" nhiều hơn (địa chỉ cạnh "Cần kiểm tra lại"). Thông số, giá, trạng thái, tiện ích không bị cắt; không hex ngoài token.
