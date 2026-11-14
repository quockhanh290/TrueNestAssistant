# Mẫu concept 04/11/2026: ba hướng cho chi tiết căn, danh sách căn, trang chính

Chỉ là mẫu HTML tĩnh, chưa sửa code sản phẩm. Đề bài chung: `BRIEF.md`.
- Mỗi hướng một thư mục: `a-viec-hom-nay/`, `b-anh-truoc/`, `c-gui-khach-nhanh/`. Trong đó có html, mock.css, build.py, shot_after.py, check_gates.py và `shots/`.
- Ảnh ghép 4 cột (polish 4/11 | A | B | C) nằm ở `compare/<màn>-<light|dark>-<first|full>.png`, tạo bằng `compose.py`.
- Cột polish của trang chính là home-b, tức bản B đã duyệt có dải 3 ô số.
- Muốn chụp lại: `serve.py` (cổng 8792), rồi trong từng thư mục chạy `python shot_after.py` và `PYTHONIOENCODING=utf-8 python check_gates.py`, cuối cùng chạy `python compose.py`.

## Ý tưởng chính
- **A · Việc hôm nay:** mở app là thấy hôm nay phải làm gì, và làm ngay trên dòng.
  - Trang chính là dòng thời gian lịch xem, khách cần gọi lại và căn cần xác nhận. Mỗi dòng có nút Gọi, Nhắn hoặc Xác nhận.
  - Danh sách nhóm theo việc: Cần xử lý, Có lịch xem hôm nay, Đang đăng.
  - Chi tiết đặt giá và liên hệ trên cùng, ngay dưới là khối "Việc của căn này".
- **B · Ảnh trước:** nhận ra căn bằng ảnh.
  - Danh sách là lưới 2 cột ảnh vuông, giá đè lên đáy ảnh.
  - Chi tiết có ảnh tràn ngang cao 300px và dải ảnh nhỏ.
  - Trang chính có dải ngang "Căn mới cập nhật".
- **C · Gửi khách nhanh:** ghép căn với khách và gửi trong ít chạm nhất.
  - Trang chính có khối "Khách đang chờ căn", mỗi khách có nút Gửi căn.
  - Danh sách là dòng dày có ô chọn, đã gắn sẵn khách nhận.
  - Chi tiết có khối "Khách hợp với căn này".

## Số đo (390x844, tối, do check_gates.py đo, điều phối chạy lại 04/11)
| Số đo | Polish 4/11 | A | B | C |
|---|---|---|---|---|
| Chi tiết: y đáy khối giá | 368 | 158 | 352 | 298 |
| Chi tiết: y đáy thẻ liên hệ | 440 | 230 | 530 | 370 |
| Danh sách: chiều cao thẻ | 148 | 96 | 261 (ô vuông) | 80 |
| Danh sách: số thẻ trọn trong khung đầu | 3 | 6 | 4 | 6 |
| Trang chính: y đáy nội dung | 696 (home-b) | 635 | 762 | 734 |
| Trang chính: phần màn trống | 18% | 25% | 10% | 13% |
| Cổng G1–G6 | đạt | đạt | **G6 đỏ** (thẻ 261 > 150) | đạt |

Phần màn trống tính bằng (844 − đáy nội dung) / 844. Ảnh sáng và ảnh tối khác hash ở cả 40 ảnh.

## Luật phải đổi, hoặc chỗ lệch
- **A**
  - Gửi cho khách và Đặt lịch xem cần 3 chạm, vì thẻ gọn đã bỏ hai icon này. Luật là ≤ 2 chạm. Thêm lại hai icon thì thẻ cao khoảng 140px và còn khoảng 4 thẻ trong khung đầu.
  - Năm lối điều hướng thành lưới 5 ô icon. CLAUDE.md quy định trang chính là danh sách dòng có icon + `›`, nên đây là đổi luật. Agent không tự báo điểm này; điều phối phát hiện khi xem ảnh. Ở 390px, chữ "Quản lý căn" và "Quản lý khách" bị xuống 2 dòng.
- **B**
  - G6 đỏ: ngưỡng thẻ ≤ 150px đặt ra cho thẻ ngang. Muốn dùng lưới thì phải đổi cổng thành một ngưỡng khác, ví dụ "≥ 4 căn trọn khung đầu".
  - Trang chính có thêm nội dung ảnh, lệch thêm khỏi hướng tối giản quyết 18/10.
  - Chữ phụ trên ảnh sáng ở chế độ tối khó đọc.
- **C**
  - Bản mặc định không phải đổi luật nào. Có thêm `list-select-bar.html`, là ĐỀ XUẤT PHÁ LUẬT: một thanh đáy "Gửi N căn" trên danh sách. Không đổi số chạm, chỉ đỡ phải cuộn lên đầu; chưa có số đo cho lợi ích đó.
- **Cả ba hướng đều bỏ hàng 2 nút Sửa + Bài đăng dưới thẻ liên hệ mà chủ dự án đã duyệt 4/11.** Ảnh polish trong after/ cũng chưa có hàng này. Hướng nào được chọn cũng phải thêm lại hàng này.
- Hướng C bỏ "Trang đã chia sẻ / Bài đăng sẵn" và "Thêm căn" khỏi danh sách. Hướng A bỏ "Trang đã chia sẻ / Bài đăng sẵn". Các lối này cần chỗ khác.

## Dữ liệu: trường có trong API và trường còn thiếu (đọc webapp/api.py)
- `/api/today` có `counts.clients`, là tổng khách mọi trạng thái, không phải "khách đang tìm". Có `counts.viewings_upcoming`, là mọi lịch sắp tới. **Không có số lịch xem trong tuần.** Ô "Lịch xem tuần này" của home-b vì vậy sai nghĩa, phải đổi thành "Lịch sắp tới" hoặc thêm trường mới.
- Không có tên chủ nhà, chỉ có `phone`. Cả ba hướng đều vậy.
- **A còn thiếu:** số điện thoại hoặc Telegram id của khách trong `viewings`/`followups` (cho nút Gọi/Nhắn), danh sách tên căn quá hạn (hiện chỉ có `stale_listings.count`), lịch xem theo căn, lịch sử gửi theo căn.
- **B còn thiếu:** danh sách "căn mới cập nhật" (`get_today` không trả).
- **C:** dùng `GET /api/listing/<id>/clients` (api.py:461) và `GET /api/client/<id>/matches` (api.py:385), cả hai đã có, gói Free nhận 403 `auto_match` nên cần trạng thái khoá. Chưa kiểm thang điểm `match_score`. "Xem hết 7" là số mẫu.

## Đề xuất sửa tokens.css
- B: `--c-photo-veil: color-mix(in srgb, var(--c-surface) 86%, transparent)`, là lớp mờ dưới giá đè ảnh.
- Cả ba hướng dùng lại `--mk-acc-*-bg` và `--mk-photo-chip` của polish. Nếu đưa vào sản phẩm thì hai token này cũng cần vào tokens.css.

## Tệp sản phẩm sẽ phải sửa (chỉ đọc, chưa sửa)
- **Chung cho cả ba:**
  - `webapp/static/v2/ui2.js` (`listingCard`)
  - `webapp/static/v2/pages-listings.js`
  - `webapp/static/v2/pages-hub.js`
  - `webapp/static/v2/app2.css`
  - Test ghim class: `tests/acceptance/uifix`, `uipolish1`, `uipolish3`, `multi`
- **A:**
  - `webapp/api.py`: `get_today` thêm SĐT/tg khách và tên căn quá hạn; `listing_detail` thêm lịch xem và lịch sử gửi theo căn.
  - Đổi CLAUDE.md, phần dòng điều hướng ở trang chính.
- **B:**
  - `webapp/api.py`: thêm danh sách căn mới cập nhật.
  - Đổi CLAUDE.md, phần hướng 18/10.
  - Đổi ngưỡng G6.
- **C:**
  - `webapp/static/v2/api.js`: gọi `/clients` và `/matches`.
  - Router: thêm tham số khách nhận và mã `startapp`. `router.js` hiện đang bị cấm đụng nên phải chờ.
  - Không cần trường API mới.
