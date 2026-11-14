# Bàn giao: dựng bản thử (staging) trên VPS — 14/11/2026

## Đã có
- VPS 103.82.26.218 (chung Radar), SSH: `ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218`.
- Hạ tầng nền + bộ deploy đã cài (nhật ký `.coord/vps/install-log-2026-11-13.md`). Chưa bật unit nào.
- `/etc/truenest/` có `env.example`, `r2.env.example`, `registry.toml`. CHƯA có `staging.env`. `/opt/truenest/app/current` rỗng.
- Bot thử (Khanh tạo 14/11): môi giới `@truenest_assistant_stagingbot`, khách `@truenest_sale_stagingbot`.
- Token nằm ở `D:\TrueNest\staging_tokens.txt` (2 dòng `BOT_TOKEN=`, `RENTER_BOT_TOKEN=`). KHÔNG đọc/in ra chat; chép thẳng bằng scp/ssh vào staging.env, quyền `root:truenest 640`.

## Việc kế tiếp
1. Dựng `/etc/truenest/staging.env` từ `env.example`: ghép token từ tệp trên (không qua chat), `BOT_DB_PATH`/`PHOTO_DIR` tuyệt đối dưới `/var/lib/truenest/staging`, `BOT_STOP_FILE`, cổng khóa khác prod. Khanh ĐÃ TRẢ LỜI 14/11: CÓ dùng ADMIN_TELEGRAM_ID và khoá Google Maps cho bản thử (khoá ở `D:\TrueNest\google_maps_key.txt`, chép thẳng, không in ra chat; ADMIN_TELEGRAM_ID lấy từ cấu hình Windows hiện chạy).
2. Chưa có tên miền → mini app dùng tunnel tạm (cloudflared quick trên VPS) đặt vào `WEBAPP_URL`; ghi rõ là tạm.
3. Deploy bố cục PHẲNG từ nhánh `claude/youthful-villani-88a3ef` (chưa gộp main; hỏi Khanh trước khi gộp) bằng `deploy.sh`, bật `truenest-web@staging`, `truenest-bot@staging`, `truenest-renter@staging`.
4. Kiểm: health, log khởi động, RAM; Khanh thử trên Telegram máy thật.
5. KHÔNG làm sắp xếp thư mục lúc này: Khanh quyết 14/11 chọn package (`reorg-pkg-fix` c775ad50) và chỉ gộp sau khi VPS chạy ổn. Việc trước khi gộp: `.coord/vps/reorg-test-followups-2026-11-14.md`.

## Việc khác còn mở
- Khanh cung cấp: tên miền + email ACME, bucket R2 + khoá, giờ cắt chuyển, chính sách link `/s/` cũ, bridge Zalo/WhatsApp + AI calling.
- Hỏi phiên Radar: watchdog hỏng từ 13/11 07:57, logrotate, Tailscale logged out, RAM tăng.
- 9 tệp test cần dữ liệu Windows: chạy trên Windows.
- Windows: bot + mini app đang chạy với tunnel quick `https://geology-water-pdf-brave.trycloudflare.com` (cloudflared PID 29932, không tự sống lại khi khởi động lại máy).
