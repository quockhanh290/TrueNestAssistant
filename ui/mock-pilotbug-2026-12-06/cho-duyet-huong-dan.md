# PILOTBUG — câu hướng dẫn MỚI cho màn «Việc cần thử»

Khanh 06/12: DUYỆT T5, T6, T9, T10 (đã chép vào cau-chu.md). T13 bảng dưới KHÔNG dùng — thay bằng mục 2. Q13: không ghép cặp.

Nguồn: ghi chú điều phối 06/12 (đã đọc code). Bản đã duyệt (commit 8d2ec966) giữ nguyên tới khi Khanh duyệt bảng này.

| Việc | Câu đã duyệt (đang dùng) | Câu đề xuất mới | Lý do (điều phối đọc code) |
|---|---|---|---|
| T5 | Ghi lịch xem cho khách, hoặc để khách tự đặt từ link. | Ghi lịch xem cho khách. Muốn thử phía khách: mở link căn bằng trình duyệt điện thoại, không cần Telegram. | Link /s/ đặt lịch được bằng trình duyệt thường |
| T6 | Gửi nhu cầu của khách để môi giới khác có căn phù hợp báo lại. | Gửi nhu cầu của khách để môi giới khác có căn phù hợp báo lại. Cần một môi giới thử khác cùng làm. | Cần 2 môi giới thử ghép cặp |
| T9 | Trang gom các căn đang cho thuê của bạn, gửi một link cho khách. | Trang gom các căn đang cho thuê của bạn. Tự mở link bằng trình duyệt điện thoại và đặt thử một lịch. | T9 chỉ tích khi trang /m/ có lượt mở hoặc lịch đặt |
| T10 | Sau buổi xem, ghi khách thích căn nào, hoặc ghi giao dịch đã chốt. | Sau buổi xem, ghi khách thích căn nào, hoặc ghi giao dịch đã chốt. Ghi «đã xem» được từ 15 phút trước giờ hẹn. | Ghi «đã xem» sớm hơn giờ hẹn quá 15 phút bị chặn |
| T13 | Bot tự báo khi có căn mới phù hợp với khách bạn đã nhập. | Nhập khách đủ khu vực, giá, số phòng TRƯỚC, rồi đăng căn phù hợp: bot sẽ báo. Khách nhập sau không được báo căn đã có. | Khách nhập sau không được báo căn sẵn có |

Câu hỏi thêm Q13: ghép cặp cho T6/T13 — đề xuất Khanh ghép từng đôi môi giới thử trong nhóm (mỗi đôi khác khu vực); phương án khác: để môi giới tự tìm.

## 2. T13 — báo căn SẴN CÓ khi nhập khách (Khanh chọn thêm tính năng 06/12) — CÂU CHỜ DUYỆT NGUYÊN VĂN

Luật đề xuất: môi giới tạo khách, hoặc sửa nhu cầu khách, mà khách có đủ khu vực + giá + số phòng ngủ → bot nhắn ngay nếu danh mục
cho thuê của chính họ có ≥ 1 căn phù hợp (hàm khớp `db/matching.py`, cùng danh sách màn `/clients/:id/matches`). Không có căn nào →
không nhắn thêm (câu lưu khách sẵn có vẫn trả lời như cũ). Mỗi cặp khách–căn chỉ báo một lần (dùng chung nhật ký với tin «căn mới
phù hợp với khách», nên đăng căn sau không báo lại cặp đã báo). Tôn trọng cờ «Khách khớp căn đang có» (`notify_match`). Tin này tính
cho T13 khi gửi được. Chỉ Telegram.

| # | Khi | Câu |
|---|---|---|
| M1 | Có căn phù hợp | 👥 Khách {tên khách} — {tóm tắt nhu cầu}. Danh mục cho thuê của {xưng hô} có {n} căn phù hợp:<br>1. {tên căn} — {giá}<br>… (tối đa 4 dòng)<br>và {n − 4} căn nữa (khi > 4) — nút «📱 Xem {n} căn phù hợp» (mở `/clients/{id}/matches`) · «Tắt loại này» |
| T13 mới | Câu hướng dẫn ở màn Việc cần thử | Nhập khách đủ khu vực, giá, số phòng ngủ: bot báo ngay các căn phù hợp {xưng hô} đang có, và báo tiếp khi có căn mới. |

(«{tóm tắt nhu cầu}» dùng đúng hàm tóm tắt của tin «căn mới phù hợp với khách» hiện có, ví dụ «Sơn Trà, 2PN, tối đa 15.000.000đ».)
