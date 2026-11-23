# Route môi giới → màn mẫu v3 (23/11/2026)

Nguồn: `.coord/v3-mock/INVENTORY.md` (60 route; môi giới = #1–40, admin #56–60 ngoài phạm vi, khách #41–55 phiên khác) + mẫu v3.
Mẫu v3 nằm ở: `ui/mock-v3-hybrid-2026-11-16/` (hub, danh sách, chi tiết) và `ui/mock-v3-all-2026-11-19/` (form, cài đặt, công cụ, danh sách phụ, Dashboard A/B).
**Lưu ý đo được:** thư mục 19/11 chỉ có ở commit b6e2700b trên nhánh claude/festive-goldberg-af285a, KHÔNG có trên main; bản hybrid trên main thiếu bộ màu `cl`. Phiên này đã chép cả hai về worktree (chưa commit) để dựng ảnh. Cần điều phối merge nhánh đó hoặc cho phép phiên này commit hai thư mục mẫu.
Ảnh: `ui/mock-v3-broker-2026-11-23/NN-*.png` (390×844, bộ `cl` sáng; 04–06 tối; 07–09 ba kiểu danh sách khác).

| # | Route | Tệp v2 | Mẫu v3 | Ảnh |
|---|-------|--------|--------|-----|
| 1 | `/` | hub | CÓ hybrid home | 01, 04(tối) |
| 2 | `/welcome` | hub | CÓ S8 | 29 |
| 3 | `/dashboard` | hub | CÓ D1 (A) / D2 (B) / D3 rỗng | 10, 11, 12 |
| 4 | `/settings` | more | CÓ S1 (+ chọn bộ màu, kiểu danh sách), S2 lỗi | 22, 23 |
| 5 | `/settings/post` | more | CÓ S3 | 24 |
| 6 | `/profile` | lists | CÓ S4 | 25 |
| 7 | `/profile/notifications` | more | CÓ S5, S6 lỗi lưu | 26, 27 |
| 8 | `/profile/upgrade` | more | CÓ S7 | 28 |
| 9 | `/help` | static | CÓ S9 | 30 |
| 10 | `/listings` | listings | CÓ hybrid list, 4 kiểu (chat/dense/luoi/anh) | 02, 05(tối), 07–09 |
| 11 | `/listings/:id` | listings | CÓ hybrid detail | 03, 06(tối) |
| 12 | `/listings/:id/post` | more | CÓ T6 | 36 |
| 13 | `/canxem` | canxem | CHƯA v3 (mẫu cũ UI/mock-canxem) | – |
| 14 | `/canxem/:kind/:id` | canxem | CHƯA v3 (mẫu cũ detail-draft/dup/hold…) | – |
| 15 | `/send/clients` | more | CHƯA v3 (mẫu cũ matches-selected) | – |
| 16 | `/send/review` | more | CÓ T7 | 37 |
| 17 | `/clients` | lists | CHƯA riêng; dòng khách có ở hub (avatar + 3 hàng + huy hiệu) | (01) |
| 18 | `/clients/:id` | lists | CHƯA v3 (mẫu cũ clientinfo A2) | – |
| 19 | `/clients/:id/matches` | more | CHƯA v3 (mẫu cũ matches) | – |
| 20 | `/listings/:id/clients` | listings | CHƯA v3 | – |
| 21 | `/listings/new` | forms | CÓ F1, F2 lỗi | 13, 14 |
| 22 | `/listings/:id/edit` | forms | CÓ F3 | 15 |
| 23 | `/clients/new` | forms | CÓ F4 | 16 |
| 24 | `/clients/:id/edit` | forms | CÓ F5 | 17 |
| 25 | `/viewings/new` | forms | CÓ F6 | 18 |
| 26 | `/deals/new` | forms | CÓ F7 | 19 |
| 27 | `/profile/edit` | forms | CÓ F8 | 20 |
| 28–29 | `/tools/templates/new`, `:id/edit` | tools | CÓ F9 | 21 |
| 30 | `/viewings` | lists | CÓ L1, L2 rỗng | 38, 39 |
| 31 | `/deals` | lists | CÓ L3 | 40 |
| 32 | `/deals/:id` | lists | CÓ L4 | 41 |
| 33 | `/tools` | tools | CÓ T1 | 31 |
| 34 | `/tools/marketing` | tools | CÓ T2 | 32 |
| 35 | `/tools/templates` | tools | CÓ T3, T4 rỗng | 33, 34 |
| 36 | `/tools/templates/:key` | tools | CÓ T5 | 35 |
| 37 | `/shares` | lists | CÓ L5 | 42 |
| 38 | `/xbroker` | lists | CÓ L6 | 43 |
| 39 | `/xbroker/:id` | more | CÓ L7 | 44 |
| 40 | `/pick/:id` | schedule | CÓ L8 | 45 |

Tổng 40 route môi giới: CÓ mẫu v3 = 33; CHƯA = 7 (#13, 14, 15, 17, 18, 19, 20). Trang dán bài (`/paste`…) không nằm trong 60 route kiểm kê; phiên intake-70 đang sửa bản v2.

## Đề xuất cho 7 route chưa có mẫu v3
- #17 `/clients`: dùng khung dòng v3 chung (dòng khách như hub), không cần mẫu riêng.
- #20 `/listings/:id/clients` và #19 `/clients/:id/matches`: dùng khung dòng v3 chung + nút đáy chọn để gửi; mẫu cũ matches/matches-selected làm bố cục.
- #15 `/send/clients`: dùng khung dòng chung + nút đáy (chọn để gửi).
- #18 `/clients/:id`: đã có mẫu clientinfo A2 (thẻ ngân sách + ghi chú) → áp token v3, không cần mẫu mới.
- #13, #14 `/canxem*` (5 loại thẻ: nháp, trùng, giữ, ảnh giữ, ảnh lạc): màn nhiều trạng thái, nên cần mẫu riêng nếu đưa vào launch; nếu không thì giữ v2.
