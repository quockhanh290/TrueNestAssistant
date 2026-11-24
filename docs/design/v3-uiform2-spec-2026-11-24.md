# Đặc tả UIFORM2-24-11 — 24/11/2026

Test chấp nhận: `tests/test_v3_uiform2.py` (7 test; trên main 99b09216 đỏ 6, xanh 1 là GUARD). Màu chỉ qua token.

## 1. Lối vào "Mẫu tin mới" — không phải lỗi
`/tools/templates/new` mở từ nút "Thêm mẫu" ở `/tools/templates` (`pages-tools3.js:229-230`), màn này là dòng "Mẫu tin nhắn" trong `/clients` (`pages-clients.js:31`). Hub › Quản lý khách › Mẫu tin nhắn = 2 chạm tới màn có nút; khớp bản đồ trang dòng 45. Không sửa.

## 2. Đã đo (390px, server thử)
| # | Lỗi | Gốc | Số đo |
|---|---|---|---|
| A | `/deals/<id>` xoá hoa hồng rồi Lưu | `pages-deals.js` `bodyForChanges` gửi `commission_amount:""`; nút Lưu không bao giờ khoá; chỉ có toast chung "Bạn bổ sung thông tin còn thiếu…" (mất sau vài giây, không chỉ vào ô) | PUT /api/deal → 400; không có `.tn-fr__err` |
| B | Mũi tên ô chọn méo | `v3.css:577` hai gradient 45°/135° cách nhau 5px, mỗi cái 5px: vỡ thành 2 mảnh rời | `viewing-new`: 2 thành phần liền, hình răng cưa |
| C1 | Ô ngày → nút "Trống ngay" | `.v3-dtp--date` liền kề `button.tn-btn--soft` không khoảng hở | hở DOM 0px |
| C2 | Chữ xem trước mẫu → cảnh báo chỗ điền lạ | `.v3-prevtxt` liền kề `.v3-prev__bad` | hở DOM 0px |

## 3. Hợp đồng sửa
- **A:** khi ô hoa hồng rỗng/không đọc được: hàng `.tn-fr` có lớp `is-bad` và `<div class="tn-fr__err" role="alert">` hiện câu "Nhập số tiền hoa hồng." (tiếng Việt, ngay dưới ô, hiện lúc `change`/`input`); nút Lưu khoá (`disabled`) cho tới khi hợp lệ; không gửi PUT. Nhập số hợp lệ thì xoá lỗi và mở nút. Cách làm theo `pages-forms-*` (F3) cho ô thiếu. Chỉ sửa `webapp/static/v3/pages-deals.js` (+ CSS v3 nếu cần).
- **B:** mũi tên ô chọn là MỘT hình liền (tam giác/chevron rộng 8–16px, cao 4–10px), màu `var(--b-ink-3)`, căn giữa dọc. Chỉ sửa `webapp/static/v3/v3.css` dòng 577 (không đụng v2).
- **C1/C2:** hở ≥ `var(--s-2)` (8px) bằng token, chỉ trong `v3.css`. Không đổi cấu trúc DOM nếu margin giải quyết được.
- Không sửa: `/s/`, `share.py`, `router.js`, kho, `listing_codes.json`.

## 4. Ghi bỏ (đã xem ảnh 390px, không sửa)
`/listings` lhead→chips và chips→lnav (hở thấy được ~6px, chip hàng cuộn), cnt→foot (hai dòng chữ), hub header→page (cấu trúc, mép trên trang), client-edit notes→dup (cần trạng thái trùng tên; chưa dựng được ảnh — còn mở).

## 5. Nhãn "Theo người" / "Theo đầu người" — CHỜ ĐIỀU PHỐI
"Theo đầu người": 7 chỗ (pages-canxem.js, pages-dupupdate.js v3, v2/pages-canxem.js, db/listing_rules.py×2). "Theo người": 1 chỗ nhưng là `data/listing_codes.json` (nguồn của chip form + bài đăng vi), và bị ghim bởi `tests/acceptance/labels_kzr/test_labels_kzr_table.py` + `codes_main_d6936a2.json` (bài vi giữ nguyên từng byte). Đổi JSON phải sửa test chấp nhận + đổi chữ bài đã gửi cho khách → cần OK.
