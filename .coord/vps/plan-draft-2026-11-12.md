# Bản nháp kế hoạch chuyển TrueNest lên VPS Linux (12/11/2026)

Nhãn: [ĐÃ XM] đã xác minh · [CHƯA NGUỒN] chưa có nguồn · [CẦN ĐO] cần đo trên máy thật.
Nền: .coord/vps/inventory-2026-11-11.md. Bản nháp chỉ đọc code, chưa sửa gì.

## 0. Hai điều sửa lại bản kiểm kê (đã đọc code)
- renter_bot.py:25-26 đã bọc hasattr(socket, "SO_EXCLUSIVEADDRUSE"), giống bot.py:1960-1961. Trên Linux không gãy; chỉ mất kiểu "khoá riêng" của Windows. Khoá vẫn hoạt động nhờ bind cổng 47831/47832. [ĐÃ XM]
- webapp/server.py:1113 `allow_reuse_address = os.name != "nt"` đã đúng cho Linux, không phải việc phải sửa. [ĐÃ XM]
- Kết luận: code chạy thật hầu như không còn phụ thuộc Windows. Phần Windows còn lại là start-all.ps1, scripts/ops/*.ps1, cloudflared.exe.

## 1. Cần quyết (Khanh bấm popup)

### 1.1 Nhà cung cấp VPS và vị trí (2 vCPU / 2 GB / đĩa từ 20 GB)
| Phương án | Giá/tháng | Nguồn | Ghi chú |
|---|---|---|---|
| A. Singapore, Vultr Cloud Compute 2 vCPU/2 GB/65 GB | khoảng 15 USD (0,021 USD/giờ) | sparecores.com/server/vultr/vc2-2c-2gb ; us.fitgap.com/products/013235/vultr (trang tổng hợp, chưa xem trang Vultr) | Đắt nhất, có sẵn Singapore. [CHƯA NGUỒN chính thức] |
| B. Hetzner Cloud (Singapore hoặc châu Âu) | khoảng 4,35 đến 4,59 EUR (gói CX22; các blog lệch nhau) | agentdeals.dev/hetzner-pricing-2026 ; bitdoze.com/hetzner-cloud-cost-optimized-plans | Blog tháng 6/2026 nói giá dòng CX tăng và có lúc hết hàng; chưa có giá Singapore riêng. [CHƯA NGUỒN chính thức] |
| C. Việt Nam, Viettel IDC (T1.Base 02: 2 vCPU, 2 GB, 20 GB) | 299.000 đ | whtop.com/plans/viettelidc.com.vn/147274 (trang tổng hợp, có thể cũ) | Gần Khanh và broker. Chưa rõ IP có bị chặn / trễ tới Telegram và Anthropic. BizFly, Azdigi: chưa có giá đúng 2 vCPU/2 GB. [CHƯA NGUỒN chính thức] |

- Độ trễ tới Telegram từ Việt Nam / Singapore / châu Âu: [CHƯA NGUỒN]. Bot dùng polling (bot.py:2078, renter_bot.py:59) nên chịu được trễ vài trăm ms. Cách đo: thuê gói tính giờ 1 đến 2 ngày, chạy curl tới api.telegram.org, api.anthropic.com, R2 mỗi nơi 20 lần, lấy p95. [CẦN ĐO]
- Tải thật nhỏ (RSS khoảng 270 MB, DB 4 MB). Bộ đo 100 người đồng thời trước đây không đạt, nút thắt là lõi đơn, nên chọn gói lõi nhanh chứ không cần thêm vCPU. [ĐÃ XM, inventory mục 7]
- Đề xuất: thuê thử Singapore theo giờ, đo, rồi chốt B (rẻ nhất, kiểm tồn kho) hoặc A. Chọn C chỉ khi đo xong thấy ra Telegram/Anthropic ổn.

### 1.2 Tên miền
| Phương án | Giá | Nguồn |
|---|---|---|
| A. .com tại Cloudflare Registrar (giá gốc) | khoảng 10,46 USD/năm; một nguồn nói tăng lên khoảng 11,17 USD từ 1/11/2026 | bluehost.com/blog/?p=279253 ; costgoat.com/compare/domains/com (blog/tổng hợp, [CHƯA NGUỒN chính thức]) |
| B. Namecheap | năm đầu 6,79 đến 11,48 USD, gia hạn khoảng 18,5 USD/năm | cùng các bài trên |
| C. Không mua, giữ quick tunnel | 0 đồng | URL đổi mỗi lần chạy lại: không chấp nhận được trên VPS [ĐÃ XM, inventory mục 1, 6] |
- Đề xuất A (rẻ về lâu dài, DNS cùng chỗ với R2). Chưa có tên miền thì chưa cắt chuyển được. docs/ops/named-tunnel-2026-10-21.md ghi "chưa kiểm".

### 1.3 Bot thử riêng (staging)
- Có: một token thử + DB thử + cổng khác cùng VPS (thêm khoảng 250 MB RAM, 2 GB vẫn đủ [CẦN ĐO]). Chi phí tiền 0, tốn công cấu hình. Phải khác token để khỏi lỗi 409.
- Không: test ở máy, deploy thẳng, dựa vào sao lưu + tự quay lại. Rẻ nhất, rủi ro cao hơn cho môi giới thật.
- Đề xuất: có, chỉ webapp + bot chính (không bot khách).

### 1.4 Sao lưu ra ngoài máy
- Hiện có: job 03:00 VN giữ 14 bản trong backups/ cạnh DB (feat_backup.py:11 KEEP_DAILY_BACKUPS=14, scripts/backup_db.py). Chưa có bản ngoài máy. [ĐÃ XM]
- Cần đưa ra ngoài: DB 4 MB, data/market_cells.db 2,4 MB, photos/ 388 MB (ảnh đã có bản chính ở R2). [ĐÃ XM, inventory mục 3]
- Phương án:
  A. Cloudflare R2, bucket sao lưu riêng: 0,015 USD/GB-tháng, miễn phí 10 GB đầu, tải ra miễn phí (developers.cloudflare.com/r2/pricing) [ĐÃ XM trang chính thức]. Dưới 1 GB nên khoảng 0 đồng. Giá thao tác ghi/đọc: [CHƯA NGUỒN chính thức].
  B. Snapshot của nhà VPS: [CHƯA NGUỒN] về giá.
  C. Chép về máy Windows bằng rsync/scp: miễn phí nhưng máy có thể tắt.
- Đề xuất A: DB mỗi đêm sau 03:20 (lúc đã có bản cục bộ), giữ 30 bản; photos/ đồng bộ tăng dần mỗi đêm; thử khôi phục 1 lần/tháng.

## 2. Việc code phải làm trước khi chuyển
[KHÁCH] = thuộc phiên khách thuê (renter_*.py, feat_renter.py, webapp/share.py, route /s/), phải nhờ phiên đó.

1. Một tệp .env thay các tệp txt.
   - Hiện không có python-dotenv; chỉ start-all.ps1:6-123 nạp token.txt, renter_token.txt, anthropic_key.txt, anthropic_workspace.txt, .env (chỉ 2 khoá Maps, dòng 32-53), webapp_url.txt, unlimited_ids.txt, admin_id.txt, r2_account.txt. [ĐÃ XM]
   - Trên Linux không cần sửa code Python: systemd `EnvironmentFile=/etc/truenest/env` (quyền 600) chứa TELEGRAM_BOT_TOKEN, RENTER_BOT_TOKEN, ANTHROPIC_API_KEY, ANTHROPIC_WORKSPACE_ID, WEBAPP_URL, UNLIMITED_TELEGRAM_IDS, ADMIN_TELEGRAM_ID, R2_ACCOUNT_ID, GOOGLE_MAPS_KEY, GOOGLE_MAPS_SIGNING_SECRET, BOT_DB_PATH, PHOTO_DIR, R2_PHOTOS_ENABLED=1, REPLY_AI=1, TRUENEST_LOG_DIR, WEBAPP_HOST=127.0.0.1.
   - Việc cho Codex: một script nhỏ đọc 9 tệp txt cũ ra tệp env, giữ các kiểm của start-all (unlimited_ids.txt chỉ số + phẩy, dòng 96; admin_id chỉ số, dòng 107; r2_account chỉ hex, dòng 118; WEBAPP_URL phải HTTPS, dòng 75-80).
   - [KHÁCH] renter_bot.py:15-20 còn đọc renter_token.txt làm dự phòng; chỉ cần đặt RENTER_BOT_TOKEN là khỏi đụng.
   - Token R2 là tệp riêng ~/.config/truenest/cloudflare_token (photos.py:35-36, 256), đổi đường dẫn bằng R2_TOKEN_FILE; chép tay, quyền 600.
2. systemd cho 3 tiến trình.
   - truenest-bot.service: `python bot.py`, Restart=on-failure, TimeoutStopSec=40, ExecStop ghi tệp .bot_stop (graceful_stop.py:25, tệp nằm cạnh graceful_stop.py). Cách bot thoát khi nhận SIGTERM cùng graceful_stop: chưa thử [CẦN ĐO]; PTB run_polling mặc định bắt SIGTERM/SIGINT.
   - truenest-renter.service [KHÁCH]: `python renter_bot.py`, chỉ bật khi có RENTER_BOT_TOKEN (khoá cổng 47832, renter_bot.py:22-28).
   - truenest-web.service: `python webapp/server.py` (webapp/server.py:78-79 cổng/host, 1121-1129 main). Thứ tự web trước, bot sau (start-all.ps1:205-210).
   - Khoá chống chạy trùng bot.py:1947-1964 giữ nguyên. Log xoay vòng 5 MB x 5 đã có (db/logsetup.py).
3. Bỏ phụ thuộc Windows.
   - Đã xác minh gần như sạch (mục 0). Cần thay start-all.ps1 và scripts/ops/*.ps1 bằng deploy.sh; bỏ worktree TrueNestProd (start-all.ps1:133-152) bằng một thư mục git riêng.
   - webapp/server.py:1003-1010 `_resolve` dùng realpath + commonpath, chạy được trên Linux. graceful_stop.py:23 dùng normcase, vô hại.
   - Chữ hoa/thường tên ảnh và dấu `\` trong đường dẫn ảnh lưu ở DB: [CẦN ĐO] bằng truy vấn đếm dòng có `\` (chỉ đọc, trên bản sao DB).
   - Múi giờ: db/vntime.py:15-16 dùng ZoneInfo, cần tzdata; đặt VPS theo Asia/Ho_Chi_Minh hoặc theo múi giờ máy cũ. Các chỗ datetime.now() không múi giờ ở thư mục con: [CẦN ĐO] (grep tệp cấp 1 repo: 0 kết quả, chưa quét thư mục con).
4. requirements.txt hiện chỉ 1 dòng `python-telegram-bot[ext]==21.6`. Thêm Pillow (photos.py:50-57 dùng PIL, thiếu thì lùi âm thầm làm hỏng thumbnail) và tzdata; ghim phiên bản bằng pip freeze của venv hiện tại thành requirements.lock; Python 3.11 (máy cũ 3.11.4).
5. Đường dẫn ảnh và DB.
   - BOT_DB_PATH, PHOTO_DIR (photos.py:410-420, mặc định `photos/` cạnh DB), MARKET_CELLS_PATH đều đặt dưới /var/lib/truenest, tách khỏi thư mục code để git pull không đụng. Bot và webapp phải cùng BOT_DB_PATH và PHOTO_DIR vì webapp phục vụ ảnh local.
6. Caddy (đề xuất) hoặc nginx + HTTPS.
   - Webapp nghe 127.0.0.1:8080; Caddy `reverse_proxy 127.0.0.1:8080` cho tên miền, tự lấy chứng chỉ Let's Encrypt. Mở 80/443, đóng còn lại (ufw).
   - Phương án thay: Cloudflare named tunnel (không mở cổng; hướng dẫn chưa kiểm).
   - Đổi WEBAPP_URL (config.py:79) sang tên miền; cập nhật URL mini app ở BotFather. Link /s/ cũ trỏ quick tunnel sẽ chết. [KHÁCH] kiểm webapp/share.py và route /s/ với tên miền mới.
   - Webapp có dùng IP khách / header X-Forwarded-* qua proxy hay không: [CẦN ĐO].
7. Webhook hay long polling: đề xuất giữ long polling (bot.py:2078, renter_bot.py:59). Không cần cổng vào cho bot, không phụ thuộc tên miền, code đã chạy ổn. Webhook chỉ đáng khi cần nhận tin dưới 1 giây; chưa có số đo cho thấy cần. [CẦN ĐO]
8. Việc phụ: script sao lưu đẩy R2; đo lại tải 100 người sau WAL (inventory mục 7).

## 3. Các bước chuyển dữ liệu
Một đêm ít tải, tránh 03:00-03:40 VN (job sao lưu). Thời gian ngừng dự kiến 20 đến 40 phút [CẦN ĐO bằng diễn tập].
1. VPS chuẩn bị xong (venv, Caddy, DNS, env) và chạy thử bằng bản sao DB + bot thử, health 200.
2. Báo môi giới trước 1 ngày.
3. Windows: ghi .bot_stop, chờ tối đa 30 s (start-all.ps1:171-182), dừng webapp, bot khách, cloudflared. Xác nhận không còn tiến trình, tránh lỗi 409.
4. `PRAGMA wal_checkpoint(TRUNCATE)` hoặc scripts/backup_db.py; ghi kích thước và sha256 DB.
5. Chép: broker_bot.db (4,03 MB), photos/ (5577 tệp, 388 MB), data/market_cells.db (2,4 MB), các tệp bí mật. Dùng rsync -a --checksum. Thời gian chép photos khoảng 1 đến 3 phút [ước tính, CẦN ĐO].
6. Kiểm sau chép: photos đúng 5577 tệp và 388 MB; sha256 DB khớp; PRAGMA integrity_check = ok; số dòng bảng lớn khớp (lúc đo 11/11: tg_events 2716, outbox_notifications 621, tg_listings 323; đối chiếu lại ngay trước khi tắt).
7. VPS: `python -m db.migrate`, bật web, bot, bot khách. Đặt URL mới ở BotFather.
8. Thử nhanh: /api/health (webapp/server.py:330) = 200 qua tên miền; 1 tin vào bot; mở mini app; mở 1 link /s/ mới.
9. Giữ dữ liệu trên Windows 7 ngày, bot Windows tắt. Nếu quay lại thì tắt VPS trước.
- Nhắc hẹn đến hạn trong lúc ngừng sẽ trễ [suy ra từ cấu trúc job, chưa thử].

## 4. Quy trình mỗi lần sửa sau khi lên VPS
1. Máy Windows: sửa, chạy test, commit, push GitHub.
2. VPS: một lệnh deploy.sh:
   a) kiểm không có tệp .py sửa dở; ghi hash hiện tại làm điểm quay lại;
   b) sao lưu DB (scripts/backup_db.py);
   c) checkout hash mới; pip install -r requirements.lock nếu đổi;
   d) dừng êm bot (.bot_stop, chờ 30 s), dừng web và bot khách;
   e) `python -m db.migrate` (có sao lưu riêng); lỗi thì dừng;
   f) bật web, bot, bot khách;
   g) kiểm health: /api/health 200 trong 30 s, 3 dịch vụ active, log 60 s đầu không Traceback mới;
   h) lỗi ở e hoặc g: checkout về hash cũ, khôi phục DB nếu migrate đã chạy, bật lại, báo Khanh.
3. Diễn tập cố ý làm hỏng 1 lần trước khi tin cơ chế quay lại. [CẦN ĐO]

## 5. Cổng kiểm theo bước
| Bước | Cổng | Ngưỡng |
|---|---|---|
| Chọn VPS | curl tới api.telegram.org, api.anthropic.com, R2, mỗi nơi 20 lần | p95 dưới 500 ms, 0 lỗi kết nối |
| Tên miền | HTTPS, /api/health | 200 dưới 1 s, chứng chỉ còn hạn trên 60 ngày |
| Code | venv sạch, pip install -r requirements.lock, import PIL và ZoneInfo("Asia/Ho_Chi_Minh") | 0 lỗi |
| Code | Bộ test trên Linux (máy dev/WSL, không trên VPS thật) | số test đạt bằng bản Windows, mọi khác biệt có giải thích |
| systemd | kill -9 từng dịch vụ | tự lên lại dưới 10 s; dừng êm bot dưới 40 s |
| Dữ liệu | đếm tệp, byte, sha256, integrity_check | 5577 tệp, 388 MB, sha khớp, ok |
| Cắt chuyển | thời gian ngừng | không quá 40 phút |
| Sau chuyển | 1 tin bot, mini app, link /s/ mới | đạt hết; bot trả lời dưới 5 s |
| Sau chuyển | tải | 10 và 50 người đạt T_ack dưới 5 s như .coord/concur100/report.md; 100 người đo lại, chưa biết trước |
| Sao lưu | khôi phục thử từ R2 | DB mở được, integrity_check ok, số dòng khớp |
| Quay lại | deploy hỏng cố ý | về bản cũ dưới 2 phút, health 200 |
| 24 giờ đầu | lỗi 409 và Traceback trong log | 0 lỗi 409; Traceback không nhiều hơn bản Windows |
