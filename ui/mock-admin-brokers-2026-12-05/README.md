# Mẫu «Quản trị › Môi giới» (05/12/2026) — chờ Khanh duyệt, chưa code

Tên, số điện thoại, số liệu trong mẫu là GIẢ. Số ở ô tổng và biểu đồ được tính từ cùng một mảng dữ liệu giả nên không tự mâu thuẫn (14 môi giới: 11 hoạt động 7 ngày, 5 Premium, 7 cần chú ý).
Màu chỉ qua `webapp/static/v3/tokens.css` (bộ `cl`, sáng/tối); ba phông tự lưu; không mã hex. Dựng lại ảnh: `python shoot.py` (playwright). Mở xem: `brokers.html?screen=list&theme=dark&w=desk`.

## Ảnh (thư mục `shots/`, mỗi màn một ảnh, không ghép tờ)
Điện thoại 390x844 (ảnh 2x):
- 01 hub Quản trị có dòng mới «Danh sách môi giới» · 11 bản tối
- 02 danh sách (ô số liệu, tìm, 4 bộ lọc) · 03 danh sách cuộn · 12 bản tối
- 04 lọc «Cần chú ý» · 05 tìm «Lan» · 06 tìm không thấy
- 07a đang tải · 07b rỗng · 07c lỗi mạng · 07d hết phiên 401 · 15a–d bốn trạng thái bản tối
- 08 chi tiết (đầu thẻ, ô số liệu) · 09 chi tiết cuộn (biểu đồ 30 ngày, 4 dòng điều hướng) · 13, 14 bản tối
- 10 chi tiết môi giới có cảnh báo (nợ phí, im, ngoài nhóm)

Khổ rộng 1280 (danh sách dạng bảng 10 cột):
- 20 bảng sáng · 21 bảng tối · 22 chi tiết sáng (2 cột) · 23 chi tiết tối
- 24a đang tải · 24b rỗng · 24c lỗi mạng · 24d hết phiên 401 (sáng)

Không có nút hành động nguy hiểm, không nút đáy (màn chỉ đọc), không thanh tab, không FAB. Sắp xếp mặc định: hoạt động gần nhất trước.

## Bản đồ trang và số chạm (đếm từ trang chính)
| Màn | Đường dẫn đề xuất | Chạm |
|---|---|---|
| Quản trị | `/admin` (đã có) | 2 (hub › Cài đặt › Quản trị) |
| Danh sách môi giới | `/admin/brokers` | 3 |
| Chi tiết môi giới | `/admin/brokers/:id` | 4 |
| Từ chi tiết sang Dòng thời gian (lọc theo MG) | `/admin/timeline/broker/:id` (đã có) | 5 |
| Từ chi tiết sang Đánh giá | `/admin/reviews/:id` (đã có) | 5 |
| Căn của MG / Khách của MG | `/admin/brokers/:id/listings`, `/clients` (màn mới, chưa có mẫu) | 5 |

Đường chính là deep link từ bot ops (1 chạm), giống các màn admin khác đang chờ Khanh xác nhận miễn luật ≤ 2 chạm. Lưu ý: trong Quản trị đã có dòng «Cấu hình › Môi giới» (cài đặt gửi nhóm, nhắc việc); dòng mới đặt tên «Danh sách môi giới» để khỏi nhầm. `/admin/:group` hiện bắt các nhóm broker|renter|money|system|bridge, `brokers` không trùng nhưng phải khai báo route trước route nhóm. Hai mục «Căn của MG», «Khách của MG» cần thêm màn, chưa vẽ.

## Bảng đo dữ liệu (chỉ đọc code + schema `db/*.py`, chưa chạy số trên DB thật)
Nhãn: CÓ = tính được ngay từ cột có sẵn · MỘT PHẦN = suy ra, chưa chính xác · THIẾU = chưa có nguồn.

| Chỉ số | Nhãn | Nguồn |
|---|---|---|
| Lần cuối hoạt động | MỘT PHẦN, cần thêm dữ liệu | Không có cột `last_seen`. Phải lấy max của `bridge_sessions.last_at` (chỉ Zalo/WA), `tg_listings.updated_at`, `viewings.updated_at`, `brokers.updated_at`. `intake_events.received_at` bị xoá theo `purge_after` nên không đáng tin lâu dài. Đề xuất thêm `brokers.last_seen_at` |
| Ngày tham gia | CÓ | `brokers.created_at` |
| Căn đang đăng / tổng | CÓ | `tg_listings` (broker_id, status; đang đăng = `OPEN_STATUSES` submitted/negotiating trong `db/broker_page.py`); `brokers.listings_count` có sẵn nhưng nên đếm lại |
| Căn mới 7 ngày | CÓ | `tg_listings.created_at` |
| Số lần gửi khách | CÓ (chưa kiểm hết đường gửi) | `share_pages.sent_confirmed_at` theo `broker_id`; `clients.sent_listings` (JSON). Gửi qua cách khác không tạo `share_pages` thì chưa đếm được, chưa ai kiểm |
| Số khách | CÓ | `clients.broker_id` |
| Lịch xem (đặt / đã xem) | CÓ | `viewings.status` (scheduled/pending/done/cancelled), `created_at` |
| Deal / chốt | CÓ | `deals.broker_id`, `closed_at`, `commission_vnd` |
| Gói (Miễn phí/Premium, hạn) | CÓ | `brokers.tier`, `tier_expires_at`, `trial_ends_at` (`db/brokers.py`) |
| Nợ phí | CÓ (số tiền chưa kiểm) | cờ `feeblock_debt_state.active`; `deals.paid`, `bill_sent_at`, `commission_vnd`. Công thức ra số tiền phải dùng đúng hàm tính phí hiện có, chưa xác minh |
| Số lần bị báo tin sai | CÓ | `listing_reports.broker_id` (`reviewed` = đã xử lý), `report_penalties.applied_at/revoked_at` |
| Điểm đánh giá trung bình | CÓ | `renter_broker_review.stars` (AVG theo `broker_id`) |
| Kênh dùng (Telegram/Zalo/WA) | MỘT PHẦN | Telegram luôn có (`brokers.user_id`); Zalo/WA suy từ `bridge_sessions(broker_id, channel)` chỉ khi đã từng có phiên. `brokers.zalo` là ô liên hệ, không phải kênh |
| Trong nhóm thử nghiệm | THIẾU, cần thêm dữ liệu | GROUPGATE chưa vào main (không có cờ trong `db/`). Gần nhất là `pilot_round_usage(round_no, broker_id)` và `pilot_mode`, nghĩa khác. Mẫu coi như sẽ có cờ boolean |
| Biểu đồ 30 ngày: căn mới / gửi khách / lịch xem đặt theo ngày | CÓ | `tg_listings.created_at`, `share_pages.sent_confirmed_at`, `viewings.created_at` |

Tóm tắt: 14 chỉ số yêu cầu = 11 CÓ, 2 MỘT PHẦN (lần cuối hoạt động, kênh dùng), 1 THIẾU (nhóm thử nghiệm). Trong mẫu, nhãn «Ngoài nhóm» và dòng «Trong/Ngoài nhóm thử nghiệm» phụ thuộc cờ chưa có.

## Luật cảnh báo trong mẫu (cần Khanh duyệt)
Nhãn: Nợ phí (cờ nợ đang bật), Im N ngày (> 7 ngày không hoạt động), Báo sai ×N (báo chưa xử lý), Ngoài nhóm. «Cần chú ý» = có ít nhất một nhãn. «Hoạt động 7 ngày» = lần cuối hoạt động ≤ 7 ngày.
