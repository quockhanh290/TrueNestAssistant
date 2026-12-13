# deploy/vps — đưa TrueNest lên VPS Ubuntu (dùng chung với Radar)

Thiết kế: `.coord/vps/structure-and-scale-2026-11-13.md` (mục 3, 4, 5). Bộ này chỉ đụng `truenest-*`, `/opt/truenest`, `/etc/truenest`, `/var/lib/truenest`. Không đụng `radar-*`.

## Có gì
| Tệp | Việc |
|---|---|
| `truenest-web@.service`, `truenest-bot@.service`, `truenest-renter@.service` | unit mẫu, `%i` = tên môi trường (`prod`, `staging`) |
| `truenest-ops.service` | KHUNG; bot điều hành chưa viết, unit tự bỏ qua cho tới khi có `ops_bot.py` |
| `truenest.slice`, `truenest-prod.slice`, `truenest-staging.slice` | trần RAM: tổng 3700 MB (High 3400), prod 2000, staging 1400 (High 1300), đường hầm MemoryMin 64M |
| `truenest-backup.service/.timer`, `backup_r2.sh`, `restore_r2.sh`, `r2_tool.py`, `r2_lib.sh` | sao lưu R2 lúc 03:30 giờ VN (xem mục "Sao lưu R2" dưới) |
| `truenest-restore-test.service/.timer` | thử khôi phục từ R2, ngày 1 hàng tháng 05:00 giờ VN (khung, tự bỏ qua tới khi có khoá) |
| `truenest-backup-local@.service/.timer`, `backup_local.py` | sao lưu cục bộ mỗi 6 giờ + R2 nếu có khoá (xem mục "Sao lưu 6 giờ" dưới); `install.sh` tự enable |
| `r2.env.example` | khung `/etc/truenest/r2.env` (khoá R2 riêng cho sao lưu) |
| `deploy.sh <hash\|main> <env>` | triển khai, kiểm khói, tự quay lại nếu health hỏng |
| `disk_guard.sh` + `truenest-disk-guard.service/.timer` | chống rác phình: 04:15 giờ VN mỗi đêm xoá scratch > 3 ngày, tệp của truenest trong /tmp > 24 giờ, `uv cache prune`; `report` in dung lượng + cảnh báo (scratch > 2 GB, tổng TrueNest > 6 GB, đĩa trống < 15 GB), chạy sau mỗi deploy. Cài ở `/usr/local/sbin/truenest-disk-guard` (root chạy nên không đặt trong /opt/truenest/bin mà truenest ghi được) |
| `opsctl` | `list`, `status`, `start/stop/restart <tên>`, `logs <tên> [n]`; chỉ tên trong registry |
| `registry.toml` | NGUỒN SỰ THẬT DUY NHẤT về dịch vụ (opsctl, deploy.sh, bot điều hành đọc) |
| `env.example` | khung `/etc/truenest/<env>.env` (không có bí mật) |
| `Caddyfile.example`, `install.sh` | proxy mẫu (chưa cài); cài tệp vào đúng chỗ |

## Deploy bản thử (staging) từ Windows — một lệnh (15/11/2026)
```
.\deploy\vps\deploy-staging.ps1            # commit mới nhất của origin/main
.\deploy\vps\deploy-staging.ps1 b4a40c8a   # commit chỉ định (phải nằm trong origin/main); dùng để lùi bản
```
Các bước lệnh tự làm:
1. Kiểm commit đã push lên GitHub main (chưa push thì dừng).
2. Hỏi VPS đang có commit nào (nhánh `main-vps` trong `/opt/truenest/app`), đóng gói phần còn thiếu bằng
   `git bundle`, scp sang, `git fetch` vào `main-vps`. (Chưa có deploy key GitHub; có key thì thay bằng `git fetch`.)
   Lùi bản (commit đích đã là tổ tiên của, hoặc bằng, `main-vps` trên VPS) không cần gói lại: bỏ qua bundle/scp/fetch, không lùi `main-vps`, đi thẳng bước 3.
3. So `deploy.sh` trong commit với `/opt/truenest/bin/deploy.sh`; khác thì cài lại (root:truenest 755).
4. `staging_check.sh mark` ghi độ dài log, rồi `deploy.sh <hash> staging` (kiểm biên dịch + import, sao lưu DB,
   migrate, đổi symlink, restart, health; hỏng thì giữ bản cũ).
5. Sau 20 giây `staging_check.sh check`: 4 unit, health, số dòng lỗi chỉ trong phần log ghi thêm sau deploy.
   Thoát 1 = có lỗi mới (in kèm vài dòng), 0 = sạch.

Sau bước 5 lệnh in bảng dung lượng (`truenest-disk-guard report`); có dòng CANH BAO thì báo Khanh.

### Cầu Zalo/WhatsApp được giữ qua deploy (BRIDGEKEEP 06/12/2026)
Trước 06/12 mỗi lần deploy dừng cả hai cầu 10–17 giây (7 ngày: 81 lần Zalo, 79 lần WA, gần như toàn bộ trùng deploy).
Nay `deploy.sh`, trước khi dừng dịch vụ, so các tệp mà cầu thật sự nạp giữa release cầu **đang chạy** (lấy theo thư mục
làm việc của tiến trình) và release mới, bằng `deploy/vps/bridge_deps.py`:
- tập tệp: tệp khởi động + mọi module Python nó import, bắc cầu. BRIDGEFIX 09/12: import ở mức module được theo ở mọi
  tệp; import trong hàm (kể cả `__import__`/`import_module` chuỗi hằng) chỉ được theo ở tệp của chính cầu
  (`whatsapp_bridge/*`, `zalo_bridge/*.py`, `bridge_save.py`, `bridge_numbers.py`). Lý do: trước đó tập = 357 tệp ~ cả bot
  (`intake/pending_ask.py` import `feat_intake` trong hàm handler Telegram → `bot.py` → `webapp/server.py`), nên 93/90
  lần dừng cầu trong 7 ngày (đo 09/12) vẫn xảy ra; nay còn ~103 tệp. Sửa này chỉ ở `bridge_deps.py` (chạy từ release mới),
  không cần cài lại unit hay `deploy.sh` trên VPS; với Zalo thêm mọi `zalo_bridge/*.js` (trừ `test_*.js`), `package.json`, `package-lock.json`;
  cả hai thêm `requirements.txt`, `db/migrate.py`, unit systemd của cầu. Thừa thì chỉ khởi động lại như trước, không nguy.
- giống hệt → cầu **không dừng**, chạy tiếp release cũ; dòng in: `cau zalo: giu (khong doi), chay tiep release <hash>`.
- khác → dừng/khởi động như cũ; dòng in: `cau zalo: khoi dong lai (doi: <tối đa 5 tệp> ... tong N tep)`.
- cầu đang tắt, không xác định được release, lỗi khi so → khởi động lại (đường an toàn).
- Ép khởi động lại: `deploy.sh <hash> <env> --restart-bridges` (hoặc `TN_BRIDGE_RESTART=1`). Từ Windows:
  `ssh ... "sudo -u truenest /opt/truenest/bin/deploy.sh <hash> staging --restart-bridges"`.
- Quyết định của hai cầu được in lại ngay trước `Xong.` để thấy trong mấy dòng cuối mà `deploy-staging.ps1` hiện.
- Bước kiểm «đơn vị còn chạy release cũ thì restart» bỏ qua cầu được giữ có chủ ý. Bước dọn release không xoá release
  mà bất kỳ tiến trình nào còn chạy trong đó (đọc `/proc/*/cwd`), nên release của cầu được giữ không bị xoá dù quá 5 bản.
- Lùi bản (chạy lại với hash cũ) dùng cùng phép so: cầu chỉ khởi động lại nếu tệp cầu của bản cũ khác bản cầu đang chạy.
- Cầu WA tự ghim đường dẫn import vào release thật (`realpath`), cầu Zalo vốn đã vậy (Node giải symlink của tệp chính),
  nên import muộn trong lúc chạy không lấy nhầm mã của release mới sau khi symlink đổi.
- Đo 06/12 (trước BRIDGEFIX, sai vì tính tập hẹp): 41/100 commit đổi tệp cầu. Đo 09/12 trên VPS: cả 4 lần deploy trong ngày đều khởi động lại cầu. Sau BRIDGEFIX, chạy `bridge_deps.py changed` trên 4 cặp release thật đó: 3/4 cặp được giữ (cặp còn lại đổi `db/pair_events.py`, tệp cầu nạp thật); 100 commit main: 26–30 commit đổi tập cầu (trước 58).
- Cổng kiểm thật: deploy một commit không đụng tệp cầu, rồi
  `systemctl show -p ActiveEnterTimestamp truenest-zalo@staging truenest-wa@staging` phải giống trước deploy.

Hai cầu ghi một dòng cho mỗi tin vào/ra (không nội dung, không số điện thoại) để đo khoảng im lặng:
`msgio <giờ UTC> ch=zalo|wa dir=in|out kind=<loại> id=<8 ký tự cuối id tin>` (Zalo tin vào thêm `lag=<giây>` = trễ so
với giờ gửi). Xem: `journalctl -u truenest-zalo@staging | grep msgio`.

## Rác trên VPS không được phình (Khanh yêu cầu 15/11)
- Phần của bot đã tự giới hạn trong code: sao lưu trước migrate 10 bản, sao lưu hằng ngày 14 bản, log 5 MB × 6 tệp, release 5 bản.
- Rác của lượt chạy test KHÔNG tự giới hạn: chạy bộ test trên VPS thì đặt cây chép + kết quả trong `/opt/truenest/scratch` hoặc `/var/lib/truenest/scratch`, và cuối script tự xoá cây chép + `find /tmp -maxdepth 1 -user truenest -newer <mốc bắt đầu> -exec rm -rf {} +` (nhiều test ghi /tmp dù đặt TMPDIR). Kết quả cần giữ thì chép về Windows `backups/`.
- Lưới an toàn: `truenest-disk-guard.timer` mỗi đêm; báo cáo gần nhất ở `/var/log/truenest-disk-report.txt` (thư mục chỉ root ghi được — M10 review bảo mật 15/11).

Bẫy PowerShell 5.1 đã dính khi viết lệnh này (sửa script thì giữ):
- Tên hàm không phân biệt hoa thường: hàm `Git` gọi `git` = gọi lại chính nó (treo). `R` là alias sẵn của
  Invoke-History. Đặt tên dạng `Invoke-Xxx` và gọi `git.exe`/`ssh.exe`.
- `$ErrorActionPreference="Stop"` làm stderr của git/ssh dừng script dù lệnh thành công: dùng `Continue` + kiểm `$LASTEXITCODE`.
- Lệnh bash nhiều dấu nháy qua chuỗi `ssh` bị méo: viết thành tệp `.sh`, gửi qua stdin (`bash -s`) và `tr -d '\r'`.
- Hàm trả về MỌI dòng output: in kết quả bằng `| Out-Host` rồi mới `return $LASTEXITCODE`.
- `... | tail` nuốt mã lỗi: thêm `set -o pipefail`.

## Cách chạy ứng dụng (đọc từ code)
- Web: `python webapp/server.py`, nghe `WEBAPP_HOST:WEBAPP_PORT`, health `GET /api/health` (công khai, trả `{"ok":true}`).
- Bot môi giới: `python bot.py` (khóa chống chạy trùng `BOT_LOCK_PORT`, mặc định 47831).
- Bot khách: `python renter_bot.py` (khóa `RENTER_LOCK_PORT`, 47832; thiếu `RENTER_BOT_TOKEN` thì tự thoát mã 0).
- Trước khi bật bản mới: `python -m db.migrate` (tự sao lưu DB vào `<thư mục DB>/backups/`); `deploy.sh` làm bước này.
- Ảnh: không đặt `PHOTO_DIR`; mã mặc định `<thư mục của BOT_DB_PATH>/photos` = `/var/lib/truenest/<env>/photos`.

## Chấm kho "cùng căn hay khác" (KHOREVIEW2, 21/11)

| Thành phần | Chi tiết |
|---|---|
| Unit | `truenest-khoreview@<env>.service` (oneshot) + `.timer` mỗi giờ |
| Lệnh | `python -m db.kho_review tick`: quét cặp tin cần chấm, rồi gửi 1 tin cho admin qua bot ops khi đủ 5 nhóm hoặc nhóm cũ nhất chờ 3 ngày |
| Env | `/etc/truenest/ops.env` (OPS_BOT_TOKEN, ADMIN_TELEGRAM_ID) + `/etc/truenest/<env>.env` (WEBAPP_URL https, DB) |
| Bật | `systemctl enable --now truenest-khoreview@staging.timer`; prod chỉ bật khi Khanh duyệt |
| Xem | `journalctl -u truenest-khoreview@staging -n 20`; dòng cuối in `kho_review tick: {...}`; bảng `kho_review_meta` khoá `last_tick_at` |

Tick lỗi thì thoát mã 1 (hiện ở `systemctl --failed`). Không có gì phải chấm thì không gửi tin.

Cùng lệnh tick này còn chạy tuổi tin kho (L2, `db/kho_age.py`): mở vòng hỏi cho bản sao quá `REFRESH_AFTER_DAYS` ngày chưa
xác nhận, nhắc 1 lần sau 2 ngày (hàng outbox `kho_stale_remind`, bot môi giới gửi), ẩn 3 ngày sau nhắc; môi giới báo Đã thuê
trái với Còn trống (≤ 7 ngày) thì ẩn cả căn và báo Khanh một lần qua bot ops. Tin nhắc cần bot môi giới đang chạy (outbox 2 giây).

Số liệu kho (L3, `db/kho_metrics.py`): máy chủ web tự ghi sự kiện vào `kho_events`; không lưu IP, user agent, cookie; muối
băm đổi mỗi ngày giờ VN; sự kiện quá 90 ngày tự xoá khi tạo muối mới. Không cần cấu hình thêm.

## Dịch vụ embedding (LF2)

| Thành phần | Đường dẫn |
|---|---|
| Venv riêng | `/opt/truenest/embed-venv` |
| Trọng số | `/opt/truenest/models/dinov2/dinov2_vits14_pretrain.pth` |
| Mã hub tối thiểu | `/opt/truenest/models/dinov2/repo` |
| Unit | `truenest-embed@<env>.service` |

Worker DINOv2 không chạy trong venv bot/web và không tải trọng số hoặc mã qua mạng. Sau khi merge, điều phối viên kiểm
Python trên VPS và wheel torch CPU tương ứng, tạo embed venv, cài `requirements.txt` cùng `requirements-embed.txt`, rồi
chép trọng số (sha256 `b938bf1bc15cd2ec0feacfe3a1bb553fe8ea9ca46a7e1d8d00217f29aef60cd9`) và tập mã DINOv2 tối thiểu kèm
`LICENSE`. Thêm `EMBED_*` vào env, chạy lại `install.sh`, chạy `python -m media.embed_service --selftest <ảnh>`.

## Cầu Zalo (truenest-zalo@)

Cấu hình kho apt cung cấp Node.js >= 18, rồi cài bằng `apt-get update && apt-get install -y nodejs npm`; kiểm tra
bằng `node --version` và `npm --version`. Sau đó chạy `bash install.sh` để chép unit/registry và `daemon-reload`.
Bật riêng bản thử bằng:

```bash
systemctl enable --now truenest-zalo@staging
```

Lần đầu chưa có tệp phiên, cầu chạy và chờ (không thoát). Admin mở mini app **Quản trị › Cầu Zalo › Tạo mã QR**; mã QR
chỉ sống trong bộ nhớ cầu và đi tới trang qua webapp cùng máy (`127.0.0.1:ZALO_BRIDGE_PORT`, mặc định 8797). Bản prod
chạy cùng máy phải đặt `ZALO_BRIDGE_PORT` khác cho cả cầu và webapp prod. Trên điện thoại, dùng **tài khoản Zalo phụ**:
Zalo > trình quét QR. Mỗi lần bấm chỉ tạo tối đa 3 mã, mã hết hạn sau 60 giây; chưa quét kịp thì bấm tạo lại. Mất
phiên thì bot ops nhắn admin mở lại màn này. Chưa xác minh Zalo có quét được mã QR hiện trên màn hình cùng điện thoại
hay không, nên cần thử trên máy thật.

Chưa kiểm trên VPS (ZALOQR 23/11, kiểm khi bật cầu lần đầu):
- Khoá giữa cầu và webapp suy ra từ token bot môi giới: token cầu đọc (`token.txt` ở gốc mã, rồi `TELEGRAM_BOT_TOKEN`)
  phải trùng `BOT_TOKEN` của webapp cùng bản. Lệch thì màn Cầu Zalo luôn báo "Cầu Zalo chưa chạy".
- Bản prod chạy cùng máy với bản thử: đặt `ZALO_BRIDGE_PORT` riêng (khác 8797) trong env của **cả** cầu prod và webapp prod.
- Zalo có quét được mã QR hiện trên màn hình cùng điện thoại hay không (nếu không: mở Quản trị trên máy khác để quét).

Rủi ro khoá tài khoản: `zca-js` là giao thức không chính thức và Zalo có thể khoá nick. Chỉ dùng nick phụ; chỉ
nhắn 1:1 cho người đã gửi mã liên kết; giữ hàng chờ 2 giây và 20 tin/phút; dùng IP VPS Việt Nam cố định; không
mở nick phụ trên Zalo Web ở nơi khác để tránh đa phiên. Nếu nick bị khoá thì chỉ mất cầu, không mất nick chính.

## Cầu WhatsApp (truenest-wa@)

Trong `/etc/truenest/staging.env`, điền đủ `WA_ACCESS_TOKEN`, `WA_PHONE_NUMBER_ID`, `WA_VERIFY_TOKEN` và
`WA_APP_SECRET`. Lấy App Secret tại **Meta App Dashboard > App settings > Basic**. Tạo token vĩnh viễn từ một
**system user** trong Meta Business Manager có quyền với tài khoản WhatsApp Business; không dùng token tạm của
trang Getting Started.

Trong Meta App Dashboard, đặt verify token đúng `WA_VERIFY_TOKEN`, rồi đăng ký trường `messages`. Khi chưa có tên
miền và Caddy, dùng đường hầm nhanh bên dưới làm địa chỉ webhook; khi đã có thì đặt Callback URL thành
`https://staging.<tên miền>/wa-webhook`. Bật riêng cầu bản thử:

```bash
systemctl enable --now truenest-wa@staging
```

Khi chưa có tên miền, bật đường hầm cho cầu WhatsApp:

```bash
systemctl enable --now truenest-tunnel-wa@staging
```

Lấy địa chỉ công khai từ tin nhắn bot ops hoặc chạy
`cat /var/lib/truenest/staging/bridge/wa/tunnel_url`, rồi dùng địa chỉ đó kèm `/wa-webhook` làm Callback URL trong
Meta. Địa chỉ đường hầm thay đổi mỗi khi dịch vụ chạy lại; bot ops sẽ báo địa chỉ mới, và phải cập nhật Callback URL
trong Meta rồi bấm **Verify and save**. Để tắt và quay lui đường hầm:

```bash
systemctl disable --now truenest-tunnel-wa@staging
```

Khi đã có tên miền, bỏ unit đường hầm này và dùng URL theo tên miền (xem mục dưới).

**Tên miền cố định `staging.truenest.vn` (STAGING-DOMAIN 03/12/2026, thay hai đường hầm nhanh):** dùng đường hầm
Cloudflare có tên `truenest-staging` (kiểu token, quản lý ở Zero Trust > Networks > Tunnels), không dùng Caddy:
không mở cổng, không lộ IP VPS. Một đường hầm, hai luật Public Hostname theo đúng thứ tự:
1. `staging.truenest.vn`, path `wa-webhook.*` → `http://127.0.0.1:18090` (cầu WhatsApp);
2. `staging.truenest.vn` → `http://127.0.0.1:18081` (mini app).

Unit `truenest-tunnel-named-staging.service` chạy `cloudflared tunnel run --token-file /etc/truenest/cloudflared-staging.token`
(640 root:truenest; token chỉ chạy được đúng đường hầm này, khác `cert.pem` của `cloudflared tunnel login` có quyền cả
zone). Ghi token bằng `.\deploy\vps\set-tunnel-token.ps1` (hỏi ẩn, đi qua stdin ssh, tự bật unit, in health).
Chuyển `WEBAPP_URL` một lần bằng `staging_domain_cutover.sh` (`--check` chỉ đọc; `--apply` tắt watcher quick tunnel,
sao lưu env `.bak-domain-*`, ghi `WEBAPP_URL=https://staging.truenest.vn`, restart web + 2 bot, kiểm Menu 2 bot, rồi tắt
`truenest-tunnel-staging` + `truenest-tunnel-wa@staging`; hỏng thì tự lùi; `--rollback` bật lại quick tunnel).
Callback URL Meta: `https://staging.truenest.vn/wa-webhook`, đổi TRƯỚC `--apply`. Hướng dẫn từng bước cho Khanh:
`docs/ops/staging-domain-2026-12-03.md`. Từ đây `staging_tunnel_fix.sh` chỉ restart đường hầm có tên + web, không đổi URL;
`tunnel_staging_sync.sh` không bao giờ ghi đè `WEBAPP_URL` khi nó không phải `*.trycloudflare.com`.

**Bộ canh đường hầm có tên (TUNNELWATCH 10/12/2026):** `truenest-tunnel-watch@<env>.timer` (mỗi 2 phút) chạy
`python -m tgkit.tunnel_watch --env <env>`: gọi `127.0.0.1:<metrics>/ready` (staging 20251, prod 20252; cần `readyConnections` ≥ 1)
và `WEBAPP_URL/api/health` từ ngoài. Hỏng một trong hai 2 lượt liền thì `sudo -n systemctl restart truenest-tunnel-named-<env>`
(thêm lần nữa mỗi 5 lượt hỏng, tức 10 phút, không báo thêm) và gửi ĐÚNG MỘT tin ops mỗi vụ; lượt tốt đầu tiên sau đó gửi một tin
«đã nối lại» (cặp `admin_notify.incident/resolve` như các canh khác). Hỏng 1 lượt rồi khỏi thì im. Hai câu tin do Khanh duyệt nguyên văn (10/12). Unit đường hầm đã có `TimeoutStopSec=10`, `--loglevel info`, log ra journal.
Nguyên nhân sự cố 09/12 không báo: systemd thấy tiến trình còn sống (không `OnFailure`), `truenest-alert-check@` chỉ gọi 127.0.0.1,
còn `truenest-public-check@` chưa từng được bật bởi script nào (tin ops không đo đường hầm có tên). Bộ canh mới thay `public-check`
cho env có đường hầm có tên; đừng bật cả hai (hai tin cho cùng một vụ).
Cài: `install.sh` (deploy-staging.ps1 tự chạy khi unit đổi, kể cả tệp `truenest-tunnel-watch@.*`) chép unit, sinh một dòng sudoers
chỉ cho restart đúng hai unit đường hầm, và tự `enable --now` timer cho env có `cloudflared-<env>.token` + `<env>.env` + `web@<env>` đã enable
(prod chưa cắt chuyển nên chưa bật). Bật tay: `systemctl enable --now truenest-tunnel-watch@staging.timer` (prod: `@prod`, sau khi
`web@prod` chạy, kẻo `/api/health` 502 làm restart đường hầm vô ích). Xem: `journalctl -u truenest-tunnel-watch@staging -n 20`.
Kiểm sau cài (CHƯA kiểm trên VPS): `sudo -u truenest sudo -n systemctl restart --help` không hỏi mật khẩu; dòng sudoers trong `/etc/sudoers.d/truenest-ops`.

**Lịch sử bộ nhớ + báo sớm (TUNNELWATCH vòng 2, 10/12):** nguyên nhân gốc vụ treo 09/12: `truenest-staging.slice` MemoryHigh 900M / Max 1000M
trong khi các dịch vụ ~903M, `memory.events high` lên 61 triệu lần, đường hầm bị kìm tới ngạt. Đã đổi: staging High 1300M / Max 1400M, cha
`truenest.slice` High 3400M / Max 3700M (tổng trần con prod 2000 + staging 1400 + ops ~200 = 3600 ≤ 3700), prod giữ 1800/2000, `MemoryMin=64M`
cho đường hầm và cho các slice cha (cgroup v2 chỉ tôn trọng MemoryMin của con nếu mọi slice cha cũng bảo vệ). `truenest-memwatch@<env>.timer`
(5 phút, `install.sh` tự bật) ghi `/var/lib/truenest/<env>/logs/memwatch.csv` (ts, scope, current, peak, high_events, psi; giữ 14 ngày) cho slice và từng
unit; slice ≥ 80% MemoryHigh 2 lượt liền thì 1 tin ops mỗi vụ, < 70% thì 1 tin hạ (câu Khanh duyệt nguyên văn 10/12, trong `tgkit/memwatch.py`).
Sau ~48 giờ: `sudo -u truenest env PYTHONPATH=/opt/truenest/app/current/staging /opt/truenest/venv/bin/python -m tgkit.memwatch --env staging summary`

**memwatch@prod chưa có prod (MEMWATCHPROD 12/12).** `install.sh` mục 9 chỉ bật `memwatch@<env>.timer` khi có `<env>.env`, thư mục logs VÀ `app/current/<env>`; unit cũng bỏ qua êm nếu thiếu `app/current/%i`. Máy đã lỡ bật `memwatch@prod` (lỗi 200/CHDIR mỗi 5 phút) thì tắt một lần, KHÔNG tự chạy trong deploy; dọn tay khi điều phối duyệt:

```
[ -d /opt/truenest/app/current/prod ] || { systemctl disable --now truenest-memwatch@prod.timer; systemctl reset-failed truenest-memwatch@prod.service; }
```
Khi cắt prod (có `app/current/prod`), chạy lại `install.sh` thì timer tự bật.
in MB/giờ từng unit; dương đều = nghi rò rỉ. RAM vật lý của VPS chưa kiểm: tổng trần chỉ là trần, không phải số dùng.

**Hai bản đường hầm song song (TUNNELWATCH vòng 3, 10/12):** mỗi env chạy HAI cloudflared cùng token: bản A (`truenest-tunnel-named-<env>`, metrics
staging 20251 / prod 20252, nhóm `truenest-tunnel-a.slice`) và bản B (`truenest-tunnel-named-<env>-b`, 20253 / 20254, `truenest-tunnel-b.slice`).
Cloudflare chia tải giữa hai bản nên một bản chết thì bản kia vẫn phục vụ. Cả hai nằm dưới `truenest-tunnel.slice` (con của `truenest.slice`, MemoryMin 256M,
High 600M / Max 900M, không chung trần với bot/AI; mỗi unit MemoryMax 200M, MemoryMin 64M). Trần cha `truenest.slice` nâng lên High 4300M / Max 4600M
(prod 2000 + staging 1400 + tunnel 900 + ops ~200 = 4500; RAM vật lý VPS chưa kiểm, đối chiếu `free -m` trước khi deploy).
`tunnel_watch` kiểm TỪNG bản (`/ready`) + URL công khai: bản hỏng 2 lượt liền thì restart đúng bản đó; tin «sập» (đã duyệt) chỉ khi URL công khai hỏng 2 lượt;
một bản hỏng mà URL vẫn tốt thì 1 tin nhẹ (câu Khanh duyệt nguyên văn 10/12) + 1 tin nối lại. `install.sh` tự cài mọi unit/slice, sinh sudoers cho cả hai bản,
bật bản B khi bản A đã enable, và nếu bản A còn ở slice cũ thì đợi B sẵn sàng rồi restart A để chuyển nhóm (không mất dịch vụ).
`truenest-embed@<env>`: MemoryHigh 450M / MemoryMax 550M (đo: đỉnh 363–432M, nghỉ 240M). Chạm Max thì cgroup SIGKILL, `Restart=on-failure` sau 30 giây;
hàng đợi `photo_embed_queue` dùng hợp đồng thuê 120 giây (`db/photo_embeddings.claim`), nên bản chưa lưu được nhận lại khi hết thuê, không mất việc.
**Cổng kiểm HA sau deploy (điều phối chạy, 10 phút, root):**
`ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s -- --env staging' < deploy/vps/tunnel_ha_check.sh` (`--dry-run` chỉ in kế hoạch).
Cứ 5 giây gọi `WEBAPP_URL/api/health` từ ngoài; phút 0:30 SIGSTOP bản A giữ 5 phút rồi SIGCONT, sau khi A `/ready` thì restart bản B; ĐẠT = 0 lần khác 200
(exit 0). Lần chạy đầu 10/12: 115 lần gọi, 1 lần 502 ở +36 giây (5 giây sau SIGSTOP), sau đó 0 lỗi: Cloudflare cần ~5–10 giây để bỏ kết nối của bản bị treo; `api2.js` tự thử lại 502/503 sau 1, 2, 3 giây nên người dùng thật ít thấy. Script tạm dừng timer `tunnel-watch` trong lúc chạy (bộ canh đã restart A đang bị treo, nên SIGCONT báo «No such process», không phải lỗi).
**Cổng HA bản EDGERETRY (10/12):** 3 kiểu sự cố (`stop` SIGSTOP 5 phút, `kill` SIGKILL, `restart`) × 3 lần × 10 phút (xen kẽ bản A/B), cứ 1 giây gọi cả `/v3/` và `/api/health` từ ngoài; đạt = 0 lần khác 200; in phân bố `X-Edge-Retry`. Chọn một kiểu, chạy ngắn: `--mode stop --runs 1 --minutes 3`. Worker thử lại ở biên: `deploy/cloudflare/edge-retry/` (README riêng; Khanh tự dán token). `api2.js`: GET gặp lỗi mạng thử lại 2 lần (1 s, 2 s); 530 không thân JSON tính như 502.
**Bộ canh và HTTP 4xx (10/12):** kiểm từ ngoài gửi User-Agent riêng `TrueNest-tunnel-watch/1` (Cloudflare trả 403 cho `Python-urllib`, gây báo «sập» nhầm). HTTP 4xx = bộ canh bị chặn, KHÔNG phải đường hầm hỏng: không restart, không báo «sập», một tin riêng mỗi đợt (câu Khanh duyệt nguyên văn 10/12). Chỉ 5xx (kể cả 530), hết giờ, không kết nối mới tính là hỏng. Chỉ đụng hai unit đường hầm của env; bị ngắt thì trap SIGCONT và bật lại unit nào không active. Cần cả hai bản `/ready` trước khi chạy (không thì exit 2).

**Đường hầm mini app staging (28/11, tạm tới khi có tên miền; thay bằng mục trên từ 03/12):** `truenest-tunnel-staging.service` (cloudflared quick
tunnel, `Restart=always`, enabled, sống qua reboot) thay unit tạm `systemd-run` cũ; `truenest-tunnel-staging-sync.service`
chạy `tunnel_staging_sync.sh` (từ 03/12 `install.sh` cài vào `/usr/local/sbin/truenest-tunnel-staging-sync`, root:root,
`deploy-staging.ps1` tự cài lại khi lệch; trước đó cài tay ở `/opt/truenest/bin/`) mỗi 10 giây đọc URL từ `127.0.0.1:20250/quicktunnel`;
URL đổi thì ghi `WEBAPP_URL` (sao lưu env, giữ 5 bản), restart web + 2 bot, chờ `/api/health` 200, kiểm
`getChatMenuButton` 2 bot, rồi báo admin qua bot ops (lỗi thì ghi log `journalctl -u truenest-tunnel-staging-sync`).
Cài: `install.sh` (deploy-staging tự chạy khi unit/script lệch), rồi
`systemctl enable --now truenest-tunnel-staging truenest-tunnel-staging-sync`. Khi cần: `staging_tunnel_fix.sh --force`
giờ chỉ restart unit cố định (watcher lo phần còn lại).

Theo dõi bằng `systemctl status truenest-wa@staging` và `journalctl -u truenest-wa@staging`. Khi cần tắt hoặc
quay lui cấu hình webhook, chạy:

```bash
systemctl disable --now truenest-wa@staging
```

Rollback mã bằng quy trình release chung (`deploy.sh` trỏ lại release trước); nếu release cũ chưa hỗ trợ chữ ký
thì đồng thời gỡ URL webhook trong Meta hoặc giữ unit tắt, không mở endpoint không xác thực ra Internet.

### Khanh lấy 4 khoá ở Meta rồi tự ghi vào staging.env

> Tên menu viết theo giao diện Meta for Developers mà tôi biết, **chưa đối chiếu với giao diện hiện hành**;
> nếu tên khác, tìm mục có cùng ý nghĩa. Không dán khoá nào vào chat hay commit.

1. **Tạo app:** vào developers.facebook.com → My Apps → Create App → loại *Business* → gắn vào Business
   Manager của TrueNest → thêm sản phẩm **WhatsApp**.
2. **Số thử + người nhận:** WhatsApp → API Setup. Meta cấp sẵn một số thử. Ở ô "To", thêm số của Khanh và
   Kevin (Meta gửi mã xác nhận tới từng số). Số thử chỉ nhắn được tới tối đa 5 số đã thêm.
3. **WA_PHONE_NUMBER_ID:** cùng trang API Setup, dòng *Phone number ID* (một dãy số, không phải số điện thoại).
4. **WA_ACCESS_TOKEN (vĩnh viễn):** business.facebook.com → Settings → Users → System users → Add
   (vai trò Admin) → Assign assets → chọn app vừa tạo (Full control) → Generate new token → chọn app,
   hạn *Never*, quyền `whatsapp_business_messaging` và `whatsapp_business_management`. Chép token ngay
   (Meta chỉ hiện một lần). Không dùng token tạm 24 giờ ở trang API Setup.
5. **WA_APP_SECRET:** App Settings → Basic → App Secret → Show.
6. **WA_VERIFY_TOKEN:** Khanh tự đặt một chuỗi ngẫu nhiên dài (ví dụ chạy `openssl rand -hex 24` trên VPS).
7. **Ghi vào VPS** (không in ra màn hình):
   ```
   sudo nano /etc/truenest/staging.env      # thêm 4 dòng WA_...=giá_trị
   sudo chmod 640 /etc/truenest/staging.env && sudo chown root:truenest /etc/truenest/staging.env
   grep -cE '^WA_(ACCESS_TOKEN|PHONE_NUMBER_ID|VERIFY_TOKEN|APP_SECRET)=.+' /etc/truenest/staging.env   # phải ra 4
   sudo systemctl enable --now truenest-wa@staging
   ```
   Thiếu khoá nào thì cầu dừng và journal chỉ ghi tên khoá thiếu.
8. **Đặt webhook:** WhatsApp → Configuration → Webhook → Edit: Callback URL = địa chỉ công khai + `/wa-webhook`,
   Verify token = chuỗi ở bước 6 → Verify and save → Webhook fields → Subscribe `messages`.
9. **Thử:** từ máy Khanh (đã ghép `/linkwhatsapp`) nhắn số thử một tin căn → bot staging nhận.

Chỉ enable worker staging: `systemctl enable --now truenest-embed@staging`. Unit prod được cài nhưng không enable cho
tới khi LF3 qua cổng. Đo trên staging với ít nhất 100 ảnh: p50/p95 giây mỗi ảnh, MemoryPeak, Radar trước/sau (3 lượt
mỗi phía), `queue_counts()` sau backfill và staging_check. Cổng LF2: RSS không quá 600 MB, p95 không quá 1 giây/ảnh,
Radar không chậm hơn quá 10%.

## Sơ đồ thư mục trên VPS (13/11, quy ước tổ chức)
- `/opt/truenest/app/` chỉ chứa con trỏ `current/<env>`; `releases/` chỉ chứa bản có tên 12 ký tự hash (deploy.sh tự dọn, giữ 5).
- `/var/lib/truenest/<env>/` chỉ chứa dữ liệu thật của môi trường (DB, ảnh, nhật ký, sao lưu). Không để tệp thử ở đây.
- `/opt/truenest/scratch/` và `/var/lib/truenest/scratch/`: chỗ tạm cho bộ test, khảo sát; mỗi việc một thư mục đặt tên `<việc>-<dd-mm>` kèm README ghi lý do; xoá được bất cứ lúc nào.
- `/etc/truenest/`: env, registry, khoá sao lưu. Không để tệp nào khác.
- Đã dọn 13/11: `testrun-13-11` chuyển từ `releases/` sang `scratch/`; xoá 3 thư mục rỗng `staging/one*`.

## Promote DB staging sang prod

Chạy `promote_staging_db.sh --src staging --dst prod --dry-run` để chỉ kiểm tra; dùng `--into DIR` để tạo
`DIR/broker_bot.db` và `DIR/photos/` cho diễn tập; chỉ dùng `--apply` khi năm dịch vụ được kiểm tra đều đã dừng
(thêm `--overwrite` nếu chủ động lưu DB prod cũ thành bản `before-promote`).
Ngày cắt (Khanh duyệt 12/12): thêm `--hide-broker 8214732977` (lặp lại được cho nhiều ID) để giữ dữ liệu môi giới demo nhưng ẩn căn khỏi khách thật: mọi căn `submitted` của họ chuyển `expired` trên BẢN SAO (môi giới bật lại qua `PUT /api/listing/<id>/status`); số dòng `listing_changes` được giữ nguyên.

## Thứ tự cài (root, bằng tay)
1. `bash install.sh --dry-run` rồi `bash install.sh` (chép unit, script, registry, sinh sudoers từ registry, `daemon-reload`; không bật gì).
2. Tạo `/etc/truenest/prod.env` từ `env.example` (`sed s/ENVNAME/prod/g`), điền token, `chown root:truenest`, `chmod 640`. Staging: cổng web 18081, khóa 47841/47842.
   Tệp token R2 để ở `/etc/truenest/cloudflare_token` (640 root:truenest) nếu dùng R2.
3. Lấy mã nguồn vào `/opt/truenest/app` (git checkout, remote `origin`).
4. `systemctl enable truenest-web@prod truenest-bot@prod` (thêm `truenest-renter@prod` khi có token). `deploy.sh` chỉ động tới unit đang chạy hoặc đã enable.
5. `sudo -u truenest /opt/truenest/bin/deploy.sh main prod` (thử staging trước: `... main staging`).
6. Caddy chỉ khi có tên miền: xem `Caddyfile.example` (prod → 18080, staging → 18081). Trước khi bật: so dải IP Cloudflare trong tệp với cloudflare.com/ips và chạy `caddy validate`.
7. Soát bảo mật 15/11: `WEBAPP_DEV` trong env phải là 0 hoặc bỏ trống (`deploy.sh` từ chối deploy nếu khác); `ADMIN_TELEGRAM_ID` phải điền; `UNLIMITED_TELEGRAM_IDS` chỉ có Kevin; `WEBAPP_TRUSTED_PROXIES=127.0.0.1` (chỉ tin `CF-Connecting-IP` khi yêu cầu đến từ Caddy trên cùng máy).

### Cắt chuyển bản thật (PRODPREP 05/12/2026)
- Sau cắt chuyển, staging đặt `SHARE_REDIRECT_BASE=https://app.truenest.vn` trong ít nhất 90 ngày.
- Tên miền `app.truenest.vn` qua đường hầm có tên RIÊNG `truenest-tunnel-named-prod` (giống staging, không Caddy):
  Public Hostname `app.truenest.vn` → `http://127.0.0.1:18080`; ghi token: `.\deploy\vps\set-tunnel-token.ps1 -EnvName prod -Domain app.truenest.vn`
  (trước cắt chuyển health tên miền trả 502 là đúng: hầm nối, web prod chưa chạy).
- Token 2 bot: `.\deploy\vps\set-bot-tokens.ps1` (hỏi ẩn, getMe chỉ in id + username, không start gì).
- Deploy: `.\deploy\vps\deploy-prod.ps1` (gõ `prod`; mặc định commit staging đang chạy; chưa enable unit prod thì chỉ migrate + đổi `current/prod`).
- Máy chung (bot ops, cảnh báo, sao lưu, dọn rác, `OPS_HOST_ENV`, timer prod): `cutover-prod.sh --dry-run | --apply | --rollback`
  (chạy qua `ssh ... 'bash -s -- --dry-run' < deploy/vps/cutover-prod.sh`; ghi drop-in `/etc/systemd/system/<unit>.d/50-prodprep.conf`,
  không sửa unit trong repo; `--apply` đòi web@prod đang chạy). `disk_guard.sh` tự theo `OPS_HOST_ENV`; `deploy.sh` khởi động lại bot ops
  khi deploy đúng env mà `WorkingDirectory` của nó trỏ tới.
- Cầu WhatsApp: hai unit đọc cổng theo `/etc/truenest/<env>.env`; mặc định/staging giữ `BRIDGE_PORT=18090` và
  `WA_TUNNEL_TARGET=http://127.0.0.1:18090`. Trong `prod.env` đặt `BRIDGE_PORT=18091` và
  `WA_TUNNEL_TARGET=http://127.0.0.1:18091`; route `wa-webhook.*` của hầm prod trỏ `http://127.0.0.1:18091`.

## Việc Khanh phải cung cấp
- Tên miền (cho `WEBAPP_URL` và Caddy) và email ACME.
- Token: `TELEGRAM_BOT_TOKEN`, `RENTER_BOT_TOKEN` (prod), 2 token mới cho staging, token bot điều hành sau này.
- `ADMIN_TELEGRAM_ID`, `ANTHROPIC_API_KEY`, `R2_ACCOUNT_ID` + tệp token R2, khóa Google Maps (hiện ở `.env`/`*.txt` trên máy Windows, `start-all.ps1` đọc; trên VPS đưa vào env).
- Bot ops chạy từ `current/staging` trước prod và đọc `/etc/truenest/ops.env`; tạo từ `ops.env.example`, dán cùng `OPS_BOT_TOKEN` vào `prod.env` và `staging.env`. Khi cắt prod, đổi từ `current/staging` sang `current/prod` một lần ở: `truenest-ops.service`, `truenest-alert@.service`, `ExecStartPost` của `truenest-backup.service` và `truenest-restore-test.service`, và `RELEASE` + env-file trong `disk_guard.sh`; rồi restart thủ công. Bật kiểm sống: `systemctl enable --now truenest-alert-check@staging.timer` (khi có prod thêm `@prod`).

## Thêm bot hoặc môi trường mới
Một khối `[[service]]` trong `/etc/truenest/registry.toml` + một tệp `/etc/truenest/<env>.env` (+ thư mục `/var/lib/truenest/<env>/{logs,photos,backups}`) + chạy lại `install.sh` để sinh sudoers + `systemctl enable`. Không sửa unit, không sửa script. Cổng: web 18080+n, khóa bot 47831+10n, khóa khách 47832+10n.

## Lưu ý vận hành (đã đọc từ code, đọc kỹ)
- Con trỏ phát hành theo môi trường: `/opt/truenest/app/current/<env>` → `../../releases/<hash>`. Mỗi env một con trỏ để staging chạy bản khác prod. Tiến trình đã chạy giữ nguyên bản cũ tới khi restart.
- `.bot_stop` (tắt êm): `graceful_stop.py` đọc đường dẫn từ `BOT_STOP_FILE` (env.example đặt `/var/lib/truenest/<env>/.bot_stop`, ghi được); `opsctl` đọc cùng biến từ `/etc/truenest/<env>.env`. Env cũ thiếu biến thì lùi về tệp trong release + `ExecStartPre=+rm` như trước.
- Bot thoát mã 0 sau tắt êm nên `Restart=on-failure` không bật lại: `opsctl restart`/`deploy.sh` tự `start`.
- Rollback chỉ đổi mã; schema DB đã migrate không quay lại. Bản sao trước migrate nằm trong `<thư mục DB>/backups/`.
- Radar: `opsctl` từ chối mọi tên `radar-*`, `gap-fwd`. Điều khiển Radar cần phiên Radar đồng ý, chưa làm (TODO).

## Cô lập bí mật giữa các dịch vụ (soát bảo mật 15/11, M9)

Unit web/bot/bot khách (`truenest-{web,bot,renter}@.service`) có `InaccessiblePaths=/etc/truenest` và chỉ thấy `/var/lib/truenest/<env>` của chính nó (`TemporaryFileSystem` + `BindPaths`). Hệ quả: chiếm được tiến trình web/bot thì KHÔNG đọc được `r2.env`, `backup.key`, env của môi trường khác, và bản thử không đọc được DB bản thật. Biến môi trường vẫn nạp bình thường (systemd đọc `EnvironmentFile` bằng root trước khi dựng namespace).
Bot điều hành, `deploy.sh`, `opsctl`, sao lưu/khôi phục vẫn đọc được (cần cho việc của chúng) — đó là phần còn lại của rủi ro M9, chỉ admin dùng.
Cài: `install.sh` (chép unit + `daemon-reload`) rồi restart 3 dịch vụ mỗi môi trường. Kiểm trên VPS sau khi cài:
- `systemctl show truenest-web@staging -p InaccessiblePaths` có `/etc/truenest`;
- (root) `nsenter -t $(systemctl show -p MainPID --value truenest-web@staging) -m ls /etc/truenest /var/lib/truenest` → không thấy tệp, chỉ thấy `staging`;
- `/api/health` của cả hai môi trường vẫn 200, bot trả lời tin nhắn.

## Khoá Anthropic (AIKEY 29/11)
Từ 27/11 12:51 khoá trên staging bị Anthropic từ chối (401), mọi lời gọi AI hỏng mà không ai biết: bot lặng lẽ đọc
tin bằng luật. Giờ mỗi lần hỏng có một dòng `WARNING ai_error module=... status=... kind=... at=...` trong log
(không có khoá, header hay nội dung tin), và bot ops báo:
- khoá bị từ chối (401/403): báo ngay ở lượt quét kế (timer `truenest-ops-act@<env>` mỗi 2 phút từ ZALOKICK 09/12), rồi tối đa
  1 lần mỗi giờ khi còn hỏng. CREDPROBE 02/12: cùng lượt quét đó, mỗi 30 phút còn thăm dò miễn phí
  `GET /v1/models?limit=1` (không ai gửi bài thì khoá chết vẫn lộ), và `getMe` cho token bot Telegram
  (`TELEGRAM_BOT_TOKEN`, `RENTER_BOT_TOKEN`) + Graph cho token WhatsApp (`WA_ACCESS_TOKEN` + `WA_PHONE_NUMBER_ID`);
  thiếu cấu hình thì bỏ qua (`account/ops_signals_creds.py`);
- lỗi khác (timeout, rate_limit_error, overloaded_error, json...): báo khi có ≥ 5 lỗi liên tiếp trong 10 phút;
- một lời gọi thành công là hết báo. Bộ đếm nằm trong DB của env (bảng `ai_failures`, `ai_health`).

**Đặt khoá mới** (Khanh chạy ở gốc repo trên Windows):
```powershell
.\deploy\vps\set-ai-key.ps1                        # staging, hỏi khoá bằng ô nhập ẩn
.\deploy\vps\set-ai-key.ps1 -Target prod           # prod, hỏi gõ "prod" để xác nhận
.\deploy\vps\set-ai-key.ps1 -FromFile D:\...\khoa.txt -AlsoWindows   # đọc từ tệp, ghi luôn anthropic_key.txt
```
Script sao lưu `/etc/truenest/<env>.env` thành `.bak-ai-*`, thay dòng `ANTHROPIC_API_KEY`, khởi động lại các dịch
vụ đang bật của env (qua `opsctl restart`), rồi gọi `GET /v1/models` từ VPS. Khoá đi qua stdin của ssh và của
`curl -K -`, không nằm trên dòng lệnh. Đạt khi: `so_dong_khoa=1`, mọi dịch vụ `active`, `http=200 loai_loi=-`.
`-AlsoWindows` chỉ ghi `D:\TrueNest\TrueNestAssistant\anthropic_key.txt` khi VPS đã nhận khoá; sau đó chạy
`.\start-all.ps1`.

## AI đọc lại tin cho bản tin thị trường (MARKETAI 12/12)

`truenest-market-ai@staging.service` đọc bản chụp Radar chỉ-đọc, che SĐT/link/email rồi ghi các cờ thời hạn, wifi, bếp, máy lạnh và thú cưng vào `/var/lib/truenest/staging/market/market_ai.db`. `truenest-market@` chỉ dùng các cờ này khi `MARKET_AI_FIELDS=1`; mặc định build vẫn dùng parser. `install.sh` tự chép hai unit mới bằng glob, `daemon-reload`, rồi (mục 10) bật cả hai timer `truenest-market@staging.timer` và `truenest-market-ai@staging.timer` khi có `/etc/truenest/staging.env`; prod không bật. Giờ chạy (giờ VN): `truenest-market@` 04:40, 05:30, 06:30; `truenest-market-ai@` 04:30, 05:15, 06:15. `truenest-market@` có `MemoryMax=1200M` (12/12 peak đo được 600M, đúng trần cũ).

Khoá `ANTHROPIC_API_KEY` nằm trong env; `MARKET_AI_ENABLED` do unit đặt. Có thể đặt `MARKET_AI_DAILY_USD` (mặc định 1 USD/ngày VN), `MARKET_AI_MONTHLY_USD` (15 USD/tháng VN), và `MARKET_AI_FIELDS=1` trong `staging.env`. Chạm trần được ghi journal và gửi qua bot ops; bộ đọc không dùng sổ `ai_calls` của bot.

Timer staging đã do `install.sh` bật; chỉ cần bật tay nếu `staging.env` chưa có lúc cài: `systemctl enable --now truenest-market@staging.timer truenest-market-ai@staging.timer`. Chạy đo nhãn bằng tay (vẫn tính chi phí/caps): `sudo -u truenest /opt/truenest/venv/bin/python -m db.market.ai_reader --snapshot-dir /root/backup-staging --out /var/lib/truenest/staging/market/market_ai.db --eval /duong-dan/tin.jsonl --labels /duong-dan/nhan_tin.jsonl`.

## Sao lưu R2 (quyết định 12/11: mỗi đêm, giữ 30 bản, thử khôi phục mỗi tháng)
- Quy trình dựng lại máy và khôi phục từng loại dữ liệu: [RESTORE.md](RESTORE.md).
- `backup_r2.sh <env>`: lấy bản sao lưu đã verify (gọi `scripts.backup_db` của bot; thiếu mã bot thì tự sao lưu bằng API backup của SQLite + integrity_check + đếm hàng) cho `broker_bot.db` và `market_cells.db` → tar.zst → mã hoá `openssl aes-256-cbc -pbkdf2` bằng `/etc/truenest/backup.key` → `<env>/db/truenest-<env>-YYYYMMDD-HHMMSS.tar.zst.enc` lên R2; giữ 30 bản mới nhất theo tên. Ảnh gửi tăng dần thành các gói `<env>/photos/photos-*.tar.zst.enc` (tệp trạng thái `<thư mục DB>/backups/.r2_photos_sent`), không xoá gói ảnh cũ. Chỉ lấy hai DB và `photos/`; thư mục `bridge/` (phiên Zalo/WhatsApp) không bao giờ nằm trong danh sách.
- Chọn công cụ: VPS không có aws/rclone/sqlite3/age, có Python 3.14, openssl, zstd, gpg → S3 SigV4 viết bằng thư viện chuẩn (`r2_tool.py`, kiểm bằng vector thử của AWS: `python3 r2_tool.py selftest`), không cài thêm gì.
- Trước khi bật: tạo `/etc/truenest/r2.env` từ `r2.env.example` (640 root:truenest, khoá R2 RIÊNG chỉ quyền bucket sao lưu), `openssl rand -base64 48 > /etc/truenest/backup.key` (chủ truenest, 600) và CẤT MỘT BẢN khoá ra ngoài VPS (mất khoá = không giải mã được); rồi `systemctl enable --now truenest-backup.timer truenest-restore-test.timer`. Thiếu một trong ba tệp thì unit tự bỏ qua.
- Thử không cần khoá R2: `backup_r2.sh prod --dry-run`; `backup_r2.sh prod --target /thư/mục/thử`; đặt `TN_VAR`, `TN_ETC` để chạy trong sandbox.
- Dấu cho bot điều hành: `/var/lib/truenest/<env>/logs/backup_r2.last_ok` (dòng 1 = ngày giờ VN, dòng 2 = khoá bản vừa gửi); nhật ký `backup_r2.log`. Khôi phục: `restore_r2.sh <env> [--latest|--date YYYYMMDD] [--into DIR]` → giải vào thư mục tạm, kiểm integrity + số hàng từng bảng, KHÔNG ghi đè DB đang chạy, ghi `restore_r2.last_ok`. Gói ảnh giải tay bằng cùng khoá (restore_r2.sh chưa tự giải ảnh).

## Sao lưu 6 giờ (BACKUP 07/12/2026, Khanh duyệt «Bật sao lưu ngay + R2»)

- `truenest-backup-local@<env>.timer`: 00:15, 06:15, 12:15, 18:15 giờ VN, chạy `backup_local.py` của release đang chạy bằng user truenest. DB: API backup của SQLite (nhất quán khi bot đang ghi) → integrity_check + số hàng từng bảng khớp nguồn → gzip → `<env>/backups/periodic/broker_bot.periodic-*.db.gz`, giải nén kiểm lại, giữ 14 bản (3,5 ngày). Ảnh: gương tăng dần vào `<env>/backups/photos` (chung với job 03:00 của bot, không nhân đôi, không xoá). `bridge/` không bao giờ vào bản sao lưu.
- Song song vẫn còn job 03:00 trong bot (`broker_bot.daily-*.db`, giữ 14 ngày). Hai lớp này đều nằm CÙNG ổ đĩa VPS; chỉ R2 mới là bản ngoài máy.
- R2: có cả `/etc/truenest/r2.env` và `/etc/truenest/backup.key` thì mỗi lượt gọi thêm `backup_r2.sh <env> --own-snapshot` (mã hoá, giữ 30 bản trên R2, ảnh tăng dần); thiếu thì ghi «chua cau hinh R2» và bỏ qua. Mã thoát 3 = cục bộ xong, R2 hỏng.
- `install.sh` (deploy-staging.ps1 tự chạy khi unit đổi) tự `enable --now` timer cho env có `<env>.env` + DB — ngoại lệ duy nhất của luật «install.sh không enable».
- Nhật ký: `<env>/logs/backup_local.log`, dấu `backup_local.last_ok`. Chạy tay: `systemctl start truenest-backup-local@staging`. Khôi phục tay: `gzip -dc <tệp>.db.gz > /chỗ/tạm/r.db` rồi `PRAGMA integrity_check` (không ghi đè DB đang chạy khi chưa dừng dịch vụ).

### Bật R2 — việc của Khanh (một lần)
1. Cloudflare → R2: tạo bucket riêng cho sao lưu (ví dụ `truenest-backup`, khác bucket ảnh). Manage R2 API Tokens → Create API token, quyền **Object Read & Write**, phạm vi **chỉ bucket đó** (không Admin, không bucket ảnh). Ghi lại Access Key ID (32 ký tự hex) và Secret Access Key (64 ký tự hex); Account ID đã có trong staging.env.
2. Trên Windows, ở gốc repo: `.\deployps\set-r2-keys.ps1` → nhập tên bucket, Enter cho Account ID, dán hai khoá (không hiện chữ). Lệnh ghi `/etc/truenest/r2.env` (4 biến `R2_ACCOUNT_ID`, `R2_BUCKET`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, quyền 640 root:truenest), tạo `backup.key` và chép một bản về `Documents	ruenest-backup-staging.key` — cất bản này vào trình quản lý mật khẩu (mất khoá = không giải mã được bản R2). Lệnh cũng bật timer R2 03:30 sẵn có; chạy trùng với lượt 6 giờ là vô hại, chỉ làm 30 bản trên R2 phủ ít ngày hơn.
3. Kiểm: `ssh … 'systemctl start truenest-backup-local@staging; tail -3 /var/lib/truenest/staging/logs/backup_local.log; cat /var/lib/truenest/staging/logs/backup_r2.last_ok'` → dòng «R2: backup_r2.sh ma=0», last_ok có ngày hôm nay. Thử giải mã: `sudo -u truenest /opt/truenest/bin/restore_r2.sh staging --latest` → integrity ok + số hàng.

## Báo cáo sáng + /metrics /baocao trên bot ops (OPSBOT2a)
- `truenest-ops-report@<env>.timer` chạy 08:00 giờ VN (ghi múi giờ trong unit) mỗi ngày; thứ Hai VN gửi thêm tổng tuần. Chống gửi lặp bằng dấu `report-daily-<env>-<ngày VN>` trong `OPS_ALERT_DIR`. Bật: `systemctl enable --now truenest-ops-report@staging.timer` (bản thử bật ngay, tin gắn `[Bản thử]`; prod bật lúc cắt chuyển).
- `/opt/truenest/bin/opsreport <env> metrics|reports|report-action` là lệnh bot ops gọi cho `/metrics [env]`, `/baocao [env]` và nút `rpt:`; `install.sh` chép cùng `opsctl`. `OPS_DEFAULT_ENV` (ops.env) là env mặc định khi không gõ env.
- `truenest-alert-check@` có thêm `--registry`: gọi `/api/health` của web (chỉ địa chỉ 127.0.0.1/localhost), hai lần lỗi liền (~4 phút) báo sự cố, hồi phục báo một tin.
- Bot môi giới vẫn giữ `/metrics`, `/baocao` (Khanh quyết 21/11; bỏ sau 1 tuần prod).

## Hoá đơn, Premium, /deallog trên bot ops (OPSBOT2b)
- Cùng wrapper `opsreport <env> ...`, thêm lệnh: `premium-list`, `premium-approve ID [TIER]`, `premium-reject ID`, `bill-confirm DEAL`, `bill-reject DEAL`, `deallog`. Bot ops: `/approve [env] <id> premium`, `/reject [env] <id>`, `/deallog [env]`, nút `bill:<env>:confirm|reject:<deal>` dưới ảnh bill. Chỉ ADMIN_TELEGRAM_ID.
- Chống bấm hai lần nằm ở DB (một câu `UPDATE ... WHERE <trạng thái chờ>` + `rowcount`): hai lần bấm, kể cả hai tiến trình cùng lúc, chỉ một lần thắng và chỉ một tin tới môi giới. Tin cho môi giới xếp vào outbox kiểu `admin_action_notice`, bot môi giới gửi trong ≤ 2 giây.
- Ảnh bill: khi có `OPS_BOT_TOKEN` và `TRUENEST_ENV`, bot môi giới tải ảnh rồi gửi sang bot ops (nút `bill:`); gửi lỗi thì lùi về bot môi giới (nút `pay:`).
- Bot môi giới vẫn giữ `/approve`, nút `pay:confirm` / `pay:reject`, `/deallog` cùng hàm dùng chung (`account/admin_billing.py`), bỏ sau 1 tuần prod. Tin "MG xin Premium" nay đi bot ops.
- Trước khi cắt prod: đếm deal `paid=0 AND bill_sent_at IS NULL` trên DB VPS (từ chối bill của deal này trả "Bill này đã xử lý rồi.").

## Nút việc cần làm trên bot ops (truenest-ops-act@)
- Bản thử, sau khi deploy, đúng thứ tự: chạy `install.sh` (chép unit + `daemon-reload`), `systemctl restart truenest-ops`, rồi mới `systemctl enable --now truenest-ops-act@staging.timer` (bật trước thì tin có nút tới khi bot chưa biết nút `act:`). Timer quét việc tiền mỗi 2 phút (ZALOKICK 09/12, để báo cầu bị đá trong 3 phút) và chỉ gửi qua bot ops.
- Khi cắt prod: bản prod đã có code này, khởi động lại `truenest-ops`, rồi mới `systemctl enable --now truenest-ops-act@prod.timer`, rồi kiểm tra timer của cả prod và staging.

### Tín hiệu bảo mật + tin cậy (OPSACT lượt 4: SSH lạ, SSH còn mật khẩu, WEBAPP_DEV, tin kẹt, web chậm/5xx, thử khôi phục, dịch vụ im)
- **Bước cài (root, một lần):** `install.sh` chép lại `truenest-ops-act@.service` (có `SupplementaryGroups=systemd-journal` để user `truenest` đọc `journalctl -u ssh`, không thêm quyền gì khác), `daemon-reload`, rồi `systemctl restart truenest-ops` (bot phải biết kết quả `run` trước khi tin có nút lệnh), rồi `systemctl restart truenest-ops-act@staging.service` nếu timer đang bật. Chưa kiểm trên VPS: `sudo -u truenest -g systemd-journal journalctl -u ssh -n 1` phải ra dòng, không lỗi quyền.
- **`OPS_HOST_ENV` trong `/etc/truenest/ops.env`:** tín hiệu của cả máy (SSH lạ, SSH mật khẩu, thử khôi phục) chỉ quét ở env này để khỏi báo hai lần (mỗi env một tiến trình ops-act trên cùng VPS). Mặc định `prod`; **bản thử đặt `OPS_HOST_ENV=staging` cho tới lúc cắt prod, khi cắt prod đổi về `prod`** (hoặc xoá dòng).
- **`OPS_SSH_KNOWN_FP` trong `/etc/truenest/ops.env`:** các dấu vân `SHA256:...` của khoá SSH quen (Khanh), cách nhau bằng dấu phẩy. Lấy bằng `ssh-keygen -lf ~/.ssh/authorized_keys` trên VPS. Khoá không có trong danh sách thì mỗi ngày báo một lần (so theo dấu vân, không theo IP). Bot không bao giờ sửa danh sách này, `sshd_config` hay `authorized_keys`: nút `Đúng là tôi` chỉ đóng tin, muốn thêm khoá phải sửa tay `ops.env`.
- **`OPS_SSHD_CONFIG`** (mặc định `/etc/ssh/sshd_config`): tệp cấu hình sshd và các tệp `Include` được đọc để biết `PasswordAuthentication`. Chưa kiểm: `sshd_config.d/*.conf` do cloud-init đặt có thể là 600 (user `truenest` không đọc được) thì tín hiệu `ssh_password` báo lỗi đọc (log `ops signal ssh_password failed`), không báo sai; khi đó cần `chmod 640` + nhóm đọc.
- Nút lệnh (`Khởi động lại`, `Lùi bản`, `Thử lại`) hỏi lại 60 giây; `Xem log` chạy ngay. Bot ops chỉ chạy `opsctl restart|logs`, `deploy.sh <bản trước> <env>`, `restore_r2.sh <env> --latest` bằng danh sách tham số, ghi `act-run ...` vào log.
- Trước khi bật tin `Web chậm`: đo trên VPS bao nhiêu dòng `webapp.access` khớp mẫu (đo 22/11 chỉ 393/2.926 dòng khớp) vì p95 chỉ đúng cho phần khớp.


## Chủ đề (topic) trong chat bot ops — OPSTHREAD 29/11/2026

Sáu chủ đề: Cần xử lý, Hệ thống, Báo cáo, Cung, Cầu, Sweep (mẫu `ui/mock-opsthread-2026-11-29/`). Chưa bật thì mọi tin gửi như cũ.
1. BotFather > bot ops > Bot Settings > bật **Threaded mode**.
2. Trên VPS, một lần: `sudo -u truenest env PYTHONPATH=/opt/truenest/app/current/staging /opt/truenest/venv/bin/python -m tgkit.ops_topics --env-file /etc/truenest/ops.env ensure`. Lệnh kiểm `getMe.has_topics_enabled`, tạo chủ đề còn thiếu, ghi `ops_topics.json` trong `OPS_ALERT_DIR`, in `OPS_TOPIC_HE_THONG=<id>` và `OPS_TOPIC_SWEEP=<id>` (không in token) cho phiên Radar đặt env. Chạy lại an toàn (không tạo trùng); `show` chỉ đọc tệp.
   Chủ đề thêm sau (ví dụ «Hỗ trợ» 07/12): bot ops tự chạy `ensure-missing` mỗi lần khởi động (deploy env của bot ops khởi động lại nó), chỉ tạo chủ đề còn thiếu khi chủ đề đã bật, không gọi getMe (TGFIX 07/12).
3. Tắt khẩn cấp: `OPS_TOPICS=0` trong ops.env (hoặc xoá `ops_topics.json`). Chủ đề bị xoá tay: lần gửi kế tiếp gặp "thread not found" tự tạo lại đúng 1 lần.
4. Tin có nút callback của bot môi giới vẫn đi bot môi giới (chat đó không có chủ đề), không kèm thread id.

## Inline mode cho bot môi giới (INLINEMODE 29/11) — việc Khanh làm ở BotFather
Môi giới gõ `@<bot> 2pn sơn trà` (hoặc `12tr hải châu`, tên toà, mã căn) trong bất kỳ chat nào, chọn căn của chính mình, thẻ căn (ảnh + tóm tắt + link /s/) được chèn vào chat. Code đã có trong `broker_clients/feat_inline.py`; bot chỉ nhận inline khi BotFather bật:
1. BotFather → `/setinline` → chọn `@truenest_assistant_stagingbot` → placeholder gợi ý: `2pn sơn trà`.
2. Tuỳ chọn: `/setinlinefeedback` → chọn bot → `Enabled` (100%). Khi bật, lúc môi giới chọn một căn, trang chia sẻ của căn đó được đặt `sent_confirmed_at` (hiện trong danh sách link đã gửi). Không ghi khách nào và không ghi lịch sử gửi. Không bật thì thẻ vẫn gửi được, trang chỉ không hiện trong danh sách link đã gửi.
3. Bản thật (prod) làm lại hai bước trên cho bot prod khi được duyệt. Môi giới chưa đăng ký thấy nút «Đăng ký TrueNest» mở chat bot, không thấy căn nào.
