# Bàn giao POLISH: thăm dò thiết kế mini app môi giới (4/11/2026, giờ Calgary 21:xx)

## Đã xong
- Đã chụp hiện trạng 5 màn × sáng/tối, kèm số đo: UI/mock-polish-2026-11-04/before/ (shot_before.py, measure.json).
- Đã có 3 màn mẫu + bản B của trang chính: UI/mock-polish-2026-11-04/ (detail, list, home, home-quiet, home-b; mock.css; build.py; shot_after.py; check_gates.py G1–G6 đều đạt). Ảnh trước/sau nằm ở compare/; số đo ở README.md.
- Chủ dự án duyệt cả 4 màn, kể cả bản B, tức là đổi hướng 18/10 cho trang chính. Hai nút Sửa và Bài đăng xếp thành một hàng ngay dưới thẻ liên hệ. Chi tiết trong memory project-polish-decisions-04-11.
- Chủ dự án chọn: **THĂM DÒ ĐỔI HẲN UI TRƯỚC**, rồi mới viết đặc tả/test.

## Việc kế tiếp (phiên mới)
1. Giao Sonnet dựng 2–3 hướng concept mới cho đúng 3 màn: chi tiết căn, danh sách, trang chính. Mỗi hướng có ảnh 390px sáng/tối, đặt trong UI/mock-concept-<ngày>/.
   - Giữ luật A trong CLAUDE.md repo: màu qua token, nút gốc Telegram, không tab dưới, không FAB, nút đáy tự vẽ ≤ 2.
   - Muốn thêm token mới thì ghi rõ là đề xuất sửa tokens.css.
   - Mẫu 4/11 là đường gốc để so.
2. Dùng lại build.py, shot_after.py và check_gates.py của mẫu 4/11. Cổng giữ nguyên G1–G6.
3. Hỏi chủ dự án chọn hướng bằng popup, rồi mới viết đặc tả + test chấp nhận cho Codex (đọc D:\TrueNest\codex_rules.md).

## Ràng buộc còn hiệu lực
- Không sửa webapp/static/v2/. app2.css và forms.js đang do TRIALFIX giữ ở cây TrueNestTRF.
- Không đụng renter_*, pages-debrief.js, router.js, các cây TRF/CC/SF. Không commit main, không deploy.
- Lúc chụp, data-scheme đặt trên <html>, không dựa vào color_scheme của Playwright. Phông phải được phục vụ qua http, tức là cần một máy chủ tĩnh có /static/ và /UI/.

## Dữ liệu/công cụ
- DB thử: bản chép của D:/TrueNest/test_dbs/seed_rid.db, broker_id 900000001 (291 căn, KHÔNG có ảnh). Ảnh mẫu lấy từ photos/ (có watermark của bên đăng gốc).
- Server demo: `cd webapp; WEBAPP_DEV=1 WEBAPP_PORT=8791 BOT_DB_PATH=<bản chép> python server.py`.

## Chưa kiểm / phát hiện kèm
- API chưa xác nhận có số khách, số lịch xem tuần (cho dòng "12 khách" và ô số bản B). API không có tên chủ nhà, chỉ có phone.
- GET /api/listings mất 33 giây với 291 căn; chưa tìm nguyên nhân.
- Chi tiết căn có lớp CSS "tn-s-undefined" cho trạng thái pending_info.
- Chưa thử trên Telegram thật.
- Token phiên này: 2 agent Sonnet, khoảng 277 nghìn token. Cả tuần 4.316 triệu; đặt lại lúc 21:00 ngày 05/11 giờ Calgary.
