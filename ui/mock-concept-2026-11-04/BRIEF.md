# Đề bài chung: mẫu concept 4/11/2026 (chỉ mẫu HTML tĩnh, không sửa code sản phẩm)

App: mini app Telegram cho môi giới cho thuê ở Đà Nẵng, công cụ làm việc hằng ngày.
Dựng 3 màn theo HƯỚNG được giao: `detail.html` (chi tiết căn), `list.html` (danh sách căn), `home.html` (trang chính).
Đường gốc để so: `UI/mock-polish-2026-11-04/` (đã duyệt). Xem `compare/*.png`, README.md, mock.css, build.py.

## Đọc trước (theo đoạn, không đọc nguyên tệp lớn)
- `UI/mock-polish-2026-11-04/README.md` (trường API cho từng khối, cổng, đếm chạm).
- `webapp/static/v2/tokens.css` (tên biến). `CLAUDE.md` repo, mục "Thiết kế giao diện" + A1–A7 + "Cổng kiểm".

## Luật (không được phá; muốn phá thì ghi thành mục "ĐỀ XUẤT PHÁ LUẬT" riêng trong README kèm lý do đo được, và vẫn làm bản trong luật làm mặc định)
- Màu chỉ qua `var(--...)` của tokens.css. Token mới chỉ dựng bằng `color-mix` từ `--st-*`, `--acc-*`, `--c-surface*`, đặt tên `--mk-*` trong mock.css của hướng, và liệt kê trong README mục "Đề xuất sửa tokens.css". Không mã hex/rgb trong html/css của thư mục.
- Màu ngoài theme chỉ thuộc bộ trạng thái (`--st-*`) hoặc 6 màu nhấn (`--acc-*`).
- Phông: Be Vietnam Pro (chữ), Space Grotesk (giá, số), JetBrains Mono (số mono nhỏ), nạp từ `/static/v2/fonts/` như mock.css của polish.
- Thanh đầu và nút Back do Telegram vẽ: không tự vẽ. Không tab dưới, không nút nổi/FAB. Nút đáy tự vẽ tối đa 2, CHỈ ở detail; list và home không có phần tử fixed/sticky ở đáy.
- Chi tiết căn: giá + liên hệ (số điện thoại + nút Gọi) thấy trọn trong khung đầu 390x844, trên nút đáy (y < 772).
- Mọi hành động thường dùng ≤ 2 chạm từ trang chính (Gọi, Gửi khách, Đặt lịch xem, Thêm căn, mở chi tiết, Dashboard, Quản lý khách, Hồ sơ, Cài đặt). Trang chính vẫn phải tới được Dashboard, Quản lý căn, Quản lý khách, Hồ sơ, Cài đặt.
- Không chữ < 12px. Nút chạm ≥ 44px (chip lọc 36px được, theo `--chip-h`).
- Ảnh: dùng lại `UI/mock-polish-2026-11-04/img/p1..p5.jpg` (đường dẫn tương đối `../../mock-polish-2026-11-04/img/`). Có ít nhất 1 căn không ảnh trong list.

## Dữ liệu: chỉ trường API có thật (đã đo trong webapp/api.py)
- Thẻ/chi tiết căn: `title, price, street, ward, district, status, availability, available_from, photos[], photo_count, bedrooms, bathrooms, area_m2, furnishing, floor_number, pet_policy, quality_score, quality_missing, phone` (+ các trường "Thông tin thêm" trong README polish). KHÔNG có tên chủ nhà.
- Trang chính `/api/today` (`get_today`, api.py ~1515–1625): `viewings` (hôm nay: time, client_name, listing_title, status_label), `followups` (name, summary, urgency, days_since_update), `today_items`, `stale_listings.count`, `listed_count`, `status_counts`, `counts.listings`, `counts.clients` (TỔNG khách mọi trạng thái, không phải "đang tìm"), `counts.viewings_upcoming` (mọi lịch sắp tới, KHÔNG có số theo tuần), `counts.xbroker_pending`, `month_summary.total_commission_vnd`.
- Ô số nào không có trường thật thì ghi chú dưới ô là "số mẫu, API chưa có" trong README, không đặt nhãn sai nghĩa (ví dụ không ghi "Lịch xem tuần này"; ghi "Lịch sắp tới").

## Công cụ (chép từ polish vào thư mục hướng rồi sửa đường dẫn/danh sách màn, không nới cổng)
- Máy chủ tĩnh ĐANG CHẠY ở http://127.0.0.1:8792 (phục vụ /static/, /UI/, /webapp/). Không tự bật máy chủ khác, không tắt nó.
- `build.py` (sinh html, có sprite icon), `shot_after.py` (chụp 390x844 @2x, sáng + tối, `-first` + `-full`, data-scheme đặt trên `<html>`, băm sha256), `check_gates.py` (G1–G6). Sửa BASE thành `.../UI/mock-concept-2026-11-04/<huong>/`, MEN = detail, list, home. Bỏ phần ghép trước/sau trong shot_after (điều phối tự ghép 4 cột).
- Ảnh ra: `<huong>/shots/<man>-<light|dark>-<first|full>.png`, số đo `<huong>/shots/measure.json`, cổng `<huong>/shots/gates.json`.
- G6 của list giữ nghĩa "đếm thẻ trọn trong khung đầu + cao thẻ"; nếu hướng dùng lưới/dòng, đếm mỗi ô/dòng là một thẻ. Đỏ thì sửa mẫu, không nới cổng.

## Đo thêm (ghi vào measure.json và README)
- detail: y đáy khối giá, y đáy thẻ liên hệ (khung đầu, tối).
- list: chiều cao thẻ, số thẻ trọn trong khung đầu.
- home: y đáy nội dung, % màn trống = (844 − đáy nội dung)/844, có cuộn không.

## Không đụng
`webapp/` (chỉ đọc), `UI/mock-polish-2026-11-04/` (chỉ đọc), thư mục của hướng khác, các cây TrueNestTRF/CC/SF, DB. Không git add/commit.

## Báo cáo cuối (≤ 40 dòng, tiếng Việt)
Ý tưởng chính 1 câu; kết quả G1–G6; các số đo trên; đếm chạm cho các hành động thường dùng; luật nào phải đổi (nếu có); token mới đề xuất; danh sách tệp sản phẩm sẽ phải sửa (đọc webapp/static/v2/ chỉ để biết tên tệp/hàm, không sửa).
