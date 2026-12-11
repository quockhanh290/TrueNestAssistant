# Thẻ xem trước link — câu chữ (OGAUDIT 11/12/2026)

**Khanh duyệt hết 11/12/2026** (nguyên văn «Duyệt hết, làm đi»), kể cả các thẻ ảnh vẽ mới (ảnh mẫu 06, 08, 13, 15, 17–21).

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
| Mô tả | khoảng giá · tối đa 3 khu (không tên môi giới: đọc tên là thêm một lần đọc DB, Khanh dặn không làm chậm app) | «5,5 – 13,5 triệu / tháng · Hải Châu · Thanh Khê» |

## 3. /premium và /legal/<tài liệu>
Trước: không có thẻ. Sau: ảnh landing (đã chốt) + chữ có sẵn của trang.
- /premium: tiêu đề «Gói Premium TrueNest», mô tả «Thêm công cụ để môi giới ghép khách và đăng tin nhanh hơn.»
- /legal/privacy (link gửi trong tin đồng ý của bot khách): tiêu đề = tên tài liệu, không mô tả.

## 4. Trang môi giới cá nhân (`/m/<tên>`) — ảnh vẽ mới
Trước: ảnh gốc của một căn (staging: ảnh thử 640×480). Sau: lưới 3–4 ảnh căn (căn môi giới chọn làm ảnh đại diện đứng đầu),
đè chữ. Tiêu đề và mô tả của thẻ **giữ nguyên** (O1, O2 đã có). Chữ MỚI chỉ nằm trên ảnh:

| Chỗ trên ảnh | Tiếng Việt (nháp) | Tiếng Anh (nháp) |
|---|---|---|
| Số to + chữ nhỏ (O4) | «13» + «căn cho thuê ở Đà Nẵng» | «13» + «homes for rent in Da Nang» |
| Hàng tên | avatar (ảnh, không có thì chữ cái đầu) + tên môi giới | như tiếng Việt |
| Dòng khu | tối đa 3 khu nhiều căn nhất, cách nhau « · » | tên khu bỏ dấu |
| Dòng giá (O5) | «từ 5,5 triệu / tháng» (giá thấp nhất) | «from 5.5 M ₫ / month» |

## 5. `/kho` và `/kho/<mã>` — ảnh vẽ mới
Trước: chỉ chữ «TrueNest» + ảnh landing. Sau: lưới 4 ảnh căn đầu kho.

| Chỗ | Tiếng Việt (nháp) | Tiếng Anh (nháp) |
|---|---|---|
| Tiêu đề (có sẵn ở trang kho) | «Kho TrueNest» | «TrueNest Listings» |
| Mô tả | «10 căn cho thuê · Hải Châu · Ngũ Hành Sơn · Sơn Trà · từ 6,8 triệu / tháng» | «10 homes for rent · … · from 6.8 M ₫ / month» |
| Trên ảnh | «10» + «căn cho thuê», «Kho TrueNest», dòng khu, dòng giá | như trên |

Kho chưa ghi thành phố nên trên ảnh không ghi «ở Đà Nẵng».

## 6. Link hết hạn / không tìm thấy
- `/s/` hết hạn hoặc sai: trước không có thẻ; sau = ảnh landing + câu màn hình có sẵn
  («Liên kết không còn hiệu lực» / «Hãy liên hệ môi giới để nhận link mới.»; «Không tìm thấy trang này» / …).
- `/m/` không tồn tại: trước chỉ chữ «TrueNest»; sau = thêm ảnh landing, chữ giữ nguyên.

## Chưa làm
- `/kho/<mã>` dùng chung thẻ của cả kho, chưa có thẻ riêng từng căn/yêu cầu (link này đi bằng nút trong bot khách).
- Link `t.me/…`: Telegram tự vẽ từ hồ sơ bot (@BotFather), ngoài code.
