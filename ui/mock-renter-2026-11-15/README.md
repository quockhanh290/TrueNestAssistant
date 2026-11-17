# Mẫu khách thuê 15/11/2026 (hướng B "thẻ tạp chí")

Mẫu để Khanh duyệt trước khi code, cho các màn mini app khách thuê chưa có mẫu. Không sửa code app. Xem `index.html` (ảnh sáng/tối/rỗng mỗi màn) hoặc mở từng `<màn>.html?theme=dark&state=empty&lang=vi`.

Nền dùng lại của mẫu 08/11 (`../mock-renter-2026-11-08/_base`: tokens, phông OFL, icon, ảnh RID thật 9 căn). Thành phần mới ở `m15.css`, màu chỉ qua `var()`.
Dữ liệu: căn, giá, ảnh lấy từ `data.js` của mẫu 08/11 (tin RID thật). Phần dựng cho mẫu: tên khách Anna K., 4 tên môi giới, ngày giờ, ngân sách 10M–20M, hạn lưu 15/12/2026. Vị trí giá (-29%, +18%) tính từ giá trung vị 17M Sơn Trà 2PN trong `_built` của mẫu 08/11 theo công thức `price_position` (12M → 29%, 20M → 18%); khu khác ghi "Chưa đủ dữ liệu".

| màn | file | câu hỏi chính | hành động chính | chạm từ trang chính |
|---|---|---|---|---|
| Yêu cầu của tôi `/request/:id` | request.html | Nhu cầu hiện tại và còn mấy lượt sửa | Lưu thay đổi | 2 (Kho › Sửa); 1 nếu dòng hub "Yêu cầu của tôi" mở màn này (hiện mở bot) |
| Hồ sơ `/me/profile` | profile.html | Hồ sơ lưu gì | Xoá hồ sơ (nguy hiểm) | 2 (Riêng tư › Hồ sơ) |
| Riêng tư `/me/privacy` | privacy.html | Đã giữ gì, ai thấy gì | Giữ / Không giữ (trong thẻ) | 1 |
| Lịch sử `/history/:id` | history.html | Đã xem căn nào, thấy sao | không (tra cứu) | 2 |
| Căn đã giữ `/kept/:id` | kept.html | Căn đã ưng còn trống không | Giữ danh sách / Không giữ | 3 hiện tại (Hồ sơ › Đã giữ); 2 nếu thẻ trong Riêng tư mở màn |
| Liên hệ `/contacts/:id` | contacts.html | Môi giới nào có số của tôi | không (tra cứu) | 2 |
| Phản hồi `/debrief/:id` | debrief.html, debrief-tags.html, debrief-done.html | Căn vừa xem thế nào | 4 ô 1 chạm; Căn tiếp / Xong | 1 |
| Kho `/kho/:id` | kho.html, kho-grid.html | Căn nào khớp để xin xem | Xin xem N căn | 1 |

## Không vẽ
- `/pick/:id`: là màn của môi giới (chọn giờ cho khách, hiện tên và liên hệ của khách; code `pages-schedule.js:82`, AUDIT 08/11 đã ghi), không phải màn khách.

## Điểm khác code hiện tại (cần Khanh quyết)
1. Kept: đề xuất đưa Giữ/Không giữ xuống nút đáy (code hiện để 2 nút trong nội dung, dễ khuất).
2. Request: dòng hub "Yêu cầu của tôi" hiện mở bot; mẫu coi `/request` là đích của dòng đó.
3. Kho dạng lưới dùng câu vị trí giá rút gọn ("-29%") vì chỗ hẹp; câu đầy đủ của máy chủ dùng ở dạng danh sách.
4. Profile: nút đáy là nút nguy hiểm "Xoá hồ sơ" (như code); AUDIT 08/11 đã nêu thao tác phá huỷ làm nút chính, mẫu giữ nguyên.
5. Ảnh căn L6 (12M, Võ Nguyên Giáp) trong dữ liệu RID là ảnh dạng bảng/đồ hoạ phẳng do môi giới đăng; mẫu giữ vì là dữ liệu thật.

## Kiểm
`python tools/build.py` dựng HTML, `python tools/check.py` chụp `shots/` (390x844) và kiểm: không mã hex trong HTML/CSS mới, một trạng thái hiện tại một thời điểm, khối `data-q=main` nằm trọn khung đầu trừ nút đáy, tối đa 2 nút đáy, không tab bar/FAB, không URL ngoài, không lỗi JS, không tràn ngang, ảnh không vỡ, số thành phần tối thiểu. `python tools/index.py` dựng `index.html`.
