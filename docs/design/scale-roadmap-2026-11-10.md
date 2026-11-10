# Lộ trình mở rộng bot môi giới — 10/11/2026

Chủ dự án đồng ý 10/11/2026. Mỗi bước chỉ làm khi số đo thật tới mốc của bước đó; mỗi bước có cổng đo.

## Số đo nền (10/11, công cụ scripts/dev/concur_load.py, DB riêng, mạng Telegram giả 150 ms)
- "N người" = N môi giới cùng thao tác dồn trong 60–90 giây (album 3 ảnh, trả lời giá, mở danh sách, gửi khách). Không phải số tài khoản đăng ký.
- Bản trước CONCFIX, máy rảnh: 100 người p95 báo nhận 4,75 s, p95 làm xong 13,7 s (cổng 5 s / 10 s). 10 người đạt; 50 người sát ngưỡng.
- Lượt đo đầu (CONC100) thấy vòng lặp đứng 30–39 s, lượt sau 0,85 s — chưa giải thích được.
- 100 người gọi Telegram 1.596 lần/60 s, có giây chạm 29–30 lần; 23% là tim và "đang gõ".

## Ba trần, theo thứ tự sẽ chạm
1. Một tiến trình Python + SQLite một nơi ghi (CONCFIX: WAL + synchronous=NORMAL).
2. Telegram ~30 tin/giây mỗi bot (theo tài liệu Telegram, chưa đo trên bot mình). Không nới được bằng thêm máy.
3. Một máy Windows ở nhà (điện, mạng, CPU dùng chung).

## Các bước
| Bước | Khi nào | Làm gì | Cổng |
|---|---|---|---|
| 1 | Ngay (bản thử ≤ 5 MG) | CONCFIX: WAL; nếu còn trượt thì tim/"đang gõ" chỉ gửi khi bộ giới hạn còn ≥ 10/30 chỗ | concur_load 100 người × 2 lúc máy rảnh: p95 ≤ 5 s / ≤ 10 s, 0 mất tin, 0 locked, đúng thứ tự |
| 2 | Vài chục MG dùng thật | Máy chủ thuê + webhook; sao lưu ngoài máy (K3); ghi chỉ số cao điểm từ nhật ký (tin/phút đông nhất, lần gọi Telegram/thao tác) | Cao điểm thật đo được; concur_load lặp lại trên máy chủ mới |
| 3 | Cao điểm thật ≥ 50% trần đã đo | Postgres thay SQLite; nhiều tiến trình bot chia theo người (giữ thứ tự mỗi người); tải ảnh và AI qua hàng đợi riêng | concur_load ở 2× cao điểm thật đạt cổng bước 1 |
| 4 | Lần gọi Telegram chạm ~70% của 30/giây lúc cao điểm | Giảm lần gọi mỗi thao tác (sửa tin thay gửi mới, bỏ tin trung gian); chuyển luồng nặng sang mini app (không tính vào giới hạn Telegram) | Lần gọi Telegram/thao tác giảm, đo bằng concur_load |

## Chưa ai kiểm
- Tỉ lệ người thao tác cùng lúc trên số MG đăng ký (đo từ nhật ký khi bản thử chạy).
- Trần thật sau khi lên máy chủ thuê.
