# Review trang mẫu nestliving + đối chiếu kho TrueNest (24/11/2026, vòng 2: đã đọc trang thật)

## 0. Cách đo
Đọc trang chi tiết căn mẫu và trang tìm kiếm của họ bằng trình duyệt tích hợp; đo vị trí từng khối bằng script ở khổ 390×844 và 1280×900.
Khung trình duyệt quá nhỏ để chụp rõ, nên không lưu ảnh trang của họ; mọi nhận xét dưới đây dựa trên số đo vị trí (y tính bằng px từ đầu trang).
Không chép chữ, ảnh, logo, tên hay số điện thoại của họ.

## 1. Trang chi tiết của họ (390px, trang dài 13.120px)
Thanh đầu ghim (69px) → đường dẫn (y 247) → ảnh bo góc chừa lề 24px, cao 300 (y 369) → mã căn → tiêu đề (y 725) → địa chỉ → Lưu/So sánh/Chia sẻ
→ nhãn loại nhà, kiểu thuê, nội thất, đã xác minh (y 859) → GIÁ (y 875, **nằm dưới khung đầu 844**) → 4 ô số: PN, WC, m², nội thất (y 955)
→ mô tả (1.240) → bảng tiền thuê + tổng (1.702) → cọc / tiền vào ở / thuê tối thiểu / điện nước / phí môi giới (2.492)
→ tiện ích có ✓ và ✗ (3.179) → bảng thông số (3.492) → tiện ích dạng chip (4.001) → vị trí + 9 điểm gần nhà có khoảng cách + bản đồ (4.337)
→ form đặt lịch xem dài (họ tên, email, SĐT, cách xem, 3 khung giờ, số người, ngày dọn vào) → khối môi giới có ảnh, số năm, ngôn ngữ, SĐT/Zalo/WhatsApp (6.402)
→ "cách thuê hoạt động" (7.414) → căn tương tự, thẻ dọc 342×228 (7.700) → chân trang (10.881).
Ghim đáy: thanh 67px gồm giá + nút "đặt lịch xem". Câu hỏi chính được trả lời nhờ thanh ghim này, không nhờ khung đầu.
Desktop 1280: ảnh 1 lớn 800×480 + 2 ảnh nhỏ 400×236 xếp dọc, ảnh cuối phủ "+N"; cột phải 384px ghim (giá, quy đổi, tổng, ngày trống, form, môi giới).

## 2. Trang danh sách của họ
Desktop: cột lọc trái ghim 286px (ngày trống, giá tháng, phòng ngủ, loại...), lưới 3 cột thẻ 293×412; trên có tab dài hạn / ngắn hạn, chọn thành phố,
sắp xếp, "báo căn mới qua email", nút Danh sách / Bản đồ, đánh số trang. Điện thoại: 5 chip lọc trên 2 hàng (giá, PN, ngày dọn, loại, thêm),
sắp xếp, đăng ký báo căn; thẻ đầu tiên ở y 1.440 (khung đầu không thấy căn nào). Thẻ: ảnh 3:2 → giá + quy đổi USD → tiêu đề → địa chỉ → loại · PN · WC · m² · đỗ xe; nhãn MỚI, nút so sánh.

## 3. Bảng so sánh (họ / mẫu mình / đã sửa gì)
| Phần | nestliving | Mẫu mình (vòng 1) | Sửa vòng 2 |
|---|---|---|---|
| Đầu trang | thanh ghim + đường dẫn riêng dòng | thanh ghim gọn, đường dẫn chỉ desktop | giữ (điện thoại cần chỗ cho ảnh + giá) |
| Ảnh | ĐT: ảnh bo góc chừa lề; DT: 1+2, ô cuối "+N" | ĐT: tràn khổ; DT: 1+4 | DT đổi sang 1+2 có "+3 ảnh"; ĐT giữ tràn khổ |
| Tiêu đề + giá | giá dưới khung đầu, sau nhãn | giá ngay dưới ảnh, trong khung đầu | giữ của mình (tốt hơn); thêm hàng nhãn loại/kiểu thuê/nội thất/ngày trống + Lưu/So sánh/Chia sẻ |
| Thông số | 4 ô ngay dưới giá + bảng chi tiết | 4 ô + bảng điều khoản | giữ |
| Chi phí | bảng tiền thuê, tổng, tiền vào ở | không có | thêm khối "Chi phí vào ở" (thuê + cọc = cần có khi nhận nhà), từ deposit_months + pay_months |
| Tiện ích | ✓ có và ✗ không | chỉ chip ✓ | giữ chip ✓; ✗ chỉ làm được cho thú cưng/người nước ngoài/xe điện (có dữ liệu có/không) — để lượt code |
| Mô tả | đoạn dài, giọng biên tập | đoạn + Xem thêm | giữ; dòng "gộp từ 3 bài" dời xuống dưới mô tả |
| Bản đồ | bản đồ tương tác + 9 điểm gần nhà có khoảng cách | ảnh tĩnh mức phường | giữ mức phường (luật D13/D34); điểm gần nhà: chưa có dữ liệu |
| Liên hệ | form dài + SĐT/Zalo/WhatsApp hiện thẳng; ghim đáy giá + nút | ghim đáy tên MG + nút | ghim đáy đổi thành giá + nút như họ; thêm khối "Môi giới phụ trách" trong thân trang; KHÔNG làm form, KHÔNG hiện số |
| Căn tương tự | thẻ dọc cuối trang | băng trượt ngang 3 thẻ | giữ (API căn tương tự: chưa có) |
| Chân trang | chân trang lớn nhiều cột | 1 dòng giải thích kho | giữ |
| Danh sách | lọc trái ghim + 3 cột; ĐT 5 chip; thẻ đầu ở y 1.440 | lọc trái + 3 cột; ĐT 1 hàng chip; thẻ đầu trong khung đầu | giữ; chip "ngày dọn vào" cần API nhận available_from — chưa có |

## 4. Dữ liệu kho (đo từ code: `db/kho_review.py` KHO_FIELDS, `webapp/kho_public.py`)
Có: giá (thấp nhất khi gộp), quận, phường, loại nhà, số PN/WC, m², tầng, nội thất, ngày trống, thuê tối thiểu, tháng cọc, tháng trả, phí quản lý,
giá điện/nước, thú cưng, người nước ngoài, xe điện, hướng, view, kiểu thuê, tiện ích, điểm nổi bật, mô tả, ảnh, số bài/số MG, tên công khai MG,
bản đồ mức phường, giá thị trường (trung vị, p25, p75, n), mã mở bot. Lọc: giá, PN, quận, loại; sắp xếp giá/mới; phân trang.
Chưa có dữ liệu: mã căn ngắn, quy đổi USD, ảnh/số năm/ngôn ngữ của MG, điểm gần nhà, API căn tương tự, lọc theo ngày trống / tiện ích, video.

## 5. Đặc tả nút trạng thái rỗng (Khanh duyệt 24/11)
"Nhờ bot báo khi có căn" ở trạng thái rỗng: mở bot khách TrueNest trên Telegram và lưu nhu cầu theo bộ lọc đang chọn (quận, số PN, khoảng giá, loại nhà);
khi kho có căn khớp, bot khách báo cho khách. Giữ cả nút "Bỏ bớt lọc".

## 6. Mẫu `ui/mock-kho-public-2026-11-24/`
Tệp: list.html, detail.html, states.html (4 trạng thái theo `#state=`), tokens.css (bộ `cl`), kho.css, shoot.py, contrast.py. Ảnh trong `shots/`
(thư mục ui/ chặn ảnh bằng .gitignore; bản chép ở thư mục ghi chú chung `kho-web-mock-24-11/`):
01 danh sách sáng · 02 danh sách tối · 03 chi tiết sáng · 04 chi tiết tối · 05 chi tiết cả trang · 06 danh sách desktop · 07 chi tiết desktop ·
08 đang tải · 09 rỗng · 10 lỗi mạng · 11 bị chặn 429 (01–05, 08–11 khổ 390).
Tương phản (`contrast.txt`): 20 cặp × 2 chế độ, 0 cặp trượt; chữ thấp nhất sáng 5,06, tối 5,15; đồ hoạ thấp nhất 4,16 / 4,23 (ngưỡng 3).
Cổng: 0 mã màu / URL ngoài tokens.css; tên MG mẫu là tên gọi chung, không số điện thoại.
