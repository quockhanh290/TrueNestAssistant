# deploy/vps — đưa TrueNest lên VPS Ubuntu (dùng chung với Radar)

Thiết kế: `.coord/vps/structure-and-scale-2026-11-13.md` (mục 3, 4, 5). Bộ này chỉ đụng `truenest-*`, `/opt/truenest`, `/etc/truenest`, `/var/lib/truenest`. Không đụng `radar-*`.

## Có gì
| Tệp | Việc |
|---|---|
| `truenest-web@.service`, `truenest-bot@.service`, `truenest-renter@.service` | unit mẫu, `%i` = tên môi trường (`prod`, `staging`) |
| `truenest-ops.service` | KHUNG; bot điều hành chưa viết, unit tự bỏ qua cho tới khi có `ops_bot.py` |
| `truenest.slice`, `truenest-prod.slice`, `truenest-staging.slice` | trần RAM: tổng 3300 MB, prod 2000, staging 1000 |
| `truenest-backup.service/.timer` | KHUNG sao lưu R2 lúc 03:30 giờ VN; TODO R2: `backup_r2.sh` chưa có |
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
- `.bot_stop` (tắt êm) nằm trong thư mục release, dịch vụ chỉ-đọc ở đó: bot không xóa được tệp sau khi dùng. Đã xử lý bằng `ExecStartPre=+rm -f` trong unit và `opsctl` xóa sau khi bot dừng. Nên sửa `graceful_stop.py` cho đọc đường dẫn từ biến môi trường (`BOT_STOP_FILE` dưới `/var/lib/truenest/<env>`); chưa làm vì ngoài phạm vi.
- Bot thoát mã 0 sau tắt êm nên `Restart=on-failure` không bật lại: `opsctl restart`/`deploy.sh` tự `start`.
- Rollback chỉ đổi mã; schema DB đã migrate không quay lại. Bản sao trước migrate nằm trong `<thư mục DB>/backups/`.
- Radar: `opsctl` từ chối mọi tên `radar-*`, `gap-fwd`. Điều khiển Radar cần phiên Radar đồng ý, chưa làm (TODO).
