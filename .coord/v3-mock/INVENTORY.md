# Kiểm kê màn mini app v2 để lập kế hoạch mẫu v3 (16/11/2026)

Nguồn đo: `webapp/static/v2/pages-*.js` (60 lời gọi `App.route`; `router.js` chỉ chứa bộ định tuyến, không đăng ký route), `webapp/share.py` (1.406 dòng), 8 thư mục mẫu trong `UI/`.
Nhãn mẫu: **CÓ** = có mẫu duyệt khớp màn; **MỘT PHẦN** = mẫu chỉ phủ một phần hoặc màn tương tự; **CHƯA** = không có mẫu trong 8 thư mục được hỏi (nếu có mẫu cũ ngoài 8 thư mục thì ghi chú).
"Dòng" = số dòng từ lời gọi route tới route kế trong tệp [đo], chỉ là ước lượng cỡ màn (gồm hàm phụ).
Trạng thái tải/rỗng/lỗi/401: [đo ở mức tệp] mọi tệp pages-* có đủ bốn nhóm từ khoá, trừ `pages-static.js` (chỉ rỗng/lỗi); bốn trạng thái dùng chung ở `ui2.js:455-481` (401 không có nút Thử lại). [chưa kiểm] từng route riêng có đủ cả bốn hay không.

## 1. Bảng route (60)

| # | Route | Bên | Tệp | Dòng | Mẫu |
|---|-------|-----|-----|------|-----|
| 1 | `/` | broker | pages-hub | 25 | CÓ mock-hub (hub-b), redesign/home |
| 2 | `/welcome` | broker | pages-hub | 10 | CHƯA |
| 3 | `/dashboard` | broker | pages-hub | 16 (+vẽ ở ui2) | MỘT PHẦN polish §4 (chỉ ô số liệu) |
| 4 | `/settings` | broker | pages-more | 13 | CHƯA |
| 5 | `/settings/post` | broker | pages-more | 26 | CHƯA |
| 6 | `/profile` | broker | pages-lists | 41 | CHƯA |
| 7 | `/profile/notifications` | broker | pages-more | 53 | CHƯA |
| 8 | `/profile/upgrade` | broker | pages-more | 71 | CHƯA |
| 9 | `/help` | chung | pages-static | 18 | CHƯA |
| 10 | `/listings` | broker | pages-listings | 374 | CÓ redesign/list + polish §2 |
| 11 | `/listings/:id` | broker | pages-listings | 194 | CÓ redesign/detail, detail-free, listinghead |
| 12 | `/listings/:id/post` | broker | pages-more | 147 | CHƯA |
| 13 | `/canxem` | broker | pages-canxem | 93 | CÓ canxem/entry, list, states |
| 14 | `/canxem/:kind/:id` | broker | pages-canxem | 164 | CÓ canxem/detail-draft, dup, hold, photohold, stray |
| 15 | `/send/clients` | broker | pages-more | 22 | MỘT PHẦN redesign/matches-selected |
| 16 | `/send/review` | broker | pages-more | 63 | CHƯA |
| 17 | `/clients` | broker | pages-lists | 56 | MỘT PHẦN (kiểu dòng chung redesign/list; mẫu riêng chỉ có bản cũ mock-client-2026-10-17) |
| 18 | `/clients/:id` | broker | pages-lists | 170 | CÓ clientinfo (A2/B2) |
| 19 | `/clients/:id/matches` | broker | pages-more | 135 | CÓ redesign/matches, matches-selected |
| 20 | `/listings/:id/clients` | broker | pages-listings | 135 | MỘT PHẦN (cùng kiểu matches; mẫu "khách hợp với căn" nằm ngoài danh sách: mock-concept-2026-11-04) |
| 21 | `/listings/new` | broker | pages-forms | 98 | CHƯA |
| 22 | `/listings/:id/edit` | broker | pages-forms | 104 | CHƯA |
| 23 | `/clients/new` | broker | pages-forms | 54 | CHƯA |
| 24 | `/clients/:id/edit` | broker | pages-forms | 72 | CHƯA |
| 25 | `/viewings/new` | broker | pages-forms | 84 | CHƯA (có mock-cb3 ngoài danh sách) |
| 26 | `/deals/new` | broker | pages-forms | 81 | CHƯA |
| 27 | `/profile/edit` | broker | pages-forms | 46 | CHƯA |
| 28 | `/tools/templates/new` | broker | pages-tools | 16 | CHƯA |
| 29 | `/tools/templates/:id/edit` | broker | pages-tools | 27 | CHƯA |
| 30 | `/viewings` | broker | pages-lists | 201 | CHƯA |
| 31 | `/deals` | broker | pages-lists | 38 | CHƯA |
| 32 | `/deals/:id` | broker | pages-lists | 85 | CHƯA |
| 33 | `/tools` | broker | pages-tools | 48 | CHƯA |
| 34 | `/tools/marketing` | broker | pages-tools | 49 | CHƯA |
| 35 | `/tools/templates` | broker | pages-tools | 142 | CHƯA |
| 36 | `/tools/templates/:key` | broker | pages-tools | 170 | CHƯA (có mock-tplen-2026-11-09 ngoài danh sách) |
| 37 | `/shares` | broker | pages-lists | 55 | CHƯA |
| 38 | `/xbroker` | broker | pages-lists | 54 | CHƯA |
| 39 | `/xbroker/:id` | broker | pages-more | 148 | CHƯA |
| 40 | `/pick/:id` | broker (chọn giờ) | pages-schedule | 24 | CHƯA (có mock-cb3/pick ngoài danh sách) |
| 41 | `/me` | khách | pages-me | 107 | CÓ renter s6 (A/B), mock-2c |
| 42 | `/me/language` | khách | pages-me | 26 | CHƯA |
| 43 | `/me/privacy` | khách | pages-me | 72 | CHƯA (AUDIT: ngoài 14 màn; có mock-2c/privacy ngoài danh sách) |
| 44 | `/me/profile` | khách | pages-profile | 84 | CÓ renter s14 |
| 45 | `/history/:id` | khách | pages-me | 27 | CHƯA (AUDIT: ngoài 14 màn) |
| 46 | `/request/:id` | khách | pages-request | 147 | CHƯA (AUDIT: ngoài 14 màn) |
| 47 | `/offers/:id` | khách | pages-offers | 399 | CÓ renter s7 + s8 so sánh + polish §1 |
| 48 | `/offers/:id/home/:key` | khách | pages-offers | 92 | CÓ renter s7b |
| 49 | `/kho/:id` | khách | pages-kho | 161 | CÓ mock-kho (kho.html, offers-s6) |
| 50 | `/schedule/:id` | khách | pages-schedule | 59 | CÓ renter s9 |
| 51 | `/booked/:id` | khách | pages-booked | 106 | CÓ renter s10 |
| 52 | `/debrief/:id` | khách | pages-debrief | 304 | CÓ renter s11 |
| 53 | `/deal/:id/:home` | khách | pages-dealcheck | 60 | CHƯA (AUDIT: chưa là màn trong brief) |
| 54 | `/contacts/:id` | khách | pages-contacts | 55 | CÓ renter s12 |
| 55 | `/kept/:id` | khách | pages-kept | 55 | CÓ renter s13 |
| 56 | `/admin` | admin | pages-admin | 24 | CHƯA |
| 57 | `/admin/log` | admin | pages-admin | 40 | CHƯA |
| 58 | `/admin/reviews` | admin | pages-admin | 28 | CHƯA |
| 59 | `/admin/reviews/:broker` | admin | pages-admin | 20 | CHƯA |
| 60 | `/admin/:group` | admin | pages-admin | 35 | CHƯA |

Ghi chú: "so sánh" của khách là view trong `/offers/:id`, không phải route riêng (AUDIT 08/11). `/s/` không thuộc router v2, xem mục 2.

## 2. Trang công khai /s/<token> (webapp/share.py; route ở server.py:519-524)
Trạng thái: 410 hết hạn/đã gỡ, 404 không thấy, 410 "empty" (share.py:1109-1135); lỗi mạng chỉ ở nút đặt lịch/báo sai (AUDIT).

| # | Màn | Hàm dựng | Mẫu |
|---|-----|----------|-----|
| S1 | Danh sách căn (thẻ nổi + thẻ gọn, đổi ngôn ngữ) | `render_share_page`, `_feature_card`, `_compact_card` | CÓ renter s1 (A/B) |
| S2 | Chi tiết căn (`#can-N`: ảnh, ô thông số, khối info, thanh liên hệ, thẻ môi giới) | `_detail`, `_gallery`, `_spec_tiles`, `_info_blocks`, `_broker_card`, `_action_bar` | CÓ renter s2 (A/B) |
| S3 | Bảng so sánh (>=2 căn) | `_compare_table` (share.py:895) | MỘT PHẦN (mẫu so sánh chỉ cho /offers, s8) |
| S4 | Form đặt lịch xem + đã gửi | `_booking_form`, `_handle_booking_raw` | CÓ renter s3 |
| S5 | Form báo tin sai + đã gửi | `_report_form`, `_handle_report_raw` | CÓ renter s4 |
| S6 | Thẻ "đã thuê" | `_rented_card` | CÓ renter s5 |
| S7 | Trang lỗi (hết hạn / không thấy / rỗng) | `_error_page` | CÓ renter s5 |

## 3. Tổng hợp [đo, đã cộng chéo]
- Route v2: 60 = CÓ 17 + MỘT PHẦN 4 + CHƯA 39. /s/: 7 màn = CÓ 6 + MỘT PHẦN 1. Tổng 67 màn: CÓ 23, MỘT PHẦN 5, CHƯA 39.
- Chưa mẫu tính cả một phần: 44/67 (39 chưa + 5 một phần).
- Mẫu cũ ngoài 8 thư mục có thể làm điểm khởi đầu [chưa kiểm khớp token hiện tại]: mock-cb3-2026-11-01 (schedule, pick), mock-tplen-2026-11-09, mock-2c-renter-2026-11-06/privacy, mock-concept-2026-11-04, mock-contactlog, mock-s9, mock-compare, mock-dupcompare.

## 4. Nhóm màn để duyệt từng đợt

| Nhóm | Nội dung (số # ở bảng 1) | Số màn | Chưa mẫu (gồm một phần) | Độ khó | Phụ thuộc |
|------|--------------------------|--------|--------------------------|--------|-----------|
| N0 Nền | token, khung, dòng danh sách, thẻ, nút đáy, bốn trạng thái (polish 16/11 đã có dòng, thẻ, ô số) | 0 | - | vừa | không |
| N1 Trang chính + Cài đặt/Hồ sơ | #1-9 | 9 | 8 (7 chưa + dashboard một phần) | thấp-vừa | N0 |
| N2 Căn + Cần xem + Gửi | #10-16 | 7 | 3 (post, send/review chưa; send/clients một phần) | vừa | N0 |
| N3 Khách + khớp căn-khách | #17-20 | 4 | 2 (một phần) | thấp | N2 |
| N4 Form tạo/sửa | #21-29 | 9 | 9 | cao (nhiều ô, bàn phím, nút đáy, dirty) | N0, N2, N3 |
| N5 Lịch + hoa hồng + công cụ + liên kết | #30-40; admin #56-60 dùng lại mẫu này, không dựng riêng [suy luận] | 11 (+5 admin) | 11 (+5 admin) | vừa-cao (viewings 201 dòng, templates 142+170) | N0, N4 |
| N6 Khách thuê | #41-49, 53-55 | 12 | 5 (language, privacy, history, request, deal) | thấp (đa số đã có mẫu, chủ yếu soát) | N0 |
| N7 Lịch khách + sau xem | #50-52 (có thể gộp vào N6) | 3 | 0 | thấp | N6 |
| N8 /s/ công khai | S1-S7 | 7 | 1 (so sánh) | thấp-vừa (diện mạo riêng, 5 ngôn ngữ) | N0, N6 |

Cộng chéo: N1 8 + N2 3 + N3 2 + N4 9 + N5 11 + N6 5 + N8 1 = 39, cộng admin 5 = 44 (khớp mục 3).

## 5. Đề xuất thứ tự [suy luận, chưa hỏi chủ dự án]
1. N0 nền (đã có một nửa nhờ polish 16/11).
2. N6 + N7 khách thuê (mẫu đã duyệt gần hết, rủi ro thấp, kiểm cờ /v3 sớm).
3. N8 /s/ (dùng token của khách, chỉ 1 màn chưa có mẫu).
4. N2 căn + Cần xem + Gửi (lõi broker, dùng nhiều nhất, mẫu đã nhiều).
5. N3 khách (nhỏ, dựa N2).
6. N1 trang chính + cài đặt.
7. N5 lịch + hoa hồng + công cụ (+ admin dùng lại).
8. N4 form (cuối vì khó nhất, cần mọi thành phần đã chốt).
Lý do: làm chỗ đã có mẫu trước để cờ /v3 chạy sớm; form để sau cùng.
