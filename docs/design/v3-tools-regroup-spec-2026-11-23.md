# Đặc tả: bỏ trang Công cụ, chia lại các dòng, nút "Ghi deal" (v3) — 23/11/2026

Khanh duyệt 23/11 (sơ đồ trang): "Bỏ Công cụ, chia lại", "Giữ hai dòng" (Hồ sơ và Cài đặt vẫn là hai dòng riêng ở trang chính),
"Nút ở buổi xem xong" (nút Ghi deal). Nguồn lý do: `docs/reviews/ux-miniapp-2026-11-23.md` (mục tìm đường) và
`docs/reviews/page-map-redesign-2026-11-23.html` (sơ đồ cũ/mới). Test chấp nhận: `tests/test_v3_tools_regroup.py`.
Màn còn chạy v2 (`/admin*`, `/listings/:id/post`, `/send/review`, `/xbroker/board/:id`, `/dupupdate/*`) và trang Thông báo **không** nằm ở đây.

## 0. THỨ TỰ LÀM — đọc trước khi sửa tệp nào
Hai tệp **không được sửa cho tới khi hai việc kia vào main**: `webapp/static/v3/pages-viewings.js` và `webapp/static/v3/pages-hub.js`.
Đang có hai nhánh khác sửa chúng: PENDVIEW (`docs/design/v3-pending-viewings-spec-2026-11-23.md`, commit d7e93a21; thêm dòng Lịch xem ở trang
chính + tab Chờ chốt) và picker gộp. Sửa song song sẽ xung đột.
- **Làm ngay được (không đụng hai tệp trên):** mục 2.1 (`pages-clients.js`), 2.2 (`pages-listings.js`), 2.3 (`pages-settings.js` — Hồ sơ + Cài đặt),
  2.4 (`pages-tools3.js` bỏ route `/tools`), bản đồ trang. Sáu test đỏ đầu của mục 5 (hai test Ghi deal để sau).
- **Chờ PENDVIEW + picker gộp:** mục 3 (nút Ghi deal, sửa `pages-viewings.js`). Hai test `test_done_viewing_detail_has_deal_button` và
  `test_deal_button_click_opens_commission_form` làm sau.
- Trang chính: **không** sửa `pages-hub.js` trong đặc tả này. Dòng Lịch xem do PENDVIEW thêm; dòng Thông báo và dòng "Chấm cặp kho (n)" (chỉ khi
  `is_admin`) do lượt sau / phiên ui-v3-admin. Trang chính sau cùng = 7 dòng: Thông báo, Lịch xem, Quản lý căn, Quản lý khách, Dashboard, Hồ sơ,
  Cài đặt (+ dòng admin). Hôm nay có 5 dòng điều hướng; sau PENDVIEW 6.

## 1. Nhóm dòng mới
| Trang | Dòng (đích) |
|---|---|
| Quản lý căn `/listings` | Căn đã gửi (`/shares`), Bài đăng sẵn (`/tools/marketing`) — thêm |
| Quản lý khách `/clients` | Deal và hoa hồng (`/deals`), Mẫu tin nhắn (`/tools/templates`), Yêu cầu đang tìm (`/xbroker`) — bỏ Lịch xem (về trang chính, PENDVIEW), Căn đã gửi, Bài đăng sẵn |
| Hồ sơ `/profile` | giữ Sửa hồ sơ (`/profile/edit`), Nâng cấp gói (`/profile/upgrade`), ô số liệu; **bỏ** Công cụ, Yêu cầu đang tìm, Thông báo, Trợ giúp, dòng Deal / "Đã chốt tháng này" |
| Cài đặt `/settings` | giữ Giao diện, Bài đăng hiện gì (`/settings/post`), Admin; **đổi tên** dòng `/profile/notifications` thành "Cài đặt thông báo"; **thêm** Trợ giúp (`/help`); **bỏ** dòng Nâng cấp gói trùng |
| Công cụ `/tools` | **bỏ trang**. Các route `/tools/marketing`, `/tools/templates`, `/tools/templates/:key` và form mẫu giữ nguyên |

## 2. Việc cho từng tệp
1. `webapp/static/v3/pages-clients.js` (rows quanh dòng 28-35): đổi nhóm dòng theo bảng trên. Nhãn "Yêu cầu đang tìm" cho `/xbroker`.
2. `webapp/static/v3/pages-listings.js` (đầu danh sách, quanh `.v3-lhead`, dòng 196-214): thêm hai dòng điều hướng cùng kiểu `U3.row`, đặt dưới thanh tìm/lọc
   và trên danh sách căn; không làm lệch kiểu danh sách chọn trong Cài đặt (chat/dense/luoi/anh). Hai dòng nhỏ, cùng một khối bo góc. Chế độ Chọn để gửi
   thì ẩn hai dòng (không làm nhiễu việc chọn).
3. `webapp/static/v3/pages-settings.js` (`/settings` rows ~48-52, `/profile` rows ~223 và ~247-252): theo bảng. Dòng Nâng cấp gói ở Cài đặt bỏ; ở Hồ sơ giữ.
4. `webapp/static/v3/pages-tools3.js` (dòng 143): xoá `App.route('/tools', …)` và hàm dựng trang; giữ ba route con. Ai mở link cũ `/v3/tools`
   (tin bot, mã startapp) → phải rơi về trang chính, không trang trắng (chưa đo hành vi route lạ của `App` hiện nay: người code đo và thêm test nếu cần).
5. Quét toàn kho: mọi chỗ còn trỏ `/tools` (bot `webapp_url("/tools")`, `startapp`, tài liệu) đổi sang đích mới (`/tools/marketing` hoặc `/tools/templates` hoặc trang cha).
6. `docs/design/v3-page-map-2026-11-23.md`: đã cập nhật cùng commit đặc tả (nhóm mới, số chạm). Dựng xong phải đếm lại thật trên màn.

## 3. Nút "Ghi deal" ở buổi xem xong (**sau PENDVIEW + picker gộp**)
- Chỗ: màn chi tiết `/viewings/:id` (`pages-viewings.js`, `actionsHtml`/`kindOf`). Buổi xem **đã xong** (`status === 'done'`) và loại "đã trả lời"
  (`kind === 'answered'`) có đúng **một** nút `data-vw="deal"`, chữ **"Ghi deal"**, kiểu nút chính (`tn-btn--primary`), icon đồng tiền/đường dẫn như `/deals`.
- Không có nút này ở chờ chốt, đã hẹn, chờ phản hồi, quá hạn, đã hủy, khách không đến. Buổi có `no_show` giữ nút "Hẹn lại" như cũ (không thêm Ghi deal).
- Chạm nút: mở form F7 `/deals/new` qua cùng cách `pages-clients.js` đã dùng: `F.open('/deals/new', {client_id, client_label})` với `client_id`/`client_name`
  của buổi xem. Form đã chọn sẵn khách; đáy là nút "Lưu hoa hồng". Buổi xem không có `client_id` (khách chỉ có tên) → không hiện nút.
- Đếm chạm (luật 05/11): hub › Lịch xem › dòng buổi xem = 2 chạm tới màn có nút; chạm nút mở form.
- Sửa bản cũ: trên v2 giữ nguyên (chưa đổi); test cũ `test_v3_n5.py:260` ("v4" không có hành động) chỉ áp trên v2 (`test_harness_v2_viewings_actions_per_kind`), không đụng v3.

## 4. Tệp cũ sẽ đỏ khi làm (cập nhật cùng commit, không phải bỏ qua)
Không sửa các test này trước; người code sửa kỳ vọng cho khớp quyết định rồi ghi trong commit.
- `tests/test_v3_n5.py`: `N5_ROUTES` (dòng ~60, bỏ `/tools`), bảng `SCREENS` (dòng ~246, bỏ `/tools`), `test_tools_rows` (dòng ~641-644, đổi thành kiểm trang `/tools/templates`), dòng ~305 (v2 `/tools`: giữ — v2 vẫn còn).
- `tests/test_v3_qa2.py` dòng 195-210 (`test_q18_tools_has_cross_broker_group_one_row`): mở `/tools`; thay bằng kiểm dòng `/xbroker` ở `/clients` ("Yêu cầu đang tìm") và bỏ nhóm "Liên môi giới".
- Có thể đỏ thêm (chưa xác minh, chạy tầng nhanh để biết): các test hub/điều hướng trong `test_v3_n1*.py` đếm dòng của `/profile`/`/settings`, test hàng dòng của `/clients` trong `test_v3_n3*.py`.

## 5. Kiểm nhận
`tests/test_v3_tools_regroup.py`: 12 test, trên main 463565f0 đỏ 8, xanh 4 (4 test GUARD: hai trang giữ lại còn dựng được; Ghi deal vắng ở chờ chốt/đã hẹn/chờ phản hồi).
Chạy: `python -m pytest tests/test_v3_tools_regroup.py` (cần `node`). Sau khi code: chạy thêm tầng nhanh theo CLAUDE.md và bản đồ trang.

## 6. Ngoài phạm vi
Trang Thông báo; sửa `pages-hub.js`; chuyển 12 route admin + 5 route còn v2 sang v3; thay đổi phía khách thuê; v2.
