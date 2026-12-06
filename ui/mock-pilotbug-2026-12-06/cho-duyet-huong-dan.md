# PILOTBUG — câu hướng dẫn MỚI cho màn «Việc cần thử», CHỜ KHANH DUYỆT (chưa đưa vào cau-chu.md đã duyệt)

Nguồn: ghi chú điều phối 06/12 (đã đọc code). Bản đã duyệt (commit 8d2ec966) giữ nguyên tới khi Khanh duyệt bảng này.

| Việc | Câu đã duyệt (đang dùng) | Câu đề xuất mới | Lý do (điều phối đọc code) |
|---|---|---|---|
| T5 | Ghi lịch xem cho khách, hoặc để khách tự đặt từ link. | Ghi lịch xem cho khách. Muốn thử phía khách: mở link căn bằng trình duyệt điện thoại, không cần Telegram. | Link /s/ đặt lịch được bằng trình duyệt thường |
| T6 | Gửi nhu cầu của khách để môi giới khác có căn phù hợp báo lại. | Gửi nhu cầu của khách để môi giới khác có căn phù hợp báo lại. Cần một môi giới thử khác cùng làm. | Cần 2 môi giới thử ghép cặp |
| T9 | Trang gom các căn đang cho thuê của bạn, gửi một link cho khách. | Trang gom các căn đang cho thuê của bạn. Tự mở link bằng trình duyệt điện thoại và đặt thử một lịch. | T9 chỉ tích khi trang /m/ có lượt mở hoặc lịch đặt |
| T10 | Sau buổi xem, ghi khách thích căn nào, hoặc ghi giao dịch đã chốt. | Sau buổi xem, ghi khách thích căn nào, hoặc ghi giao dịch đã chốt. Ghi «đã xem» được từ 15 phút trước giờ hẹn. | Ghi «đã xem» sớm hơn giờ hẹn quá 15 phút bị chặn |
| T13 | Bot tự báo khi có căn mới phù hợp với khách bạn đã nhập. | Nhập khách đủ khu vực, giá, số phòng TRƯỚC, rồi đăng căn phù hợp: bot sẽ báo. Khách nhập sau không được báo căn đã có. | Khách nhập sau không được báo căn sẵn có |

Câu hỏi thêm Q13: ghép cặp cho T6/T13 — đề xuất Khanh ghép từng đôi môi giới thử trong nhóm (mỗi đôi khác khu vực); phương án khác: để môi giới tự tìm.
