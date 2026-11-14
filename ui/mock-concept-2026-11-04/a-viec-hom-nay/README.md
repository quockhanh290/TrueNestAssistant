# Hướng A: "Ưu tiên việc hôm nay" (mẫu tĩnh 4/11/2026)

Tệp: `detail.html`, `list.html`, `home.html`, `mock.css` (nối `../../../webapp/static/v2/tokens.css`), `build.py`, `shot_after.py`, `check_gates.py`.
Ảnh: `shots/<man>-<light|dark>-<first|full>.png`; số đo `shots/measure.json` (có khối `do_them`); cổng `shots/gates.json`. Ảnh căn dùng lại `../../mock-polish-2026-11-04/img/`.

## Ý tưởng
- home: dòng tóm tắt "3 lịch xem · 2 khách cần gọi lại · 5 căn cần xác nhận" + dòng thời gian Hôm nay (3 lịch xem, 2 khách gọi lại, 1 dòng "căn quá 14 ngày") mỗi dòng có nút làm ngay 44px (Nhắn/Gọi/Xác nhận). Năm lối điều hướng thành lưới 5 ô icon dưới.
- list: nhóm "Cần xử lý" (3), "Có lịch xem hôm nay" (2), "Đang đăng"; thẻ gọn 96px, có dòng lý do bằng chữ; một nút Gọi 44px mỗi thẻ.
- detail: giá + số + nút Gọi ngay đầu; dưới là khối "Việc của căn này" (lịch xem sắp tới, khách đã gửi, mục thiếu + Bổ sung); dải ảnh ngang 128x88 (thay ảnh lớn 220px); nút đáy Gửi cho khách + Đặt lịch xem.

## Số đo (390x844, tối)
| Số đo | Giá trị |
|---|---|
| detail: y đáy khối giá / y đáy thẻ liên hệ | 158 / 230 (giới hạn 772) |
| detail: dài trang | 1279 (polish: 1216; thêm khối việc nhưng bỏ ảnh 220px) |
| list: cao thẻ | 96 (cả 6 thẻ) |
| list: thẻ trọn trong khung đầu | 6 (polish: 3) |
| home: y đáy nội dung | 635; 24,8% màn trống; không cuộn |
| chữ < 12px | 0 ở cả 3 màn, sáng và tối |

## Cổng
G1 0 hex/rgb; G2 detail 1 fixed đáy, list và home 0; G3 đạt; G4 không biến lạ, không token mới ngoài `--mk-*` cũ; G5 sáng khác tối, phông 3/3; G6 home không cuộn, list 6 thẻ trọn, cao nhất 96. Tất cả ĐẠT.

## Đếm chạm từ trang chính
- Gọi khách / Nhắn khách (dòng lịch xem, dòng khách): 1. Xác nhận căn: 1 (mở danh sách xác nhận; xem ghi chú API).
- Dashboard, Quản lý căn, Quản lý khách, Hồ sơ, Cài đặt: 1. Mở chi tiết căn: 2 (Quản lý căn rồi thẻ). Thêm căn: 2.
- Gọi chủ nhà: 2 từ thẻ danh sách (hoặc 3 qua chi tiết). Gửi cho khách, Đặt lịch xem: 3 từ chi tiết; từ dòng lịch xem trên home cũng đi qua chi tiết căn = 2 tới chi tiết + 1 = 3. Hai hành động này ở bản polish có icon trên thẻ danh sách (2 chạm); hướng A bỏ icon Chia sẻ/Đặt lịch khỏi thẻ để thẻ gọn, nên Gửi/Đặt lịch thành 3 chạm. VI PHẠM luật ≤ 2 chạm nếu giữ nguyên. Cách chữa trong luật: thêm lại icon chia sẻ/đặt lịch vào thẻ gọn (thẻ 96 thành khoảng 140, còn 4 thẻ trong khung đầu) hoặc chấp nhận đây là ngoại lệ như CB3. Chưa làm trong mẫu; cần quyết.
- Trang đã chia sẻ / Bài đăng sẵn: 2 (đặt cuối danh sách, phải cuộn).

## Trường API không có thật hoặc chưa đối chiếu
- home: dòng lịch xem lấy từ `viewings` (time, client_name, listing_title, status_label): có thật. "Đã xác nhận / Chờ khách" = `status_label` (giá trị mẫu). Dòng khách gọi lại: `followups` (name, summary, days_since_update): có thật. Dòng "căn quá 14 ngày": `stale_listings.count` có thật, nhưng ngưỡng 14 ngày và tên căn trong dòng phụ (Hiyori, Khuê Mỹ Đông 3) chưa chắc API trả (API có count, tôi chưa kiểm danh sách tên). Ngưỡng stale phải đối chiếu `get_today`.
- Nút Gọi khách / Nhắn khách: API `/api/today` KHÔNG có số điện thoại hay Telegram id của khách trong `viewings`/`followups`. Cần thêm trường `client_phone`/`client_tg` hoặc nút chỉ mở trang khách.
- Gói Premium, ngày: từ hồ sơ như polish. "3 lịch xem" = số `viewings` hôm nay; "2 khách" = số `followups`; "5 căn" = `stale_listings.count`.
- list: nhóm "Có lịch xem hôm nay" cần ghép `viewings` theo listing (client_name, time): ghép ở client được nhưng `listing_summary` không có sẵn cờ lịch xem. "Cần xử lý" từ `quality_missing` và `availability`/ngày cập nhật (tuổi xác nhận 18 ngày: trường `updated_at`/`days_since_update` của căn chưa kiểm). Số "184" ở nhóm Đang đăng là số mẫu (`listed_count` có thật).
- detail: "Lịch xem sắp tới" cần `viewings` theo căn (chưa chắc có trong `listing_detail`); "Khách đã gửi (Chị Lan, 2 ngày trước)" cần lịch sử gửi theo căn: API chưa có, số mẫu. "Còn thiếu 3 mục": `quality_missing` có thật.

## Luật phá
Không có đề xuất phá luật. Hai chỗ chạm giới hạn: 3 chạm của Gửi cho khách/Đặt lịch xem (xem trên), và home trống 24,8% (không lấp thêm).

## Đề xuất sửa tokens.css
Không có token mới. Dùng lại `--mk-acc-*-bg`, `--mk-photo-chip` của polish (nên chuyển `--mk-acc-*-bg` vào tokens.css như polish đã đề xuất).

## Tệp sản phẩm sẽ phải sửa
- `webapp/static/v2/pages-hub.js` (home: dòng thời gian, tóm tắt, lưới 5 ô thay `navRows`), `webapp/static/v2/ui2.js` (`listingCard` gọn + dòng lý do, nhóm), `webapp/static/v2/pages-listings.js` (nhóm theo việc, khối "Việc của căn này", dải ảnh), `webapp/static/v2/app2.css`.
- `webapp/api.py`: thêm `client_phone` vào viewings/followups, tên căn trong `stale_listings`, lịch xem + lịch sử gửi theo căn trong `listing_detail`.
- Test ghim class: `tests/acceptance/uifix`, `uipolish1`, `uipolish3`, `multi`.
