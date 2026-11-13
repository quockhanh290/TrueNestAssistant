# Kiểm kê chuyển TrueNest lên VPS Linux (11/11/2026, chỉ đọc)

Nhãn: [XM] đã xác minh (kèm nguồn) · [CXM] chưa xác minh.

## 1. Tiến trình
- start-all.ps1 (234 dòng) bật 3 tiến trình `pythonw`: webapp `TrueNestProd\webapp\server.py` (cwd TrueNestProd, git worktree detach ở `main`), `bot.py` và `renter_bot.py` (cwd repo chính; renter chỉ bật nếu có renter_token.txt). [XM]
- Cổng: webapp `WEBAPP_PORT` mặc định 8080, `WEBAPP_HOST` mặc định 127.0.0.1 (webapp/server.py:77-78). Bot không mở cổng nghe; cả hai bot dùng `run_polling()` (bot.py:2078, renter_bot.py:59), không webhook. [XM]
- Khoá chống chạy trùng: bot.py:1947-1964 bind socket 127.0.0.1:47831 (`BOT_LOCK_PORT`); renter_bot.py:22-28 cũng bind cổng, dùng `SO_EXCLUSIVEADDRUSE` (chỉ có trên Windows; có bọc kiểm hasattr hay không: [CXM]). Trên Linux nên dùng thêm systemd 1 đơn vị mỗi tiến trình.
- Tắt êm: start-all ghi tệp `.bot_stop`, bot đọc qua graceful_stop.py, chờ 30 s rồi mới Stop-Process. Cần tương đương: systemd `ExecStop` ghi `.bot_stop` + `TimeoutStopSec=40`. [XM]
- Trước khi bật: `python -m db.migrate` (sao lưu vào backups\ rồi migrate); start-all từ chối restart nếu repo có .py chưa commit. [XM]
- Tunnel: KHÔNG do start-all bật. Đang chạy `cloudflared.exe tunnel --no-autoupdate --url http://127.0.0.1:8080 --logfile logs\cloudflared-quick.log` = QUICK TUNNEL (URL ngẫu nhiên *.trycloudflare.com), cài ở `C:\Program Files (x86)\cloudflared`. URL nằm trong `webapp_url.txt` (start-all bắt buộc HTTPS, thiếu thì thoát). Có sẵn hướng dẫn named tunnel: docs/ops/named-tunnel-2026-10-21.md + scripts/ops/cloudflared-config.example.yml, nhưng chưa có tên miền và hướng dẫn ghi "chưa kiểm". [XM]
- Việc định kỳ nằm trong code (JobQueue, bot.py:153-172): outbox 30 s, renter dispatch 30 s, send_tick 1 s, reminder 300 s, giữ chỗ trùng 3600 s; run_daily 03:00/03:20/03:40 giờ VN (sao lưu DB, dọn log nhắc, dọn intake events) và purge share bookings; renter_tick 30 s ở feat_renter.py:1021. Không thấy Task Scheduler trong repo. Task Scheduler/Startup thật trên máy: [CXM].

## 2. Biến môi trường / bí mật (chỉ TÊN)
Đọc trong code chạy thật (grep os.environ/getenv, trừ tests/.coord/scripts): TELEGRAM_BOT_TOKEN (bắt buộc; webapp chấp nhận BOT_TOKEN dự phòng), RENTER_BOT_TOKEN (bot khách; code còn đọc renter_token.txt), ANTHROPIC_API_KEY, ANTHROPIC_WORKSPACE_ID, WEBAPP_URL (bắt buộc với mini app; mặc định localhost), WEBAPP_PORT, WEBAPP_HOST, WEBAPP_DEV, BOT_DB_PATH, PHOTO_DIR, TRUENEST_LOG_DIR, MARKET_CELLS_PATH, BOT_LOCK_PORT, R2_PHOTOS_ENABLED, R2_ACCOUNT_ID, R2_BUCKET, R2_PUBLIC_BASE, R2_TOKEN_FILE (mặc định ~/.config/truenest/cloudflare_token), GOOGLE_MAPS_KEY, GOOGLE_MAPS_SIGNING_SECRET, ADMIN_TELEGRAM_ID, UNLIMITED_TELEGRAM_IDS, BOT_USERNAME, BOARD_CHANNEL_ID, BROKER_GROUP_ID, BROADCAST_DAILY_LIMIT, BROADCAST_WEEKLY_LIMIT, BROADCAST_COOLDOWN_HOURS, FREE_LISTING_LIMIT, PLATFORM_FEE_RATE, TRUENEST_FEE_ENABLED, PAYMENT_MOMO, PAYMENT_BANK, TRANSLATION_ENABLED, LISTING_AI, INIT_DATA_MAX_AGE, INTAKE_EVENTS; REPLY_AI (start-all đặt =1; chỗ đọc không nằm trong kết quả grep, [CXM] cách đọc). Chỉ test/gate: E2E_FAMILY, E2E_RUN_DIR, GATE_MUTATION, GATE_MUTATION_FILE, PLAYWRIGHT_BROWSERS_PATH, LOCALAPPDATA. [XM]
- Nguồn nạp: KHÔNG có python-dotenv; toàn bộ do start-all.ps1 nạp vào môi trường tiến trình từ các tệp: token.txt, renter_token.txt, anthropic_key.txt, anthropic_workspace.txt, .env (chỉ 2 khoá GOOGLE_MAPS_KEY + GOOGLE_MAPS_SIGNING_SECRET), webapp_url.txt, unlimited_ids.txt, admin_id.txt, r2_account.txt. Start-all cũng cố định BOT_DB_PATH, R2_PHOTOS_ENABLED=1, REPLY_AI=1, TRUENEST_LOG_DIR. Linux cần EnvironmentFile của systemd (hoặc script thay start-all). Ngoài repo còn ~/.config/truenest/cloudflare_token (R2). [XM]
- Bắt buộc tối thiểu: TELEGRAM_BOT_TOKEN, WEBAPP_URL (HTTPS), BOT_DB_PATH; còn lại tuỳ tính năng (R2, Maps, AI, bot khách).
- Tệp bí mật bị gitignore (token.txt, .env, photos/…, .gitignore:5-17) nên PHẢI chép tay, không có trong git. [XM]

## 3. Dữ liệu
- broker_bot.db: 4.03 MB, WAL (journal_mode=wal; -shm 32 KB, -wal 0 KB lúc đo 19:11), 80 bảng; bảng lớn nhất tg_events 2716 dòng, outbox_notifications 621, tg_listings 323. Dữ liệu nhỏ. [XM, sqlite chỉ đọc]
- WAL bật bởi bot.main (db/core.py:466-478), synchronous NORMAL.
- Thư mục: photos/ 388 MB (5577 tệp gồm .thumb.jpg; gitignore), backups/ 373 MB, _db_backups 39 MB, logs/ 43 MB (xoay vòng 5 MB x 5), ui/ 180 MB (mẫu thiết kế, không cần chạy), data/ 6.6 MB (gồm data/market_cells.db 2.4 MB, các json/prompt .txt trong git), webapp/ 2 MB. Cạnh repo còn D:\TrueNest\backup, db_backups. [XM]
- Ảnh: start-all đặt R2_PHOTOS_ENABLED=1, R2 là kho công khai chính nhưng "luôn giữ bản local" (photos.py:~41). Bucket mặc định truenest-images, public base r2.dev. Thư mục local mặc định cạnh DB (`photos/`, photos.py:410-420), webapp cũng phục vụ ảnh/thumb local nên PHẢI mang photos/ theo. [XM]
- Sao lưu hiện có: job 03:00 VN gọi scripts/backup_db.py, giữ 14 bản trong `backups\` cạnh DB (feat_backup.py); tay: broker_bot.db.bak-*, _db_backups. Không có sao lưu ra ngoài máy (dự án ghi "để sau"). [XM]

## 4. Phụ thuộc Windows (code chạy thật)
- Không thấy msvcrt/win32/taskkill/đường dẫn D:\ cứng trong code chạy thật (grep ngoài tests/.coord/scripts). Chỉ: `os.name != "nt"` ở webapp/server.py:1104; `SO_EXCLUSIVEADDRUSE` ở renter_bot.py:26; chặn đường dẫn ổ khác ở webapp/server.py:1003. [XM]
- Thật sự Windows: start-all.ps1 (Get-CimInstance, Start-Process pythonw, Stop-Process), scripts/ops/*.ps1, cloudflared.exe. `pythonw` làm stdout None, db/logsetup.py đã xử lý; Linux không vướng.
- Có thư mục lồng `TrueNestAssistant/TrueNestAssistant/` (bản sao bot.py, feat_*.py) và hàng chục worktree ở D:\TrueNest\; không đưa lên VPS. [XM]
- Công cụ ngoài: Playwright chỉ ở scripts/e2e, ui/ và test, không ở runtime. ffmpeg/tesseract: không thấy trong code runtime (không grep subprocess toàn diện: [CXM]). Phông tự lưu trong webapp/static/v2/fonts (theo git). Pillow dùng cho ảnh, có đường lùi nếu thiếu.

## 5. Phụ thuộc Python
- requirements.txt chỉ có 1 dòng: `python-telegram-bot[ext]==21.6` (kéo APScheduler, httpx). KHÔNG khai Pillow dù code import PIL; cũng không khai tzdata. Không có pyproject. [XM]
- Python đang dùng 3.11.4 (Windows). Cần Python 3.11 + Pillow + tzdata (hệ thống) cho zoneinfo; SQLite hệ thống có WAL (mọi bản gần đây). Playwright chỉ cho test. [XM/CXM]

## 6. Mạng ra ngoài
- Telegram API (api.telegram.org, polling), Anthropic (api.anthropic.com), Cloudflare R2 + API (api.cloudflare.com, pub-….r2.dev), Google Maps Static (maps.googleapis.com, URL ký ở máy chủ). t.me/zalo.me/google.com chỉ là link. Không thấy OpenAI hay crawler Nhà Tốt/RID trong code runtime (nằm ở scripts/data: [CXM]). [XM: grep URL]
- Cổng vào duy nhất: webapp 8080 qua tunnel. URL công khai: `webapp_url.txt` -> `WEBAPP_URL` (config.py:79). Mini app BotFather và link `/s/<token>` đã gửi khách phụ thuộc URL này; quick tunnel đổi URL mỗi lần cloudflared chạy lại, nên link cũ chết. Chuyển VPS nên kèm tên miền cố định (named tunnel hoặc Caddy/nginx + Let's Encrypt) và cập nhật URL mini app ở BotFather. [XM/suy luận]
- Bot polling không cần IP công khai, chỉ cần ra HTTPS. Chặn/độ trễ từ IP VPS tới Telegram/Anthropic: [CXM].

## 7. Tải hiện tại
- Máy chủ dự án: 16 luồng, ~32 GB RAM. Tiến trình TrueNest lúc đo: bot.py 87 MB RSS, renter_bot.py 70 MB, webapp 69 MB, cloudflared 46 MB; tổng ~270 MB, CPU tích luỹ nhỏ (3-13 s mỗi tiến trình). Các python khác (pytest, global_index/ibkr, monitor) không thuộc TrueNest. [XM, Get-CimInstance]
- Đo tải .coord/concur100/report.md: 100 người đồng thời KHÔNG đạt (p95 T_ack 9.3-13.5 s > 5 s; T_done p95 19.7-24.6 s > 10 s); 10 và 50 người đạt T_ack. Nút thắt: hàm db đồng bộ chạy thẳng trên vòng asyncio một luồng, nên thêm vCPU không giúp, tốc độ lõi đơn và đĩa mới quyết định. Sau đó CONCFIX 10/11 bật WAL (commit 1.9 ms -> 0.014 ms theo db/core.py:469); đo lại sau WAL chưa có [CXM].
- Ước cỡ (ước tính, chưa thử trên VPS): 2 vCPU lõi nhanh, 2 GB RAM, đĩa >= 20 GB (photos 388 MB + backups 373 MB + log + dư địa) đủ cho tải hiện tại.

## 8. Rủi ro khi chuyển
1. Quick tunnel: URL đổi, link cũ/BotFather chết. Rủi ro lớn nhất, kèm điều kiện chặn là chưa có tên miền.
2. Phân biệt hoa thường tên tệp trên Linux: tên ảnh dạng hex thường nên ổn; chưa chạy thử toàn bộ [CXM]. Tên tệp ảnh trong DB có thể kèm dấu `\` kiểu Windows: [CXM].
3. Giờ: code dùng ZoneInfo("Asia/Ho_Chi_Minh") (db/vntime.py:16 và nhiều tệp renter_*) cho hạn nhắc/03:00; cần tzdata. Còn nhiều `datetime.now()` ở nơi khác, theo giờ hệ thống của máy: VPS nên đặt cùng múi giờ máy cũ (máy ở Calgary theo ghi chú dự án, nên múi giờ máy cũ không phải VN: [CXM] mỗi chỗ naive-datetime lấy giờ nào).
4. Mã hoá: logsetup dùng utf-8; Linux mặc định UTF-8 nên thường lợi hơn Windows (cp1252/cp1258). Mới thấy các open() chế độ "rb" không encoding; phần còn lại [CXM].
5. Chuyển DB: dừng bot/webapp (ghi `.bot_stop`), checkpoint WAL (`PRAGMA wal_checkpoint(TRUNCATE)` hoặc scripts/backup_db.py), chép broker_bot.db + photos/ + data/market_cells.db, chạy migrate. Không chạy song song hai nơi: cùng token Telegram polling sẽ xung đột 409 và khoá socket chỉ chặn trong một máy. Nhắc hẹn giờ nằm trong bảng DB nên tiếp tục sau khi chuyển, nhưng tin đến hạn trong lúc dừng sẽ trễ [suy ra từ cấu trúc job, chưa thử].
6. Cách triển khai "TrueNestProd = worktree main" phải thay bằng thư mục git riêng/quy trình pull + restart.
7. requirements thiếu Pillow/tzdata: bản sạch sẽ gãy ảnh hoặc giờ.
8. Bí mật: EnvironmentFile mode 600, không in token ra log.

## Phải làm khi chuyển
| Việc | Độ khó | Chặn? |
|---|---|---|
| Tên miền + named tunnel (hoặc reverse proxy HTTPS) cố định; cập nhật WEBAPP_URL và URL mini app ở BotFather | Vừa | CHẶN (chờ tên miền) |
| Đơn vị systemd cho bot, renter_bot, webapp (+ cloudflared); EnvironmentFile; tắt êm bằng .bot_stop | Vừa | Chặn |
| Thay start-all.ps1: nạp bí mật, `python -m db.migrate`, kiểm trùng, thứ tự bật | Vừa | Chặn |
| Hoàn thiện requirements (Pillow, tzdata) + venv Python 3.11 | Dễ | Chặn |
| Chép bí mật (token.txt, renter_token.txt, anthropic_key.txt, anthropic_workspace.txt, .env, r2_account.txt, admin_id.txt, unlimited_ids.txt, ~/.config/truenest/cloudflare_token) | Dễ | Chặn |
| Chuyển dữ liệu: DB (checkpoint WAL) + photos/ (388 MB) + data/market_cells.db khi bot dừng | Dễ | Chặn |
| Chọn múi giờ hệ thống VPS; rà các chỗ datetime.now() naive | Vừa | Không (nên làm) |
| Chạy bộ test trên Linux + thử bot thật; kiểm hoa-thường/đường dẫn | Vừa | Không (nên) |
| Sao lưu ngoài máy (cron rsync/rclone R2) | Dễ | Không |
| Quy trình triển khai thay worktree TrueNestProd | Vừa | Không |
| Đo lại tải 100 người sau WAL | Vừa | Không |
| Tắt bản Windows sau cắt chuyển (tránh 409 polling) | Dễ | Chặn lúc cắt |
