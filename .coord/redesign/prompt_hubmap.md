Đọc và tuân thủ D:\TrueNest\codex_rules.md trước khi làm. Cây làm việc: D:\TrueNest\TrueNestHM (tách từ main 413c71d). Chỉ sửa trong cây này. Không commit.

VIỆC: REDESIGN HUBMAP — làm xanh tests/acceptance/redesign/test_redesign_hubmap.py và tests/acceptance/b12map/test_b12map.py (Opus viết/sửa theo quyết định chủ dự án 07/11; KHÔNG được sửa hai tệp test này). Đọc docstring đầu test_redesign_hubmap.py.
MẪU ĐÃ DUYỆT (chuẩn bố cục, khoảng cách, cỡ chữ; đọc HTML/CSS của mẫu và README):
- Trang chính: UI/mock-hub-2026-11-07/hub-b.html (+ hub-b-max.html ca đầy), hub.css.
- Thẻ bản đồ: BỐ CỤC của map-b.html (ảnh 2:1, chip "Vị trí gần đúng · <đường>" nằm trên ảnh, bản quyền "© OpenStreetMap" nhỏ ở góc ảnh, dòng "Mở Google Maps" có icon ngay dưới ảnh) + MÀU của map-a.html (chế độ tối chỉ giảm sáng ảnh bằng filter brightness, KHÔNG invert/hue-rotate) + GIỮ VÒNG TRÒN XANH của map-a (lớp phủ SVG circle hoặc phần tử [data-map-ring], viền màu var(--acc-blue) + nền mờ, tâm ở giữa ảnh, bán kính = radius_m / (mét mỗi px ở zoom+1) trên ảnh rộng 1280, co theo bề rộng hiển thị).
Ảnh chụp so sánh: UI/mock-hub-2026-11-07/shots/compare-hub-dark.png, compare-map-dark.png.

PHẠM VI:
1. Trang chính (webapp/static/v2/pages-hub.js + app2.css phần .tn-page--hub + ui2.js chỗ dựng icon/row/navRow/chevron/sec nếu cần):
   - tiêu đề nhỏ xám (--c-muted, ≤14px): "Hôm nay · <ngày gọn>", "Khách cần căn · N", "Quản lý" (nhóm 5 dòng điều hướng);
   - mọi dòng 52px (dòng Hôm nay, dòng khách có avatar, dòng điều hướng); cột đầu chung tâm cho icon và avatar (avatar ≤40px);
   - icon dòng 24px đúng viewBox 24 (1:1), vị trí nguyên px; chevron cùng độ dày nét hiển thị với icon (vd viewBox 16 nét 2 ở 16px, hoặc tương đương); icon Cài đặt theo mẫu;
   - một thang khoảng cách: khoảng trên mọi tiêu đề bằng nhau và ≥16px, tiêu đề→nhóm bằng nhau ≤12px;
   - khách đã hiện trong "Khách cần căn" không lặp thành dòng ở Hôm nay (lọc ở pages-hub.js; KHÔNG đổi db/today.py vì bot dùng chung);
   - "Xem tất cả" chỉ hiện khi nhóm còn mục bị ẩn (Hôm nay > 3 mục hiển thị được, khách > 3);
   - ca đầy (3 việc + 3 khách + 5 điều hướng) vừa một màn hình 844px.
   - CHÚ Ý: các màn khác dùng chung UI.row/ICON. Nếu đổi cỡ icon/chevron ở hàm dùng chung, chạy lại toàn bộ tests/acceptance/redesign/ và các test UI liên quan; nếu chỉ muốn đổi cho hub thì giới hạn bằng .tn-page--hub. Không để luật hub lan sang dòng căn B4 (.tn-lr) — test_redesign_r1_guards.py và test_redesign_b4.py phải xanh.
2. Ảnh bản đồ (map_render.py): tile zoom = ZOOM[level] + 1, ảnh 1280×640 (đủ tile để phủ, ≤ 24 tile, vẫn dùng cache 7 ngày và TILE_DELAY_S), KHÔNG vẽ vòng hay chữ bản quyền vào ảnh. map_service: ảnh cũ (src_key dạng 'level:lat:lon:radius' của bản cũ) phải được vẽ lại — thêm phiên bản vào khoá (vd map_geo.map_src_key thêm tiền tố 'v2:') để refresh_listing_map không coi là 'unchanged'; tên tệp theo khoá mới. Payload broker/public thêm thông tin đủ để vẽ vòng (vd ring tỉ lệ đường kính/bề rộng ảnh).
3. Thẻ bản đồ chi tiết căn (pages-listings.js:454): bỏ style inline, dùng lớp CSS trong app2.css; ảnh khung 2:1; vòng + chip + bản quyền phủ trên ảnh; dòng "Mở Google Maps" (icon + ›, cao ≥44px) ngay dưới ảnh. Màu chỉ qua token, không hex.
4. Trang khách /s/ (webapp/share.py khoảng dòng 600, CSS của trang /s/): cùng ảnh mới nên thêm lớp phủ vòng xanh (svg circle) và bản quyền chỉ một lần.

RÀNG BUỘC: CLAUDE.md của repo (màu chỉ qua tokens.css, phông tự lưu, không hex trong tệp giao diện). Không đụng tệp ngoài: pages-hub.js, pages-listings.js, ui2.js, app2.css, map_render.py, map_service.py, map_geo.py, webapp/share.py (+ CSS của /s/ nếu ở tệp riêng), và test cũ buộc phải đổi vì quyết định này (ghi rõ từng test và lý do trong báo cáo; KHÔNG sửa test để che lỗi).
TRƯỚC KHI NỘP (R26): chạy test_redesign_hubmap.py, b12map, toàn bộ tests/acceptance/redesign/, và mọi tệp tests/ có nhắc map_render|map_service|map_geo|map-block|tn-map|pages-hub|navRow|tn-page--hub|today_items|open_clients (grep -l). Báo số đạt/trượt từng tệp. Trình duyệt không mở được trong sandbox thì ghi "không chạy được", KHÔNG gọi là lỗi cũ.
BÁO CÁO: tệp sửa, tóm tắt từng mục 1–4, test cũ đã đổi + lý do, số test, chỗ còn lệch so với mẫu.
