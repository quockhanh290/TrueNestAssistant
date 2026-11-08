# Mẫu khách thuê 08/11/2026 (RENTERUI)

## Mục đích
Mẫu duyệt trước cho vòng RENTERUI (quyết định 08/11/2026, đề bài `.coord/renterui/brief.md`): toàn bộ trang `/s/` công khai và mini app của khách thuê, diện mạo riêng, phong phú. Mẫu chỉ để duyệt, chưa phải code thật.

## Cách xem
Mở `index.html` (mục lục: nhóm a-e, ảnh thu nhỏ sáng/tối, liên kết trạng thái và view phụ, nút en/vi/both).
Mỗi trang nhận tham số trên URL:
- `theme=light|dark`
- `state=ok|loading|empty|error|expired` (với `/s/`, expired = link hết hạn)
- `lang=en|vi|both`
- `view=...` (view phụ: s3/s4 `sent`; s11 `optional`, `done`, `t1`, `t2`, `missed`)

Hai hướng: A "Ảnh tràn viền" (ảnh tràn hết bề ngang, giá lớn đè vùng tối dưới ảnh); B "Thẻ tạp chí" (nền xám nhạt, thẻ bo góc lề 16px, ảnh trong thẻ, dải giá màu nhấn).

## 15 màn
Route lấy từ `AUDIT.md` (đối chiếu code thật 08/11). Nguồn quyết định: memory `project-renterui-decisions-08-11`, trừ khi ghi khác.

| id | nhóm | route thật | hướng | nguồn quyết định |
|----|------|-----------|-------|------------------|
| s1-list | a | `GET /s/<token>` | A, B | renterui 08/11, share.py |
| s2-detail | a | `/s/<token>#can-N` | A, B | renterui 08/11, GMAP 08/11 |
| s3-book | a | `POST /s/<token>/book` | 1 | renterui 08/11, CB3 01/11 |
| s4-report | a | `POST /s/<token>/report` | 1 | renterui 08/11, CONTACTLOG |
| s5-status | a | `/s/<token>` (410, 404, đã thuê) | 1 | renterui 08/11 |
| s6-hub | b | `/v2/me` | A, B | 2C 06/11, hub 07/11 |
| s7-offers | b | `/v2/offers/:id` | A, B | 2C 06/11, CB2 |
| s7b-home | b | `/v2/offers/:id/home/:key` | 1 | AUDIT 08/11 (thiếu trong brief) |
| s8-compare | c | chưa có route riêng (view `compare` của `/v2/offers/:id`) | A, B | compare 31/10 |
| s9-schedule | d | `/v2/schedule/:id` | A, B | CB3 01/11 |
| s10-booked | d | chưa có route (chỉ tin bot; vào từ dòng Lịch trên hub) | A, B | S8 04/11 |
| s11-debrief | d | `/v2/debrief/:id` | 1 | S9/S9ONE 04/11, 07/11 |
| s12-contacts | e | `/v2/contacts/:id` | 1 | CONTACTLOG 03/11 |
| s13-kept | e | `/v2/kept/:id` (dưới Riêng tư) | 1 | 2C 06/11 |
| s14-profile | e | chưa có route | 1 | S9b/4C 07/11 (Đ11) |

## Nền chung
- `_base/`: tokens.css, fonts.css, base.css, icons, mock.js, data.js. Màu chỉ qua `var()`.
- Dữ liệu thật từ `broker_bot.db`, chỉ đọc: 9 căn, 17 ảnh.
- Bản đồ là ảnh giữ chỗ; bản thật là Google Static ký ở máy chủ (GMAP).

## Công cụ
- `tools/check.py`: kiểm thành phần bắt buộc, hex, URL ngoài, theo nhóm.
- `tools/shoot.py`: chụp `shots/` (390x844, sáng/tối, mọi trạng thái).
- Kết quả: 5 nhóm PASS, tổng thành phần 117/117, 244 ảnh.

## Quyết định đã có trong phiên (08/11)
- `/kho`, `/request`, `/history` để vòng sau (chưa có mẫu).
- "Lịch đã đặt" mở từ dòng Hôm nay của hub.
- "Hồ sơ thuê" là một dòng trong Riêng tư.
- Hub đúng 5 dòng.
- Lý do báo sai = 5 lý do của máy chủ.
- Đặt lịch theo Buổi + giờ lẻ (01/11).
- s11 có view T1/T2, câu chữ lấy từ `.coord/s9b/texts-draft.md`.

## Chỗ còn hỏi
- s14 thời hạn giữ hồ sơ "24 tháng" là số dựng (Đ11 chỉ nói giữ lâu).
- s13 nút đáy "Thả hết căn đã giữ" là thao tác phá huỷ đặt làm hành động chính — cần đổi.
- s12 nút đáy "Xem lịch của tôi" do agent chọn.
- s10 nút đáy [Can't make it] + [Call broker] do agent chọn.
- s11: câu chữ en S9ONE đã đổi về chữ đang chạy trên main (Liked / Didn't like / Could close / Could not view); luồng sau T1 ("chưa, còn nghĩ" bỏ T2); T3 chỉ là tin bot lượt này; view missed do agent thêm.
- s8 có thêm khối "Rẻ nhất / Hợp nhất" vào hướng A không; 3 căn phải cuộn ngang.
- /s/: bảng so sánh khi ≥2 căn chưa dựng; nút Liên hệ chưa vẽ Zalo/Gọi; giờ ở s3 dựng tay.
- Dữ liệu dựng: tên môi giới phụ, giá thị trường trung vị 17M, x/5, vài ảnh mẫu trơn (L5, L6, l4-1 có chữ).

## Đã duyệt (08/11)
Khanh chọn hướng **B "Thẻ tạp chí"** cho mọi nhóm màn. Màn một hướng (s7b, s11, s12, s13, s14) đang vẽ kiểu A, cần chuyển sang B trước khi viết đặc tả.

**Chốt 08/11:** Khanh duyệt toàn bộ mẫu B, gồm 8 màn một hướng đã chuyển B. s13 không nút đáy, giữ câu về thả căn; s14 giữ tới khi khách xoá.
