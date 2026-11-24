# Review trang mẫu nestliving + đối chiếu kho TrueNest (24/11/2026)

## 0. Trạng thái: CHƯA đọc được trang nestliving
- Trình duyệt tích hợp: lệnh mở trang treo rồi bị dừng; thử lại thì bộ duyệt tự động chặn. Không chụp được ảnh 390px / desktop.
- Đọc bằng web-fetch: cả trang chi tiết lẫn trang danh sách trả lỗi 429 (máy chủ họ chặn vì gửi quá nhanh), không thử lại.
- Vì vậy mục 1 dưới đây **chưa xác minh với trang gốc**: đó là bố cục chuẩn của trang chi tiết căn cho thuê
  (ảnh lớn → giá → thông số → mô tả → tiện ích → bản đồ → liên hệ ghim → căn tương tự), không phải mô tả trang của họ.
  Không ghi gì về câu chữ, màu hay nhận diện của nestliving vì chưa thấy.
- Muốn đối chiếu thật: Khanh cho phép site nestliving.vn trong khung trình duyệt của app (hoặc gửi 2–3 ảnh chụp
  trang chi tiết + trang danh sách trên điện thoại), rồi phiên này sửa mục 1 và chỉnh mẫu trong 1 lượt.

## 1. Bố cục dùng cho mẫu (giả định, chờ đối chiếu)
Trang chi tiết, từ trên xuống:
1. Ảnh: điện thoại = băng trượt hết khổ, đếm "1/6"; desktop = lưới 1 ảnh lớn + 4 ảnh nhỏ, nút "Xem 6 ảnh".
2. Khối đầu: giá to (Space Grotesk) + "/tháng", tên ngắn (loại · số PN · m²), dòng địa chỉ mức phường, huy hiệu "Giá tốt nhất" khi căn gộp nhiều bài.
3. Hàng thông số nhanh 4 ô: phòng ngủ · phòng tắm · diện tích · nội thất.
4. Liên hệ: điện thoại = thanh ghim đáy (tên MG + nút "Hỏi xem căn"); desktop = thẻ ghim cột phải.
5. Mô tả → Tiện ích (chip) → Điểm nổi bật → Bảng điều khoản thuê (cọc, thuê tối thiểu, ngày trống, điện, nước, phí quản lý, thú cưng, người nước ngoài).
6. Giá so với thị trường (thanh p25–p75, đã có ở kho hiện tại) → Bản đồ mức phường → Căn tương tự.
Trang danh sách: thanh tìm + chip lọc (quận, số PN, khoảng giá, loại nhà) + sắp xếp; thẻ ảnh lớn, giá trên ảnh;
desktop lưới 3 cột + cột lọc bên trái.

## 2. Câu hỏi chính "giá bao nhiêu, liên hệ ai" ở khung đầu
- Mẫu đặt ảnh cao 260px trên điện thoại để giá + tên + địa chỉ + 4 ô thông số lọt khung 844px, và thanh liên hệ ghim luôn thấy.
- Kho hiện tại (`kho-ui.js` hàm `detail`): ảnh băng trượt → giá → tên → địa chỉ → thẻ môi giới → so sánh → thị trường → mô tả → bản đồ → thông số → tiện ích; nút liên hệ ghim đáy. Thông số đang nằm SAU thị trường và bản đồ → mẫu đưa 4 ô thông số lên ngay dưới giá.

## 3. Dữ liệu kho đang có (đo từ code, `db/kho_review.py` KHO_FIELDS + `webapp/kho_public.py`)
Có: giá (price_vnd, giá thấp nhất khi gộp), quận, phường, loại nhà, loại phụ, số PN, số WC, m², tầng, số tầng nhà,
nội thất, ngày trống, thuê tối thiểu, số tháng cọc, số tháng trả, phí quản lý, giá điện/nước + đơn vị, thú cưng,
người nước ngoài, xe điện, hướng ban công, view, kiểu thuê, tiện ích (danh sách), điểm nổi bật (danh sách), mô tả,
ảnh (web_url), số bài gộp + số MG, tên công khai của MG giá thấp nhất, bản đồ tĩnh mức phường, giá thị trường
(trung vị, p25, p75, n), mã start_code để mở bot. Danh sách: lọc giá, PN, quận, loại nhà; sắp xếp giá tăng/giảm/mới; phân trang.

## 4. Khối cần dữ liệu mình CHƯA CÓ
- Tiêu đề viết tay đẹp: chưa có dữ liệu (đang ghép từ loại · PN · m²).
- Video / tour 360: chưa có dữ liệu.
- Địa chỉ đường, toạ độ chính xác: cố ý không có (chỉ mức phường, luật D13/D34) → bản đồ giữ mức phường.
- Ảnh đại diện thật của MG, số năm hoạt động, đánh giá: chưa có dữ liệu → giữ ô chữ cái đầu.
- Mã căn ngắn để đọc qua điện thoại: chưa có (id nội bộ dài) → mẫu không hiện.
- Lọc theo tiện ích / thú cưng / nội thất ở trang danh sách: dữ liệu có trong từng căn nhưng API `/api/kho` chưa nhận tham số → mẫu vẽ chip "Thêm lọc" để Khanh quyết có làm không.
- "Căn tương tự": chưa có API; làm được bằng cùng quận ± số PN ± 20% giá từ chính danh sách kho.
- Form gửi email/điện thoại tại chỗ: KHÔNG lấy (khách web không Telegram đang gác, xem KHOWEB 24/11); liên hệ vẫn đi qua bot.

## 5. Nên lấy / không hợp
Nên lấy: thông số nhanh ngay dưới giá; bảng điều khoản thuê gom một chỗ; lưới ảnh desktop; thẻ liên hệ ghim cột phải trên desktop; căn tương tự cuối trang.
Không hợp: số điện thoại hiện thẳng (kho ẩn số, liên hệ qua bot); bản đồ chính xác tới nhà; nhiều nút liên hệ (WhatsApp/Zalo/form) — kho chỉ một hành động chính "Hỏi xem căn" để giữ luồng chốt qua bot.

## 6. Mẫu
`ui/mock-kho-public-2026-11-24/` — `list.html`, `detail.html`, `tokens.css` (chép bộ `cl` từ `webapp/static/v3/tokens.css`), ảnh `shots/`.
Ảnh (`shots/`): 01 danh sách sáng 390 · 02 danh sách tối 390 · 03 chi tiết sáng 390 · 04 chi tiết tối 390 ·
05 chi tiết sáng cả trang 390 · 06 danh sách desktop 1280 · 07 chi tiết desktop 1280. Chụp lại: `python shoot.py`.
Tương phản (`contrast.py` → `contrast.txt`): 17 cặp mẫu dùng × 2 chế độ, 0 cặp trượt. Chữ thấp nhất: sáng 5,06
(chữ trên nút chính cam), tối 5,23 (chữ mờ trên thẻ). Đồ hoạ thấp nhất: sáng 4,16, tối 4,23 (chấm giá trên thanh, ngưỡng 3).
Giá trên ảnh đo với nền mờ đặt trên ảnh trắng tinh (trường hợp xấu nhất): 9,90.
Cổng: 0 mã hex / rgba ngoài `tokens.css`; 0 URL ngoài; ảnh căn lấy từ `ui/mock-dupcompare-2026-11-12/img/` (bỏ bộ có logo bên khác);
tên MG mẫu chỉ là tên gọi chung (Thảo, Vy, Nam, Hà), không số điện thoại.
Chưa làm: bốn trạng thái (đang tải / rỗng / lỗi / 429) chưa vẽ trong mẫu này — kho hiện tại đã có, giữ nguyên khi code.
