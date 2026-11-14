# Nhật ký dựng bản thử (staging) trên VPS — 14/11/2026 (giờ VN)

## Đã làm
- `/etc/truenest/staging.env` (root:truenest 640) ghép từ `env.example`, ENVNAME=staging. Token 2 bot thử, khoá Anthropic + workspace, khoá + secret Google Maps, ADMIN_TELEGRAM_ID, UNLIMITED_TELEGRAM_IDS chép thẳng từ tệp trên Windows bằng scp, so SHA256 hai bên (8/8 khớp), không in ra. `WEBAPP_DEV=0`, `R2_PHOTOS_ENABLED=0`, `REPLY_AI=1`. Cổng: web 18081, khoá bot 47841, khoá renter 47842. DB `/var/lib/truenest/staging/broker_bot.db`, log `/var/lib/truenest/staging/logs/`.
- `/opt/truenest/bin/cloudflared` 2026.11.0 (SHA256 khớp release, root:truenest 755).
- Tunnel TẠM: unit `truenest-tunnel-staging` (systemd-run, user truenest, `Restart=no`), URL `https://wet-gone-opportunities-vocational.trycloudflare.com` → 127.0.0.1:18081, đặt vào `WEBAPP_URL`.
- Mã nguồn: `/opt/truenest/app` lấy từ bundle nhánh `claude/youthful-villani-88a3ef` (bố cục PHẲNG, chưa gộp main, chưa có bản package).
- `deploy.sh 9ea96745d48f staging` lúc 23:09: migrate DB mới (286 trigger), symlink `current/staging`, health OK. Enable 3 unit `truenest-{web,bot,renter}@staging`.

## Kiểm sau 20 giây
- 4 unit active (web, bot, renter, tunnel). `/api/health` 200 cả local lẫn qua tunnel.
- bot.log, renter_bot.log: "Application started", 0 dòng error/traceback. webapp.log 0 lỗi.
- RAM: web 38 MB, bot 54 MB, renter 44 MB. Máy còn ~3,1 GB available.

## 23:32 — deploy lại bằng main mới nhất
- Khanh thử lần 1: bot môi giới ổn, bot khách chậm/giật/UI xấu. Đo: máy chủ 2–17 ms/yêu cầu; tunnel quick qua Cloudflare HKG thêm 0,17–0,97 s/yêu cầu; mỗi màn tải lại trang + 2–3 lời gọi API nối tiếp; lần đầu ~40 tệp, 900 KB không nén, không header cache; phông về trễ 1,5–3,5 s (đổi phông giữa chừng → giật). Bot khách không ghi log xử lý tin nên chưa đo được độ trễ trả lời; VPS → api.telegram.org ~0,65–0,7 s/lần gọi.
- Phát hiện bản thử lần 1 THIẾU 28 commit của main (SEC8, B3, TTL5, K22FIX, TRANSCHECK...). Khanh quyết (popup): gom main → gộp package → mới sửa; dọn rác theo cách soát rồi duyệt.
- Gộp main vào nhánh VPS (349d0849, không xung đột), main fast-forward lên 349d0849. Phần code khác main cũ chỉ `graceful_stop.py` (BOT_STOP_FILE, không đổi hành vi Windows khi không đặt biến) + requirements (Pillow, tzdata); test_graceful_stop_path 4/4. Bot Windows không cần khởi động lại.
- Deploy 349d0849 lên staging: migrate 296 trigger (sao lưu trước migrate trong backups/), health OK, 0 lỗi log.

## 15/11 00:50 — gộp SEC9B, deploy lại
- Khanh quyết (popup): gộp sec9b + cập nhật mốc; geoseg gộp nhưng đối chiếu 383 thay đổi mốc trước (Sonnet đang làm).
- sec9b gộp main, mốc readfix3 bỏ 5 tin "Duplex … cho thuê" (691, 977, 1746, 3413, 7256 — đều là tin cho thuê thật, 4–5,5tr/tháng); readfix3 82/82. main ff → 4f31cdef, push.
- Deploy 4f31cdef lên staging: 4 unit active, health 200, 0 lỗi log.

## 15/11 — gộp GEOSEG, deploy 228dfdc6
- Sonnet đối chiếu 369 thay đổi mốc (seed 20261112): phần lớn đúng theo OSM + số đếm Nhà Tốt; 2 lỗi thật (toà nhà rõ bị cầu/đường nhiều quận ghi đè; khoá hẻm một quận không được tra).
- Khanh quyết: sửa 2 lỗi trước; ngưỡng tự gán = ≥90% tin, hoặc 85–90% khi quận đó cũng nhiều điểm OSM nhất (chỉ Trần Hưng Đạo đổi → Sơn Trà); chấp nhận ~99 ca OSM mỏng và hẻm K18 Lý Thường Kiệt, B1 Hồng Phước; cập nhật mốc 13 ca test cũ.
- Commit 00856bcb, b9deba7c, 228dfdc6. Bảng thay đổi cuối 383 ca (.coord/geoseg/golden-diff-final-2026-11-15.md); số học 383 + 26 − 6 = 403, rồi −20 (Trần Hưng Đạo về như main) = 383. 11 tệp test liên quan xanh.
- main ff → 228dfdc6, push; deploy staging: health 200, 0 lỗi log.
- Dọn: xoá worktree SEC9B, GEOSEG2, agent-a3f518 và 4 nhánh tạm (_secm7 đã có bản sao trong backups/git-cleanup-2026-11-14).
- Còn mở (chưa quyết): phía khách không lấy quận từ tên đường trơn (có sẵn từ trước, vd Ông Ích Khiêm: bot ra Hải Châu, khách None); "gần cầu Trần Thị Lý" không kèm toà nhà: bot Ngũ Hành Sơn, khách None.

## Lưu ý
- Tunnel quick không tự sống lại; URL đổi mỗi lần chạy lại → phải sửa `WEBAPP_URL` rồi restart bot. Thay bằng Caddy + tên miền khi Khanh có tên miền.
- Chưa thử trên Telegram máy thật.
- Bot Windows vẫn chạy song song (token khác, không đụng nhau).
