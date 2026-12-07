# Đặc tả P12 — phục hồi nguội khi VPS chết (phương án A, Khanh chọn 07/12/2026)

Nguồn: `docs/plan/vps-down-recovery-2026-12-07.md`. Đo trên commit `70957ec5`.
Tệp được sửa/tạo (chỉ những tệp này): `deploy/vps/backup_r2.sh`, `deploy/vps/r2_tool.py`, `deploy/vps/restore_r2.sh`,
`deploy/vps/truenest-backup-hourly.service` (mới), `deploy/vps/truenest-backup-hourly.timer` (mới), `deploy/vps/install.sh`
(chỉ thêm 2 unit mới vào danh sách chép nếu install.sh liệt kê tay), `deploy/vps/rebuild_host.sh` (mới),
`deploy/vps/RESTORE.md` (mới), `deploy/vps/README.md` (một mục ngắn trỏ tới RESTORE.md), test trong `tests/acceptance/p12/`.

## 1. Hiện trạng đo được
- [đã xác minh] `backup_r2.sh <env>` chạy 03:30 giờ VN qua `truenest-backup.timer`; giữ `--keep 30` bản theo tên dưới `<env>/db/`;
  ảnh gửi tăng dần dưới `<env>/photos/`; mã hoá `openssl aes-256-cbc -pbkdf2` bằng `/etc/truenest/backup.key`.
- [đã xác minh] `ExecStartPost` của unit sao lưu gửi tin «unit-ok» lên bot ops sau mỗi lần thành công.
- [đã xác minh] `/etc/truenest/` (640 root:truenest; `backup.key` 600 truenest) chứa mọi token/khoá; không có bản nào ngoài VPS.
- [đã xác minh] DB mã hoá ~87 KB/bản (07/12).

## 2. Hành vi cần có

### 2.1 Sao lưu DB mỗi giờ
- Timer mới `truenest-backup-hourly.timer`: mỗi giờ phút 17 (`OnCalendar=*-*-* *:17:00 Asia/Ho_Chi_Minh`), `Persistent=true`,
  bỏ qua giờ 03 (lượt đêm đã chạy). Unit theo mẫu `truenest-backup.service` (cùng điều kiện tồn tại tệp, cùng hạn chế
  systemd), **không** có `ExecStartPost` unit-ok (không gửi tin mỗi giờ); `OnFailure` giữ báo lỗi.
- `backup_r2.sh <env> --hourly`: chỉ DB (không ảnh), khoá R2 `<env>/db-hourly/truenest-<env>-YYYYMMDD-HHMMSS.tar.zst.enc`,
  giữ 48 bản mới nhất **chỉ trong tiền tố `db-hourly/`**. Lượt đêm vẫn giữ 30 bản trong `db/` như cũ — tỉa của lượt này
  không được động sang tiền tố kia và ngược lại.
- Hai lượt không chạy chồng: dùng `flock` trên một tệp khoá chung trong `/var/lib/truenest/<env>/backups/`; lượt tới sau
  thấy khoá thì thoát 0 và ghi một dòng log «bỏ qua: đang có lượt khác».
- Dấu `backup_r2_hourly.last_ok` riêng (không ghi đè `backup_r2.last_ok`).

### 2.2 Sao lưu bí mật
- Lượt đêm (không phải lượt giờ) thêm: tar `/etc/truenest/` **trừ** `backup.key` và trừ tệp `*.bak*`, mã hoá cùng cách,
  khoá R2 `host/etc-truenest-YYYYMMDD-HHMMSS.tar.zst.enc`, giữ 30 bản trong tiền tố `host/`.
- Chỉ ghi bí mật khi nội dung đổi so với bản gửi gần nhất (so sha256 của tar trước mã hoá, lưu trong tệp trạng thái);
  không đổi thì log «bí mật không đổi».
- Không in tên khoá hay giá trị nào ra log; log chỉ ghi số tệp và kích thước mã hoá.
- `backup.key` tuyệt đối không nằm trong gói (kể cả khi đổi tên/symlink): test phải kiểm danh sách tệp trong tar.

### 2.3 Khôi phục
- `restore_r2.sh <env> --latest` chọn bản mới nhất **giữa `db/` và `db-hourly/`** theo dấu thời gian trong tên.
- `restore_r2.sh <env> --photos --into DIR`: giải mọi gói ảnh theo thứ tự thời gian vào DIR (hiện phải giải tay).
- `restore_r2.sh host --secrets --into DIR`: giải bản bí mật mới nhất vào DIR (chmod 700), không tự chép vào `/etc`.
- Mọi lệnh khôi phục mặc định KHÔNG ghi đè DB/thư mục đang chạy (giữ luật hiện tại).

### 2.4 Dựng lại máy
- `rebuild_host.sh --env staging|prod [--dry-run]` cho máy Ubuntu trống, chạy bằng root, đọc `backup.key` + `r2.env` từ
  hai tệp Khanh dán vào `/root/rebuild/` (không hỏi trên dòng lệnh). Các bước, mỗi bước in `[ok]`/`[LOI]` và dừng ở lỗi đầu:
  tạo user `truenest` + thư mục chuẩn → cài gói hệ thống cần (đọc danh sách từ `install.sh`/README) → Python 3.12 (uv) →
  `git clone` repo vào `/opt/truenest/app` → khôi phục bí mật vào `/etc/truenest/` đúng chủ/quyền → `install.sh` →
  khôi phục DB + ảnh vào `/var/lib/truenest/<env>/` → `deploy.sh <hash main> <env>` → in danh sách việc tay còn lại
  (chạy cloudflared bằng token hầm, quét QR Zalo, kiểm Menu bot).
- `--dry-run` in kế hoạch, không ghi gì.
- `RESTORE.md`: hướng dẫn tiếng Việt cho Khanh, từng bước, kèm ước lượng thời gian mỗi bước (ghi rõ «ước lượng, cập nhật
  sau diễn tập»), và mục «diễn tập» ghi ngày + số phút thật (để trống tới khi diễn tập).

## 3. Cổng kiểm
- Test chấp nhận `tests/acceptance/p12/` (Opus viết, đỏ trước khi code) chạy bằng thư mục giả `TN_VAR`, `TN_ETC` và
  `--target` thư mục thay R2 (cơ chế `backup_r2.sh --target` đã có): tách tiền tố + tỉa đúng tiền tố; flock; bí mật không
  chứa `backup.key`; bí mật không đổi thì không ghi; `--latest` chọn đúng bản mới nhất giữa hai tiền tố; khôi phục ảnh
  đủ tệp; `rebuild_host.sh --dry-run` không ghi tệp nào ngoài thư mục tạm.
- Đột biến: bỏ loại trừ `backup.key` → test đỏ; tỉa sai tiền tố → test đỏ.
- Tầng nhanh xanh. Không chạy gì trên VPS thật trong lượt code; cài lên VPS + diễn tập là bước riêng có Khanh duyệt.
