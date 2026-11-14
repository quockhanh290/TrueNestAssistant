# Trang chính + thẻ bản đồ, mẫu tĩnh (07/11/2026) - chưa sửa app

Dựng lại: `python build.py` rồi `PYTHONIOENCODING=utf-8 python shoot.py` (Playwright, 390x844, DPR 3). `tokens.css` chép từ `webapp/static/v2/tokens.css` (chỉ đổi đường dẫn phông); không có mã hex nào ngoài tệp đó.
Ảnh: `shots/compare-hub-{dark,light}.png`, `compare-map-{dark,light}.png`, `compare-hub-max.png` (3 việc + 3 khách), `metrics.json`. Ảnh hiện trạng trang chính là chụp app thật (WEBAPP_DEV, API giả).

## Đo icon trang chính hiện tại (app thật, 390px, tối, DPR 3)
Cả 7 icon dòng: viewBox 0 0 24 24, thuộc tính width/height = 23, stroke-width 2, transform không có.
- Tỉ lệ vẽ 23/24 = 0,9583, nét thật 1,917 px (5,75 px máy): không nguyên.
- Vị trí x = 31,5, y = .5 ở mọi dòng (94,5 px máy): nửa điểm ảnh, nên nét nhoè. Icon 23 nằm trong hộp 24 (lệch 0,5).
- Chevron `›`: 16px, tỉ lệ 0,667, nét 1,333 px, mực 4x8 px. Nét icon 1,917 vs chevron 1,333: không đều độ dày.
- Cỡ mực (rộng x cao, px): làm mới 17,3x17,3; cảnh báo 19,2x17,3; Dashboard 20,1x15,3; Quản lý căn 19,2x19,2; khách 19,2x17,3; Hồ sơ 13,4x17,3; Cài đặt 15x14,9. Chênh 13-20 px: không đều cỡ (Cài đặt là đường vẽ tay riêng, nhỏ nhất).
- Cắt mép: đo getBBox cộng nửa nét so với viewBox: không nét nào vượt (lề trong 0-4,4 đơn vị). Vậy "bị cắt" không do viewBox; nghi do nét 1,917 nhoè + chevron mỏng sát mép ảnh. Chưa chứng minh được cắt thật bằng số.
- Khoảng dọc (px): tiêu đề→nhóm Hôm nay 8; nhóm Hôm nay→tiêu đề Khách 0 (dính, app2.css:732 margin-top 0); tiêu đề→thẻ khách 8; thẻ khách→nhóm điều hướng 10. Bốn khoảng khác nhau. Chiều cao dòng: 48 (Hôm nay một và hai hàng đều 48 vì ép min-height) nhưng dòng khách 64; avatar 44 tâm x=52, icon 23 tâm x=43: lệch 9 px.

## Mẫu (đo trên mẫu: 15 icon, nét hiệu dụng 2,0 px, tỉ lệ 1, x/y nguyên ở DPR 3, cột đầu 40 px tâm x=50 cho cả icon lẫn avatar)
Chung: icon 24x24 đúng 1:1, nét 2; chevron vẽ riêng ở lưới 16 (nét 2, không scale); Cài đặt chuyển sang Lucide (mực 20x20); thang 4/8/16/24: tiêu đề cách nhóm trên 24, cách nhóm dưới 8 (A) / 6 (B); dòng cao đều trong mẫu; "Xem tất cả ›" chỉ hiện khi có mục bị ẩn (mẫu không có); Kevin Do chỉ ở Khách cần căn (việc theo dõi khách không lặp ở Hôm nay); ngày gọn "CN, 08/11".
- **hub-a**: thoáng. Dòng 56, tiêu đề đậm 16 trắng, ngày xám bên phải tiêu đề Hôm nay, "N khách" bên phải tiêu đề Khách. Đáy nhóm điều hướng y=640 (3 việc + 3 khách: y=808, sát đáy 844 nếu có header Telegram + vùng an toàn thì phải cuộn nhẹ).
- **hub-b**: gọn. Dòng 52, tiêu đề nhỏ xám kiểu Cài đặt Telegram (13/500), "Hôm nay · CN, 08/11" một cụm. Đáy y=596 (tối đa y=752): luôn vừa một màn hình.
Hiện trạng đáy y=532 vì dòng 48 và các khoảng 0-10.

## Thẻ bản đồ (ảnh minh hoạ: ô OSM z17 thật có sẵn trong photos/_tiles, cùng một chỗ cho cả ba)
Số đo hiện trạng: ảnh 640 px hiển thị 358 css px = 1074 px máy DPR 3, phóng 1,68 lần; bản quyền 2 lần (trong ảnh + dòng chữ); "Mở Google Maps" không icon/mũi tên; nền trắng chói ở chế độ tối.
Ảnh `map-new.png` trong mẫu là ảnh z17 phóng 2x bằng Lanczos, CHỈ ĐỂ MINH HOẠ BỐ CỤC: độ nét thật không chứng minh được vì chưa tải ô z18 (đề xuất app: 1280x800 từ ô zoom+1, 24 ô thay vì 9; 1074/1280 = 0,84 lần, tức không phải phóng).
Chung: vòng và chữ bản quyền không vẽ vào ảnh; vòng vẽ bằng SVG phủ ảnh (màu --acc-blue, viền 2px + nền 14%), bản quyền một lần "© OpenStreetMap" nhỏ 10px ở góc ảnh, "Mở Google Maps" thành dòng có icon + mũi tên.
- **map-a**: ảnh 8:5, vòng viền mảnh + nền mờ; dưới ảnh nhãn "Vị trí gần đúng" + đường/phường; dòng "Mở Google Maps" + icon mở ngoài (↗). Tối: giảm sáng ảnh (brightness .74, saturate .8). Ít thay đổi nhất.
- **map-b**: ảnh 2:1 thấp hơn (đỡ chiếm màn), không vòng cứng mà vùng mờ gradient + chấm giữa, nhãn gộp thành chip trên ảnh, cả ảnh bấm được; tối: đảo màu bản đồ (invert + hue-rotate) cho hợp nền tối. Rủi ro: màu đảo làm đổi nghĩa màu nhãn OSM (đường vàng thành xanh); cần duyệt bằng mắt.

## Chưa làm / không đo
Chưa thử trên Telegram iPhone thật (mục C của CLAUDE.md). A/B chưa chạm mã app, nên "khách trùng" và "Xem tất cả" mới là hành vi mẫu, app phải đổi pages-hub.js.
