# Hướng B "Ảnh trước": kho căn như một bộ sưu tập (4/11/2026)

Mẫu HTML tĩnh, không sửa code sản phẩm. Tệp: `detail.html`, `list.html`, `home.html`, `mock.css` (nối sau `mock-polish/mock.css`), `build.py`, `shot_after.py`, `check_gates.py`. Ảnh: `shots/`, số đo: `shots/measure.json`, `shots/gates.json`.

## Ý tưởng
Nhận ra căn bằng ảnh trước tên. List = lưới 2 cột ảnh vuông; detail = ảnh tràn ngang 300px + dải thumbnail; home = dải ngang "Căn mới cập nhật".
Chữ trên ảnh nằm trên lớp mờ `--mk-photo-veil` (86% `--c-surface`): màu nền thẻ theo theme nên chữ `--c-text` tương phản sáng và tối.

## Số đo (390x844, tối)
- detail: y đáy khối giá (veil trên ảnh) 352; đáy thẻ liên hệ 530; đáy banner thiếu 582; nút đáy cao 72, giới hạn 772. Ảnh cao 300 (polish 220).
- list: ô cao 261 (ảnh vuông 175 + tên + địa chỉ + hàng 3 nút 44px); 4 ô trọn trong khung đầu (2 hàng), hàng 3 dở; chiều dài trang 1071 cho 6 ô.
- home: đáy nội dung y=762, màn trống (844-762)/844 = 9,7%, không cuộn dọc (dải ảnh cuộn ngang).
- Chữ < 12px: 0 (xem `measure.json` small_lt12).

## Cổng G1-G6
G1 0 hex/rgb; G2 detail=1 fixed ở đáy, list/home 0; G3 đạt (352, 530 < 772); G4 đạt; G5 đạt (sáng khác tối, 3/3 phông).
**G6 ĐỎ ở vế "cao thẻ <= 150"**: vế cuộn home và vế "thẻ trọn khung đầu >= 3" đạt (4), nhưng ô lưới cao 261 > 150. Ngưỡng 150 viết cho thẻ ngang, ô vuông của lưới không thể thấp hơn; không nới cổng, ghi lại để điều phối quyết. So đúng nghĩa: polish 3 thẻ/khung đầu (148 mỗi thẻ), B 4 ô/khung đầu nhưng mỗi ô chỉ có ảnh + giá + tên.

## Tự nhìn tương phản chữ trên ảnh
- Giá (Space Grotesk 20/28px) trên veil: rõ ở cả sáng và tối, cả khi ảnh sáng (p1, p3).
- Chữ phụ trên veil ("2PN · 65 m²", `--c-muted` 12px): trên ảnh sáng ở chế độ tối còn xám trên xám, yếu nhất; chấp nhận được nhưng là điểm yếu. Nếu thực tế kém thì đổi sang `--c-text`.
- Nhãn trạng thái, "Thiếu N" dùng nền `--mk-photo-chip` (90% `--c-surface`), không để chữ màu trên ảnh trần (lần đầu dùng `--st-attn-bg` trong suốt thì chữ cam chìm trên ảnh tối, đã sửa).
- Ảnh có hình mờ "HAVILAND" của nguồn; không liên quan thiết kế.

## Trường API
Như polish (`title, price, street, ward, district, status, availability, available_from, photos[], photo_count, bedrooms, bathrooms, area_m2, quality_missing, phone`). Dải thumbnail dùng `photos[]` (+N = `photo_count` - 5, số mẫu). "Căn mới cập nhật" của home: **API chưa có truy vấn "căn mới cập nhật"** (`get_today` không trả); mẫu giả định lấy N căn mới sửa gần nhất từ danh sách căn (`photos[0].thumbnail, price, title, availability`), cần endpoint hoặc trường mới. Số mẫu 291 / 12 khách lấy từ `counts`.
Ô không ảnh ("Chưa có ảnh"): không có `photos[]`; ô thay có icon máy ảnh + câu nhắc bổ sung ảnh.

## Chỗ lệch / giữ từ polish
- Thẻ liên hệ không có tên chủ nhà (API không có), như polish.
- Hàng 3 nút Gọi/Chia sẻ/Đặt lịch giữ dưới mỗi ô để mọi hành động <= 2 chạm; hàng này chiếm 44px/ô, là cái giá của việc giữ chạm.
- Home không vượt luật 18/10: dải ảnh nhỏ là "một dải", không là KPI; nhưng đây vẫn là nội dung ảnh trên trang chính nên cần chủ dự án xem có coi là phá hướng "tối giản" không (đề xuất: ghi nhận như đề xuất đổi khung, bản này là mặc định trong khung vì Hôm nay 3 dòng + 5 dòng điều hướng vẫn đủ trong một màn).

## Đếm chạm từ trang chính
Dashboard, Quản lý khách, Hồ sơ, Cài đặt: 1. Quản lý căn: 1. Mở chi tiết căn: 1 (thẻ dải ảnh) hoặc 2 (qua list). Gọi / Gửi khách / Đặt lịch xem: 2 (hàng nút trên ô list). Thêm căn: 2. Không hành động nào > 2.

## Đề xuất sửa tokens.css
- `--mk-photo-veil: color-mix(in srgb, var(--c-surface) 86%, transparent)` dưới giá/chữ đè ảnh (tên đề xuất `--c-photo-veil`).
- `--mk-photo-chip` đã có ở polish (90% `--c-surface`), dùng cho nhãn trạng thái và "Thiếu N" trên ảnh.
Không cần token khác.

## ĐỀ XUẤT PHÁ LUẬT
Không có.

## Tệp sản phẩm sẽ phải sửa nếu duyệt (chỉ đọc)
- `webapp/static/v2/ui2.js`: `listingCard` thành ô lưới (ảnh vuông + veil + hàng nút).
- `webapp/static/v2/pages-listings.js`: lưới 2 cột cho danh sách; chi tiết: hero tràn ngang, dải thumbnail, veil giá.
- `webapp/static/v2/pages-hub.js`: dải "Căn mới cập nhật" (cần dữ liệu mới từ `webapp/api.py`).
- `webapp/static/v2/app2.css`: lớp `tn-lc`, `tn-detail__hero`, lớp mới cho veil/grid/hscroll.
- Test ghim class: `tests/acceptance/uifix`, `uipolish1`, `uipolish3`, `multi`.
