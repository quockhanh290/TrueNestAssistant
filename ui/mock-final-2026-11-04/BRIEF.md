# Đề bài: bản ghép cuối (design khuyến nghị), 04/11/2026. Chỉ mẫu HTML tĩnh, không sửa code sản phẩm.

Luật, phông, token, công cụ chụp/cổng, máy chủ tĩnh (cổng 8792 ĐANG CHẠY, không tự bật hay tắt): y hệt `UI/mock-concept-2026-11-04/BRIEF.md`. Đọc tệp đó trước.

## Ý tưởng chính của app (đặt ở đầu README)
Môi giới làm việc theo một vòng: có căn → ghép với khách → gửi → hẹn xem → chốt. Màn nào cũng phải giúp vòng này đi nhanh hơn.

## Nguồn để chép
- Hướng C: `UI/mock-concept-2026-11-04/c-gui-khach-nhanh/` (detail, home, mock.css, build.py, shot_after.py, check_gates.py).
- Polish: `UI/mock-polish-2026-11-04/list.html` và phần build của list trong `build.py`.

## Các màn cần dựng (thư mục `UI/mock-final-2026-11-04/`)
1. `home.html`: lấy trang chính hướng C, sửa hai chỗ.
   - Khối khách đổi nhãn đúng nghĩa dữ liệu `followups` (khách gấp hoặc quá 3 ngày chưa liên hệ). Ví dụ đặt tên khối là "Khách cần căn" và dòng phụ ghi "2 ngày chưa liên hệ". Không hứa điều API không có.
   - Bỏ "Xem hết 7". Nếu cần thì thay bằng "Quản lý khách ›" ở dòng điều hướng sẵn có.
   - Nút "Gửi căn" dẫn sang `matches.html`.
2. `matches.html`, màn mới "Căn hợp với Chị Lan".
   - Đầu trang: avatar chữ cái đầu, tên, tóm tắt nhu cầu (`summary`), và số căn hợp.
   - Bên dưới là thẻ căn y hệt thẻ polish 148px. Hàng icon trên thẻ đổi thành một nút "Gửi cho Chị Lan" 44px (chính), cộng icon Gọi.
   - Dữ liệu lấy từ `GET /api/client/<id>/matches` (api.py:385). Đọc theo đoạn để biết trường trả về, và chỉ dùng trường có thật (nhãn hợp như `warning_label`/`over_budget_note` nếu có).
   - Đây là trang danh sách nên không có nút đáy và không có phần tử fixed.
3. `detail.html`: lấy chi tiết hướng C, sửa hai chỗ.
   - Thêm lại hàng 2 nút "Sửa" + "Bài đăng" (đã duyệt 4/11) ngay dưới thẻ liên hệ.
   - Khối "Khách hợp với căn này" vẫn nằm trong khung đầu nếu được. Đo y đáy khối. Nếu bị đẩy quá 772 thì rút xuống 2 khách và ghi số đo.
   - Nút đáy: Gửi cho khách và Đặt lịch xem.
4. `detail-free.html`: giống detail, nhưng khối khách hợp ở trạng thái khoá. Giữ đúng chiều cao, ghi "Ghép khách tự động có trong Premium" kèm một nút "Xem gói Premium". Không lộ tên hay số khách.
5. `list.html`: chép nguyên danh sách polish 4/11 để bộ đủ 5 màn.

## Cổng
G1–G6 như polish và C.
- G2: chỉ detail và detail-free có fixed ở đáy.
- G3: chạy cho cả detail và detail-free.
- G6: đo cả list và matches (thẻ ≤ 150, ≥ 3 thẻ trọn khung đầu).
- Ảnh ra ở `shots/`, sáng và tối, khung đầu và toàn trang. Kiểm hash sáng khác tối. Đỏ thì sửa mẫu, không nới cổng.

## Đếm chạm (ghi trong README)
- Mở app → gửi 1 căn cho 1 khách: Gửi căn → Gửi cho Chị Lan = 2.
- Gửi 3 căn cho 1 khách.
- Gọi chủ nhà, Đặt lịch xem, Thêm căn, mở chi tiết, Sửa căn, Bài đăng.
- Không hành động nào > 2 chạm từ trang chính, trừ khi ghi rõ lý do.

## Báo cáo cuối (≤ 40 dòng, tiếng Việt)
Kết quả G1–G6; số đo (detail: y giá, y liên hệ, y hàng Sửa/Bài đăng, y đáy khối khách; list và matches: cao thẻ, số thẻ trọn khung; home: % màn trống); đếm chạm; trường API đã dùng và trường còn thiếu; tệp sản phẩm sẽ phải sửa.

Không đụng `webapp/` (chỉ đọc) và các thư mục mẫu khác (chỉ đọc). Không git add hay commit.
