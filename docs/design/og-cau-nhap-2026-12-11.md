# Thẻ xem trước link — câu chữ chờ Khanh duyệt (OGAUDIT 11/12/2026)

Không có câu chữ mới viết tay. Mọi chữ dưới đây ghép từ nhãn đã có trên trang (cùng cách ghép của thẻ /s/ đã duyệt 07/12).
Chỗ mới chỉ là **nơi dùng** và **cách ghép**; Khanh duyệt nguyên văn từng dòng.

## 1. Căn mở từ trang môi giới cá nhân (`/m/<tên>/<mã căn>`)
Trước: chữ «Căn hộ Sơn Trà» / «28 triệu / tháng», ảnh gốc của căn (không có giá đè lên ảnh).
Sau: thẻ giống hệt `/s/` một căn (ảnh tràn, giá đè ảnh), **không có tên toà nhà** (giữ riêng tư của /m/).

| Chỗ | Cách ghép | Ví dụ (căn thật trên staging) |
|---|---|---|
| Tiêu đề | loại căn + quận · giá | «Căn hộ Sơn Trà · 28 triệu / tháng» |
| Mô tả | số PN · diện tích · phường · trạng thái | «3 PN · 112 m² · An Hải · Còn trống» |
| Chữ trên ảnh | loại căn + quận · phường | «Căn hộ Sơn Trà · An Hải» |
| Tên trang | TrueNest | |

Tiếng Anh: cùng cách ghép bằng nhãn tiếng Anh của trang /s/.

## 2. Trang so sánh của /m/ (`/m/<tên>/so-sanh?ids=...`)
Trước: không có thẻ nào. Sau: thẻ nhiều căn của `/s/` (lưới 3–4 ảnh, khoảng giá).

| Chỗ | Cách ghép | Ví dụ |
|---|---|---|
| Tiêu đề + chữ trên ảnh | nhãn có sẵn «So sánh N căn» | «So sánh 2 căn» |
| Mô tả | tên môi giới · khoảng giá · tối đa 3 khu | «Kevin Do · 5,5 – 13,5 triệu / tháng · Hải Châu · Thanh Khê» |

## 3. /premium và /legal/<tài liệu>
Trước: không có thẻ. Sau: ảnh landing (đã chốt) + chữ có sẵn của trang.
- /premium: tiêu đề «Gói Premium TrueNest», mô tả «Thêm công cụ để môi giới ghép khách và đăng tin nhanh hơn.»
- /legal/privacy (link gửi trong tin đồng ý của bot khách): tiêu đề = tên tài liệu, không mô tả.

## Không đổi (cần Khanh quyết nếu muốn đổi)
- `/kho` và `/kho/<mã>`: thẻ chung «TrueNest» + ảnh landing. Link `/kho/<mã>` là kết quả yêu cầu của khách,
  đi bằng nút trong bot khách (nút không có thẻ xem trước). Làm thẻ riêng từng yêu cầu thì phải đọc kho phía máy chủ.
