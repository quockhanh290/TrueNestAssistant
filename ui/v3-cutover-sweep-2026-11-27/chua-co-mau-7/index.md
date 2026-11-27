# 7 màn chưa có mẫu (V3CUT Bước 1, 390x844, chủ dự án duyệt)

| Số | Route | Trạng thái | Tệp gốc |
|---|---|---|---|
| 01 | `/canxem` (Cần xem) | có dữ liệu | 17-canxem.png |
| 02 | `/canxem` (Cần xem) | loading | 17-canxem-loading.png |
| 03 | `/canxem` (Cần xem) | empty | 17-canxem-empty.png |
| 04 | `/canxem` (Cần xem) | error | 17-canxem-error.png |
| 05 | `/canxem` (Cần xem) | 401 | 17-canxem-401.png |
| 06 | `/canxem/:kind/:id` (Chi tiết Cần xem) | có dữ liệu | 18-canxem-kind-id.png |
| 07 | `/canxem/:kind/:id` (Chi tiết Cần xem) | loading | 18-canxem-kind-id-loading.png |
| 08 | `/canxem/:kind/:id` (Chi tiết Cần xem) | empty | 18-canxem-kind-id-empty.png |
| 09 | `/canxem/:kind/:id` (Chi tiết Cần xem) | error | 18-canxem-kind-id-error.png |
| 10 | `/canxem/:kind/:id` (Chi tiết Cần xem) | 401 | 18-canxem-kind-id-401.png |
| 11 | `/send/clients` (Chọn khách để gửi) | có dữ liệu | 21-send-clients.png |
| 12 | `/send/clients` (Chọn khách để gửi) | loading | 21-send-clients-loading.png |
| 13 | `/send/clients` (Chọn khách để gửi) | empty | 21-send-clients-empty.png |
| 14 | `/send/clients` (Chọn khách để gửi) | error | 21-send-clients-error.png |
| 15 | `/send/clients` (Chọn khách để gửi) | 401 | 21-send-clients-401.png |
| 16 | `/clients` (Khách) | có dữ liệu | 23-clients.png |
| 17 | `/clients` (Khách) | loading | 23-clients-loading.png |
| 18 | `/clients` (Khách) | empty | 23-clients-empty.png |
| 19 | `/clients` (Khách) | error | 23-clients-error.png |
| 20 | `/clients` (Khách) | 401 | 23-clients-401.png |
| 21 | `/clients/:id` (Chi tiết khách) | có dữ liệu | 25-clients-id.png |
| 22 | `/clients/:id` (Chi tiết khách) | loading | 25-clients-id-loading.png |
| 23 | `/clients/:id` (Chi tiết khách) | empty | 25-clients-id-empty.png |
| 24 | `/clients/:id` (Chi tiết khách) | error | 25-clients-id-error.png |
| 25 | `/clients/:id` (Chi tiết khách) | 401 | 25-clients-id-401.png |
| 26 | `/clients/:id/matches` (Căn hợp với khách) | có dữ liệu | 27-clients-id-matches.png |
| 27 | `/clients/:id/matches` (Căn hợp với khách) | loading | 27-clients-id-matches-loading.png |
| 28 | `/clients/:id/matches` (Căn hợp với khách) | empty | 27-clients-id-matches-empty.png |
| 29 | `/clients/:id/matches` (Căn hợp với khách) | error | 27-clients-id-matches-error.png |
| 30 | `/clients/:id/matches` (Căn hợp với khách) | 401 | 27-clients-id-matches-401.png |
| 31 | `/listings/:id/clients` (Khách hợp với căn) | có dữ liệu | 16-listings-id-clients.png |
| 32 | `/listings/:id/clients` (Khách hợp với căn) | loading | 16-listings-id-clients-loading.png |
| 33 | `/listings/:id/clients` (Khách hợp với căn) | empty | 16-listings-id-clients-empty.png |
| 34 | `/listings/:id/clients` (Khách hợp với căn) | error | 16-listings-id-clients-error.png |
| 35 | `/listings/:id/clients` (Khách hợp với căn) | 401 | 16-listings-id-clients-401.png |
| 36 | `/clients/:id/matches` (Căn hợp với khách) | đã chọn 2 căn | (test_compare_extra.py) |
| 37 | `/canxem/draft/:id` | căn nháp thiếu giá | (test_compare_extra.py) |
| 38 | `/canxem/dup/:token` | tin trùng | (test_compare_extra.py) |
| 39 | `/canxem/hold/:id` | bài chờ ảnh | (test_compare_extra.py) |
| 40 | `/canxem/photohold/:id` | ảnh chờ chữ | (test_compare_extra.py) |
| 41 | `/canxem/stray/:id` | ảnh chờ chọn bài (có ứng viên) | (test_compare_extra.py) |
| 42 | `/canxem` | đủ 5 nhóm (ảnh 01 chỉ có tin trùng) | (test_compare_extra.py) |
| 43 | `/listings/:id/clients` | căn có khách khớp (ảnh 31 rỗng vì l1 đã thuê) | (test_compare_extra.py) |
