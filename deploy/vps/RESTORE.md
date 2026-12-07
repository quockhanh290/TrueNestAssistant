# Khôi phục TrueNest khi VPS hỏng

Tài liệu này dành cho chủ dự án. Không chạy trực tiếp trên VPS đang phục vụ nếu chưa xác nhận đó là máy thay thế trống. Mọi thời gian bên dưới là **ước lượng, cập nhật sau diễn tập**.

## Chuẩn bị (ước lượng 10 phút, cập nhật sau diễn tập)

1. Tạo VPS Ubuntu mới và đăng nhập `root`.
2. Chép bản `backup.key` và `r2.env` đã cất ngoài VPS vào `/root/rebuild/`; đặt quyền `600`.
3. Chép `rebuild_host.sh` vào máy mới. Không ghi giá trị khóa/token vào terminal, lịch sử lệnh hoặc log.

## Dựng lại tự động (ước lượng 25–45 phút, cập nhật sau diễn tập)

1. Xem kế hoạch, lệnh này không thay đổi máy: `bash rebuild_host.sh --env staging --dry-run`.
2. Dựng staging trước: `bash rebuild_host.sh --env staging`.
3. Script tạo user/thư mục, cài gói và Python 3.12, clone mã, khôi phục bí mật, chạy `install.sh`, khôi phục DB/ảnh rồi chạy `deploy.sh` tại hash `main`.
4. Nếu có dòng `[LOI]`, dừng ở lỗi đầu tiên; sửa nguyên nhân rồi bắt đầu lại trên máy trống.

## Kiểm tra và chuyển prod (ước lượng 20–40 phút, cập nhật sau diễn tập)

1. Kiểm tra DB, ảnh, web và bot trên staging.
2. Gắn token đường hầm cloudflared bằng cách nhập ẩn; không đưa token vào lệnh hoặc log.
3. Quét lại QR Zalo và kiểm tra Menu bot.
4. Khi staging đạt, dựng/triển khai `prod` theo cùng quy trình và chỉ chuyển DNS/đường hầm sau kiểm tra.

## Khôi phục riêng (ước lượng 5–30 phút, cập nhật sau diễn tập)

- DB mới nhất: `restore_r2.sh <env> --latest --into THU_MUC_RONG`.
- Ảnh: `restore_r2.sh <env> --photos --into THU_MUC_RONG`.
- Bí mật: `restore_r2.sh host --secrets --into THU_MUC_RONG`; thư mục nhận có quyền `700`. Lệnh không tự chép vào `/etc/truenest`.
- Luôn kiểm tra nội dung ở thư mục tạm trước khi chép vào vị trí chạy thật.

## Diễn tập

- Ngày: 
- Thời gian thực tế (phút): 
- Ghi chú: 
