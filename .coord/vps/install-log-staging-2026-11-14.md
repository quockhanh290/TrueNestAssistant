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

## Lưu ý
- Tunnel quick không tự sống lại; URL đổi mỗi lần chạy lại → phải sửa `WEBAPP_URL` rồi restart bot. Thay bằng Caddy + tên miền khi Khanh có tên miền.
- Chưa thử trên Telegram máy thật.
- Bot Windows vẫn chạy song song (token khác, không đụng nhau).
