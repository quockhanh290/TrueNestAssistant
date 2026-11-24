# Đặc tả: yêu cầu xem căn chờ chốt gom vào Lịch xem (v3) — 23/11/2026

Khanh duyệt phương án A ngày 23/11: gộp yêu cầu xem của khách thuê (mini app khách) và của trang chia sẻ
`/s/<token>` vào `/viewings` tab "Chờ chốt", có nhãn nguồn; nút bot "Chốt giờ" và "Xem chi tiết" về đó.
Nguồn lý do: `docs/reviews/ux-miniapp-2026-11-23.md` mục 0. Test chấp nhận: `tests/test_v3_pending_viewings.py`.
Trang thông báo (hộp thư) **không** nằm trong đặc tả này, làm lượt sau.

## 1. Vấn đề đã đo (main b00ef1a6)
- Yêu cầu xem từ mini app khách nằm ở `renter_contact_intents` (`status='pending'`), chưa có dòng `viewings` hay `clients`
  cho tới khi môi giới chốt (`renter/renter_schedule.py`). `/api/viewings` và `/api/today` không đọc bảng này: trong app
  môi giới **không có chỗ nào** liệt kê chúng; chỉ có nút trong tin bot (`/pick/<id>`, ép giao diện v2).
- Yêu cầu từ trang chia sẻ có dòng `viewings` `status='pending'` (hiện ở tab Chờ chốt), nhưng nút "Xem chi tiết" trong tin bot
  mở `/shares`, không phải Lịch xem.
- Hôm nay trên trang chính chỉ có buổi xem **trong ngày**; yêu cầu của ngày mai trở đi không báo ở đâu.

## 2. Hợp đồng dữ liệu

### 2.1 `GET /api/viewings` (không đổi quyền: Pro, như cũ)
Mỗi phần tử của `viewings` có thêm hai trường:

| Trường | Giá trị |
|---|---|
| `source` | `"renter"` yêu cầu từ mini app khách thuê; `"share"` yêu cầu từ trang chia sẻ (mọi dòng `viewings` `status='pending'`); `"broker"` mọi dòng còn lại |
| `source_label` | `"Khách thuê"` / `"Trang chia sẻ"` / `""` (broker) |

Yêu cầu khách thuê đang chờ (`renter_contact_intents.status='pending'`, đúng `broker_id` của người gọi) được thêm vào
`viewings` thành phần tử mới, đủ trường như một buổi xem chờ:
- `id` = mã yêu cầu `rr:...`; `status` = `"pending"`; `source` = `"renter"`; `client_name` = tên khách thuê;
- `scheduled_at` = khung giờ sớm nhất khách đề xuất (`renter_availability.slot_at`, nhỏ nhất, còn trong tương lai; không có thì `null`);
- `target` = `"/pick/<id>"` (màn chốt giờ hiện có, **giữ nguyên**);
- `listing_ids`/`listing_titles` có thể rỗng; `request_id` = `id`.
Phần tử khác (`share`, `broker`) cũng có `target` = `"/viewings/<id>"` để giao diện không phải tự ghép đường dẫn.

Phản hồi có thêm `pending_count` = số phần tử `status='pending'` (cả hai nguồn) của người gọi. Yêu cầu `booked`, `declined`,
`cancelled` của khách thuê và yêu cầu của môi giới khác **không** xuất hiện.
`scope=upcoming|past` vẫn lọc như cũ; yêu cầu `renter` chờ chốt đi theo `upcoming` (và `all`), không vào `past`.

### 2.2 `GET /api/today`
- `counts.viewings_pending` = `pending_count` ở trên (0 khi không có; khoá luôn có mặt).
- Khi `pending_count > 0`, `today_items` có một dòng `{"kind": "pending_viewings", "label": "N yêu cầu chờ chốt",
  "sub": "Khách đã gửi giờ xem, chờ bạn xác nhận", "target": "/viewings?tab=pending", "count": N}`.
- Thứ tự và trần 3 dòng: `canxem` (nếu có) → **`pending_viewings`** → buổi xem hôm nay / tin cũ / việc theo dõi → `xbroker` (cuối).
  Dòng `pending_viewings` giữ một chỗ, như `canxem`: không bao giờ bị đẩy ra bởi dòng ưu tiên thấp hơn.
  Chạm dòng này = 1 chạm tới danh sách chờ chốt.

## 3. Giao diện v3 (`webapp/static/v3/`)
- `/viewings` đọc tham số `?tab=pending|upcoming|past`, mở thẳng tab đó (mặc định `upcoming`, giá trị lạ → `upcoming`).
- Tab "Chờ chốt" gộp cả hai nguồn từ cùng một lần gọi `/api/viewings`; số trên tab = số dòng thật.
  Mỗi dòng hiện nhãn nguồn (`source_label`) cạnh tên khách; dòng `renter` chạm cả dòng đi tới `target` (`/pick/<id>`),
  dòng `share` đi tới `/viewings/<id>`. Vẫn một kiểu dòng gọn, không nút trên dòng.
- Trang chính: thêm một dòng điều hướng **Lịch xem** (`/viewings`, icon lịch, cùng kiểu các dòng điều hướng khác), chuyển ra khỏi
  "Quản lý khách" theo mục 5.2 của báo cáo. Dòng phụ = `"N chờ chốt"` khi `counts.viewings_pending > 0`, trống khi 0.
  Chạm dòng = 1 chạm tới Lịch xem; xác nhận một yêu cầu = hub › Lịch xem (hoặc dòng Hôm nay) › dòng › nút = ≤ 2 chạm tới màn hành động.
- Bốn trạng thái (tải, rỗng, lỗi mạng, hết phiên) giữ như `/viewings` hiện có; tab Chờ chốt rỗng giữ câu "Không có lịch chờ xác nhận."
- Màu chỉ qua token; nhãn nguồn dùng lớp pill sẵn có, không thêm màu.

## 4. Nút trong tin bot
Cả hai trỏ về **cùng một đích** `webapp_url("/viewings", tab="pending")` (theo `config.WEBAPP_UI`, **không** ép `ui="v2"`):
- `renter/feat_renter_dispatch.py::send_tick`, tin "khách thuê gửi giờ xem": nút chính ("Chốt giờ") thay `/pick/<id>` bằng đích trên.
  Nút phụ "xem từng căn" (`?step=homes`) giữ nguyên `/pick/<id>?step=homes` (màn chọn căn riêng).
- `reminders/feat_notify.py::notify_new_booking`: nút "👀 Xem chi tiết" thay `/shares` bằng đích trên; ba nút `vw:cf/rs/dc` giữ.
- `/pick/:id` vẫn tồn tại và là màn chốt giờ thật; đường vào là dòng trong tab Chờ chốt.
- Phía khách thuê (v2) không đổi.

## 5. Ngoài phạm vi (làm lượt sau)
Trang thông báo / hộp thư, chấm chưa đọc, dòng "Thông báo" ở trang chính, các thay đổi phía khách thuê (báo cáo mục 2, 5.1).

## 6. Tệp dự kiến sửa (để Codex không lan ra ngoài)
`webapp/api_clients_deals.py` (`list_viewings_api`, `_viewing_item`), `db/viewings.py` hoặc `db/renter.py` (hàm đọc yêu cầu chờ chốt),
`db/today.py` (`today_items`, `counts`), `webapp/api.py` nếu `counts` build ở đó, `webapp/static/v3/pages-viewings.js`,
`webapp/static/v3/pages-hub.js`, `webapp/static/v3/pages-clients.js` (bỏ dòng Lịch xem khỏi nhóm), `renter/feat_renter_dispatch.py`,
`reminders/feat_notify.py`, `docs/design/v3-page-map-2026-11-23.md` (cập nhật bản đồ trang).
