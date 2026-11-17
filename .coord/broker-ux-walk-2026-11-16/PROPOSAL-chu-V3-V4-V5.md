# Đề xuất chữ + bớt nút (V3, V4, V5) — CHỜ KHANH DUYỆT, chưa code
Nguồn: đi thử 16/11, ảnh 02/03 cùng thư mục. Mỗi mục có "Trước" (đo được) và "Sau" (đề xuất).

## V3a. Nhãn tiếng Anh / cụt trong chi tiết và danh sách căn
| Chỗ | Trước | Sau (đề xuất) |
|---|---|---|
| Chi tiết căn, dòng ngày trống | `Availability: Chưa rõ ngày trống` | `Còn trống: Chưa rõ ngày trống` |
| Chi tiết căn, thú cưng | `Pets: ...` | `Thú cưng: ...` |
| Dòng căn trong danh sách | `Full NT \| 👀 0 \| nháp` | `Full NT \| 👀 0 xem \| nháp` |
| Nút trang | `⬅️`  `➡️` (không chữ) | `⬅️ Trang trước`  `➡️ Xem thêm` (cùng chữ với các màn khác) |
Ghi chú: "Hủy" / "Huỷ" lẫn ở 29 chỗ — đề xuất để nguyên (cả hai đều đúng chính tả); nếu muốn thống nhất thì chọn "Huỷ" (đã dùng ở nút Huỷ bài này).

## V3b. Bớt nút ở danh sách căn (5 căn hiện 9 hàng nút, 12 nút)
Trước: hàng lọc trạng thái (3) + hàng lọc PN/Giá/Khu vực (3) + 5 hàng "N. Chi tiết" + ➡️ + Trang chính.
Sau: [Tất cả | Đang trống | Không còn trống] / [🔎 Lọc theo PN · Giá · Khu vực] / [1][2][3][4][5] / [⬅️ Trang trước | Xem thêm ➡️] / [☰ Trang chính] = 5 hàng, ~11 nút → tiết kiệm 4 hàng (màn thấp hơn một nửa).
Nút số 1–5 tương ứng số đầu dòng; bấm mở chi tiết (cùng chạm). Lọc nhanh hơn 1 chạm (mở menu lọc) nhưng ít dùng hơn xem chi tiết.
Căn nháp: đề xuất xếp cuối danh sách và ghi "nháp — thiếu N mục" thay cho "?/tháng ... nháp" (giá chưa rõ hiện "chưa có giá").

## V4. Dán chữ chưa ảnh: hai tin gần trùng ý thành một
Trước (2 tin, tin 2 đến sau ~4–8 s):
 1) `Em nhận bài rồi! Đang đợi ảnh... (anh gửi ít nhất 1 ảnh nhé, em cần ảnh để lưu tin)`
 2) `Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn Nhà 3PN · Hòa Xuân · 40tr ... Bài được giữ trong 5 ngày ... [Huỷ bài này]`
Sau (1 bubble, vẫn có tin báo nhận trong ≤2 s theo PHOTOACK): tin 1 giữ ngắn `Em nhận bài rồi 📥 Em đang đọc...`, rồi SỬA CHÍNH tin đó thành nội dung tin 2 (kèm nút Huỷ). Người dùng chỉ thấy một khung đổi chữ, không còn hai khung ý lặp.
Ai bị ảnh hưởng: mọi môi giới dán chữ trước ảnh (luồng phổ biến nhất).

## V5. Dán lại đúng bài đang giữ
Trước: trả y hệt như lần đầu, như thể bài mới (số "tin chờ" có thể tăng).
Sau: `Bài này em đang giữ rồi: Nhà 3PN · Hòa Xuân · 40tr. Anh gửi ảnh là em lưu nhé.` + [Huỷ bài này]. Không tạo bài thứ hai.
Quy tắc "trùng": cùng nội dung đã chuẩn hoá (bỏ khoảng trắng/dấu câu thừa) với một bài đang giữ của cùng môi giới trong 5 ngày.

## Cần Khanh chọn
(a) duyệt bảng nhãn V3a; (b) duyệt bố cục danh sách mới V3b (hoặc chỉ giữ 3 hàng lọc→1 nút Lọc); (c) V4 sửa tin cũ thay vì gửi tin mới; (d) V5 câu báo trùng.
Ràng buộc đã biết: test PHOTOACK/groupc khoá hành vi hai tin hiện nay → V4 phải cập nhật các test đó; bot=web: danh sách trên mini app không đổi.
