# Mẫu polish 04/11/2026: chi tiết căn, danh sách căn, trang chính

Chỉ là mẫu HTML tĩnh, chưa sửa code sản phẩm. Mở qua máy chủ tĩnh (phông nạp từ `/static/v2/fonts/`):
`python scratchpad/serve.py` (cổng 8792, phục vụ `/static/`, `/UI/`, `/webapp/`), rồi `build.py`, `shot_after.py`, `check_gates.py`.
Tệp: `detail.html`, `list.html`, `home.html`, `home-quiet.html`, `home-b.html`, `mock.css` (nối `../../webapp/static/v2/tokens.css`).
Sáng/tối bằng `data-scheme` trên `<html>` (tối mặc định). Ảnh: `after/`, ghép: `compare/`, số đo: `after/measure.json`, `after/gates.json`.

## Lưu ý đọc ảnh trước/sau
Ảnh trước có dòng "Trang trước" (khoảng 50px) vì chụp ngoài Telegram. Trong Telegram nút Quay lại do Telegram vẽ, nên mẫu không vẽ.
Khoảng 50px tiết kiệm ở chỗ đó KHÔNG phải công của thiết kế; chỉ so số đo trừ 50px khi nói về "bớt chiều cao".
Ảnh căn thật lấy từ `D:/TrueNest/TrueNestAssistant/photos/` (kho ảnh của bot, 5 ảnh jpg thu về cạnh dài 800px, 1 ảnh p6 chưa dùng). Bản seed không có ảnh; mẫu dùng ảnh thật để thấy bố cục, nên không phản ánh căn thiếu ảnh. Ô không ảnh vẽ bằng `--c-surface-thumb` + chữ "Ảnh" (thẻ Villa).

## Bảng trước / sau (390x844, chế độ tối)
| Số đo | Trước | Sau |
|---|---|---|
| Chi tiết: y đáy khối giá | 521 (đỉnh 487) | 368 |
| Chi tiết: liên hệ trong khung đầu | chỉ nút Gọi, không tên/số | số điện thoại + nút Gọi, đáy y=440 |
| Chi tiết: chiều cao ô ảnh | 269 | 220 |
| Chi tiết: chiều dài trang | 2009 | 1216 |
| Chi tiết: chữ < 12px | 1 | 0 |
| Danh sách: cao thẻ | 183, 190, 183 | 148 (cả 6 thẻ) |
| Danh sách: thẻ trọn trong khung đầu | 0 đủ 2 + dở (đo 2,5) | 3 trọn + thẻ 4 dở |
| Danh sách: nhãn viền đứt mỗi thẻ | tới 5 | 0, thay bằng một nhãn "Thiếu N" |
| Danh sách: chữ < 12px | 203 (cả 291 thẻ) | 0 |
| Trang chính: đáy nội dung | y=522 (38% màn trống) | home 600 (29%), home-quiet 488, home-b 696 (18%) |
| Trang chính: chiều cao trang | 844 | 844 (không cuộn) |
Lưu ý: số "trước" của danh sách tính trên 291 thẻ thật nên 203 phần tử chữ < 12px không so ngang được với 6 thẻ mẫu; so đúng là 0 phần tử < 12px mỗi thẻ sau. Hai số này không nên quy thành "giảm 100%".

## Trường API cho từng khối (webapp/api.py, `listing_summary` + `listing_detail`)
- Ảnh, đếm 1/N: `photos[]`, `photo_count`. Nhãn trạng thái: `status`, `availability`/`labels`. Điểm AI: `quality_score`.
- Tên: `title`. Địa chỉ: `street`, `ward`, `district`. Giá: `price`/`price_vnd`. Ngày trống: `available_from`.
- Liên hệ: chỉ có `phone` (từ `primary_phone`). **API không có tên chủ nhà**, nên thẻ liên hệ không có tên: avatar là icon người (nền `--acc-teal`), dòng nhỏ "Số liên hệ chủ nhà" là nhãn cố định, số mono chọn-chép được, nút Gọi 44px. Đây là chỗ lệch đề bài (đề bài cho avatar chữ cái đầu + tên). Muốn có tên cần thêm trường vào parsed/API, ngoài phạm vi mẫu.
- Thiếu thông tin: `quality_missing`, `missing_required`, `missing_fields`. Lưới thông số: `bedrooms`, `bathrooms`, `area_m2`, `furnishing`, `floor_number`, `pet_policy`.
- Thông tin thêm (chỉ trường có giá trị): `property_type`, `min_lease_months`, `electricity_price`/`electricity_unit`, `water_price`/`water_unit`, `management_fee`, `balcony_direction`, `foreigner_ok`. Dòng cuối "12 mục chưa có" gộp các trường rỗng (con số mẫu).
- Thẻ danh sách: `title`, `price`, `bedroom_label`/`bedrooms`/`bathrooms`/`area_m2`, `street`+`ward`, `availability`, `quality_missing` (đếm thành "Thiếu N"), `photos[0].thumbnail`.
- Trang chính: tên/ngày/gói từ hồ sơ; Hôm nay từ `today_items` (tối đa 3); số căn/khách từ `counts`. Ba ô số của home-b (187 / 12 / 4) là SỐ MẪU: chưa kiểm API có "lịch xem tuần này"; `dashboardToday`/`viewings` có dữ liệu lịch nhưng chưa đối chiếu.

## Chỗ lệch đề bài (có lý do)
1. Thẻ liên hệ thiếu tên chủ nhà (API không trả). Giữ số + nút Gọi; hàng Gọi/Sửa/Bài đăng cũ bỏ vì Gọi đã có ở thẻ, còn Sửa/Bài đăng chưa có chỗ trong mẫu (cần quyết: đưa vào menu hay giữ lại hàng nút).
2. Banner thiếu: đề bài ví dụ "Ảnh, Tiền cọc, Thú cưng". Mẫu có ảnh nên ghi "Tầng, Tiền cọc, Thú cưng". Bỏ icon cảnh báo, dùng chấm `--st-attn-fg` vì có icon thì chữ bị cắt ở 390px.
3. Nhãn trạng thái trên ảnh là "Còn trống" (`status`); "Trống từ 15/11" chỉ ở hàng giá, để không lặp.
4. Danh sách: bỏ tiêu đề trang "Quản lý căn" (lặp với thanh tên "Căn hộ"). Điểm AI bỏ hẳn khỏi thẻ (đề bài cho phép).
5. Biểu ngữ và chip không có thêm màu nào ngoài `--st-*`; các ô nền icon dùng `color-mix` từ `--acc-*` (định nghĩa `--mk-acc-*-bg`, `--mk-photo-chip` trong `mock.css`, nguồn `--acc-*` và `--c-surface`).
6. Nút Gọi, Chia sẻ, Đặt lịch trên thẻ là icon 44x44; chip lọc cao 36px theo token `--chip-h` hiện có (dưới 44px, giữ như sản phẩm).
7. Số liệu "29% trống" của trang chính chỉ giảm từ 38%; mẫu không lấp đầy màn. Nếu muốn gần 0% cần thêm nội dung (home-b) hoặc dòng cao hơn.

## home-b: ĐỀ XUẤT ĐỔI KHUNG (mục riêng)
Dải 3 ô số dưới lời chào ("Căn đang đăng", "Khách đang tìm", "Lịch xem tuần này"). Biến thể này phá hướng chủ dự án quyết 18/10/2026
("nội dung phong phú chỉ ở chi tiết căn và Dashboard"). Lý do đo được duy nhất: 38% màn trống ở trang chính hiện tại; home-b còn 18%.
Cần chủ dự án duyệt riêng; `home.html` (trong khung) là bản mặc định.

## Cổng (kết quả cuối, `check_gates.py`)
G1 0 hex/rgb trong 6 tệp html/css; G2 detail=1 fixed ở đáy, các màn khác 0; G3 giá y=368, liên hệ y=440 < 772; G4 không biến lạ; G5 sáng khác tối, phông 3/3 đã nạp; G6 home cuộn 0, list 3 thẻ trọn, cao nhất 148.

## Đếm chạm từ trang chính (mẫu)
- Dashboard 1; Quản lý căn 1; mục Hôm nay (ví dụ xem căn Hiyori) 1.
- Danh sách: Gọi / Chia sẻ / Đặt lịch trên thẻ 2 chạm; Thêm căn 2; Chọn để gửi 2; Trang đã chia sẻ / Bài đăng sẵn 2; mở chi tiết 2.
- Chi tiết căn: Gọi 3 (nhưng đã có ở thẻ danh sách = 2); Gửi cho khách và Đặt lịch xem 3 từ chi tiết, 2 từ thẻ danh sách. Không hành động thường dùng nào > 2 nếu tính đường ngắn nhất qua thẻ.

## Tệp sản phẩm sẽ phải sửa nếu duyệt (đã chỉ đọc, chưa sửa)
- `webapp/static/v2/ui2.js`: `listingCard` (dòng ~656-700) cùng `cardMissing`, `cardFooterAge`; render thẻ `.tn-lc` (bỏ nhãn viền đứt, thành "Thiếu N").
- `webapp/static/v2/pages-listings.js`: dựng chi tiết (`.tn-detail`, `.tn-detail__hero`, `.tn-dhead`, dòng ~436-470), thẻ liên hệ, banner thiếu, "Thông tin thêm"; phần đầu trang danh sách.
- `webapp/static/v2/pages-hub.js`: `greeting`, `todayRows`, `navRows` (giá trị phụ bên phải), và (home-b) dải ô số.
- `webapp/static/v2/app2.css`: 41 chỗ khớp `tn-lc|tn-detail|tn-dhead|tn-price|tn-hub` (kích thước ảnh 96, hero 220, thẻ 148).
- Có thể thêm trường tên liên hệ vào `webapp/api.py` (`listing_detail`) nếu muốn có tên chủ nhà.
- Test ghim class: `tests/acceptance/uifix`, `uipolish1`, `uipolish3`, `multi` (có nhắc `tn-lc`/`tn-dhead`/`tn-greet`), chưa chạy, sẽ phải cập nhật.
