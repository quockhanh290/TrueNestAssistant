# Việc bảo mật còn mở sau SECFIX15 (15/11)

Main 4d52ee3b đã có SECFIX15 (H1, H2 phần code, M1, H3, M2, M3, M6, AI3, M8, M10). Chi tiết từng mục ở REPORT.md.
Kiểm lại trên 4d52ee3b: phép thử riêng của phiên soát 3/3 đạt; test chấp nhận secfix15 78/78 đạt (test do chính lượt sửa viết, không phải kiểm độc lập).

## Không làm vòng này (điều phối quyết 15/11: đang ĐỐT PHÍ token)

| Mục | Mức | Lỗ (nói gọn) | Đề xuất |
|---|---|---|---|
| M9 | Trung bình | Bot, webapp và tệp bí mật cùng chạy bằng một người dùng hệ thống `truenest`; lỗi đọc tệp ở một dịch vụ đọc được khoá của mọi dịch vụ | Mỗi dịch vụ một người dùng hoặc `LoadCredential=` của systemd; tệp env chỉ root đọc |
| M4 | Trung bình | Môi giới bị tắt tiếng vẫn gọi được các đường AI trong mini app (`_MUTED_BLOCKED` chỉ có 3 đường) | Chặn theo nhóm "đường có gọi AI" thay vì liệt kê tay; test: tài khoản bị tắt tiếng gọi mọi đường AI → 403 |
| M5 | Trung bình | Tin lạc đề gửi kèm/ngay sau ảnh không bị tính lạc đề | Xét lạc đề cả chữ đi kèm ảnh; test ca minh hoạ ảnh + chữ rác |
| M7 | Trung bình | Nhiều tài khoản Telegram cùng đốt AI; dịch `/s/?lang=` tính vào hạn mức chủ căn | Khanh đã quyết để nguyên phần người lạ (REPORT mục 7); còn lại: trần riêng cho dịch `/s/` theo IP |
| M11 | Trung bình | Bot khách và API khách không giới hạn tần suất | Giới hạn tin/phút theo người ở bot khách và theo người + IP ở `/api/renter/*` |

## Trước bản thật (đã nằm trong danh sách của điều phối)
- H2: chép Caddyfile, so dải IP Cloudflare với danh sách chính thức, `caddy validate` (bản thử đi tunnel nên chưa có hiệu lực).
- Gỡ tay các lệnh cấm vĩnh viễn cũ trong DB (chưa có lệnh admin).
- Khanh đặt trần chi tiêu workspace Anthropic lúc launch.
