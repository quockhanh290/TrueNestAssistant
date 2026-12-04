
## 3. Cần Khanh quyết (chưa sửa trên trang)

| ID | Câu hỏi | Đề xuất của phiên này |
|---|---|---|
| D01 | Tiêu đề landing Daisy | «Bạn lo chốt khách. Daisy lo việc còn lại.» Câu cũ «lo phần còn lại» hứa quá, vì gửi khách, chọn giờ và ghi deal vẫn cần môi giới chạm |
| E01 | Tiêu đề landing Ember | «Một lần chia sẻ. Nhiều lựa chọn phù hợp.» (theo hướng đề bài) |
| D27 | Nhãn «Sắp ra mắt» của Ember | Code không có mốc mở Ember. Nếu chưa có kế hoạch thì đổi thành «Chưa mở cho người thuê» |
| F26 | Dòng «Bản nháp · 03/12/2026» trên Câu hỏi thường gặp và Điều khoản | Đổi thành «Cập nhật lần cuối: …» khi Khanh coi đây là bản chính thức |
| T18 | «Nhật ký trả lời: 180 ngày» | **Trang đang hứa một thời hạn hệ thống không thi hành**: hàm xoá có định nghĩa nhưng không nơi nào gọi (`db/reply_log.py:102`). Hai cách: sửa code để việc xoá thật sự chạy, hoặc bỏ dòng này khỏi trang |
| T20 | Mục 5 ghi «có thể khoá», mục 9 ghi «khoá ngay» khi gian lận phí hoặc đăng căn giả | Thống nhất một câu. Code chỉ khoá vĩnh viễn khi admin bấm (`db/spam.py:58`) |
| X05 | Khách đã có trong danh sách của môi giới, sau đó đến lại qua Ember và được ghép cho chính môi giới đó: code tính là khách TrueNest, có phí (`renter/renter_schedule.py:1029-1040`) | Giữ luật code và ghi rõ trên Câu hỏi thường gặp, hoặc đổi code (khi đó cần phiên bản điều khoản phí mới). Bản sửa F14 hiện đã tránh hứa sai |
| X09 | Mọi con số trên trang lấy từ giá trị mặc định trong `db/settings.py` | Đối chiếu với cài đặt thật trên prod trước khi công bố. Phiên này không đọc DB (ràng buộc) |

## 4. Cần xem pháp lý — phiên bản điều khoản phí sau (không sửa bản 2026-12-01)

Bản 2026-12-01 đã được môi giới đồng ý (`db/broker_terms.py:20`; bảng `broker_terms_acceptance` có trigger chặn sửa/xoá). Muốn đổi bất kỳ câu nào thì phải ra phiên bản mới và môi giới đồng ý lại.

- **L01 — điều 1, «Ngày giới thiệu»:** văn bản nói «ngày đầu tiên hệ thống đưa khách tới». Code đếm 90 ngày từ lúc chia sẻ liên hệ (`contact_released_at`, `db/deal_source.py:24,51`). Hai mốc lệch nhau vài ngày, nên ý nghĩa của cửa sổ 90 ngày khác nhau.
- **L02 — điều 2:** câu «Gói Premium hiện tại không bao gồm việc giới thiệu khách» dễ hiểu nhầm là Premium không được nhận khách.
- **L03 — điều 4:** «ảnh bill», «app» đổi thành «chứng từ thanh toán», «ứng dụng».
- **L04 — điều 6:** «Khách đang dở luồng» đổi thành «Khách đang được hỗ trợ».
- **L05 — điều 5 (rủi ro lớn nhất):** văn bản đã ký chỉ nêu một hạn chế khi quá hạn. Code áp năm hạn chế, tức là có bốn hạn chế môi giới chưa đồng ý bằng văn bản.

## 5. Lỗi chữ trong sản phẩm (ghi lại, không sửa — ngoài phạm vi)

- Màn chi tiết căn trong app có dòng «Khách hợp với căn này». Nếu áp thuật ngữ «khách phù hợp» thì phải sửa ở app (`webapp/static/v3/`), và ảnh trên landing sẽ đổi theo.
- `db/reply_log.py`: `purge_old` không được gọi ở đâu, nên nhật ký trả lời không bao giờ bị xoá (liên quan T18).
- `db/kho_metrics.py`: số liệu kho chỉ bị xoá sau 90 ngày khi trong ngày có sự kiện mới, không có việc chạy theo lịch.
- `webapp/api.py:417-418`: chú thích cũ không còn khớp với code đang chạy.
- Thời điểm gửi tin nhắc «30 phút trước buổi xem» phía người thuê: có câu chữ (`renter/renter_text.py`) nhưng chưa tìm thấy chỗ hẹn giờ. Trang Ember vẫn giữ câu này. **Chưa ai kiểm.**

## 6. Kiểm đã chạy

| Kiểm | Kết quả |
|---|---|
| `apply_copy.py` chạy lần 2 | 0 thay, 194 bỏ qua (không làm hỏng khi chạy lại) |
| `build_legal.py`, `build_web.py` (gồm `build_all` → `build_kh` → `build_v8`) | dựng xong; các assert sẵn có đều qua, gồm: 7 điều phí khớp nguyên văn `db/broker_terms.py`, không còn `googleapis` / `signature=` / `key=` trong `web/`, mọi tệp ảnh được tham chiếu đều có |
| Quét `AIza\|signature=\|googleapis` (phân biệt hoa thường) | `web/*.html`, Câu hỏi thường gặp, Điều khoản, trang duyệt: 0. `TrueNest-landing-v8.html`: 1 chuỗi `AIza` nằm giữa dữ liệu base64 của một ảnh JPEG (cách đầu data URI 66.513 ký tự, mẫu khoá Google đầy đủ = 0). Bản HEAD trước khi sửa cũng có chuỗi này |
| Câu cũ sai còn trên `web/` | 0 cho 13 cụm cần bỏ: «căn bạn tự chốt», «gửi thẳng cho môi giới», «tối đa 5 môi giới», «tạm ngừng đăng tin», «những việc nhỏ», «vài điều nhỏ», «sẽ có nút bắt đầu», «Premium còn hạn», «Ember sẽ mở cho người thuê sau», «xét ảnh bill», «goes straight to that agent», «up to 5 agents», «khách hợp». Còn 3 lần «Khách hợp với căn này», đều nằm trong màn app dựng lại (mục 5) |
| Trang Điều khoản ở khổ 390px, trong khung trình duyệt của app | mục lục, «Giới hạn sử dụng», «Xử lý vi phạm» hiển thị đúng; không cuộn ngang (scrollWidth 390) |
| Trang duyệt | tab và số đếm đúng; Duyệt / Chỉnh sửa cập nhật tiến độ; ô sửa hiện ra; lọc P0 ở tab Điều khoản ra 6 mục (T06, T09, T12, T14, T16, T17); không lỗi console |
| `tests/test_landing_page.py` | 9 passed (`--timeout=120`). **Lưu ý:** tệp này kiểm trang landing cũ trong `webapp/`, không kiểm bản v8 |

**Chưa kiểm:**
- chế độ tối;
- khổ 1280px;
- landing Daisy/Ember sau khi sửa ở khổ 390px (chữ dài hơn có thể làm vỡ dòng ở thẻ bước);
- nút chuyển ngôn ngữ, các mục mở/đóng trên Câu hỏi thường gặp;
- mở trên Telegram thật.

Cần chụp lại bằng `shoot_legal.py` / `real_*.py` trước khi gộp.

## 7. Tệp đã đổi (thư mục `ui/mock-landing-2026-11-29/v8/`)

- **Nguồn:** `build_v8.py`, `build_kh.py`, `build_legal.py`.
- **Đầu ra dựng lại:**
  - `TrueNest-landing-v8.html`, `TrueNest-gioi-thieu-v8.html`, `TrueNest-nguoi-thue-v8.html`;
  - `TrueNest-dieu-khoan.html`, `TrueNest-hoi-dap.html`;
  - `web/index.html`, `web/TrueNest-dieu-khoan.html`, `web/TrueNest-hoi-dap.html`.
- **Mới:**
  - `copy_items.py` (danh mục);
  - `apply_copy.py`, `build_review.py`, `build_report.py` (công cụ);
  - `report_head.md`, `report_tail.md` (phần viết tay của báo cáo);
  - `TrueNest-copy-review.html` (trang duyệt);
  - báo cáo này.

**Sau khi Khanh duyệt:**
1. Xuất JSON từ trang duyệt.
2. Phiên sau cập nhật `copy_items.py` theo các mục Chỉnh sửa / Giữ nguyên / phương án đã chọn.
3. Chạy lại `apply_copy.py` → `build_legal.py` → `build_web.py` → `build_review.py` → `build_report.py`.
4. Chụp kiểm, rồi gộp.
