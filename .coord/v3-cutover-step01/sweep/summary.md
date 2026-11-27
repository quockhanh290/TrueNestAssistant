# Quét route v3 390px (27/11/2026)

Môi giới 44 (+ /tools v2 ngoài kế hoạch 1), admin 14. TRẮNG 0, lỗi console 1, Back sai 1, cờ V2 0.
Lõi v2 không tính cờ: platform, api2, router, ui2, forms, status-banner, renter-fallback.

| NN | Route | Trắng | Console | Back hiện/ẩn | Back bấm -> | Nguồn | V2 | Chữ đầu |
|---|---|---|---|---|---|---|---|---|
| 01 | `/v3/` | ok | 1: console.error: Failed to load resource: net::ERR_NO_BUFFER_S | ok | (hub) | pages-hub |  | TrueNest TrueNest Không kết nối được máy |
| 02 | `/v3/welcome` | ok | 0 | SAI (hiện=False) | SAI  | pages-hub |  | Chào mừng Chào mừng |
| 03 | `/v3/dashboard` | ok | 0 | ok | ok /v3/ | pages-hub |  | Dashboard Dashboard Hôm nay 7 ngày 30 ng |
| 04 | `/v3/settings` | ok | 0 | ok | ok /v3/ | pages-settings |  | Cài đặt Cài đặt Bộ màu Claude kem cam Nú |
| 05 | `/v3/settings/post` | ok | 0 | ok | ok /v3/ | pages-settings |  | Bài đăng hiện gì Bài đăng hiện gì Địa ch |
| 06 | `/v3/profile` | ok | 0 | ok | ok /v3/ | pages-settings |  | Hồ sơ Hồ sơ T Môi giới Thử Gói Free 0901 |
| 07 | `/v3/profile/edit` | ok | 0 | ok | ok /v3/ | pages-forms-more |  | Sửa hồ sơ Sửa hồ sơ Tên, số điện thoại v |
| 08 | `/v3/profile/notifications` | ok | 0 | ok | ok /v3/ | pages-settings |  | Thông báo Thông báo Việc cần làm Khách k |
| 09 | `/v3/profile/upgrade` | ok | 0 | ok | ok /v3/ | pages-settings |  | Nâng cấp gói Nâng cấp gói Bạn đang dùng  |
| 10 | `/v3/help` | ok | 0 | ok | ok /v3/ | pages-settings |  | Trợ giúp Trợ giúp Bốn việc thường làm 1  |
| 11 | `/v3/listings` | ok | 0 | ok | ok /v3/ | pages-listings |  | Căn hộ Tất cả 9 Còn trống 6 Sắp trống 0  |
| 12 | `/v3/listings/new` | ok | 0 | ok | ok /v3/ | pages-forms-listing |  | Đăng căn mới Đăng căn mới Ảnh Thêm ảnh Ả |
| 13 | `/v3/listings/tg:047168e08573` | ok | 0 | ok | ok /v3/ | pages-listings |  | TrueNest |
| 14 | `/v3/listings/tg:047168e08573/edit` | ok | 0 | ok | ok /v3/ | pages-forms-listing |  | Sửa căn Sửa căn 2PN · Hồ Xuân Hương, Sơn |
| 15 | `/v3/listings/tg:047168e08573/post` | ok | 0 | ok | ok /v3/ | pages-post3 |  | Bài đăng Bài đăng 2PN · Hồ Xuân Hương, S |
| 16 | `/v3/listings/tg:abf94264117a/clients` | ok | 0 | ok | ok /v3/ | pages-matches |  | Khách hợp với căn Khách hợp với căn Hồ X |
| 17 | `/v3/canxem` | ok | 0 | ok | ok /v3/ | pages-canxem |  | Cần xem Cần xem 2 mục bot đang giữ, mới  |
| 18 | `/v3/canxem/draft/tg%3Aaa72b15dd85b` | ok | 0 | ok | ok /v3/canxem | pages-canxem |  | Chi tiết Tin trùng Căn nháp này giống mộ |
| 19 | `/v3/dupupdate/968ba7f43195` | ok | 0 | ok | ok /v3/ | pages-dupupdate |  | Cập nhật căn cũ Cập nhật căn cũ Tin mới  |
| 20 | `/v3/dupupdate/968ba7f43195/tg:abf94264117a` | ok | 0 | ok | ok /v3/ | pages-dupupdate |  | Cập nhật căn cũ Cập nhật căn cũ Tin mới  |
| 21 | `/v3/send/clients?ids=tg:6fd12f490876,tg:498436c0d89a` | ok | 0 | ok | ok /v3/ | pages-matches |  | Chọn khách Chọn khách Căn sẽ gửi Võ Nguy |
| 22 | `/v3/send/review?ids=tg:d99ed9ab7aef,tg:bb08f766785d&client=cli:c73f51e8fc24` | ok | 0 | ok | ok /v3/ | pages-post3 |  | Xem lại Xem lại trước khi gửi 2 căn cho  |
| 23 | `/v3/clients` | ok | 0 | ok | ok /v3/ | pages-clients |  | Khách Khách Quản lý khách Deal và hoa hồ |
| 24 | `/v3/clients/new` | ok | 0 | ok | ok /v3/ | pages-forms-client |  | Thêm khách Thêm khách Dán tin khách Đọc  |
| 25 | `/v3/clients/cli:39f957cbd771` | ok | 0 | ok | ok /v3/ | pages-clients |  | TrueNest Khách L Nguyễn Thị Lan Mới Gấp  |
| 26 | `/v3/clients/cli:39f957cbd771/edit` | ok | 0 | ok | ok /v3/ | pages-forms-client |  | Sửa khách Sửa khách Liên hệ Tên khách *  |
| 27 | `/v3/clients/cli:39f957cbd771/matches` | ok | 0 | ok | ok /v3/ | pages-matches |  | Căn hợp với khách Căn hợp với khách L Ng |
| 28 | `/v3/viewings` | ok | 0 | ok | ok /v3/ | pages-viewings |  | Lịch xem Lịch xem Đặt lịch Sắp tới 1 Chờ |
| 29 | `/v3/viewings/new` | ok | 0 | ok | ok /v3/ | pages-forms-more |  | Đặt lịch xem Đặt lịch xem Khách Chọn khá |
| 30 | `/v3/viewings/vw%3Af47ce5bdd0c1` | ok | 0 | ok | ok /v3/ | pages-viewings |  | Buổi xem Buổi xem Khách Đã hẹn Giờ hẹn 1 |
| 31 | `/v3/deals` | ok | 0 | ok | ok /v3/ | pages-deals |  | Hoa hồng Hoa hồng Hoa hồng tháng 11/2026 |
| 32 | `/v3/deals/new` | ok | 0 | ok | ok /v3/ | pages-forms-more |  | Ghi nhận hoa hồng Ghi nhận hoa hồng Khác |
| 33 | `/v3/deals/deal%3A3ffe56501523` | ok | 0 | ok | ok /v3/ | pages-deals |  | Sửa hoa hồng Sửa hoa hồng L Nguyễn Thị L |
| 34 | `/v3/tools/marketing` | ok | 0 | ok | ok /v3/ | pages-tools3 |  | Bài đăng sẵn Bài đăng sẵn Tất cả 8 Đã có |
| 35 | `/v3/tools/templates` | ok | 0 | ok | ok /v3/ | pages-tools3 |  | Mẫu tin nhắn Mẫu tin nhắn Chưa chọn khác |
| 36 | `/v3/tools/templates/new` | ok | 0 | ok | ok /v3/ | pages-forms-tools |  | Thêm mẫu Thêm mẫu Tên mẫu * 0/60 Nội dun |
| 37 | `/v3/tools/templates/tpl%3A0f6df2d13e28` | ok | 0 | ok | ok /v3/ | pages-tools3 |  | TrueNest Chi tiết mẫu Mẫu bịa Mẫu của bạ |
| 38 | `/v3/tools/templates/tpl%3A0f6df2d13e28/edit` | ok | 0 | ok | ok /v3/ | pages-forms-tools |  | Sửa mẫu Sửa mẫu Mẫu bịa Tên mẫu bắt buộc |
| 39 | `/v3/shares` | ok | 0 | ok | ok /v3/ | pages-shares |  | Căn đã gửi Căn đã gửi Trang 1 đang mở Lư |
| 40 | `/v3/shares/Yn5RETU3lTd7` | ok | 0 | ok | ok /v3/ | pages-shares |  | Trang chia sẻ Trang chia sẻ L Nguyễn Thị |
| 41 | `/v3/xbroker` | ok | 0 | ok | ok /v3/ | pages-xbroker |  | Yêu cầu đang tìm Yêu cầu đang tìm Tôi gử |
| 42 | `/v3/xbroker/mr%3Ab7e8acd7889e` | ok | 0 | ok | ok /v3/ | pages-xbroker |  | TrueNest Đề xuất căn Gấp Còn 7 ngày 2PN  |
| 43 | `/v3/xbroker/board/mr%3A9c8c8e744dcb` | ok | 0 | ok | ok /v3/ | pages-xboard |  | Đề xuất nhận được Đề xuất nhận được Nguy |
| 44 | `/v3/pick/rr%3A191e0ecee924` | ok | 0 | ok | ok /v3/ | pages-pick |  | Chốt giờ xem Khách muốn xem 1 căn của bạ |
| 45 | `/v3/tools` | ok | 0 | ok | ok /v3/ | pages-listings |  | Căn hộ Tất cả 9 Còn trống 6 Sắp trống 0  |
| 46 | `/v3/admin` | ok | 0 | ok | ok /v3/ | pages-admin3 |  | Quản trị Quản trị Chỉ Khanh thấy trang n |
| 47 | `/v3/admin/broker` | ok | 0 | ok | ok /v3/ | pages-admin3 |  | Môi giới Cấu hình Môi giới Gửi nhóm, tin |
| 48 | `/v3/admin/log` | ok | 0 | ok | ok /v3/ | pages-admin3 |  | Nhật ký thay đổi Nhật ký thay đổi Chưa c |
| 49 | `/v3/admin/reviews` | ok | 0 | ok | ok /v3/ | pages-admin3 |  | Đánh giá môi giới Đánh giá môi giới 30 n |
| 50 | `/v3/admin/reviews/790426` | ok | 0 | ok | ok /v3/ | pages-admin3 |  | V3 Rest Đánh giá môi giới V3 Rest Điểm T |
| 51 | `/v3/admin/khoreview` | ok | 0 | ok | ok /v3/ | pages-admin3 |  | Chấm cặp kho Chấm cặp kho 1 nhóm · 1 cặp |
| 52 | `/v3/admin/khoreview/labeled` | ok | 0 | ok | ok /v3/ | pages-admin-kho3 |  | Đã chấm gần đây Đã chấm gần đây Tất cả 0 |
| 53 | `/v3/admin/khoreview/tg%3Aeabbead4a562/tg%3Ae77a25dde304` | ok | 0 | ok | ok /v3/ | pages-admin-kho3 |  | Chấm cặp kho Chấm cặp kho Cặp 1/1 · nhóm |
| 54 | `/v3/admin/khoreview/tg%3Aeabbead4a562/tg%3Ae77a25dde304/merge` | ok | 0 | ok | ok /v3/ | pages-admin-kho3 |  | Tin gộp: các trường Tin gộp: các trường |
| 55 | `/v3/admin/khoreview/tg%3Aeabbead4a562/tg%3Ae77a25dde304/preview` | ok | 0 | ok | ok /v3/ | pages-admin-kho3 |  | Xem trước tin gộp Xem trước tin gộp |
| 56 | `/v3/admin/khostock` | ok | 0 | ok | ok /v3/ | pages-admin3 |  | Tình hình kho Tình hình kho |
| 57 | `/v3/admin/khoage` | ok | 0 | ok | ok /v3/ | pages-admin3 |  | Tin cũ đang hỏi lại Tin cũ đang hỏi lại  |
| 58 | `/v3/admin/khometrics` | ok | 0 | ok | ok /v3/ | pages-admin3 |  | Số liệu kho Số liệu kho 7 ngày 30 ngày C |
| 59 | `/v3/admin/zalo` | ok | 0 | ok | ok /v3/ | pages-admin3 |  | Cầu Zalo Cầu Zalo |

## Bốn trạng thái

| NN | Route | Trạng thái | OK | Ghi chú |
|---|---|---|---|---|
| 12 | `/listings/new` | 401 | ok | không có nút Thử lại (đúng luật 401) / Đăng căn mới Đăng căn mới Phiên đã hết hạn Phiên đ |
| 12 | `/listings/new` | empty | ok |  / Đăng căn mới Đăng căn mới Ảnh Thêm ảnh Ảnh đầu là  |
| 12 | `/listings/new` | error | ok | có nút Thử lại / Đăng căn mới Đăng căn mới Không tải được form thêm |
| 12 | `/listings/new` | loading | ok | có chữ nhưng không thấy khung tải / Đăng căn mới Đăng căn mới |
| 16 | `/listings/:id/clients` | 401 | ok | không có nút Thử lại (đúng luật 401) / Khách hợp với căn Khách hợp với căn Phiên đã hết h |
| 16 | `/listings/:id/clients` | empty | ok |  / Khách hợp với căn Khách hợp với căn Chưa có khách  |
| 16 | `/listings/:id/clients` | error | ok | có nút Thử lại / Khách hợp với căn Khách hợp với căn Không tải được |
| 16 | `/listings/:id/clients` | loading | ok | có chữ nhưng không thấy khung tải / Khách hợp với căn Khách hợp với căn |
| 17 | `/canxem` | 401 | ok | không có nút Thử lại (đúng luật 401) / Cần xem Cần xem Phiên đã hết hạn Phiên đã hết hạn, |
| 17 | `/canxem` | empty | ok |  / Cần xem Cần xem Không có gì cần xem Bot không đang |
| 17 | `/canxem` | error | ok | có nút Thử lại / Cần xem Cần xem Không tải được danh sách Cần xem K |
| 17 | `/canxem` | loading | ok | có chữ nhưng không thấy khung tải / Cần xem Cần xem |
| 18 | `/canxem/:kind/:id` | 401 | ok | không có nút Thử lại (đúng luật 401) / Chi tiết Phiên đã hết hạn Phiên đã hết hạn, bạn đó |
| 18 | `/canxem/:kind/:id` | empty | ok |  / Chi tiết Căn nháp Đủ thông tin, mở form để xác nhậ |
| 18 | `/canxem/:kind/:id` | error | ok | có nút Thử lại / Chi tiết Không tải được mục này Không kết nối được |
| 18 | `/canxem/:kind/:id` | loading | ok | có khung tải / Chi tiết |
| 21 | `/send/clients` | 401 | ok | không có nút Thử lại (đúng luật 401) / Chọn khách Chọn khách Phiên đã hết hạn Phiên đã hế |
| 21 | `/send/clients` | empty | ok |  / Chọn khách Chọn khách Gửi không chọn khách Chưa có |
| 21 | `/send/clients` | error | ok | có nút Thử lại / Chọn khách Chọn khách Không tải được khách Không k |
| 21 | `/send/clients` | loading | ok | có chữ nhưng không thấy khung tải / Chọn khách Chọn khách |
| 23 | `/clients` | 401 | ok | không có nút Thử lại (đúng luật 401) / Khách Khách Quản lý khách Deal và hoa hồng Mẫu tin |
| 23 | `/clients` | empty | ok |  / Khách Khách Quản lý khách Deal và hoa hồng Mẫu tin |
| 23 | `/clients` | error | ok | có nút Thử lại / Khách Khách Quản lý khách Deal và hoa hồng Mẫu tin |
| 23 | `/clients` | loading | ok | có chữ nhưng không thấy khung tải / Khách Khách Quản lý khách Deal và hoa hồng Mẫu tin |
| 25 | `/clients/:id` | 401 | ok | không có nút Thử lại (đúng luật 401) / TrueNest Khách Phiên đã hết hạn Phiên đã hết hạn,  |
| 25 | `/clients/:id` | empty | ok |  / TrueNest Khách K Khách Khách Chưa có số điện thoại |
| 25 | `/clients/:id` | error | ok | có nút Thử lại / TrueNest Khách Không tải được thông tin khách Khôn |
| 25 | `/clients/:id` | loading | ok | có chữ nhưng không thấy khung tải / TrueNest Khách |
| 27 | `/clients/:id/matches` | 401 | ok | không có nút Thử lại (đúng luật 401) / Căn hợp với khách Căn hợp với khách Phiên đã hết h |
| 27 | `/clients/:id/matches` | empty | ok |  / Căn hợp với khách Căn hợp với khách K Khách Chưa c |
| 27 | `/clients/:id/matches` | error | ok | có nút Thử lại / Căn hợp với khách Căn hợp với khách Không tải được |
| 27 | `/clients/:id/matches` | loading | ok | có chữ nhưng không thấy khung tải / Căn hợp với khách Căn hợp với khách |
| 59 | `/admin/zalo` | 401 | ok | không có nút Thử lại (đúng luật 401) / Cầu Zalo Cầu Zalo Phiên đã hết hạn Phiên đã hết hạ |
| 59 | `/admin/zalo` | empty | ok |  / Cầu Zalo Cầu Zalo Chưa kết nối Bấm Tạo mã QR rồi q |
| 59 | `/admin/zalo` | error | ok | có nút Thử lại / Cầu Zalo Cầu Zalo Không tải được cầu Zalo Không kế |
| 59 | `/admin/zalo` | loading | ok | có chữ nhưng không thấy khung tải / Cầu Zalo Cầu Zalo |