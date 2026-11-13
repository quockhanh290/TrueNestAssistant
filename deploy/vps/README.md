# deploy/vps — đưa TrueNest lên VPS Ubuntu (dùng chung với Radar)

Thiết kế: `.coord/vps/structure-and-scale-2026-11-13.md` (mục 3, 4, 5). Bộ này chỉ đụng `truenest-*`, `/opt/truenest`, `/etc/truenest`, `/var/lib/truenest`. Không đụng `radar-*`.

## Có gì
| Tệp | Việc |
|---|---|
| `truenest-web@.service`, `truenest-bot@.service`, `truenest-renter@.service` | unit mẫu, `%i` = tên môi trường (`prod`, `staging`) |
| `truenest-ops.service` | KHUNG; bot điều hành chưa viết, unit tự bỏ qua cho tới khi có `ops_bot.py` |
| `truenest.slice`, `truenest-prod.slice`, `truenest-staging.slice` | trần RAM: tổng 3300 MB, prod 2000, staging 1000 |
| `truenest-backup.service/.timer`, `backup_r2.sh`, `restore_r2.sh`, `r2_tool.py`, `r2_lib.sh` | sao lưu R2 lúc 03:30 giờ VN (xem mục "Sao lưu R2" dưới) |
| `truenest-restore-test.service/.timer` | thử khôi phục từ R2, ngày 1 hàng tháng 05:00 giờ VN (khung, tự bỏ qua tới khi có khoá) |
| `r2.env.example` | khung `/etc/truenest/r2.env` (khoá R2 riêng cho sao lưu) |
| `deploy.sh <hash\|main> <env>` | triển khai, kiểm khói, tự quay lại nếu health hỏng |
| `opsctl` | `list`, `status`, `start/stop/restart <tên>`, `logs <tên> [n]`; chỉ tên trong registry |
| `registry.toml` | NGUỒN SỰ THẬT DUY NHẤT về dịch vụ (opsctl, deploy.sh, bot điều hành đọc) |
| `env.example` | khung `/etc/truenest/<env>.env` (không có bí mật) |
| `Caddyfile.example`, `install.sh` | proxy mẫu (chưa cài); cài tệp vào đúng chỗ |

## Cách chạy ứng dụng (đọc từ code)
- Web: `python webapp/server.py`, nghe `WEBAPP_HOST:WEBAPP_PORT`, health `GET /api/health` (công khai, trả `{"ok":true}`).
- Bot môi giới: `python bot.py` (khóa chống chạy trùng `BOT_LOCK_PORT`, mặc định 47831).
- Bot khách: `python renter_bot.py` (khóa `RENTER_LOCK_PORT`, 47832; thiếu `RENTER_BOT_TOKEN` thì tự thoát mã 0).
- Trước khi bật bản mới: `python -m db.migrate` (tự sao lưu DB vào `<thư mục DB>/backups/`); `deploy.sh` làm bước này.
- Ảnh: không đặt `PHOTO_DIR`; mã mặc định `<thư mục của BOT_DB_PATH>/photos` = `/var/lib/truenest/<env>/photos`.

## Sơ đồ thư mục trên VPS (13/11, quy ước tổ chức)
- `/opt/truenest/app/` chỉ chứa con trỏ `current/<env>`; `releases/` chỉ chứa bản có tên 12 ký tự hash (deploy.sh tự dọn, giữ 5).
- `/var/lib/truenest/<env>/` chỉ chứa dữ liệu thật của môi trường (DB, ảnh, nhật ký, sao lưu). Không để tệp thử ở đây.
- `/opt/truenest/scratch/` và `/var/lib/truenest/scratch/`: chỗ tạm cho bộ test, khảo sát; mỗi việc một thư mục đặt tên `<việc>-<dd-mm>` kèm README ghi lý do; xoá được bất cứ lúc nào.
- `/etc/truenest/`: env, registry, khoá sao lưu. Không để tệp nào khác.
- Đã dọn 13/11: `testrun-13-11` chuyển từ `releases/` sang `scratch/`; xoá 3 thư mục rỗng `staging/one*`.

## Thứ tự cài (root, bằng tay)
1. `bash install.sh --dry-run` rồi `bash install.sh` (chép unit, script, registry, sinh sudoers từ registry, `daemon-reload`; không bật gì).
2. Tạo `/etc/truenest/prod.env` từ `env.example` (`sed s/ENVNAME/prod/g`), điền token, `chown root:truenest`, `chmod 640`. Staging: cổng web 18081, khóa 47841/47842.
   Tệp token R2 để ở `/etc/truenest/cloudflare_token` (640 root:truenest) nếu dùng R2.
3. Lấy mã nguồn vào `/opt/truenest/app` (git checkout, remote `origin`).
4. `systemctl enable truenest-web@prod truenest-bot@prod` (thêm `truenest-renter@prod` khi có token). `deploy.sh` chỉ động tới unit đang chạy hoặc đã enable.
5. `sudo -u truenest /opt/truenest/bin/deploy.sh main prod` (thử staging trước: `... main staging`).
6. Caddy chỉ khi có tên miền: xem `Caddyfile.example` (prod → 18080, staging → 18081).

## Việc Khanh phải cung cấp
- Tên miền (cho `WEBAPP_URL` và Caddy) và email ACME.
- Token: `TELEGRAM_BOT_TOKEN`, `RENTER_BOT_TOKEN` (prod), 2 token mới cho staging, token bot điều hành sau này.
- `ADMIN_TELEGRAM_ID`, `ANTHROPIC_API_KEY`, `R2_ACCOUNT_ID` + tệp token R2, khóa Google Maps (hiện ở `.env`/`*.txt` trên máy Windows, `start-all.ps1` đọc; trên VPS đưa vào env).

## Thêm bot hoặc môi trường mới
Một khối `[[service]]` trong `/etc/truenest/registry.toml` + một tệp `/etc/truenest/<env>.env` (+ thư mục `/var/lib/truenest/<env>/{logs,photos,backups}`) + chạy lại `install.sh` để sinh sudoers + `systemctl enable`. Không sửa unit, không sửa script. Cổng: web 18080+n, khóa bot 47831+10n, khóa khách 47832+10n.

## Lưu ý vận hành (đã đọc từ code, đọc kỹ)
- Con trỏ phát hành theo môi trường: `/opt/truenest/app/current/<env>` → `../../releases/<hash>`. Mỗi env một con trỏ để staging chạy bản khác prod. Tiến trình đã chạy giữ nguyên bản cũ tới khi restart.
- `.bot_stop` (tắt êm): `graceful_stop.py` đọc đường dẫn từ `BOT_STOP_FILE` (env.example đặt `/var/lib/truenest/<env>/.bot_stop`, ghi được); `opsctl` đọc cùng biến từ `/etc/truenest/<env>.env`. Env cũ thiếu biến thì lùi về tệp trong release + `ExecStartPre=+rm` như trước.
- Bot thoát mã 0 sau tắt êm nên `Restart=on-failure` không bật lại: `opsctl restart`/`deploy.sh` tự `start`.
- Rollback chỉ đổi mã; schema DB đã migrate không quay lại. Bản sao trước migrate nằm trong `<thư mục DB>/backups/`.
- Radar: `opsctl` từ chối mọi tên `radar-*`, `gap-fwd`. Điều khiển Radar cần phiên Radar đồng ý, chưa làm (TODO).

## Sao lưu R2 (quyết định 12/11: mỗi đêm, giữ 30 bản, thử khôi phục mỗi tháng)
- `backup_r2.sh <env>`: lấy bản sao lưu đã verify (gọi `scripts.backup_db` của bot; thiếu mã bot thì tự sao lưu bằng API backup của SQLite + integrity_check + đếm hàng) cho `broker_bot.db` và `market_cells.db` → tar.zst → mã hoá `openssl aes-256-cbc -pbkdf2` bằng `/etc/truenest/backup.key` → `<env>/db/truenest-<env>-YYYYMMDD-HHMMSS.tar.zst.enc` lên R2; giữ 30 bản mới nhất theo tên. Ảnh gửi tăng dần thành các gói `<env>/photos/photos-*.tar.zst.enc` (tệp trạng thái `<thư mục DB>/backups/.r2_photos_sent`), không xoá gói ảnh cũ. Chỉ lấy hai DB và `photos/`; thư mục `bridge/` (phiên Zalo/WhatsApp) không bao giờ nằm trong danh sách.
- Chọn công cụ: VPS không có aws/rclone/sqlite3/age, có Python 3.14, openssl, zstd, gpg → S3 SigV4 viết bằng thư viện chuẩn (`r2_tool.py`, kiểm bằng vector thử của AWS: `python3 r2_tool.py selftest`), không cài thêm gì.
- Trước khi bật: tạo `/etc/truenest/r2.env` từ `r2.env.example` (640 root:truenest, khoá R2 RIÊNG chỉ quyền bucket sao lưu), `openssl rand -base64 48 > /etc/truenest/backup.key` (chủ truenest, 600) và CẤT MỘT BẢN khoá ra ngoài VPS (mất khoá = không giải mã được); rồi `systemctl enable --now truenest-backup.timer truenest-restore-test.timer`. Thiếu một trong ba tệp thì unit tự bỏ qua.
- Thử không cần khoá R2: `backup_r2.sh prod --dry-run`; `backup_r2.sh prod --target /thư/mục/thử`; đặt `TN_VAR`, `TN_ETC` để chạy trong sandbox.
- Dấu cho bot điều hành: `/var/lib/truenest/<env>/logs/backup_r2.last_ok` (dòng 1 = ngày giờ VN, dòng 2 = khoá bản vừa gửi); nhật ký `backup_r2.log`. Khôi phục: `restore_r2.sh <env> [--latest|--date YYYYMMDD] [--into DIR]` → giải vào thư mục tạm, kiểm integrity + số hàng từng bảng, KHÔNG ghi đè DB đang chạy, ghi `restore_r2.last_ok`. Gói ảnh giải tay bằng cùng khoá (restore_r2.sh chưa tự giải ảnh).
