# ADMINCFG — đồng nhất layout và padding (07/11/2026)

Đo bằng Chromium/Playwright ở viewport 390×844; light và dark có cùng hình học. `L/R` là inset từ mép viewport. Thứ tự chiều cao row đúng theo thứ tự hiển thị từ trên xuống.

| Trang / khối | Trước — L/R, chiều cao row (px) | Sau — L/R, chiều cao row (px) |
|---|---|---|
| Settings (mốc chuẩn) | heading 26/26; group 16/16; rows `44,44,44` và `44` | không đổi |
| Admin home — Tổng quan | không heading; card 32/32, H64 | heading chuẩn 26/26; card 16/16, H64 |
| Admin home — Cấu hình | heading 26/26; group 16/16; rows `50,66,66,50` (chỉ row có subtitle mới >44) | không đổi; cùng cấu trúc shared của Settings |
| Admin home — footnote | block 16/16; mép chữ 30/30, H60 | block 16/16; mép chữ 65/28, H62; trái trùng mép label row |
| Admin home — Nhật ký | heading 26/26; group 16/16; row `50` | không đổi; row có subtitle |
| Nhóm Môi giới | heading 26/26; group 16/16; rows `48,54,44,44,44,44,44` | heading 26/26; group 16/16; rows `44,44,44,44,44,44,44` |
| Nhóm Khách thuê | heading 26/26; group 16/16; rows `48,44,44,44,44,44,44,44,44,44,44` | heading 26/26; group 16/16; 11 rows đều `44` |
| Nhóm Tiền & gói | heading 26/26; group 16/16; rows `48,48,54,54,44,44,44,44,44,44` | heading 26/26; group 16/16; 10 rows đều `44` |
| Nhóm Hệ thống | heading 26/26; group 16/16; rows `44,44,44,54,54` | heading 26/26; group 16/16; 5 rows đều `44` |
| Footnote dưới mỗi nhóm | block 16/16; mép chữ 30/30, H42 | block 16/16; mép chữ 65/28, H44; trái trùng mép label row |
| Nhật ký thay đổi | heading 26/26; group 16/16; rows `50,50,70,70,50,70` | heading 26/26; group 16/16; 6 rows có subtitle đều `50` |
| Editor sheet | sheet 0/0; head/body/input/save/reset 16/16; meta 18/18; H `44/244/52/46/46` | không đổi; padding ngang chuẩn 16 |
| Loading | block 16/16, H230; không có row | không đổi |
| Lỗi mạng | block 16/16, H302; không có row | không đổi |
| Hết phiên | block 16/16, H240; không có row | không đổi |
| Không có quyền | block 16/16, H240; không có row | không đổi |
| Rỗng | block 16/16, H220; không có row | không đổi |

`đã đổi` trước đây là một dòng `<small>` riêng làm row nhảy chiều cao. Sau sửa, giá trị và dấu đổi nằm cùng một dòng, canh phải và ellipsis; row chỉ có hai dòng khi có subtitle. Ảnh đối chiếu và số đo máy nằm trong `shots/` và `shots/capture_log.json`.
