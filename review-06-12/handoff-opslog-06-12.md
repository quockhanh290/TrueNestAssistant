# Bàn giao OPSLOG — Nhật ký vận hành (06/12/2026)

Nhánh `claude/opslog-0612-0320df`. Chưa merge main, chưa deploy.

## Đã xong
- **fdeadf9b — S+M (máy chủ).**
  - Bảng chỉ-thêm `ops_events`. Hàm ghi `record()` không bao giờ raise.
  - Che token và số điện thoại (3 số đầu + `***`).
  - Dọn dữ liệu trong job hằng ngày: mức info giữ 30 ngày, warn trở lên giữ 90 ngày.
  - Ghi lỗi trang khách `/s/`, không lưu danh tính, không lưu IP.
  - Mọi tin ops ghi kết quả gửi (gửi được / gửi lỗi). Có hàng đầu «Xem chi tiết» mở `/v3/admin/ops/<id>`, chỉ khi WEBAPP_URL là https.
  - API chỉ đọc: `/api/admin/ops` (4 tab + bộ lọc) và `/api/admin/ops/<id>`. Quyền admin kiểm ở máy chủ.
- **Commit giao diện (cùng commit với tệp này).**
  - `/v3/admin/ops`: 4 tab, nút «Lọc» mở bottom sheet, có hàng chip tóm tắt.
  - `/v3/admin/ops/:id`: màn chi tiết chỉ đọc.
  - Dòng mới ở trang Quản trị. Đã cập nhật bản đồ trang (hàng 55f/55g).
  - Theo mẫu `claude/opslog-mock-0612` 9afbc71f. Script chụp: `ui/opslog-2026-12-06/shoot_ops.py` (28 ảnh, sáng + tối, không commit ảnh).

## CHẶN trước khi merge — cần điều phối/Khanh quyết
Thêm hàng «Xem chi tiết» làm **11 test chấp nhận cũ đỏ**. Các test này ghim đúng bàn phím cũ:
- `tests/acceptance/khoreview/test_age.py`: 1 test.
- `tests/acceptance/khoreview/test_notify.py`: 4 test. Có một test đòi tin không nút thì không có `reply_markup`.
- `tests/acceptance/opsact/test_bridgemon_ops.py`: 6 test.

Hai hướng:
- (a) Sửa các test cũ để chấp nhận hàng đầu «Xem chi tiết».
- (b) Chỉ thêm nút cho tin có bàn phím sẵn, hoặc chỉ cho tin của ops_act.

Lượt 67 tệp liên quan mới chạy 43% thì dừng (chốt phiên). Phần còn lại **chưa kiểm**, có thể còn test ghim kiểu này.

## Lệnh test
```
python -m pytest tests/test_opslog_06_12.py tests/test_opslog_ui_06_12.py tests/test_opslog_browser_06_12.py -q --timeout=120
```
Tầng nhanh theo CLAUDE.md, thêm `--timeout=120`.
Danh sách 67 tệp liên quan: lấy các tệp test có nhắc `admin_notify`, `ops_act`, `server` hoặc `api_admin`.
Đã sửa tệp dùng chung (server.py, api2.js, bot.py, admin_notify.py, index.html) nên phải chạy tầng 2.

## Còn lại
- Bước 4: timer tóm tắt journal VPS vào `ops_events`. Chưa làm.
- Đột biến cho phần giao diện. Chưa làm. Đột biến phía máy chủ đã làm: 12/12 bị bắt.
- Thử trên Telegram thật. Chưa làm.

## Câu chữ mới ngoài mẫu — chờ duyệt
- Sự kiện không có trạng thái (pilot/AI/outbox): không hiện nhãn.
- Bảng mức độ theo tín hiệu, xem `_SIGNAL_LEVEL` trong `account/ops_log.py`.
- Tiêu đề máy ghép cho p/f/o, ví dụ «GET /s/abcdef… · 500».
- «Không có sự kiện khớp bộ lọc» / «Bỏ bớt bộ lọc để xem thêm.»
- «Chỉ hiện 200 mục mới nhất; dùng Lọc để xem cũ hơn.»
- «Không chủ đề · bot môi giới»
- Các bước diễn biến:
  - «Hệ thống ghi nhận sự kiện»
  - «Bot ops nhắn cho Khanh (chủ đề …), gửi được»
  - «Khanh bấm «…»»
  - «, không làm được (…)»
  - «Tự đóng: tín hiệu không còn»
  - «Đã xử lý bằng nút «…»»
- «Không có»
- Nhãn khối kỹ thuật: Khoá, Đối tượng, Chi tiết, Nơi ghi, Mã tham chiếu, Lỗi gửi, Ngày, Số lần.
- «Không còn sự kiện này» / «Sự kiện này không còn trong nhật ký.»
- Dòng ở trang Quản trị:
  - «Lỗi và cảnh báo của hệ thống»
  - «Không có sự kiện đang mở»
  - «N sự kiện đang mở · mới nhất HH:MM»
  - Nhóm «Việc cần làm» chỉ có dòng này (mẫu có cả Chấm cặp kho).
- «Chọn môi giới ▾» và «Đang tải…»
