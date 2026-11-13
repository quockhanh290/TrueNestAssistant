# VPS: cấu trúc, đường scale, bot điều hành (13/11/2026)

Nhãn: [ĐO] đo trực tiếp trên VPS 13/11 09:55 giờ VN · [ĐỌC] đọc từ code/tài liệu · [ĐỀ XUẤT] chưa ai quyết · [CHƯA BIẾT].
Bổ sung và thay mục 2 của `plan-2026-11-12.md`. Chưa sửa gì trên VPS.

## 1. VPS hiện trạng [ĐO]
| Hạng mục | Số đo |
|---|---|
| Máy | truenest-radar, Ubuntu 26.04.1, 4 nhân, RAM 7.936 MB, ổ 77 GB (trống 68 GB), không swap |
| Múi giờ hệ thống | Asia/Ho_Chi_Minh. Máy Windows cũ chạy giờ Calgary, nên hai chỗ `datetime.now()` không múi giờ trong code sẽ đổi hành vi khi lên VPS (cần xem từng chỗ) |
| RAM | đang dùng 1.899 MB, available 6.036 MB. Đỉnh `%memused` theo ngày (sysstat): 18,4 → 18,9 → 20,5 → 22,4 → 22,6 → 24,0 → 24,9 → 26,4 → 26,6 (05→13/11). Tăng đều ~1 điểm mỗi ngày trong 9 ngày. Tiến trình lớn nhất là Chrome của Radar (renderer 708 MB, chạy 8,9 ngày). Chỉ 9 điểm, chưa kết luận là rò rỉ |
| Tải | loadavg-5 đỉnh theo ngày 1,17 → 1,66, hôm nay 1,34 (không phải 0,8 như ghi chú cũ) |
| Python | chỉ có 3.14.4. `apt-cache policy python3.11/3.12` không có candidate |
| Chưa cài | caddy, nginx, sqlite3, uv, rclone, docker |
| Cổng đang nghe | chỉ 22 (mọi địa chỉ), còn lại là 127.0.0.1: 5900, 6080, 9222, 14002, DNS. **80/443/18080/4783x đều trống** |
| ufw | inactive. SSH mở ra toàn mạng, đăng nhập chỉ bằng key (`PasswordAuthentication no`, `PermitRootLogin prohibit-password`) |
| Reboot | `/var/run/reboot-required` có tệp (kernel chờ khởi động lại). `Automatic-Reboot` đang tắt. Khi ai đó reboot, dịch vụ TrueNest phải tự lên lại |
| Mạng ra ngoài | Telegram: connect p50 219 ms, p95 254 ms; total p50 668 ms, p95 765 ms, 20/20 thành công. Anthropic: connect p50 53 ms, total p95 193 ms. Cloudflare API: connect p50 32 ms. Cùng phép đo từ máy Windows hiện tại tới Telegram: connect p50 240 ms, total p50 720 ms, p95 811 ms. Vậy **VPS nhanh hơn hoặc bằng máy hiện tại** (phép đo là kết nối tới trang chủ api.telegram.org, trả 302, không phải một lệnh API thật) |
| IP có bị chặn không | Không. Telegram trả `401 {"ok":false}`, Anthropic trả 405 |
| Tailscale | `Logged out` (Radar có `gap-fwd.service` chuyển tiếp qua Tailscale tới 100.116.58.45; việc của Radar, ghi lại để phiên Radar biết) |

## 2. Quy ước của Radar (để TrueNest không đụng) [ĐO]
- Chạy dưới **root**, code ở `/root/workspace/fb-scan-chromium`, venv ở `venv/`, ghi chú vá ở `VPS_PATCHES.md`.
- Unit tên `radar-*` (backup, deadman, groups-hunt, groups-join, tier15/30/120, watchdog) chạy bằng **timer**, cộng `gap-fwd.service` và Chrome nằm ngoài systemd.
- `/opt` chỉ có `google/`, `meta-chromium/`; `/srv`, `/var/lib` không có gì của Radar; không có `/etc/radar*`.
- Kết luận: tên `truenest-*`, user riêng, thư mục `/opt`, `/etc`, `/var/lib` của TrueNest **không trùng** thứ gì của Radar.

## 3. Cấu trúc đề xuất [ĐỀ XUẤT]
Nguyên tắc: **một môi trường = một tên**. Mọi đường dẫn, unit, cổng, tệp env đều sinh ra từ tên môi trường (`prod`, `staging`, sau này `eu`, `lab`…). Thêm một bot hay môi trường mới = thêm một dòng đăng ký + một tệp env, không sửa unit.

```
user hệ thống   truenest (không đăng nhập, không sudo)
/opt/truenest/
   app/                git checkout (một bản, dùng chung mọi môi trường)
   releases/<hash>/    mỗi lần deploy một thư mục; current -> releases/<hash>  (quay lại = đổi symlink)
   venv/               Python riêng, khoá bằng requirements.lock
   bin/                deploy.sh, backup_r2.sh, restore_r2.sh, opsctl (xem mục 4)
/etc/truenest/
   registry.toml       DANH SÁCH BOT: tên, loại, unit, env, health URL, cổng (nguồn sự thật duy nhất)
   prod.env  staging.env     quyền 600, chủ truenest
/var/lib/truenest/<env>/    broker_bot.db, photos/, market_cells.db, backups/
/var/log/truenest/<env>/    hoặc journald
/etc/systemd/system/
   truenest-web@.service  truenest-bot@.service  truenest-renter@.service   (unit mẫu, %i = tên môi trường)
   truenest-ops.service   truenest.slice  truenest-staging.slice
   truenest-backup.timer  truenest-backup.service
Cổng            web: 18080 prod, 18081 staging, 18082… (mỗi môi trường +1) · khoá bot: 47831+10×n, khoá bot khách: 47832+10×n
Proxy           Caddy riêng của TrueNest ở 80/443 (hiện trống): prod.<tên miền> → 18080, staging.<tên miền> → 18081, ops.<tên miền> không mở
```
Bản thử: `systemctl start truenest-bot@staging` dùng `EnvironmentFile=/etc/truenest/%i.env` và `Slice=truenest-%i.slice`.

## 4. Bot điều hành: một bot duy nhất bạn nói chuyện [ĐỀ XUẤT]
Yêu cầu của chủ dự án 13/11: sau này chỉ giao tiếp với một bot cho cả hệ thống.

**Thiết kế**
- Là **một dịch vụ riêng `truenest-ops`, token riêng**, không nằm trong tiến trình bot môi giới. Lý do: bot môi giới chết hay treo thì bot điều hành vẫn còn để bạn bấm khởi động lại.
- Đọc `registry.toml` để biết có những bot nào. Thêm bot mới = thêm vào registry, bot điều hành tự biết, không sửa code.
- Chỉ nhận lệnh từ `ADMIN_TELEGRAM_ID` (đã có trong cấu hình), kiểm ở máy chủ mỗi lệnh. Mọi người khác bị im lặng.
- **Không có shell**. Chỉ một danh sách lệnh cố định, gọi qua `opsctl` (script nhỏ trong `/opt/truenest/bin`). `opsctl` chỉ đụng unit `truenest-*`, không bao giờ đụng `radar-*`; kiểm tên bằng danh sách cho phép chứ không bằng cấm.
- Lệnh có hậu quả (restart, deploy, rollback, khôi phục) hiện nút **Xác nhận**; deploy mặc định chạy trên staging trước.
- Mọi lệnh ghi vào nhật ký (ai, lệnh, kết quả, giờ).

**Lệnh dự kiến**
| Lệnh | Việc |
|---|---|
| `/status` | một tin: mỗi bot (tên, active/failed, uptime, RAM, health 200?), RAM/ổ đĩa/tải VPS, bản R2 gần nhất, số lỗi 409/Traceback 6 giờ qua |
| `/logs <bot> [n]` | n dòng cuối, đã che token |
| `/restart <bot>` | restart êm (ghi `.bot_stop`, chờ ≤30 s) |
| `/deploy <hash\|main> [staging\|prod]` | chạy `deploy.sh`, báo từng bước, tự quay lại nếu hỏng |
| `/rollback <bot>` | về bản trước |
| `/backup` / `/restore_test` | sao lưu ngay / khôi phục thử vào thư mục tạm |
| `/usage` | chi phí AI hôm nay so trần, số người dùng |
| `/bots` | liệt kê registry; thêm bot theo hướng dẫn trong tài liệu, không thêm qua chat |

**Cảnh báo chủ động** (bot nhắn bạn không cần hỏi): dịch vụ failed, health lỗi 2 lần liên tiếp, ổ trống dưới 10 GB, RAM nhóm TrueNest vượt trần, thiếu bản R2 đêm qua, lỗi 409, chạm trần chi phí AI.

**Đã có sẵn trong code [ĐỌC]:** bot môi giới đã có `ADMIN_TELEGRAM_ID`, trần AI (`ai_budget.py`), sao lưu 03:00. Bot điều hành chỉ đọc kết quả các thứ này, không viết lại.

**Radar:** `radar-watchdog.service --alert` và `radar-deadman` đã có kênh báo riêng của Radar [CHƯA BIẾT kênh nào]. Đề xuất giai đoạn đầu bot điều hành chỉ **đọc** `systemctl is-active radar-*` và nhắc trong `/status`, không điều khiển Radar.

## 5. Đường scale: nấc nào, khi nào [ĐỀ XUẤT; ngưỡng có nhãn]
| Nấc | Khi nào chuyển | Làm gì |
|---|---|---|
| 0. Một VPS chung Radar (kế hoạch này) | bây giờ | prod + staging, giới hạn RAM/CPU bằng slice, Caddy riêng |
| 1. Tách Radar khỏi TrueNest | RAM available của VPS dưới 2 GB trong 24 giờ, hoặc Radar làm TrueNest chậm (T_ack p95 > 5 s), hoặc Radar thêm việc nặng. Xu hướng RAM Radar tăng ~1 điểm/ngày là lý do theo dõi | thuê VPS thứ hai cho TrueNest; chép `/opt/truenest`, `/etc/truenest`, `/var/lib/truenest` (mọi thứ đã gói theo cấu trúc trên); đổi DNS |
| 2. Nhiều bot / nhiều thành phố | có bot thứ hai (bot sale, bot thành phố khác) | thêm dòng vào `registry.toml` + tệp env + `systemctl enable truenest-bot@<tên>`; không sửa code deploy |
| 3. Quá tải bot đơn | đo lại 100 người đồng thời sau WAL vẫn không đạt T_ack ≤ 5 s [CHƯA ĐO]; nút thắt đã biết là hàm DB đồng bộ chạy trên vòng asyncio một luồng, nên thêm nhân CPU không giúp | tối ưu đường DB trước; chỉ khi không đủ mới tách web và bot sang máy riêng |
| 4. Nhiều tiến trình cùng một token | rất xa | polling chỉ cho một tiến trình mỗi token (lỗi 409 nếu hai). Muốn nhiều worker phải chuyển webhook + hàng đợi, và DB SQLite một ghi sẽ phải đổi. Đây là thay đổi kiến trúc, chưa đặt vào kế hoạch |

Lý do cấu trúc ở mục 3 chịu được nấc 1–2: không có đường dẫn nào ghi cứng tên máy; dữ liệu, bí mật, code tách thư mục; môi trường sinh từ tên.

## 6. Thứ tự làm từng mục (mỗi mục xong mới sang mục sau)
| # | Mục | Ai | Cổng kiểm |
|---|---|---|---|
| 1 | **Khảo sát VPS (xong)** | tôi | mục 1–2 ở trên |
| 2 | Chốt cấu trúc mục 3 + bot điều hành mục 4 (bạn duyệt) | K | các lựa chọn bên dưới |
| 3 | Hạ tầng nền: user `truenest`, thư mục, ufw (22/80/443), Python, Caddy | tôi qua SSH, từng lệnh bạn duyệt | `ss -ltn` đúng; Radar vẫn chạy: so `systemctl is-active radar-*` và tải trước/sau |
| 4 | Sửa repo: requirements (Pillow, tzdata), tệp env, unit mẫu, `deploy.sh`, `opsctl`, `registry.toml` | Sonnet | `systemd-analyze verify` 0 lỗi; test Linux đạt bằng bản Windows |
| 5 | Bot thử staging (token mới) | tôi + Sonnet | health 200; tin vào bot thử trả lời < 5 s |
| 6 | Bot điều hành `truenest-ops` | Sonnet code, tôi kiểm | mọi lệnh trong bảng chạy được trên staging; người lạ gửi lệnh không có phản hồi; deploy cố ý hỏng tự quay lại |
| 7 | Sao lưu R2 + khôi phục thử | Sonnet | như bước 7 của plan-2026-11-12 |
| 8 | Diễn tập chuyển dữ liệu, đo tải, cắt chuyển | như plan-2026-11-12 bước 13–19 | như cũ |

## 7. Chưa biết
- Python: dùng bản nào cho PTB 21.6 (3.14 chưa thử, 3.12 phải cài bằng uv hoặc nguồn ngoài apt). [CHƯA BIẾT]
- Hai chỗ `datetime.now()` không múi giờ sẽ lệch từ giờ Calgary sang giờ VN. [CHƯA ĐỌC từng chỗ]
- Xu hướng RAM của Radar tăng đều: 9 điểm, chưa rõ nguyên nhân. Cần theo dõi tiếp.
- Kênh báo động hiện tại của Radar. [CHƯA BIẾT]
- Bộ test chạy trên Linux. [CHƯA CHẠY]
